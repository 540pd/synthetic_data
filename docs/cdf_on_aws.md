# CDF on AWS

Snapshot of the Claude Doc [CDF on AWS](https://claude.ai/artifact/UTVVNDxS3Qz6iPurCKd2Tc), exported 2026-11-25. How the pipeline runs on S3, AWS Glue (Python shell) and Athena; code in [`aws/`](../aws/). See [README](README.md).

## Overview

The CDF pipeline runs on three AWS services: **S3** holds every layer, **AWS Glue** runs each pipeline stage as a Python shell job, and **Athena** queries the harmonized, curated and golden layers. All layers are CSV for now; Parquet comes later and changes only the storage step.

The Glue jobs do not reimplement the pipeline. Each job downloads the code bundle and its input tables from S3, runs the same Python script the local tests verify, and uploads what the script wrote, one S3 prefix per table. The pipeline scripts use only the Python standard library and give byte-identical output on Python 3.9 (Glue) and 3.12 (local).

| Step | What happens | Service |
| --- | --- | --- |
| 1. Land | Source extracts arrive unchanged under `raw/` | S3 |
| 2. Harmonize | One clean table per source object; failing rows quarantined | Glue job `cdf-harmonize` |
| 3. Check | Plausibility rules; an error rule stops the run | Glue job `cdf-plausibility` |
| 4. Resolve identity | One customer_id per person across Contact, User, orders and web ids, from the harmonized tables | Glue job `cdf-identity` |
| 5. Curate | Customer, commerce and engagement tables, each carrying customer_id; market and social tables from Google Trends and Sprinklr | Glue jobs `cdf-curated_domain`, `cdf-curated_market` |
| 6. Signals | Monthly facts, indicator changes, Hidden Signal evidence | Glue job `cdf-curated_signals` |
| 7. Golden | customer\_360, need state, audiences, features | Glue job `cdf-golden` |
| 8. Query | Typed views over every table | Athena |

**Verified:** the full pipeline run through the Glue job code against a local stand-in for the bucket reproduces all 37 published tables of the reference build byte for byte (plus the identity stage's working data under curated/_identity/); this runs in the test suite (`datagen/tests/test_aws.py`). Pega's harmonized table is built from raw, so `aws/bootstrap.py` now loads only Sprinklr and Google Trends as frozen inputs.

## Current way of working: notebooks on S3 (2026-11-26)

The pipeline currently runs as AWS Glue notebooks directly on S3, from aws/notebooks/; the Glue jobs and Athena sections below are kept for later and are not maintained for now. Each notebook is self-contained (engine, mappings, schemas and catalogues in cells) and is generated from the repo, so it always matches the local pipeline byte for byte.

| # | Notebook | Reads | Writes |
| --- | --- | --- | --- |
| 1 | archive/cdf_test_raw2harmonized.ipynb | raw | harmonized |
| 2 | cdf_test_harmonized2curated.ipynb | harmonized | identity first (customer_identity_map, customer_registry; identity_link under curated/_identity/), then the curated domain tables, each carrying customer_id |
| 3 | cdf_test_curated2signals.ipynb | curated | curated signals |
| 4 | cdf_test_curated2golden.ipynb | curated | golden |
| – | archive/cdf_test_harmonized2curated.ipynb | harmonized | the same as 2, with dated file names (<entity>_<yyyymmdd>.csv) |

Since 2026-11-26 identity resolution runs before the curated domain (in the pipeline as the identity stage, in notebook 2 as its first step), and web consent keeps only changes of state. Pega is in all of them since 2026-11-26: notebook 1 harmonizes pega_data_<yymmdd>_1.csv (the export's duplicate request rows go to quarantine), notebook 2 resolves cases by email and phone and writes engagement/service_case, notebook 3 writes customer_service_monthly and the care evidence, and notebook 4 adds the care columns to customer_360 and the activation guard (suppression_reason) to customer_audience. After any change to the model or pipeline, the notebooks are regenerated with aws/notebooks/build/ and checked against the reference build.

## S3 layout

One bucket, one prefix for the CDF (default `cdf`). Every harmonized, curated and golden table has its own prefix, because Athena reads a whole prefix as one table. `load_date` is the date of the raw extract a run processed; each run writes a new partition and never changes an older one.

| Prefix | Holds |
| --- | --- |
| `cdf/raw/<source hierarchy>/<file>` | Raw extracts exactly as delivered (CSV, User JSON, clickstream NDJSON); the extract date is in the file name |
| `cdf/harmonized/<table>/load_date=YYYY-MM-DD/<table>.csv` | Harmonized tables (9 in scope, including Pega pega_service_request, Google Trends google_trends and Sprinklr social_interactions since 2026-11-26; nothing parked) |
| `cdf/curated/<table>/load_date=YYYY-MM-DD/<table>.csv` | Curated domain, identity, market and signal tables (25) |
| `cdf/golden/<table>/load_date=YYYY-MM-DD/<table>.csv` | customer\_360, customer\_need\_state, customer\_audience, customer\_features |
| `cdf/<layer>/_quarantine/<table>/load_date=.../` | Rows that failed their schema, with the reason |
| `cdf/<layer>/_reports/<stage>/load_date=.../` | Run and plausibility reports, one prefix per stage |
| `cdf/_manifest/<layer>.json` | Table name → path inside the job workspace (lets a job download its inputs) |
| `cdf/code/` | `cdf_code.zip` (pipeline scripts + model files) and `cdf_glue_job.py` |
| `cdf/athena-results/` | Athena query results |

Inputs are read from the newest partition at or before the run's `load_date`, so a stage can be rerun for any past date. Rerunning a date replaces that date's partitions as a whole. Encryption comes from the bucket's default encryption (SSE-S3, or SSE-KMS with a customer managed key).

## Storage adapter

The pipeline scripts read and write a local `data/` tree. Instead of changing them, the job module `aws/glue/cdf_glue_job.py` wraps each run:

1. **Code:** download `cdf/code/cdf_code.zip` and unpack it into a fresh workspace (`/tmp/cdf_work`).
2. **Inputs:** for each input layer, read `cdf/_manifest/<layer>.json` and download every table's newest partition (at or before `load_date`) to its workspace path. For harmonize, download the raw files whose name carries the `load_date`; a missing extract stops the job.
3. **Run:** execute the unchanged script (`scripts/<stage>.py`) in the workspace. A non-zero exit fails the Glue job.
4. **Outputs:** every file the script wrote is uploaded to its table prefix for this `load_date`, the date's old partition files are removed first, and the layer manifest is updated. Files are detected by modification time, so a stage whose output did not change still publishes its partition.

The same module runs locally against a folder that stands in for the bucket (`LocalStore`), which is how it is tested. Raw stays as delivered; harmonized and above stay CSV. Moving to Parquet later means changing only the upload and download functions (and the Athena DDL), not the pipeline logic.

## Glue jobs

One Glue **Python shell** job per stage (Python 3.9, standard library + boto3 only). All jobs share the script `s3://<bucket>/cdf/code/cdf_glue_job.py`; the `--stage` argument picks the stage. They run in this order:

| Job | Script | Reads | Writes | DPU |
| --- | --- | --- | --- | --- |
| `cdf-harmonize` | harmonize.py | raw (files dated load\_date) | harmonized | 0.0625 |
| `cdf-plausibility` | check\_plausibility.py | harmonized | harmonized report; fails on error rules | 0.0625 |
| `cdf-identity` | build\_identity.py | harmonized | curated identity\_link, customer\_identity\_map, customer\_registry | 1 |
| `cdf-curated_domain` | build\_curated\_domain.py | harmonized + curated identity map | curated customer, commerce, engagement (with customer\_id) | 1 |
| `cdf-curated_market` | build\_curated\_market.py | harmonized google\_trends + keyword theme map | curated search interest | 0.0625 |
| `cdf-curated_signals` | build\_curated\_signals.py | curated | curated signal tables | 1 |
| `cdf-golden` | build\_golden.py | curated + previous golden | golden tables | 1 |

**Parameters:** `--stage` and `--bucket` and `--prefix` are set on each job; `--load_date YYYY-MM-DD` is passed per run; `--code_key` optionally points at another code bundle. Golden reads the previous golden partition so an audience member keeps its original `entered_at`.

**Orchestration:** `aws/run_pipeline.py --load_date ...` starts the jobs in order and stops at the first failure; `--from_stage` restarts mid-way. Logs are in CloudWatch (`/aws-glue/python-jobs/output` and `/error`). An EventBridge rule on raw arrival or a Glue workflow can replace the script later.

## Athena

`aws/athena_ddl.py` generates the DDL from the model's schemas (`aws/athena/ddl.sql`): three databases (`cdf_harmonized`, `cdf_curated`, `cdf_golden`), 36 tables and 36 typed views.

- **Tables** hold every column as STRING in the CSV's exact column order (OpenCSVSerde, header skipped). They are partitioned by `load_date` with partition projection, so new partitions appear without a crawler or `MSCK REPAIR`. A test checks every table's columns against its CSV header.
- **Views** `v_<table>` cast each column to its schema type: integer → BIGINT, number → DOUBLE, boolean, date → DATE, date-time → TIMESTAMP; empty strings become NULL. Query the views.

Example queries:

```sql
-- Who is in each audience today, and can we reach them?
SELECT audience_id, count(*) AS members, sum(CASE WHEN is_activatable THEN 1 ELSE 0 END) AS activatable
FROM cdf_golden.v_customer_audience
WHERE load_date = '2026-11-24'
GROUP BY audience_id ORDER BY audience_id;

-- Need state: primary reading and confidence across customers
SELECT primary_use_case, primary_need, primary_brand_act, confidence, count(*) AS customers
FROM cdf_golden.v_customer_need_state
WHERE load_date = '2026-11-24'
GROUP BY 1, 2, 3, 4 ORDER BY customers DESC;

-- Why one customer reads HS01: the evidence that supports it
SELECT evidence_code, evidence_strength, observed_value
FROM cdf_curated.v_hs_customer_evidence
WHERE load_date = '2026-11-24' AND customer_id = '<customer_id>' AND use_case = 'HS01' AND supports = true;
```

In the queries, `load_date` picks the run; the rows' own `as_of_date` is the extract date the data describes.

## Security and IAM

- **Glue job role** (trusted by `glue.amazonaws.com`): the AWS managed policy `service-role/AWSGlueServiceRole` plus `aws/iam/glue_job_policy.json`, which allows list, read, write and delete only under the lake prefix. With SSE-KMS and a customer managed key, add `kms:Decrypt` and `kms:GenerateDataKey` on that key.
- **Encryption:** bucket default encryption; block public access on the bucket; TLS only (a bucket policy denying `aws:SecureTransport = false`).
- **Analysts:** Athena on the `cdf_*` databases, read on the lake prefix, read/write on `cdf/athena-results/`. Point them at the typed views of golden, not at raw.
- **Personal data:** raw, harmonized contact and golden customer\_360 hold direct identifiers (name, email, phone, address). The PII class of every column is in the data model workbook (Column Dictionary). Next step: Lake Formation tags from those classes for column-level access, and a masked golden view for analysts.
- **Consent:** activation uses `customer_audience.is_activatable` and the eligible channels, which already apply the consent gate.

The details are in `aws/iam/README.md`.

## Deploy and run

One-time setup:

1. Create the S3 bucket (default encryption on, public access blocked) and the Glue job role (section above).
2. Deploy code, jobs and Athena tables: `python aws/deploy.py --bucket <bucket> --role <role-arn> [--region <region>]`. Add `--dry_run` first to see what it will do. Rerun it after any model or code change; it updates the jobs and tables in place.
3. Load the first extract and the frozen parked inputs: `python aws/bootstrap.py --bucket <bucket>`. In production the sources deliver to `cdf/raw/` instead.

Each extract:

4. `python aws/run_pipeline.py --load_date 2026-11-24` runs the six jobs in order.
5. Check: the plausibility report under `cdf/harmonized/_reports/plausibility/`, no files under `cdf/*/_quarantine/`, and the Athena audience query returning ten audiences (one per Hidden Signal).

Before deploying a change, run it locally: `python aws/run_local.py` runs the whole AWS pipeline against a local folder and checks every table against the reference build; `python -m pytest datagen/tests` includes it.

| File | Purpose |
| --- | --- |
| `aws/glue/cdf_glue_job.py` | The Glue job: storage adapter and stage runner |
| `aws/build_bundle.py` | Builds `cdf_code.zip` (scripts + model files) |
| `aws/bootstrap.py` | Loads raw extracts and frozen parked inputs |
| `aws/deploy.py` | Uploads code, creates or updates the Glue jobs, runs the Athena DDL |
| `aws/run_pipeline.py` | Runs the jobs in order for one `load_date` |
| `aws/run_local.py` | Runs the same jobs against a local folder and verifies the output |
| `aws/athena_ddl.py`, `aws/athena/ddl.sql` | Athena tables and typed views |
| `aws/iam/` | Glue job policy and IAM notes |

**Not yet run against a real AWS account.** The jobs, adapter and DDL are tested locally (the adapter end to end, the DDL against every CSV header); `deploy.py` and `run_pipeline.py` use standard boto3 calls but have only been dry-run. The first real deployment should go to a dev account.

## Path to scale, and open decisions

The Python shell jobs run on one node (up to 16 GB). That is ample for the synthetic data (about 8,000 web events) and for a pilot client, not for full-volume clickstream.

| Step | When | Change |
| --- | --- | --- |
| Parquet | Agreed for later | Write Parquet for harmonized and above (upload / download functions and DDL only); raw stays as delivered |
| Iceberg tables | With Parquet | Upserts, deletes and history (settles the history decision OD01) |
| Glue Spark | When volume needs it | Port the engines to PySpark stage by stage, starting with harmonize and signals; each port is checked against the Python version on the same data until they match |
| Orchestration | Before daily runs | EventBridge on raw arrival → Step Functions or a Glue workflow |
| Lake Formation | Before analysts get access | Column-level permissions from the PII classes; masked golden view |
| Infrastructure as code | Before a second environment | CDK or Terraform for the bucket, role, jobs and Athena |

Open decisions:

- [ ] Region, account and bucket naming; dev and prod environments
- [ ] Orchestration: run script now; EventBridge + Step Functions or Glue workflow later?
- [ ] Lake Formation now or after the pilot?
- [ ] CDK or Terraform?
