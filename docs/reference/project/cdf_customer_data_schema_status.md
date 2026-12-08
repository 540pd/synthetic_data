# CDF Customer Data Schema — Status

Snapshot of the Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak) (main tab), exported 2026-11-24 after the final regression. The live doc is updated as work progresses; earlier sections keep the history of how the model was built, and the decision log at the end is the current record. See [README](../README.md).

## Context

Steps 0–3 are done for Salesforce customer data: raw contracts, a canonical CDP customer model, a Salesforce mapping and a regenerated, HS01-seeded sample that maps cleanly end to end. Step 4 (contracts for the other five sources) is next; steps 2–3 are not yet committed.

The work supports the **CPG Golden Signal Brief** (Hidden Signals HS01–HS10). Salesforce is the identity layer: it links web, service and order behaviour to one customer. HS01 (indulgence being renegotiated) is the first use case being seeded.

The guiding principle is a **composable CDP**: the same pipeline should serve another client by changing configuration, not code.

## Design approach

Raw is the source's contract, as delivered; everything reusable sits above it, so a new client supplies only its extension and mapping.

```mermaid
flowchart TD
    std["Standard field dictionary<br/>Salesforce Contact + User fields<br/>shared by every Salesforce client"] --> rawc
    ext["Client extension (cpg_demo)<br/>15 custom fields + extract spec<br/>the only part that changes per client"] --> rawc
    rawc["Raw source contract<br/>66 contact + 165 user columns, as delivered<br/>--check flags sample defects against it"]
    rawc -- "mapping file (per client): Salesforce done" --> canon["Canonical CDP model<br/>individual, contact_point, consent,<br/>identity_link, profile_attribute, login, loyalty_membership"]
    canon --> gold["Curated / golden customer_360<br/>feeds Hidden Signals HS01 to HS10"]
    seed["Seed manifest<br/>persona + scenario<br/>outside raw, validation only"] -. validates .-> gold
```

- **Base + extension:** standard Salesforce fields are defined once; each client adds its custom `__c` fields, column order, aliases, picklist values and encoding.
- **B2B fields are dropped from the cpg\_demo extract** (contract 1.2.0 / 1.1.0) but stay in the shared standard dictionary, so another client can still include them.
- **Identity as data:** an `identity_link` table will record every source id, the customer it resolves to and the match rule, instead of hard-coding the key.
- **Seed ground truth outside raw:** persona and scenario live in the seed manifest, joined only for validation.

## Data model

The model has three layers. Raw keeps each extract as the source delivers it. Harmonized gives one clean table per source object: renamed, typed and normalized, with no derived values. Curated splits those tables into source-agnostic domain tables (customer, commerce, engagement), and every row carries `client_id`, `source_system`, `source_object`, `source_record_id` and `as_of_date` for lineage.

```mermaid
flowchart LR
    subgraph Seed["Seed: generator input, not part of the pipeline"]
        s1[cpg_demo_people] ~~~ s2[cpg_demo_products] ~~~ s3[cpg_demo_skus] ~~~ s4["seed_manifest (validation only)"]
    end
    subgraph Raw["Raw (per source extract)"]
        r1["contact<br/>Salesforce Contact · CSV · 66 cols"]
        r2["salesforce_user<br/>Salesforce User · JSON · 165 fields"]
        r3["salesforce_product<br/>Product2 · CSV · 27 cols"]
        r4["salesforce_order<br/>Order · CSV · 37 cols"]
        r5["salesforce_order_item<br/>OrderItem · CSV · 17 cols"]
        r6["clickstream_events<br/>Web analytics · NDJSON · 19 top-level keys"]
    end
    subgraph Harm["Harmonized (per source)"]
        h1["contact · 74 cols"]
        h2["salesforce_user · 42 cols"]
        h3["salesforce_product · 30 cols"]
        h4["salesforce_order · 41 cols"]
        h5["salesforce_order_item · 19 cols"]
        h6["clickstream_events · 83 cols"]
    end
    subgraph Cur["Curated (per domain)"]
        c1["customer: individual, contact_point, consent,<br/>profile_attribute, loyalty_membership, identity_link"]
        c2["customer: login, identity_link"]
        c3["commerce: product, product_claim"]
        c4["commerce: sales_order (+ identity_link)"]
        c5["commerce: sales_order_line"]
        c6["engagement: digital_session, digital_event<br/>(+ consent, identity_link)"]
    end
    Seed -. sample builders .-> Raw
    r1 --> h1 --> c1
    r2 --> h2 --> c2
    r3 --> h3 --> c3
    r4 --> h4 --> c4
    r5 --> h5 --> c5
    r6 --> h6 --> c6
    Cur --> idr["Identity resolution: identity_link → customer_identity_map → customer_registry"]
    idr --> gold["Golden: customer_360, customer_audience, customer_features"]
```

