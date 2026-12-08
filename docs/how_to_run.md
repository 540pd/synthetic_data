# How to run it

Run every command from the repo root (`cdf/`). For a guided run, with a pandas look at the output after each step, use the
notebook: `.venv/bin/jupyter lab docs/notebooks/cdf_walkthrough.ipynb`.

## Setup (once)

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-datagen.txt -r requirements-analysis.txt
```

## Everything at once

```bash
.venv/bin/python -m pytest datagen/tests      # generate, run the pipeline, run every check (several minutes)
```

## Step by step

Each step reads only what earlier steps wrote, so you can stop after any step, look at its output, and carry on.

| # | Command (`.venv/bin/python …`) | Reads | Writes | Time | Worked if it prints |
| --- | --- | --- | --- | --- | --- |
| 1 | `scripts/build_seed_from_catalogue.py` | `data/client_input/` | `data/seed/` products and SKUs | < 1 s | `19 rows`, `11 rows` |
| 2 | `-m datagen.build` | `datagen/specs/`, `config.yaml`, `data/seed/` | `data/raw/` (10 files) and the answer key | 80 s | every file `contract ok`; every benchmark `pass` |
| 3.1 | `scripts/harmonize.py` | `data/raw/` | `data/harmonized/` | 22 s | `46353 rows written, 2 quarantined` |
| 3.2 | `scripts/check_plausibility.py` | `data/harmonized/` | a report only | 1 s | `36/36 rules pass` |
| 3.3 | `scripts/build_identity.py` | `data/harmonized/` | `data/curated/customer/` identity tables | 2 s | `539 known, 10 anonymous` |
| 3.4 | `scripts/build_curated_domain.py` | harmonized + identity | `data/curated/` customer, commerce, engagement | 8 s | every table `quarantined= 0` |
| 3.5 | `scripts/build_curated_market.py` | harmonized Trends and Sprinklr | `data/curated/intelligence/` | < 1 s | 4 tables `schema-valid` |
| 3.6 | `scripts/build_curated_signals.py` | curated (needs 3.5) | `data/curated/signals/` incl. `hs_customer_evidence` | 23 s | every table `quarantined= 0` |
| 3.7 | `scripts/build_curated_recent_signals.py` | curated | 2 recent-signal tables | 7 s | `quarantined= 0` |
| 3.8 | `scripts/build_curated_benefit.py` | curated | benefit tables | 1 s | 3 `wrote` lines |
| 3.9 | `scripts/build_golden_schema.py` | `data_model/golden_model/` | golden schemas (model files) | < 1 s | `audiences: 10` |
| 3.10 | `scripts/build_golden.py` | curated + signals | `data/golden/` (5 tables) | 3 s | `customer_360 rows= 549` |
| 4 | `-m pytest datagen/tests/test_pipeline.py` | all of the above | pass / fail | minutes | `passed` |

Steps 3.1 to 3.10 in one go:

```bash
for s in harmonize check_plausibility build_identity build_curated_domain build_curated_market \
         build_curated_signals build_curated_recent_signals build_curated_benefit build_golden_schema build_golden; do
  echo "== $s"; .venv/bin/python scripts/$s.py | tail -3 || break
done
```

Optional analysis after step 3: run `scripts/build_use_case_fit.py` **first**, then `build_curated_use_case_map.py`,
`build_customer_use_case_links.py` and `rank_use_case_customers_pandas.py`.

Every file each step reads and writes, with row counts and keys: [step_inputs_outputs.md](reference/step_inputs_outputs.md).

## What to rerun after a change

| You changed | Start again from |
| --- | --- |
| The product catalogue in `data/client_input/` | Step 1 |
| A spec or `datagen/config.yaml` | Step 2, then 3 |
| A mapping in `data_model/mappings/` | Step 3.1 |
| A signal rule in `data_model/signal_model/` | Step 3.6 |
| The golden model | Step 3.9 |

## Be careful with

- **`datagen.build P01 P02`** builds only those profiles and **replaces** `data/raw/` with just them. Run the full build
  again before step 3 or before committing.
- **`scripts/build_curated_hs01.py`** rewrites the committed `data/curated_HS01/` snapshot, which the UAT notebook uses. Run it only on purpose.
- **`scripts/build_use_case_fit_workbook.py`** changes the `.xlsx` on every run. Undo it with `git checkout -- data/use_case/use_case_customer_fit.xlsx`.

## Before committing data

1. Run `.venv/bin/python -m pytest datagen/tests`.
2. Run `git status data/`. With unchanged inputs a rebuild gives identical files, so everything listed is a real change: check each one is a change you meant to make.
