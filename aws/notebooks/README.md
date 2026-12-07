# Glue notebooks: raw → golden

Self-contained AWS Glue interactive notebooks. Each one holds its own engine, mappings, schemas and
catalogues in cells, reads its input layer from S3, processes in memory and writes the next layer
back to S3. Nothing is uploaded besides the notebook itself.

Settings (cell 2 of each): `BUCKET = "cpg-cdf"`, `PREFIX = "test"`, role `Glue-ETL-Role`.

| # | Notebook | Reads | Writes |
|---|---|---|---|
| 1 | `cdf_test_raw2harmonized.ipynb` | `test/raw/...` | `test/harmonized/<same path as raw>.csv` |
| 2 | `cdf_test_harmonized2curated.ipynb` | `test/harmonized/` | identity first (`test/curated/_identity/`, customer_identity_map, customer_registry), then `test/curated/<domain>/<entity>.csv`, each carrying customer_id |
| 3 | `cdf_test_curated2signals.ipynb` | `test/curated/<domain>/` | `test/curated/signals/<table>.csv`, including the recent readings `customer_recent_content` and `customer_recent_timing` (OD23, pandas) |
| 4 | `cdf_test_curated2golden.ipynb` | `test/curated/` | `test/golden/<table>.csv`: customer_360, customer_need_state, customer_audience, customer_features, customer_hidden_signal |
| – | `cdf_test_curated2uat.ipynb` (hand-written, pandas) | 12 tables under `test/curated/` (customer, commerce incl. full product and product_claim, engagement, social posts, Google Trends keyword-monthly) | the same paths under `test/uat/`: per-customer tables keep only the 10 HS01 customers hard-coded in the notebook, product and market tables keep every row; each table keeps the columns listed for it in `TABLES` |

Each layer also writes `_quarantine/` (rows failing schema validation, with `_reason`) and
`_reports/<layer>_run_report_<date>.json`. Pega service requests are in all four (since 2026-11-26). Google Trends and Sprinklr are harmonized by the raw-to-harmonized notebook, and the curated-to-signals notebook builds the market tables (search interest) and the social tables (social_post, social_theme_monthly) before the signals (since 2026-11-26). Nothing is parked.

## Rebuilding

`cdf_test_curated2uat.ipynb` is a hand-written utility and is edited directly. The others:

The notebooks are generated from the repo's scripts, mappings and models. Do not edit them by hand;
change the source and rebuild:

```
python aws/notebooks/build/build_harmonize_notebook.py . aws/notebooks/cdf_test_raw2harmonized.ipynb
python aws/notebooks/build/build_curated_notebook.py   . aws/notebooks/cdf_test_harmonized2curated.ipynb
python aws/notebooks/build/build_signals_notebook.py   . aws/notebooks/cdf_test_curated2signals.ipynb
python aws/notebooks/build/build_golden_notebook.py    . aws/notebooks/cdf_test_curated2golden.ipynb
```

Builders fail if any cell exceeds 60,000 characters (Glue rejects cells over 68,000).

## Testing

Each `build/test_<layer>_notebook.py <repo> <notebook>` runs the notebook's code cells against a
fake S3 seeded from `data/`, and byte-compares the output with the repo's reference build (exit 1 on a mismatch).

```
python3 aws/notebooks/build/test_harmonize_notebook.py . aws/notebooks/cdf_test_raw2harmonized.ipynb
python3 aws/notebooks/build/test_curated_notebook.py   . aws/notebooks/cdf_test_harmonized2curated.ipynb
python3 aws/notebooks/build/test_signals_notebook.py   . aws/notebooks/cdf_test_curated2signals.ipynb
python3 aws/notebooks/build/test_golden_notebook.py    . aws/notebooks/cdf_test_curated2golden.ipynb
```