Column counts are today's schemas, before the planned pruning of admin-only columns. A person is never merged inside a domain table: other domains hold identity references, and `customer_id` is resolved only through the identity tables.

Two raw tables carry sub-tables. `clickstream_events` nests 5 objects (session, page, device, geo, consents) and 3 key–value lists (eventProperties, pageProperties, userProperties). Harmonize flattens them into one table, and curated splits them back into `digital_session` and `digital_event`. `salesforce_user` is built from field groups, and harmonize drops the preference, permission, profile and email-settings groups.

The four seed tables feed the sample builders and validation only. Each now has a schema in `data_model/data_schema/seed/` and rows in `schema_dictionary.csv`.

### Curated domain tables

| Domain | Table | Grain | Key | Built from |
| --- | --- | --- | --- | --- |
| customer | individual | one row per person record per source | individual\_id | Contact |
| customer | contact\_point | one email, phone or address per source record | contact\_point\_id | Contact |
| customer | consent | subject × channel × purpose per source record | consent\_id | Contact, clickstream |
| customer | profile\_attribute | individual × attribute × value × valid\_from | individual\_id, attribute\_name, attribute\_value, valid\_from | Contact |
| customer | loyalty\_membership | individual × programme × state | membership\_id, valid\_from | Contact |
| customer | login | one login account per source | login\_id | User |
| customer (identity stage, working data) | identity\_link | identifier × namespace × observing source | id\_namespace, id\_value, source\_system, source\_object | Contact, User, Order, clickstream, Pega |
| customer | customer\_identity\_map | one row per identifier, resolved | id\_namespace, id\_value | identity\_link |
| customer | customer\_registry | one row per customer | customer\_id | customer\_identity\_map |
| commerce | product | one product (SKU) per source | product\_id | Product2 |
| commerce | product\_claim | product × claim type × claim | product\_id, claim\_type, claim | Product2 |
| commerce | sales\_order | one order per source | order\_id | Order |
| commerce | sales\_order\_line | one order line per source | order\_line\_id | OrderItem |
| engagement | digital\_session | one visit per source | session\_id | clickstream |
| engagement | digital\_event | one event, duplicate deliveries collapsed | event\_id | clickstream |
| engagement | service\_case | one service request per source | case\_id | Pega service request |

Pega has been in scope since 2026-11-26 (decision OD18): its service requests become engagement.service\_case, with customer\_id from the identity stage (see [Pega consumer care](../sources/pega_consumer_care.md)). Google Trends has been in scope since 2026-11-26 too (decision OD20): market context in curated search\_interest\_monthly and search\_interest\_theme\_monthly, read per category a customer buys (see [Google Trends](../sources/google_trends.md)). Sprinklr has been in scope since 2026-11-26 too (decision OD21): social\_post and social\_theme\_monthly, and digital\_session.social\_post\_ref names the post a social visit came from (see [Sprinklr](../sources/sprinklr.md)). Nothing is parked. The curated signals tables are built from these domain tables and are not shown here.

### Golden layer (proposed)

Golden is the consumption layer: one trusted row per customer that activation, analytics and Hidden Signals read without joining anything. It reads only curated domain and curated signal tables. It does no identity resolution of its own, because `customer_identity_map` and `customer_registry` already do that in curated.

| Table | Grain | What it holds | Built from | Status |
| --- | --- | --- | --- | --- |
| customer\_360 | one row per customer\_id per as\_of\_date | Survived profile, reachability and consent flags, loyalty state, commerce and web summaries, Hidden Signal status | customer\_registry, customer domain, commerce, engagement, curated signals | Core, agreed |
| customer\_audience | customer × audience | Activation lists (e.g. HS01 positive) with the consent gate applied | customer\_360, hs\_customer\_evidence | Agreed |
| customer\_features | customer × as\_of\_date | Wide feature set for models (3-vs-3-month indicators) | curated signals | Agreed |

`customer_360` column groups:

