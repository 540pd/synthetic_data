# Run it step by step

A runbook: every step from the product catalogue to the golden layer and beyond, one command at a time, with what each
step reads, what it writes, how long it takes and how to tell it worked. Commands and timings were checked on 2026-12-08
on the full sample (84 profiles, 549 people).

For *why* it is built this way, read [how_the_generator_works.md](../data_generation/how_the_generator_works.md).
For every file each step reads and writes (rows, key, grain), see [step_inputs_outputs.md](step_inputs_outputs.md).
To run all of this in a notebook, with a pandas look after every step: `.venv/bin/jupyter lab docs/notebooks/cdf_walkthrough.ipynb`.
For what each script is, see [scripts/README.md](../../scripts/README.md).

All commands run from the repo root (`cdf/`).

---

## The whole process on one page

```
 Step 0  Setup                    once
 Step 1  Product seed             data/client_input/product.csv            → data/seed/cpg_demo_skus.csv, cpg_demo_products.csv
 Step 2  Generate raw             datagen/specs + config      → data/raw/  (+ answer key in data/seed/)
 Step 3  Pipeline, 10 stages      data/raw/                   → data/harmonized/ → data/curated/ → data/golden/
 Step 4  Check                    everything above            → pass / fail
 Step 5  Analysis (optional)      data/curated/, data/golden/ → data/use_case/
 Step 6  HS01 datasets (careful)  the layers                  → data/curated_HS01/, data/curated_modified/
```

Each step reads only files written by earlier steps, so you can stop after any step, look at its output, and carry on.
Nothing passes between steps in memory.

---

