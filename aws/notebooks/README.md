# Glue notebooks: raw → golden

Self-contained AWS Glue interactive notebooks. Each one holds its own engine, mappings, schemas and
catalogues in cells, reads its input layer from S3, processes in memory and writes the next layer
back to S3. Nothing is uploaded besides the notebook itself.

Settings (cell 2 of each): `BUCKET = "cpg-cdf"`, `PREFIX = "test"`, role `Glue-ETL-Role`.

| # | Notebook | Reads | Writes |
|---|---|---|---|
| 1 | `cdf_raw_to_harmonized.ipynb` | `test/raw/...` | `test/harmonized/<same path as raw>.csv` |
| 2 | `cdf_harmonized_to_curated.ipynb` | `test/harmonized/` | `test/curated/<domain>/<entity>.csv` |
| 3 | `cdf_curated_signals.ipynb` | `test/curated/<domain>/` | `test/curated/signals/<table>.csv` |
| 4 | `cdf_curated_to_golden.ipynb` | `test/curated/` | `test/golden/<table>.csv` |

Each layer also writes `_quarantine/` (rows failing schema validation, with `_reason`) and
`_reports/<layer>_run_report_<date>.json`. Pega, Sprinklr and Google Trends are parked.

## Rebuilding

The notebooks are generated from the repo's scripts, mappings and models. Do not edit them by hand;
change the source and rebuild:

```
python aws/notebooks/build/build_harmonize_notebook.py . aws/notebooks/cdf_raw_to_harmonized.ipynb
python aws/notebooks/build/build_curated_notebook.py   . aws/notebooks/cdf_harmonized_to_curated.ipynb
python aws/notebooks/build/build_signals_notebook.py   . aws/notebooks/cdf_curated_signals.ipynb
python aws/notebooks/build/build_golden_notebook.py    . aws/notebooks/cdf_curated_to_golden.ipynb
```

Builders fail if any cell exceeds 60,000 characters (Glue rejects cells over 68,000).

## Testing

Each `build/test_<layer>_notebook.py <repo> <notebook>` runs the notebook's code cells against a
fake S3 seeded from `data/`, and byte-compares the output with the repo's reference build.