- **Identity:** customer\_id, customer\_type (known / anonymous), anchor contact\_id, identifier counts, has\_web\_login, first\_seen\_at, last\_seen\_at
- **Profile (survived):** name, gender\_identity, birth year or age band, preferred\_language, country, state, postal code
- **Reachability and consent:** primary email and phone, can\_email, can\_sms, can\_personalize, consent\_updated\_at
- **Loyalty:** member\_status, tier, enrolled\_at
- **Commerce summary:** first and last order, orders and spend in the window, top category, indulgent small-pack share
- **Engagement summary:** last visit, visits in the window, top content theme
- **Signals:** hs01\_status, supporting evidence count, counter-evidence flag
- **Lineage:** as\_of\_date, and the source that won each survived attribute

Design rules:

- **Survivorship per attribute:** source priority (Contact over the User lowercase block over web), then most recent, then most complete. The winning source is recorded.
- **Consent-gated activation:** reachability fields are usable only when the matching consent flag is true.
- **Anonymous customers stay in:** the 31 anonymous browsers keep a row, so behaviour attaches once they log in; activation filters on customer\_type = known.
- **Snapshots:** one row per customer per as\_of\_date, following the history decision above.
- **PII concentration:** golden holds the most PII in one place, so direct identifiers sit in clearly marked columns that a masked view can hide.

### Detailed data model (workbook)

The full column-level model is in `data_model/CDF_Data_Model_Detailed.xlsx`, with the same content as CSV files in `data_model/data_model_csv/`. Both are generated by `scripts/build_data_model_workbook.py` from the schemas, mappings and catalogues, so rerun it after any schema change instead of editing the workbook by hand. The earlier `CDF_Data_Model.xlsx` stays as a reference only.

| Layer | Tables | Built | Parked | Columns detailed |
| --- | --- | --- | --- | --- |
| Seed | 4 | 4 | 0 | 57 |
| Raw | 9 | 9 | 0 | 479 |
| Harmonized | 9 | 9 | 0 | 326 |
| Curated | 23 | 23 | 0 | 422 |
| Golden | 4 | 4 | 0 | 284 |
| Total (workbook v3.8, 2026-11-27) | 49 | 49 | 0 | 1,568 |

Version 2.0 (2026-11-24) adds the conceptual and business views. The golden layer is built: customer\_360, customer\_need\_state, customer\_audience and customer\_features. Version 2.1 (2026-11-25) adds column-level change and usage tracking across every hop:

| Sheet | What it holds |
| --- | --- |
| Layer Changes | Per table and hop: columns kept, name standardized (snake\_case only), renamed, flattened or pivoted, transformed, added and dropped, and the share carried forward |
| Column Changes | 842 rows: every dropped, renamed, standardized, flattened, added or unused column, with the reason (e.g. superseded by a standardized column, Salesforce admin field, User person field, not mapped) |
| Column Lineage | Every raw column traced to harmonized, curated, the signal columns and rules built from it, and the golden columns it reaches (66 reach golden, 133 stop at raw by design) |
| Column Usage | Every column: the stage that reads it, downstream columns, and the indicators, evidence and checks that use it |
| Table Usage | Every table: writer and readers (script and Glue job), neighbours, share of columns used downstream, Athena view |

The Column Dictionary gains two columns: Downstream use and Read by. The golden model gains an explicit `source_columns` field (table.column per golden column) so lineage to golden is machine-readable. Open decision OD16 lists harmonized columns no curated entity uses, including `is_deleted` on product and order item.

| Sheet | What it holds |
| --- | --- |
| Subject Areas | Conceptual model: business subject areas, their entities, sources and the question each answers |
| Layers | Purpose, allowed and not-allowed work, grain, keys and paths per layer |
| Table Catalog | Every table with status, description, grain, key, upstream and downstream, schema file |
| Column Dictionary | Every column with type, required, key, references, PII, allowed values, derivation |
| Raw to Harmonized | 423 rows: each harmonized column's raw field and transforms, plus raw fields not carried and why |
| Harmonized to Curated | 427 rows: source columns, rule and row condition for each curated column |
| Curated to Golden | 216 golden columns with curated source and rule |
| Relationships | Joins per layer, including the references to the signal and golden catalogues |
| Identity Model | Identifier namespaces and the 8 resolution steps to customer\_id |
| Use Cases | HS01-HS10: Understanding Need, Brand Act, core / supporting / counter evidence counts, required evidence, audience, seeded profiles |
| Signal Catalog | 35 indicators (with seasonal adjustment) and 42 evidence rules (with strength) |
| Evidence Lineage | Evidence → indicator → signal column → curated derivation → original source |
| Audiences | 8 activation audiences: status rule, need-state and consent gates, members |
| Data Quality | Every control: raw contract, spec fidelity, 12 realism benchmarks, 13 plausibility rules, schema quarantine, mapping check, end-to-end tests, reproducibility |
| Volumetrics | Rows, columns and PII columns per table in the reference build |
| Test Coverage | Each seed profile's expectations next to what the reference build produced |
| Transformation Rules | 35 rules (field, dataset, curated, golden) referenced by id from the mapping sheets |
| Value Maps | Source value → canonical value for every client value map |
| Standards | Naming, keys, time, types, values, lineage, PII, consent, layering and change conventions |
| Glossary | Business terms and where each lives in the model |
| Decisions | Decision log and open decisions (OD01-OD19) |
| Change Log | Workbook versions |