## Step 0. Setup (once)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-datagen.txt    # generator + tests
uv pip install --python .venv/bin/python -r requirements-analysis.txt   # pandas, for step 5 and the snippets below
```

All later commands use `.venv/bin/python`.

---

## Step 1. Product seed (only when the catalogue changes)

Inputs and outputs in detail: [step_inputs_outputs.md](step_inputs_outputs.md#step-1-product-seed-scriptsbuild_seed_from_cataloguepy).

```bash
.venv/bin/python scripts/build_seed_from_catalogue.py
```

| Reads | Writes | Time |
| --- | --- | --- |
| `data/client_input/product.csv`, `data/client_input/product_claim.csv`, `data/seed/product_catalogue_map.csv` | `data/seed/cpg_demo_skus.csv` (19 SKUs), `data/seed/cpg_demo_products.csv` (11 sub-brands) | < 1 s |

**Worked if** it prints `wrote … 19 rows` and `11 rows`. With an unchanged catalogue, `git status data/seed` shows nothing.
A SKU missing from `product_catalogue_map.csv` stops the run with its name.

---

## Step 2. Generate the raw data

Inputs and outputs in detail: [step_inputs_outputs.md](step_inputs_outputs.md#step-2-generate-raw-python--m-datagenbuild).

```bash
.venv/bin/python -m datagen.build
```

| Reads | Writes | Time |
| --- | --- | --- |
| `datagen/config.yaml`, `datagen/specs/*.yaml`, `data/seed/cpg_demo_skus.csv` / `_products.csv`, the raw contracts in `data_model/data_schema/raw/` | 10 files in `data/raw/…/*_20261124_1.*` (or `_261124_1` for Salesforce Contact and User, and Pega), plus `data/seed/cpg_demo_people.csv` and `seed_manifest.csv` (the answer key) | ~80 s |

**Worked if** the report shows:

- every file line ends `contract ok` (e.g. `salesforce_order 6208 rows … contract ok`);
- `realism cases per profile` lists each profile with observed vs expected counts;
- every line under `realism benchmarks (gate 3)` says `pass`;
- the last block lists each person's metrics against their spec's constraints.

It stops with an error if a spec has a typo, or if a person cannot meet their constraints after 400 attempts.

> **Careful with `datagen.build P01 P02`.** Building some profiles only is handy for a quick look, but it **replaces**
> `data/raw/` with just those profiles. Run the full build again before step 3 and before committing.

### Step 2 in slow motion (Python, nothing is written)

To see what the generator does for one person, run the pieces of `datagen/build.py` by hand
(`.venv/bin/python`, then paste, or put it in a notebook at the repo root):

```python
from datagen.model import load_config, load_profiles
from datagen.simulate import person, draw, metrics, failures, generate

# 2a. load the settings and the specs (a typo in a spec fails here)
cfg = load_config()
profiles = {p.profile_id: p for p in load_profiles()}
p01 = profiles["P01"]
cfg.months("window")              # the dates behind M-3..M-1: Aug, Sep, Oct 2026

# 2b. who the person is (fixed: never changes between attempts)
who = person(cfg, p01, 1)
who["persona"], who["time_zone"], who["household_type"]   # e.g. health_and_wellness_seeker, America/Phoenix, couple

# 2c. one random draw of their behaviour, measured like the pipeline will measure it
u = draw(cfg, p01, 1, attempt=0, who=who)
u.metrics = metrics(cfg, u)
failures(p01.constraints_for(1), u.metrics)   # [] = this draw meets the spec; otherwise the misses

# 2d. the real thing: draw until the spec is met
u = generate(cfg, p01, 1)
u.attempt, len(u.orders), len(u.sessions), len(u.cases)    # e.g. 0, 12, 16, 1
{k: u.metrics[k] for k in p01.constraints_for(1)}         # each constrained metric and its value
u.orders[0].at, u.orders[0].channel, [(s["sku"], q) for s, q, _ in u.orders[0].items]
```

Step 2e is writing the files (`datagen.emit.write_all(cfg, users)` with every user of every profile). Leave that to
`datagen.build`, which also redraws a profile whose realism cases are off and checks every file.

---

## Step 3. The pipeline, one stage at a time

Inputs and outputs in detail: [step_inputs_outputs.md](step_inputs_outputs.md#step-31-harmonize-scriptsharmonizepy).

Run these in this order. It's the same order `datagen/tests/test_pipeline.py` uses. Each stage reads only what the stages
before it wrote. The whole chain takes about 70 seconds.

| # | Command | Reads → writes | Time | Worked if the last lines say |
| --- | --- | --- | --- | --- |
| 3.1 | `.venv/bin/python scripts/harmonize.py` | `data/raw/` → `data/harmonized/` (one table per source object, still source-shaped) | 22 s | `46353 rows written, 2 quarantined` (the 2 are the Pega export's duplicate rows, a defect the contract declares) |
| 3.2 | `.venv/bin/python scripts/check_plausibility.py` | harmonized → `data/harmonized/_plausibility_report.json` (changes no data) | 1 s | `36/36 rules pass; 0 error rule(s) failed` |
| 3.3 | `.venv/bin/python scripts/build_identity.py` | harmonized → `data/curated/customer/` identity map, links, registry | 2 s | `customers: 539 known, 10 anonymous`, `quarantined= 0` |
| 3.4 | `.venv/bin/python scripts/build_curated_domain.py` | harmonized + identity → `data/curated/customer|engagement|commerce/` | 8 s | every table `quarantined= 0`; `customer_id stamped` counts equal on both sides |
| 3.5 | `.venv/bin/python scripts/build_curated_market.py` | harmonized Trends + Sprinklr → `data/curated/intelligence/` | < 1 s | four tables, each `schema-valid` |
| 3.6 | `.venv/bin/python scripts/build_curated_signals.py` | curated → `data/curated/signals/` (monthly activity, change, `hs_customer_evidence`) | 23 s | every table `quarantined= 0` |
| 3.7 | `.venv/bin/python scripts/build_curated_recent_signals.py` | curated → `customer_recent_content`, `customer_recent_timing` | 7 s | `quarantined= 0` |
| 3.8 | `.venv/bin/python scripts/build_curated_benefit.py` | curated + claims → benefit lookup, `product_benefit`, `customer_benefit_monthly` | 1 s | three `wrote …` lines |
| 3.9 | `.venv/bin/python scripts/build_golden_schema.py` | golden model → golden JSON Schemas | < 1 s | five tables listed, `audiences: 10` |
| 3.10 | `.venv/bin/python scripts/build_golden.py` | curated + signals → `data/golden/` (customer_360, audience, features, need state, hidden signal) | 3 s | `customer_360 rows= 549 quarantined= 0` |

All in one go:

```bash
for s in harmonize check_plausibility build_identity build_curated_domain build_curated_market \
         build_curated_signals build_curated_recent_signals build_curated_benefit build_golden_schema build_golden; do
  echo "== $s"; .venv/bin/python scripts/$s.py | tail -3 || break
done
```

**If a stage fails**, fix the cause and rerun from that stage. Stages before it don't need rerunning. Rows that break a
schema are never dropped silently: they land in `data/harmonized/_quarantine/` or `data/curated/_quarantine/` with a `_reason` column.

---

## Step 4. Check

```bash
.venv/bin/python -m pytest datagen/tests                          # everything: steps 2 + 3 + every gate (several minutes)
.venv/bin/python -m pytest datagen/tests/test_pipeline.py         # end to end only: does golden match each spec's `expect`?
.venv/bin/python -m pytest datagen/tests/test_p01_raw.py          # one profile's raw facts
.venv/bin/python -m pytest datagen/tests/test_realism.py          # gate 3 benchmarks only
```

Note: the test session always ends by rebuilding the full raw sample (`datagen/tests/conftest.py`), so even a single test
file takes at least the ~80 s of step 2.

| Test file | Checks |
| --- | --- |
| `test_pipeline.py` | Runs step 2 and all of step 3, then: nothing quarantined; every seeded person resolves to one customer; every `must_trigger` fires and no `must_not` does; golden equals `expect.golden` |
| `test_p01_raw.py`, `test_p02_raw.py`, `test_hs0x_raw.py`, `test_wave2_raw.py`, `test_controls_raw.py`, `test_pega_raw.py`, `test_trends_raw.py`, `test_social_raw.py` | Facts about one profile or source in the raw files |
| `test_g01_raw.py` | Raw files against their contracts |
| `test_realism.py`, `test_realism_coverage.py` | US behaviour benchmarks; realism cases present in every profile |
| `test_plausibility.py` | Plausibility rules on harmonized |
| `test_column_roles.py`, `test_domain_lineage.py`, `test_crm_fields.py`, `test_no_assumed_values.py` | Model and mapping consistency |
| `test_use_case_scenarios.py`, `test_rank_pandas.py` | Step 5 outputs agree with the pipeline |

### Follow one customer through every layer (pandas)

The quickest way to understand the process: pick a person from the answer key and look at them in raw, curated and golden.

```python
import pandas as pd

# 1. the answer key: which Contact is P01 user 1 (only used here, after the fact)
manifest = pd.read_csv("data/seed/seed_manifest.csv", dtype=str)
row = manifest[(manifest["profile_id"] == "P01") & (manifest["profile_user"] == "1") & (manifest["source_object"] == "Contact")]
contact_id = row["source_id"].iloc[0]                       # 00380000P01U001

# 2. identity: the Contact id becomes a CDF customer id
idmap = pd.read_csv("data/curated/customer/customer_identity_map.csv", dtype=str)
is_contact = (idmap["id_namespace"] == "salesforce.contact_id") & (idmap["id_value"] == contact_id)
customer_id = idmap.loc[is_contact, "customer_id"].iloc[0]

# 3. raw: their orders as Salesforce delivered them
orders_raw = pd.read_csv("data/raw/commercial/commerce/salesforce/order_management/salesforce_order_20261124_1.csv", dtype=str)
their_orders = orders_raw[orders_raw["BillToContactId"] == contact_id]       # 12 orders

# 4. curated signals: the HS01 evidence found for them
evidence = pd.read_csv("data/curated/signals/hs_customer_evidence.csv", dtype=str)
is_theirs = (evidence["customer_id"] == customer_id) & (evidence["evidence_code"].str.startswith("HS01"))
evidence.loc[is_theirs, ["evidence_code", "supports"]]       # HS01_ORD_PACK_MIX true, HS01_COUNTER_RESTRICTION false, ...

# 5. golden: the verdict
c360 = pd.read_csv("data/golden/customer_360.csv", dtype=str)
c360.loc[c360["customer_id"] == customer_id, "hs01_status"]  # supported
```

Compare step 5's evidence with `expect` in `datagen/specs/P01_mindful_treater.yaml`: that comparison is what `test_pipeline.py`
does for every person.

---

## Step 5. Use-case analysis (optional, after step 3)

Inputs and outputs in detail: [step_inputs_outputs.md](step_inputs_outputs.md#step-5-use-case-analysis).

| Command | Writes | Time |
| --- | --- | --- |
| `.venv/bin/python scripts/build_use_case_fit.py` | `data/use_case/` fit score, tier, level, rank per customer × use case (**run first**: the next three read it) | 1 s |
| `.venv/bin/python scripts/build_curated_use_case_map.py` | `data/curated/use_case/customer_use_case_map.csv` | < 1 s |
| `.venv/bin/python scripts/build_customer_use_case_links.py` | `data/use_case/customer_use_case_links.csv` | 1 s |
| `.venv/bin/python scripts/build_use_case_fit_workbook.py` | `data/use_case/use_case_customer_fit.xlsx` | 25 s |
| `.venv/bin/python scripts/rank_use_case_customers_pandas.py` | the same ranking in plain pandas; prints agreement with the pipeline (should be 100%) | 12 s |

The `.xlsx` file changes on every run even when the data does not. If the data didn't change, put it back with
`git checkout -- data/use_case/use_case_customer_fit.xlsx`.

**Known issue:** `scripts/validate_hs_evidence.py` currently fails (`ValueError: 'care' is not in list`). Its sort order
predates the care evidence group. `test_pipeline.py` covers the same check, so nothing is unprotected.

---

## Step 6. HS01 datasets (careful: these are committed snapshots)

| Command | Writes | Note |
| --- | --- | --- |
| `.venv/bin/python scripts/build_curated_hs01.py` | `data/curated_HS01/` | **The committed folder is an older cut (10 customers); a rebuild today gives 18, changes 27 files and adds 5.** The UAT notebook reads this folder. Rebuild only when you mean to; otherwise `git checkout -- data/curated_HS01 && git clean -f data/curated_HS01` |
| `.venv/bin/python scripts/build_curated_hs01_modified.py` | `data/curated_modified/` | Builds a temporary git worktree, runs steps 2-3 there with the variant in `datagen/variants/hs01_modified/`, then cuts HS01. Its Sprinklr / Trends extracts are frozen (kept on rebuild). Slow. |

---

## Which step to rerun after a change

| You changed | Rerun from |
| --- | --- |
| `data/client_input/product.csv` or the catalogue map | Step 1 |
| A spec in `datagen/specs/` or `datagen/config.yaml` | Step 2 (full build), then step 3 |
| A raw contract in `data_model/data_schema/raw/` | Step 2 (the generator writes to it), then step 3 |
| A mapping in `data_model/mappings/` | Step 3.1 |
| Identity rules | Step 3.3 |
| A signal rule in `data_model/signal_model/` | Step 3.6 |
| The golden model | Step 3.9 |
| Use-case cards / fit levels | Step 3.10, then step 5 |

## Before you commit data

1. Run the full build and pipeline, or simply `.venv/bin/python -m pytest datagen/tests`.
2. `git status data/`: every changed file should be one you expected to change. A rebuild with unchanged inputs is
   byte-identical, so any unexpected change is a real change.
3. Restore files you didn't mean to change: the workbook (step 5) and `curated_HS01` (step 6).
