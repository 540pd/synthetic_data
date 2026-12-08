# Inputs and outputs of every step

The companion to the runbook [run_stepwise.md](run_stepwise.md): for each step, every file it reads and every file it
writes, with the row counts, key and grain you should expect.

**How this was made.** On 2026-12-08 each step was run with Python's `open()` traced, so the lists below are the files
the code really opened, not what the docs say it should open. Row counts are from the full sample (84 profiles,
549 people, extract date 2026-11-24). Key and grain come from each file's JSON Schema in `data_model/data_schema/`.
A rebuild with unchanged inputs gives the same counts.

**Columns.** This page lists files, not columns. For the columns of any file, open its schema
(`data_model/data_schema/<layer>/…/<name>.schema.json`) or search `data_model/data_schema/schema_dictionary.csv`.

Path shorthand used below:

| Short | Full path |
| --- | --- |
| `raw/` | `data/raw/` |
| `harm/` | `data/harmonized/` |
| `cur/` | `data/curated/` |
| `gold/` | `data/golden/` |
| `schema/` | `data_model/data_schema/` |
| `map/` | `data_model/mappings/cpg_demo/` |
| `sig/` | `data_model/signal_model/` |
| `…/user_directory/` | `consumer/user_management/salesforce/user_directory/` |
| `…/order_management/` | `commercial/commerce/salesforce/order_management/` |

---

## The chain at a glance

```
data/client_input/product.csv ─▶ [1 seed] ─▶ data/seed/cpg_demo_skus.csv ─┐
                                                             ├─▶ [2 generate] ─▶ data/raw/ (10 files) + answer key
datagen/specs/*.yaml + config.yaml ──────────────────────────┘
data/raw/ ─▶ [3.1 harmonize] ─▶ data/harmonized/ (10 tables)
               ├─▶ [3.2 plausibility]   report only
               ├─▶ [3.3 identity] ─▶ cur/customer/ identity map, registry
               │        └─▶ [3.4 domain] ─▶ cur/customer|commerce|engagement/ (13 tables)
               └─▶ [3.5 market] ─▶ cur/intelligence/ (4 tables)
cur/ domain + intelligence ─▶ [3.6 signals] ─▶ cur/signals/ (7 tables, incl. hs_customer_evidence)
cur/ domain ─▶ [3.7 recent signals], [3.8 benefit] ─▶ cur/signals/, cur/commerce/, cur/reference/
golden model ─▶ [3.9 golden schema] ─▶ schema/golden/
cur/ + cur/signals/ ─▶ [3.10 golden] ─▶ data/golden/ (5 tables)
golden + signals ─▶ [5.1 fit] ─▶ data/use_case/ ─▶ [5.2 use-case map], [5.3 links], [5.4 workbook], [5.5 pandas rank]
```

---

## Step 1. Product seed: `scripts/build_seed_from_catalogue.py`

**Inputs**