Building the workbook surfaced two schema issues, now listed under Open decisions: the unused raw `eventCategory` field, and stale source paths in the signal schemas.

Customer segments and the 18 seed profiles for the use cases: Segments & profiles

## What has been created

Work is grouped by layer; everything below the raw contracts is client-agnostic except the `cpg_demo` folders.

| Layer | Artifact | Path | What it holds |
| --- | --- | --- | --- |
| Raw contracts | Standard Salesforce dictionaries | `data_model/source_contracts/salesforce/standard/` | Contact (67 fields) and User (81 fields + 3 flag families), shared by every Salesforce client |
| Raw contracts | cpg\_demo extension | `data_model/source_contracts/salesforce/clients/cpg_demo/` | 15 custom consumer fields; extract specs: delivered columns, aliases, picklist overrides, dropped B2B fields, known issues |
| Raw contracts | Composed contracts | `data_model/data_schema/raw/.../user_directory/` | contact v1.2.0: 66 columns; salesforce\_user v1.1.0: 165 columns |
| Canonical model | Customer model v0.4.0 | `data_model/canonical_model/customer/` | 7 entities (individual, identity\_link, contact\_point, consent, profile\_attribute, login, loyalty\_membership); conventions; profile attribute catalog |
| Canonical model | Canonical schemas | `data_model/data_schema/canonical/customer/` | One JSON Schema per entity |
| Mapping | cpg\_demo value maps | `data_model/mappings/cpg_demo/value_maps.json` | 7 maps: gender, acquisition channel, country, user type, tier rank, opt-out / opt-in status |
| Mapping | Salesforce mappings | `data_model/mappings/cpg_demo/salesforce/` | Contact: 21 emits into 6 entities; User: 3 emits into login + identity\_link |
| Sample | People seed | `data/seed/cpg_demo_people.csv` | The 100 stable people (ids, names, emails, phones, addresses) |
| Sample | Salesforce sample | `data/raw/.../user_directory/` | 100 consumer contacts; 80 users (76 consumer logins + 4 internal) |
| Sample | Seed manifest | `data/seed/seed_manifest.csv` | Persona + HS01 role per contact (schema in `data_model/data_schema/seed/`) |
| Docs | Schema dictionary | `data_model/data_schema/schema_dictionary.csv` | 349 rows: every column of every raw, canonical and seed schema |
| Docs | READMEs | `data_model/source_contracts/README.md`, `data_model/mappings/README.md` | How contracts compose; the mapping language |

| Script | Purpose |
| --- | --- |
| `build_raw_contract.py` | Compose raw contracts; `--check` validates the sample |
| `build_canonical_schema.py` | Build canonical schemas from the model definition |
| `check_mapping.py` | Static check of mappings against both contract and canonical schema |
| `apply_mapping.py` | Reference interpreter: run mappings, validate every canonical row |
| `build_sample_salesforce.py` | Deterministic Salesforce sample + seed manifest generator |
| `export_schema_csv.py` | Regenerate the schema dictionary |
| `build_schema.py` (updated) | Never overwrites a source contract |

Rebuild and verify: `build_raw_contract.py` → `build_canonical_schema.py` → `build_sample_salesforce.py` → `build_raw_contract.py --check` → `check_mapping.py` → `apply_mapping.py --out <dir>` → `export_schema_csv.py`.

## Verification results

The regenerated sample maps end to end: 180 Salesforce records become 2,046 canonical rows, and every violation traces to a deliberate defect on a background record.

| Check | Result |
| --- | --- |
| Contract check (`--check`) | Only the deliberate defects are flagged |
| Mapping check (`check_mapping.py`) | 0 errors, 0 warnings; self-test caught 6 of 6 injected errors and the value-map gap |
| Dry run (`apply_mapping.py`) | identity\_link 460 and login 80 rows valid; 47 violations, all from the 5 shifted contact rows |
| Determinism | Two generator runs produce byte-identical files |
| Cross-source links | 49 / 49 clickstream user ids still resolve; contact ids and emails unchanged for orders and Pega |

