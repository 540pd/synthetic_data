# scripts/

Fifty-odd scripts in one flat folder. They are grouped here by role. The folder stays flat on purpose: the AWS
notebooks, the tests and many docs call these scripts by path.

## 1. The pipeline (raw → golden), in run order

This is the code under test. `datagen/tests/test_pipeline.py` runs these in this order, and the same code would run on real client data.

| # | Script | Reads → writes |
| --- | --- | --- |
| 1 | `harmonize.py` | `data/raw/` → `data/harmonized/` (contract and mapping driven) |
| 2 | `check_plausibility.py` | harmonized → `_plausibility_report.json` (gate 4, never changes data) |
| 3 | `build_identity.py` | harmonized → `data/curated/customer/` identity map and registry |
| 4 | `build_curated_domain.py` | harmonized → curated customer / engagement / commerce |
| 5 | `build_curated_market.py` | harmonized Google Trends → curated market tables |
| 6 | `build_curated_signals.py` | curated → `data/curated/signals/` (evidence per use case) |
| 7 | `build_curated_recent_signals.py` | curated → recent signals (last 3 vs usual, OD23) |
| 8 | `build_curated_benefit.py` | curated → benefit layer |
| 9 | `build_golden_schema.py` | golden model → golden JSON Schemas |
| 10 | `build_golden.py` | curated + signals → `data/golden/` |

Shared modules (imported, not run): `mapping_engine.py` (harmonize), `use_case_definition.py` and `use_case_levels.py` (golden, fit).

## 2. Generator input

| Script | What it does |
| --- | --- |
| `build_seed_from_catalogue.py` | `data/client_input/product.csv` + `data/client_input/product_claim.csv` + `data/seed/product_catalogue_map.csv` → `data/seed/cpg_demo_skus.csv`, `cpg_demo_products.csv` |

The generator itself is `datagen/`; see [docs/data_generation/how_the_generator_works.md](../docs/data_generation/how_the_generator_works.md).

## 3. Data model and contracts

| Script | What it does |
| --- | --- |
| `build_raw_contract.py` | Composes raw JSON Schema contracts; `--check` validates (also used by `datagen/raw_check.py`) |
| `build_harmonized_model.py` | Harmonized layer definition for a client |
| `build_domain_schema.py` | Curated domain JSON Schemas |
| `build_signal_schema.py` | Curated signal JSON Schemas |
| `check_mapping.py` | Static check of the mapping files against both ends |
| `apply_mapping.py` | Dry run of the mappings (used by the AWS notebooks) |
| `export_schema_csv.py` | All JSON Schemas → one flat data dictionary CSV |
| `build_data_model_workbook.py` | The data model workbook and `data_model/data_model_csv/` |
| `build_diagrams.py` | Mermaid ERDs from the model CSVs |
| `build_domain_lineage.py` | Column lineage raw → harmonized → curated per domain |
| `audit_lineage.py`, `audit_downstream_lineage.py` | Can every curated / signal / golden column be traced back to raw? |

## 4. Use-case analysis (after golden)

| Script | What it does |
| --- | --- |
| `build_use_case_fit.py`, `build_use_case_fit_workbook.py` | Fit score, tier, level and rank per customer × use case; Excel view |
| `rank_use_case_customers_pandas.py` | The same ranking in plain pandas |
| `build_customer_use_case_links.py`, `build_curated_use_case_map.py`, `build_curated_table_use_case_map.py`, `build_use_case_map.py` | Links between customers, tables and use cases |
| `build_use_case_scenarios.py`, `build_use_case_customer_stories.py` | Readable scenarios and stories from the data |
| `validate_hs_evidence.py` | Signals vs the answer key (currently broken: `'care' is not in list`) |

Three scripts here read the answer key (`data/seed/seed_manifest.csv`): `validate_hs_evidence.py`, and `build_use_case_fit.py` / `build_customer_use_case_links.py`, which add comparison columns after scoring. No pipeline stage reads it.
Run `build_use_case_fit.py` first: `build_curated_use_case_map.py`, the workbook and the pandas ranking read its output.

## 5. HS01 datasets and pages

| Script | What it does |
| --- | --- |
| `build_curated_hs01.py` | `data/curated_HS01/`: curated cut to the strong HS01 customers |
| `build_curated_hs01_modified.py` | `data/curated_modified/`: HS01 variant from `datagen/variants/hs01_modified` with the real catalogue |
| `build_curated_modified_intelligence.py`, `build_curated_modified_erd.py` | Intelligence tables and ERD for that folder |
| `build_hs01_ontology.py`, `build_hs01_showcase.py` (+ `*_template.html`) | HTML pages in `docs/use_cases/` |
| `check_hs01_alignment.py` | An HS01 folder against the use case card |

## 6. Legacy and prototypes (not part of any build)

| Script | Status |
| --- | --- |
| `harmonize_legacy.py` | Superseded by `harmonize.py`; kept for reference |
| `build_schema.py` | Early schema inference from sample files (still points at the old `data/sample/` folder) |
| `prototype_recent_vs_usual.py` | Prototype behind OD23; writes `data/prototype/` (git-ignored) |