| File | Used for |
| --- | --- |
| `data/client_input/product.csv` | The client catalogue: Product2 ids, SKUs, names, brands, pack counts, prices |
| `data/client_input/product_claim.csv` | On-pack claims (fills the SKU seed's nutrition / sourcing claims) |
| `data/seed/product_catalogue_map.csv` | Each SKU in the CDF taxonomy: category, product line, indulgence tier, pack format |
| `schema/seed/cpg_demo_skus.schema.json`, `cpg_demo_products.schema.json` | Read so their allowed values can be refreshed |

**Outputs**

| File | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `data/seed/cpg_demo_skus.csv` | one row per SKU (product × pack size) | `product2_id` | 19 × 16 |
| `data/seed/cpg_demo_products.csv` | one row per product (sub-brand) | `product_key` | 11 × 9 |
| `schema/seed/cpg_demo_skus.schema.json`, `cpg_demo_products.schema.json` | allowed values (enums) updated to match the seed; other content kept | | |

---

## Step 2. Generate raw: `python -m datagen.build`

**Inputs**

| File | Used for |
| --- | --- |
| `datagen/config.yaml` | Dates, phases, rates, seasonality, care, Trends, CRM, Sprinklr settings |
| `datagen/specs/P01_*.yaml` … `P84_*.yaml` (84 files) | One profile each: who, what they do, constraints, expect |
| `data/seed/cpg_demo_skus.csv`, `cpg_demo_products.csv` | Products the customers buy and view |
| `data/client_input/product_claim.csv` | Written out as the Product_Claim extract |
| `data_model/domain_model/engagement/content_topic_catalog.csv` | Web content pages and their themes |
| `sig/keyword_theme_map.csv`, `sig/social_topic_map.csv` | Trends keywords and Sprinklr topics by theme |
| `map/value_maps.json` | Valid picklist values (so the generator only writes values harmonize knows) |
| `schema/raw/**/*.schema.json` (10 contracts) | Column order of each file, and the contract check after writing |
| `datagen/realism.yaml` | Gate 3 benchmarks, measured from the files just written |

**Outputs** (the raw files are also read back once for the contract and realism checks)

| File | What it is | Key | Rows |
| --- | --- | --- | --- |
| `raw/…/user_directory/contact_261124_1.csv` | Salesforce Contact | `Id` | 542 (539 people + 3 merged duplicates), 71 cols |
| `raw/…/user_directory/salesforce_user_261124_1.json` | Salesforce User (REST-style JSON) | `Id` | 543 (logins + internal users) |
| `raw/commercial/commerce/product/product_catalog/salesforce_product_20261124_1.csv` | Product2 | `Id` | 19, 28 cols |
| `raw/commercial/commerce/product/product_claim/product_claim_20261124_1.csv` | Product_Claim | `Product_Claim_Id` | 42, 4 cols |
| `raw/…/order_management/salesforce_order_20261124_1.csv` | Order (sales, cancellations, reduction orders) | `Id` | 6,208, 39 cols |
| `raw/…/order_management/salesforce_order_item_20261124_1.csv` | OrderItem | `Id` | 7,736, 18 cols |
| `raw/consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261124_1.ndjson` | Web events, nested, one per line | `eventId` | 27,618 |
| `raw/consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv` | Pega service requests | `service_request_id` | 554, 31 cols (includes 2 duplicate export rows on purpose) |
| `raw/intelligence/market_intelligence/google_trends/search_trends/google_trends_20261124_1.csv` | Google Trends export | `keyword, market_code, date` | 2,400, 9 cols |
| `raw/intelligence/social_intelligence/sprinklr/social_listening/social_interactions_20261124_1.csv` | Sprinklr posts | `post_id` | 693, 39 cols |
| `data/seed/cpg_demo_people.csv` | **Answer key**: one row per generated person | `contact_id` | 539, 20 cols |
| `data/seed/seed_manifest.csv` | **Answer key**: profile, role, persona, expected need per seeded record | `source_system, source_object, source_id, use_case` | 549 (539 Contacts + 10 anonymous browsers), 12 cols |

The pipeline never reads the two answer-key files. Steps 4 and 5 read them only to compare results (see step 5).

---

## Step 3.1 Harmonize: `scripts/harmonize.py`

**Inputs**

| File | Used for |
| --- | --- |
| The 10 raw files from step 2 | The data |
| `schema/raw/**` (10) | Check each file on arrival (columns, required, picklists) |
| `schema/harmonized/**` (10) | The target shape; rows that break it are quarantined |
| `map/harmonized/<source>/<object>.mapping.json` (10) | Renames, casts, flattening, dropped columns per source object |
| `map/value_maps.json` | Picklist and code translations (an unknown value stops the run) |

**Outputs**: one table per source object, still source-shaped, snake_case, typed, `as_of_date` added.

| File (under `harm/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `…/user_directory/contact.csv` | one row per source record | `contact_id` | 542 × 66 |
| `…/user_directory/salesforce_user.csv` | one row per source record | `user_id` | 543 × 14 |
| `commercial/commerce/salesforce/product_catalog/salesforce_product.csv` | one row per source record | `product_id` | 19 × 25 |
| `commercial/commerce/salesforce/product_catalog/product_claim.csv` | product × claim type × claim | `product_id, claim_type, claim` | 42 × 5 |
| `…/order_management/salesforce_order.csv` | one row per source record | `order_id` | 6,208 × 35 |
| `…/order_management/salesforce_order_item.csv` | one row per source record | `order_item_id` | 7,736 × 15 |
| `consumer/digital_engagement/web_analytics/web_behavior/clickstream_events.csv` | one row per event (flattened) | `event_id` | 27,618 × 81 |
| `consumer/consumer_care/pega/service_operations/pega_service_request.csv` | one row per source record | `service_request_id` | 552 × 39 |
| `intelligence/market_intelligence/google_trends/search_trends/google_trends.csv` | keyword × market × month | `keyword, market_code, month` | 2,400 × 10 |
| `intelligence/social_intelligence/sprinklr/social_listening/social_interactions.csv` | one row per social post | `social_post_id` | 693 × 41 |
| `_quarantine/pega_service_request.csv` | rejected rows, with `_reason` | | 2 (the declared duplicates: 554 raw = 552 + 2) |
| `_run_report.json` | per table: columns renamed, flattened, dropped, sparse; row counts | | |

## Step 3.2 Plausibility: `scripts/check_plausibility.py`

| Inputs | Outputs |
| --- | --- |
| 8 harmonized tables (all except `salesforce_user` and `product_claim`), `harm/_run_report.json`, `data_model/quality/plausibility_rules.csv` (36 rules), `map/value_maps.json`, `sig/keyword_theme_map.csv` | `harm/_plausibility_report.json`: per rule, rows checked, violations and examples. **Changes no data.** Exit code 1 if an error rule fails |

## Step 3.3 Identity: `scripts/build_identity.py`

**Inputs**: harmonized `contact`, `salesforce_user`, `salesforce_order`, `clickstream_events`, `pega_service_request` (and their
harmonized schemas); `map/identity/<source>/*.mapping.json` (5: which columns are identifiers, in which namespace);
`map/value_maps.json`; the three curated identity schemas.

**Outputs**

| File | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `cur/customer/customer_registry.csv` | one row per customer | `customer_id` | 549 × 9 (539 known + 10 anonymous) |
| `cur/customer/customer_identity_map.csv` | one row per identifier | `id_namespace, id_value` | 7,893 × 13 (7,840 resolved, 43 unresolved, 10 anonymous anchors) |
| `cur/_identity/identity_link.csv` | identifier × namespace × the source object that saw it | `id_namespace, id_value, source_system, source_object` | 11,598 × 14 |
| `cur/_identity_run_report.json` | resolution summary | | |

## Step 3.4 Curated domain: `scripts/build_curated_domain.py`

**Inputs**: the 8 harmonized person / commerce / engagement tables (not Trends or Sprinklr); `cur/customer/customer_identity_map.csv`
and `customer_registry.csv` from 3.3 (to stamp `customer_id`); `data_model/domain_model/<domain>/entities.json` (3);
`map/curated/<source>/*.mapping.json` (7); `map/value_maps.json`; the 13 curated domain schemas.

**Outputs**

| File (under `cur/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `customer/individual.csv` | person record per source | `individual_id` | 542 × 21 |
| `customer/contact_point.csv` | contact point (email, phone, address) per source record | `contact_point_id` | 2,275 × 24 |
| `customer/consent.csv` | subject × channel × purpose × state | `consent_id` | 3,690 × 15 |
| `customer/login.csv` | login account per source | `login_id` | 543 × 17 |
| `customer/loyalty_membership.csv` | individual × programme × state, history by `valid_from` | `membership_id, valid_from` | 463 × 17 |
| `customer/profile_attribute.csv` | individual × attribute × value × `valid_from` | `individual_id, attribute_name, attribute_value, valid_from` | 3,191 × 13 |
| `commerce/product.csv` | product (SKU) per source | `product_id` | 19 × 20 |
| `commerce/product_claim.csv` | product × claim type × claim | `product_id, claim_type, claim` | 42 × 7 |
| `commerce/sales_order.csv` | order per source | `order_id` | 6,208 × 24 |
| `commerce/sales_order_line.csv` | order line per source | `order_line_id` | 7,736 × 17 |
| `engagement/digital_session.csv` | visit, with identity level | `session_id` | 6,951 × 30 |
| `engagement/digital_event.csv` | event, with identity level | `event_id` | 27,618 × 38 |
| `engagement/service_case.csv` | service request | `case_id` | 552 × 31 |
| `_run_report.json` | rows, quarantine, `customer_id` stamping counts | | |

## Step 3.5 Curated market: `scripts/build_curated_market.py`

**Inputs**: harmonized `google_trends.csv` and `social_interactions.csv`; `sig/keyword_theme_map.csv`, `sig/social_topic_map.csv`; their schemas.

| Output (under `cur/intelligence/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `market_intelligence/search_interest_monthly.csv` | keyword × market × month | `keyword, market_code, month` | 1,932 × 16 |
| `market_intelligence/search_interest_theme_monthly.csv` | theme × category × market × month | `primary_theme, product_category, market_code, month` | 874 × 13 |
| `social_intelligence/social_post.csv` | social post | `social_post_id` | 693 × 15 |
| `social_intelligence/social_theme_monthly.csv` | theme × category × market × month | `signal_theme, product_category, market_code, month` | 156 × 11 |

## Step 3.6 Curated signals: `scripts/build_curated_signals.py`

**Inputs**: from 3.4 `product`, `product_claim`, `sales_order`, `sales_order_line`, `contact_point`, `login`, `profile_attribute`,
`digital_event`, `digital_session`, `service_case`, and `customer_identity_map` from 3.3; **from 3.5**
`search_interest_theme_monthly`, `social_post`, `social_theme_monthly` (so 3.5 must run first);
`sig/hs_evidence_catalog.csv` (the evidence rules), `sig/indicator_catalog.csv`, `sig/tables.json`,
`data_model/domain_model/engagement/content_topic_catalog.csv`; the 7 signal schemas.

| Output (under `cur/signals/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `customer_purchase_monthly.csv` | customer × month with an order | `customer_id, month` | 3,106 × 35 |
| `customer_purchase_mix_monthly.csv` | customer × month × category × brand × tier × pack | 6 columns | 5,069 × 10 |
| `customer_web_activity_monthly.csv` | customer × month with a visit | `customer_id, month` | 3,270 × 31 |
| `customer_content_theme_monthly.csv` | customer × month × theme viewed | `customer_id, month, signal_theme` | 2,387 × 9 |
| `customer_service_monthly.csv` | customer × month with a case or service failure | `customer_id, month` | 444 × 22 |
| `customer_signal_change.csv` | customer × indicator: baseline vs window | `customer_id, indicator_code` | 39,528 × 14 |
| `hs_customer_evidence.csv` | customer × use case × evidence code, `supports` true / false | `customer_id, use_case, evidence_code` | 60,939 × 12 |

`hs_customer_evidence.csv` is the table the end-to-end test checks against each spec's `must_trigger` / `must_not`.

## Step 3.7 Recent signals: `scripts/build_curated_recent_signals.py`

**Inputs**: from 3.4 `product`, `product_claim`, `sales_order`, `sales_order_line`, `login`, `profile_attribute`, `digital_event`,
`digital_session`, `service_case`; `content_topic_catalog.csv`; `sig/tables.json`; 2 schemas.

| Output (under `cur/signals/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `customer_recent_content.csv` | customer × occurrence type × measure: last 3 vs usual | `customer_id, occurrence_type, measure` | 37,491 × 18 |
| `customer_recent_timing.csv` | customer × occurrence type × behaviour | `customer_id, occurrence_type, behaviour` | 21,665 × 18 |

## Step 3.8 Benefit: `scripts/build_curated_benefit.py`

**Inputs**: from 3.4 `product`, `product_claim`, `sales_order`, `sales_order_line`, `digital_event`; `sig/benefit_lookup.csv`.

| Output | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `cur/reference/benefit_lookup.csv` | source table × field × value → benefit | `source_table, source_field, source_value` | 47 × 5 |
| `cur/commerce/product_benefit.csv` | product × benefit × source × value | 4 columns | 70 × 5 |
| `cur/signals/customer_benefit_monthly.csv` | customer × month × benefit | `customer_id, month, benefit_code` | 9,047 × 6 |

## Step 3.9 Golden schema: `scripts/build_golden_schema.py`

| Inputs | Outputs |
| --- | --- |
| `data_model/golden_model/tables.json`, `fields.csv`, `audiences.csv` | `schema/golden/customer_360`, `customer_features`, `customer_need_state`, `customer_hidden_signal`, `customer_audience` `.schema.json`. This step writes **model files, not data**; with an unchanged golden model they don't change |

## Step 3.10 Golden: `scripts/build_golden.py`

**Inputs**: from 3.3 `customer_registry`, `customer_identity_map`; from 3.4 `individual`, `contact_point`, `consent`, `login`,
`loyalty_membership`, `sales_order`, `digital_session`, `service_case`; all 9 tables in `cur/signals/` except
`customer_benefit_monthly`; `sig/hs_evidence_catalog.csv`, `use_case_catalog.csv`, `use_case_definition.json`,
`use_case_levels.json`, `tables.json`; `data_model/golden_model/fields.csv`, `audiences.csv`; the 5 golden schemas.
It also reads its own previous `gold/customer_audience.csv` and `customer_hidden_signal.csv`, to carry over
"since when" dates from an earlier `as_of_date` (with one extract date nothing carries over).

| Output (under `gold/`) | Grain | Key | Rows × cols |
| --- | --- | --- | --- |
| `customer_360.csv` | customer per `as_of_date`: profile, value, status per use case (`hs01_status` …) | `customer_id, as_of_date` | 549 × 99 |
| `customer_features.csv` | customer per `as_of_date`: model-ready features | `customer_id, as_of_date` | 549 × 226 |
| `customer_need_state.csv` | customer per `as_of_date`: primary use case, confidence, alternative | `customer_id, as_of_date` | 549 × 13 |
| `customer_hidden_signal.csv` | customer × use case: status, level, evidence, recent reading | `customer_id, use_case, as_of_date` | 5,490 × 62 (549 × 10) |
| `customer_audience.csv` | audience × member customer | `audience_id, customer_id, as_of_date` | 258 × 12 |

---

## Step 5. Use-case analysis

Run in this order: **5.1 must come before 5.2, 5.4 and 5.5**, because they read its output.

| # | Script | Inputs | Outputs |
| --- | --- | --- | --- |
| 5.1 | `build_use_case_fit.py` | `gold/customer_360`, `customer_audience`, `customer_need_state`; `cur/signals/hs_customer_evidence`, `customer_signal_change`; `cur/customer/` registry, identity map, individual, contact point; `sig/` use-case catalogue, definition, levels, evidence catalogue; `data/seed/seed_manifest.csv`* | `data/use_case/use_case_customer_fit.csv` (5,490 × 47: customer × use case, score, tier, level, rank), `customer_fit_matrix.csv` (549 × 44: one row per customer), `use_case_fit_summary.csv` (10 × 24: one row per use case) |
| 5.2 | `build_curated_use_case_map.py` | `data/use_case/use_case_customer_fit.csv` (from 5.1), `gold/customer_need_state.csv` | `cur/use_case/customer_use_case_map.csv`: customer × use case with tier strong / good / possible, key `customer_id, use_case`, 457 × 25 |
| 5.3 | `build_customer_use_case_links.py` | `gold/` 360, audience, features, need state; `cur/signals/hs_customer_evidence`; `cur/customer/` registry, individual, contact point; `sig/` catalogues; `data/seed/seed_manifest.csv`* | `data/use_case/customer_use_case_links.csv`: customer × use case with a reading, 1,317 × 242 |
| 5.4 | `build_use_case_fit_workbook.py` | `data/use_case/use_case_customer_fit.csv` (5.1), `gold/customer_features.csv`, `sig/` catalogues | `data/use_case/use_case_customer_fit.xlsx` (changes on every run; restore it if the data didn't change) |
| 5.5 | `rank_use_case_customers_pandas.py` | `cur/signals/hs_customer_evidence`, `customer_signal_change`; `cur/customer/` registry, identity map, individual; `sig/` definitions; `data/use_case/use_case_customer_fit.csv` (5.1, to compare) | `data/use_case/use_case_customer_rank_pandas.csv` (5,490 × 21); prints agreement with 5.1 (expect 100%) |

\* 5.1 and 5.3 read the answer key only to add comparison columns (`seeded_profile`, `seeded_use_case`, `seeded_role`,
`built_to_fit` / `matches_seed`) after the scores are computed. The scores themselves never use it.

## Step 6. HS01 datasets (not traced; from the scripts' own descriptions)

| Script | Inputs | Outputs |
| --- | --- | --- |
| `build_curated_hs01.py` | `data/curated/` (all tables), `data/use_case/use_case_customer_fit.csv`, `gold/customer_need_state.csv` | `data/curated_HS01/<domain>/…`: the curated tables cut to customers with fit tier strong or good for HS01 and HS01 as primary need state, plus the benefit layer and `use_case/customer_use_case_rank.csv` |
| `build_curated_hs01_modified.py` | the working tree (copied into a temporary git worktree), `datagen/variants/hs01_modified/` (specs, seed, model additions), `data/client_input/product.csv` | `data/curated_modified/`: the same cut from a full variant build (steps 2-3 run inside the worktree), plus its frozen Sprinklr / Trends extracts |

---

## Quick checks between steps (pandas)

```python
import pandas as pd

# step 2 → 3.1: nothing lost in harmonize except the declared quarantine
raw = pd.read_csv("data/raw/consumer/consumer_care/pega/service_operations/pega_data_261124_1.csv", dtype=str)
harm = pd.read_csv("data/harmonized/consumer/consumer_care/pega/service_operations/pega_service_request.csv", dtype=str)
quarantined = pd.read_csv("data/harmonized/_quarantine/pega_service_request.csv", dtype=str)
len(raw) == len(harm) + len(quarantined)          # 554 == 552 + 2

# 3.3: every known customer has a registry row
registry = pd.read_csv("data/curated/customer/customer_registry.csv", dtype=str)
registry["customer_type"].value_counts()          # known 539, anonymous 10

# 3.6: a key is unique (repeat for any table with its key from the tables above)
evidence = pd.read_csv("data/curated/signals/hs_customer_evidence.csv", dtype=str)
evidence.duplicated(["customer_id", "use_case", "evidence_code"]).sum()   # 0

# 3.10: one golden row per customer per use case
hidden = pd.read_csv("data/golden/customer_hidden_signal.csv", dtype=str)
len(hidden) == len(registry) * 10                 # 5,490
```