HS01 seeding, measured on the mapped output:

| Role | Contacts | Balance + treats declared | Preferences changed Mar–Jun 2026 | US | Has login |
| --- | --- | --- | --- | --- | --- |
| positive | 15 | 15 | 15 | 15 | 15 |
| negative\_control | 10 | 3 (changed 2024–25) | 0 | 10 | 10 |
| ambiguous (HS01 vs HS04) | 6 | 0 (balance + sustainability) | 6 | 6 | 6 |
| none | 69 | 0 | 12 | 60 | 45 |

Deliberate defects, kept only on background (role none) records:

| Defect | Records |
| --- | --- |
| Contact rows shifted one column (empty OtherPhone dropped) | 5 |
| Legacy B2B LeadSource values | 8 |
| Missing MailingCountryCode (tests the free-text fallback) | 4 |
| Malformed AccountId | 2 |
| Soft-deleted contact | 1 |
| User lowercase address block shifted | 3 |
| User postal code lost its leading zero | 3 |
| User name / email taken from another person | 2 |

## What is left

Salesforce customer data is proven end to end; five sources, the generic engine and identity resolution remain.

| Step | Work | Depends on | Status |
| --- | --- | --- | --- |
| 0 | Commit: raw contracts + canonical model committed (36724e6 on `schema/customer-model`); steps 2–4a committed (9ff7f24) | — | Done |
| 1 | Canonical customer model v0.4.0 (7 entities) | — | Done |
| 2 | Salesforce → canonical mapping + value maps + checker | 1 | Done |
| 3 | Salesforce sample regenerated to contract + HS01 seed manifest | 2 | Done |
| 4 | Raw contracts for the next sources, in HS01 evidence order: clickstream → Orders (+ order\_item, product) → Pega → Sprinklr / Google Trends; seed their HS01 behaviour. Pega done 2026-11-26 (contract pega\_service\_request); Google Trends done 2026-11-26 (contract google\_trends); Sprinklr done 2026-11-26 (contract social\_interactions) | 3 | Done |
| 5 | Generic harmonize engine from `apply_mapping.py`, with a declarative source-repair hook; retire `harmonize.py`; regenerate `data/harmonized` | 4 | Done |
| 6 | Identity resolution (fills customer\_id, anchor, match rule) and golden `customer_360` | 5 | Done |
| 7 | Re-point `use_case_variable_map.csv` at canonical attributes. Pega rows re-pointed 2026-11-26 (pega\_service\_request, service\_case, customer\_service\_monthly, with the use cases each attribute feeds) | 1 | In progress |
| 8 | Detailed workbook generated (CDF\_Data\_Model\_Detailed.xlsx); `ERDs per layer and table-level lineage generated in data_model/erd/; CDF_Data_Model.xlsx archived (2026-11-25)` | 4 | In progress |

Step 4a (clickstream raw) done 2026-11-22: web-analytics standard dictionary + cpg\_demo custom-dimension registry (contract v1.0.0, 74 leaf fields, nested NDJSON); CRM profile fields dropped from the extract; shared product catalogue (coffee removed); 1,519 events / 343 visits with stable gaClientId, 30 anonymous browsers and 4 anonymous-then-login stitching cases. HS01: all 15 positives show 3+ return visits in Apr–Jun mixing indulgence, balance and nutrition content with no purchase; all 10 negative controls purchase. Contract flags only the deliberate defects (13 numeric gaClientId, 6 duplicate events). Next: engagement canonical model + clickstream mapping.

Step 4a mapped 2026-11-22: engagement model v0.1.0 (digital\_session 25 cols, digital\_event 29 cols, 12-topic content catalog aligned to the Google Trends signal themes) and the clickstream mapping (sessions, events, browser / user / device identifiers, web consent). Dry run: 343 sessions, 1,513 events (6 duplicates collapsed), 289 identity observations and 1,029 web consent rows, all valid; HS01 evidence re-measured from canonical rows matches the raw analysis; 13 anonymous events attach retroactively through their browser. Customer model v0.5.0: consent gains web purposes and subject\_ref; identity\_link key includes the observing source.

