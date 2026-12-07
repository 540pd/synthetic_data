# CDF on AWS

How the CDF runs on AWS: Glue interactive notebooks reading and writing S3. Code in [`aws/notebooks/`](../../aws/notebooks/).
Originally a snapshot of the Claude Doc [CDF on AWS](https://claude.ai/artifact/UTVVNDxS3Qz6iPurCKd2Tc) (2026-11-25);
rewritten 2026-12-07 when the Glue job pipeline and Athena were removed (they are in git history before that date).

## Way of working: notebooks on S3

Data is created on AWS only with the notebooks. Each is self-contained (engine, mappings, schemas and catalogues in
cells), reads its input layer from S3, processes in memory and writes the next layer back. Nothing else is uploaded.
The notebooks are generated from the repo's scripts and models (aws/notebooks/build/) and tested against the local
reference build, so they match the local pipeline byte for byte.

Settings (cell 2 of each): `BUCKET = "cpg-cdf"`, `PREFIX = "test"`, role `Glue-ETL-Role`.

| # | Notebook | Reads | Writes |
| --- | --- | --- | --- |
| 1 | cdf_test_raw2harmonized.ipynb | test/raw/ (any folder; files found by name pattern) | test/harmonized/ (same path as raw, .csv) |
| 2 | cdf_test_harmonized2curated.ipynb | test/harmonized/ | identity first (customer_identity_map, customer_registry; identity_link under curated/_identity/), then the curated domain tables, each carrying customer_id |
| 3 | cdf_test_curated2signals.ipynb | test/curated/ | market and social tables, then test/curated/signals/ |
| 4 | cdf_test_curated2golden.ipynb | test/curated/ | test/golden/: customer_360, customer_need_state, customer_audience, customer_features, customer_hidden_signal |
| – | cdf_test_curated2uat.ipynb (hand-written) | 12 curated tables | test/uat/: the HS01 subset |

Each layer also writes `_quarantine/` (rows failing schema validation, with `_reason`) and
`_reports/<layer>_run_report_<date>.json`. Run them in order; each stops with a clear message when its input is missing.
After any change to the model or pipeline, regenerate the notebooks with aws/notebooks/build/, run their tests and
upload the changed notebooks to Glue.

## Path to scale, and open decisions

The notebooks process each layer in memory on one Glue session (G.1X, 2 workers). That is ample for the synthetic data and a pilot client, not for full-volume clickstream.

| Step | When | Change |
| --- | --- | --- |
| Parquet | Agreed for later | Write Parquet for harmonized and above (upload / download functions and DDL only); raw stays as delivered |
| Iceberg tables | With Parquet | Upserts, deletes and history (settles the history decision OD01) |
| Glue Spark | When volume needs it | Port the notebook engines to PySpark stage by stage, starting with harmonize and signals; each port is checked against the Python version on the same data until they match |
| Orchestration | Before daily runs | EventBridge on raw arrival → Step Functions or a Glue workflow |
| Lake Formation | Before analysts get access | Column-level permissions from the PII classes; masked golden view |
| Infrastructure as code | Before a second environment | CDK or Terraform for the bucket, role and notebooks |

Open decisions:

- [ ] Region, account and bucket naming; dev and prod environments
- [ ] Orchestration: run script now; EventBridge + Step Functions or Glue workflow later?
- [ ] Lake Formation now or after the pilot?
- [ ] CDK or Terraform?
