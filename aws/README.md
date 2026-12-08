# CDF on AWS

The same pipeline as `scripts/`, packed into AWS Glue notebooks so the data can be created in S3. Each notebook reads one
layer from `s3://cpg-cdf/test/`, processes it in memory and writes the next layer back. Settings are in cell 2 of
each notebook: `BUCKET = "cpg-cdf"`, `PREFIX = "test"`, role `Glue-ETL-Role`.

To work locally you don't need this folder: use `scripts/` (see [docs/how_to_run.md](../docs/how_to_run.md)).

## The notebooks, in run order

| # | Notebook | Reads (under `test/`) | Writes (under `test/`) |
| --- | --- | --- | --- |
| 1 | `cdf_test_raw2harmonized.ipynb` | `raw/` | `harmonized/` |
| 2 | `cdf_test_harmonized2curated.ipynb` | `harmonized/` | `curated/`: identity first, then customer, commerce, engagement |
| 3 | `cdf_test_curated2signals.ipynb` | `curated/` | `curated/signals/`, plus the market and social tables |
| 4 | `cdf_test_curated2golden.ipynb` | `curated/` | `golden/`: customer_360, need state, audience, features, hidden signal |
| 5 | `cdf_test_curated2uat.ipynb` | 12 curated tables | `uat/`: the HS01 UAT subset (10 customers) |

Each layer also writes `_quarantine/` (rejected rows, with `_reason`) and `_reports/` (a run report).

## Changing them

Notebooks 1–4 are **generated** from the repo's scripts, mappings and models by `build/`. Don't edit them by hand.
After any pipeline or model change, rebuild and test all four with one command:

```bash
.venv/bin/python aws/build/rebuild_all.py
```

Each test runs the notebook's code against a fake S3 seeded from `data/`, and checks the output is byte-identical to the
local build. Builders fail if a cell exceeds 60,000 characters (Glue rejects cells over 68,000).

Notebook 5 (`curated2uat`) is hand-written: edit it directly.

Background: [docs/reference/pipeline/cdf_on_aws.md](../docs/reference/pipeline/cdf_on_aws.md). The older Glue job
pipeline (deploy scripts, Athena DDL, IAM) was removed on 2026-12-07 and is in git history.