Step 4b (orders) done 2026-11-22: consumer Order / OrderItem / Product2 contracts (B2B contract-order fields dropped), 16-SKU catalogue (sub-brand x pack size, indulgence tier, claims), commerce model v0.1.0 (product, product\_claim, sales\_order, sales\_order\_line) and three mappings. Sample: 332 orders / 400 lines (153 web = every web purchase, 159 app, 20 customer care, 3 guest). HS01 from canonical rows: positives keep buying treats in Apr–Jun but 46 / 46 orders use mini or single packs and 43 add better-for-you to the basket; restriction-only controls exit to better-for-you; treats-only controls unchanged; ambiguous shift to responsibly-sourced. Clickstream regenerated so positives keep buying (consistent with orders). Guest orders link through web transaction id → browser → later login. Engagement v0.2.0 (sku, coupon), customer v0.6.0 (web.transaction\_id).

Step 5 (harmonized) done 2026-11-22: `scripts/harmonize.py` (contract + mapping driven, shared `mapping_engine.py`) writes `data/harmonized/<customer|engagement|commerce>/<entity>.csv` — 6,164 rows, 0 quarantined, deterministic. Declared source repair realigns the 5 shifted contacts; quarantine verified by disabling it (38 rows quarantined with reasons). `as_of_date` added to every canonical entity (customer 0.7.0, engagement 0.3.0, commerce 0.2.0). The four source-shaped harmonized files they replace are retired; Pega, Sprinklr and Google Trends files untouched; old script kept as `harmonize_legacy.py` behind a guard. Curated model v0.1.0 drafted for review (8 tables, 16 indicators, 10 HS01 evidence items) — no curated data written yet.

Layer restructure 2026-11-23 (agreed): **harmonized** = each source cleaned and standardised, still one table per source object in the source hierarchy (6 tables, 2,329 rows; specs + generated mappings); **curated domain** = sources combined into customer / engagement / commerce entities plus identity resolution (15 tables, 6,164 domain rows + 912 resolved identifiers, 130 customers: 99 known, 31 anonymous); **curated signals** = derived per-customer tables (schemas drafted, awaiting review). Regression: the two-stage pipeline reproduces the earlier one-stage output exactly (0 of 6,164 rows differ). Models renamed: canonical\_model → domain\_model, curated\_model → signal\_model.

Step 6 (identity and golden) done 2026-11-24: identity resolution lives in the curated customer domain; the golden layer is built schema-first from `data_model/golden_model/` (customer\_360, customer\_audience, customer\_features) by `build_golden.py`. Signal windows now follow `as_of_date` (2026-11-23: baseline May–Jul, window Aug–Oct). Test data comes from the spec-driven generator in `datagen/` with US time behaviour (local time, weekly rhythm, holidays, seasons): P01 is verified end to end, all 10 users supported and in hs01\_balance\_treaters. Details: Doc

Until step 5, do not run `harmonize.py`: it expects the old contact layout, and `data/harmonized` is now out of step with the new sample.

### Open decisions

- [ ] Folders: add a client level (`data/raw/<client>/…`) now or later
- [ ] User extract: also drop the 100 unused admin flag columns (165 → 65 columns). Decided 2026-11-25: raw stays as delivered; harmonized already excludes the flag groups
- [ ] Markets: add GB customers to match the Google Trends control market, or keep GB as market-level only
- [ ] Real client: confirm what the lowercase User field block is with the source owner
- [ ] Composable CDP – history: decide whether harmonized appends every daily extract or keeps a version history per record. `as_of_date` is already on every row (added in step 5), but the accumulation rule is not. Settle before the schemas are final.
- [ ] Composable CDP – load metadata: add the same columns to every harmonized table (source file, load ID, ingested-at, record hash) for reprocessing, deduplication across loads and audit.
- [ ] Composable CDP – naming: organize raw and harmonized by client → source system → object with consistent names (e.g. `salesforce__contact`); keep the business grouping in curated only.
- [ ] Composable CDP – harmonized column rule: keep the standardized column of each raw/standardized pair, keys, audit timestamps and the deleted flag; drop raw duplicates and admin-only columns.
- [ ] Composable CDP – sources: after the schema is final, decide whether to add marketing engagement (email/SMS), consent as its own source, or retail/loyalty receipts to make the activation story credible.
- [x] Golden – scope: keep golden to `customer_360` only, or add `customer_audience` and `customer_features`.
- [x] Golden – identity wording: the domain model files still say identity merging happens in golden; update them to say resolution happens in curated and golden only consumes it.
- [ ] Clickstream `event_category`: harmonized takes it from `eventProperties{category}` and never uses the raw `eventCategory` field. Resolved 2026-11-25: it was a name collision (the product category overwrote the event category); raw eventCategory is now event\_category and the product category is event\_product\_category, and the builder refuses such collisions.
- [ ] Signal schemas: `x-source-tables` still point to the old `data_model/canonical_model/` and `curated_model/` paths; update them to `domain_model/` and `signal_model/`. Fixed 2026-11-25; every path is checked to exist.
- [x] Test data volume: keep 50 known customers (2–5 positives per use case, as allocated in Segments & profiles) or scale each positive profile toward the brief's 15–25 positives, 10–15 negatives and 5–10 ambiguous per scenario (about 175 customers for five use cases). Decide before generating data.

### Decision log

| Topic | Decision |
| --- | --- |
| Raw layer | Raw = source contract as delivered: standard dictionary + client extension; defects documented, not baked in |
| B2B fields | Dropped from the cpg\_demo extract (Contact 7 fields incl. fax consent, User 12); kept in the standard dictionary |
| Seed ground truth | Persona / scenario live in the seed manifest, outside raw; validation only |
| Canonical basis | Own lean model; each entity notes its Salesforce Data Cloud equivalent |
| Grain | One canonical row per source record; identity resolution happens in the curated customer domain (identity\_link → customer\_identity\_map → customer\_registry); golden only consumes customer\_id and picks the trusted value per attribute |
| customer\_id | 'cus\_' + UUIDv5(client\_id \| anchor namespace \| anchor value); first minted id wins, never reused |
| Anchors | cpg\_demo: Contact.Id, then GA client id for anonymous visitors; social ids recorded but never resolved |
| Loyalty | Own entity `loyalty_membership` with status / tier history and tier\_rank |
| Household | Deferred; self-declared household attributes suffice; Contact.AccountId reserved |
| Consent | Opt-out flag false = unknown, not opt-in; only Marketing\_Opt\_In\_\_c yields opt\_in |
| User | A login, not a person: feeds login + identity\_link only |
| Legacy values | Old B2B lead sources mapped to canonical channels; unmatched = unknown; gender value Undisclosed kept |
| Sample defects | Kept only on background records so they never mask HS01 signal tests |
| Id conflict | Contact C090's login moved from ...A003 (used by orders as an internal user) to ...A902 |
| Golden scope | Golden holds customer\_360, customer\_audience and customer\_features (replaces 'golden = customer\_360 only') |
| Test data volume | 10 users per profile: 170 known customers (P01–P17) + 10 anonymous browsers (P18); raised from 5 on 2026-11-24. Data is generated from one spec per profile and replaces the earlier 100-person sample |
| Seasonal baseline | Test data follows realistic US seasonality (holidays, back to school, Halloween); signal rules measure a customer's change beyond the population's median change for the same months. Built 2026-11-24 with P16/P17 as the population; shares also need at least 3 orders or units per period |
| Evidence strength | Each evidence code is core (specific to the need) or supporting (common behaviour). A Hidden Signal is 'supported' only with core web AND core orders evidence; supporting evidence adds confidence but never qualifies alone. Found by the P17 control: continued treats + unsettled returns made all 10 promo shoppers 'supported' |
| HS04 model | Sourcing and sustainability content carry the signal theme 'values'. HS04 core evidence: values content (web) and claim-bearing units new or rising (orders); supporting: declared values, spend held; counters: promotion-driven switch, category exit. Golden carries one status per use case (hs01\_\*, hs04\_\*) and one audience per positive profile |
| Need state and ambiguity | Golden customer\_need\_state gives each customer a primary Hidden Signal (with its Understanding Need and Brand Act), a confidence (high / medium / low / none) and the credible alternative. Score = 2 x core + supporting evidence; two supported readings = ambiguous, low confidence. Audiences only take customers whose primary reading matches with high or medium confidence |
| HS08 model | New clickstream page property content\_level (beginner / how\_to / advanced) carried raw → harmonized page\_content\_level → curated digital\_event.content\_level. Gap and return is a sequence indicator over the six monthly points (orders in the baseline, 2+ empty months, an order in the window). HS08 core: gap and return (orders), beginner content (web); supporting: lower average order value on re-entry; counter: a discounted return. Phone numbers are now unique per synthetic user so identity resolution never merges two people |
| HS02 model and shared evidence | New raw content topic occasion\_ideas (theme treat\_occasion). HS02 core: family-pack orders declining or stopped (orders) and occasion-ideas views rising (web); supporting: first small snack packs, category kept; counter: promotion share of window orders >= 0.5 with the pack decline. A pack change is order evidence for both HS01 and HS02, so the web evidence decides the reading: balance content means HS01, occasion ideas mean HS02. A treater who moves from family packs to singles reads HS01 at medium confidence with HS02 as the alternative, and stays in the HS01 audience |
| HS03 model | Repeated behaviour over time: self-care content in 3+ distinct weeks (web, core) and 2+ new sub-brands with no repeated SKU (orders, core); supporting: how-to questions, and identity progression (visits made anonymously, attached to the customer through the browser, then logged in). Counter: repeat-buying the same SKUs while reading self-care content (settled loyalty). Synthetic activity for a known customer never starts before the Contact is created |
| Wave 2 model (HS09, HS10, HS05) | HS09: cart adds in visits without a purchase and visits comparing indulgent vs better-for-you products; orders falling while the cart fills. HS10: a generic mix-shift indicator (how far the basket or content mix moved, 0 to 1); profile rules work on any profile attribute, so a dated life-stage change counts; the use-case catalogue's required\_evidence makes HS10 read none without the recorded transition (brief guardrail). HS05: orders in a clear favourite category (60%+ of baseline units) declining but not stopped, while treat content continues. Wave 2 uses 10 users per profile |
| Credible alternative | Replaces part of the need-state rule: an alternative reading counts only when it has core web evidence of its own. Order changes are often shared between use cases (a smaller pack is evidence for HS01 and HS02); what the customer reads tells them apart. Clean positives now read high confidence; medium remains where content supports the alternative |
| Anonymous browsers and test hygiene | Specs can declare identity.known: false (no Contact, User or orders); such browsers resolve to anonymous customers and are never activatable. Raw tests rebuild subsets of the sample, so the test session now restores the full sample when it ends; the wave-2 commit had stored a partial sample, corrected in the next commit |
| Final regression | Every generated layer rebuilds from the specs alone and reproduces byte for byte. The parked sources (Pega, Sprinklr, Google Trends) stay as frozen harmonized inputs; the curated Trends tables are rebuilt by a pipeline stage (build\_curated\_synthetic.py). Known limitation: the Trends series ends June 2026, so the market evidence (HS01\_MARKET\_BALANCE\_RISING) reads 'no market data' for the October window until that source is brought back in scope |
| Harmonized columns curated does not read (OD19) | Harmonized stays the full, clean copy of each source: a column is not dropped because curated does not read it today or because it is empty in synthetic data. Each kept column says why (harmonize spec column_roles, schema x-role): identity (names, addresses, ids and merge links), audit (the raw value next to a value-mapped column) or reserved (record dates for incremental loads, recency, bounces). Harmonize reports a fill rate per column and lists columns under 5% filled; a column is dropped only when the client's real extract confirms the source never delivers it (2026-11-26) |
| Google Trends in scope (OD20) | Google Trends is a source: monthly full extract, 24 months of history, the current month partial. Harmonized keeps every tracked keyword; curated market tables are built from it and the keyword theme map, now a catalogue kept by the insights team. Market evidence is read per product category the customer bought and is supporting only, so it never qualifies a use case or moves an audience. US carries the HS01 pattern, GB is the negative control. Phase 1 covers HS01 (2026-11-26) |
| Sprinklr in scope (OD21) | Sprinklr is a source: posts are market context and authors are never resolved to customers. Themes come from hashtags through the social topic map catalogue. The personal link is a social web visit that names the post it came from. All Sprinklr evidence is supporting, so no use case qualifies on social alone (2026-11-26) |
| HS06 and HS07 in the data (OD22) | Every use case now has a positive profile. HS07: P21 Tradition Keeper keeps the occasion but swaps the classic chocolate box for cookies baked and shared, with new recipe and gifting content. HS06: P22 Mainstream Adopter adopts healthier snacks after social posts about them, bought again and again in their own orders while treats stay; P23 One-time Trier (bought once) is the control. 23 profiles, 230 customers (2026-11-27) |
| Recent signals: last 3 vs usual (OD23) | Signals are generic and built for every customer, read by occurrence against the customer's own history: the last, second-last and third-last time vs usual (all earlier occurrences, at least 3). Two reading types: content (what was in the last three orders or web days) and timing (when a behaviour last happened, pace vs usual gap, overdue). Use cases only read them. Prototype: HS01 17/18 strong, HS05 15/24 strong. Design: [recent signals](../signals/recent_signals_design.md) (2026-12-07) |
