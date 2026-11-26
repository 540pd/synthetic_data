# Raw to harmonized

> Snapshot of the "Raw to harmonized" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Harmonize turns each delivered source file into one clean, typed, validated table per source object, and keeps the source's own shape. It never combines sources or decides who a customer is; that happens in curated.

## What happens

Raw files arrive as delivered: Salesforce Contact, Order, OrderItem and Product2 as CSV, User as JSON, and the web clickstream as NDJSON. Each source goes through the same nine steps.

| Step | What it does | Examples |
| --- | --- | --- |
| 1. Pick and check | Takes the newest file per source and checks it against its raw contract (columns, required fields, picklists) | contact_261124_1.csv, clickstream_events_20261124_1.ndjson |
| 2. Standardise names | Source names become snake_case; a few columns are renamed for clarity | BillToContactId → bill_to_contact_id; Id → contact_id; Birthdate → birth_date |
| 3. Cast types | Text becomes dates, timestamps, numbers and booleans | Dates YYYY-MM-DD; timestamps ISO 8601 UTC; Quantity and TotalAmount numeric |
| 4. Standardise values | Formats made consistent; the original kept next to it where useful | Phones to E.164 (phone_raw keeps the original); emails trimmed and lower-cased; 18-character Salesforce ids handled; gender mapped |
| 5. Flatten | Nested web events become columns | eventProperties{category} → event_product_category; consent purposes → consent_analytics |
| 6. Drop admin columns | Removes Salesforce plumbing; keeps keys, created and modified dates, is_deleted and as_of_date | 132 raw columns dropped, mostly User preference flags and compound address fields whose parts are kept |
| 7. Add load metadata | Every row gets client_id and as_of_date | 12 added columns |
| 8. Validate and quarantine | Rows that break the harmonized schema or repeat a primary key go to _quarantine with a reason; nothing is silently dropped | 0 rows quarantined in the current run |
| 9. Plausibility gate | check_plausibility.py runs 17 business rules on harmonized data | A purchase event matches a web order; order totals equal their lines; a return follows an earlier sale |

The run is deterministic: rows are sorted by primary key, and a rebuild is byte-identical.

## Results per table

In the current run, harmonize carries 100% of Contact, Product2, Order and OrderItem columns, 92% of clickstream columns, and 24% of User columns, which are mostly preference flags.

| Table | Raw columns | Renamed | Flattened | Values transformed | Added | Dropped | Rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| contact | 66 | 3 | 0 | 37 | 8 | 0 | 180 |
| salesforce_user | 165 | 5 | 0 | 16 | 3 | 126 | 184 |
| salesforce_product | 27 | 3 | 0 | 11 | 3 | 0 | 16 |
| salesforce_order | 39 | 1 | 0 | 14 | 4 | 0 | 1,847 |
| salesforce_order_item | 18 | 2 | 0 | 9 | 2 | 0 | 2,483 |
| clickstream_events | 78 | 2 | 62 | 29 | 13 | 6 | 8,861 |

The Column Changes sheet of the data model workbook lists every column, with its target and reason.

## What the harmonized layer is for

Harmonized is the trusted copy of each source: clean, typed and validated, with no meaning added yet.

1. **Source-shaped.** One table per source object; no combining sources, no identity decisions. Anyone who knows Salesforce or GA4 recognises the tables.
2. **One place for source quirks.** Formats, nesting, Salesforce ids and admin noise are fixed once, so every later layer can assume clean input.
3. **The quality gate.** Schema validation, quarantine and the plausibility rules run here, catching bad deliveries before they reach customer data or signals.
4. **Decouples sources from the model.** A new Salesforce field, or a new client with a different extract, changes only that source's contract and harmonize spec; the curated domain model stays the same.
5. **The input to curated.** Curated mappings split or combine harmonized tables into domain entities such as individual, sales_order, digital_session and identity_link.
6. **Lineage and replay.** Every row keeps its source record id and as_of_date, so any curated or golden value traces back to a raw record.

## Where it lives

| What | Where |
| --- | --- |
| Raw contracts (what each source delivers) | data_model/source_contracts/ → schemas in data_model/data_schema/raw/ |
| Harmonize specs (renames, repairs, standardisation) | data_model/mappings/cpg_demo/harmonized/*.harmonize.json |
| Generated mappings and harmonized schemas | scripts/build_harmonized_model.py → data_model/data_schema/harmonized/ |
| Run | python scripts/harmonize.py, then python scripts/check_plausibility.py |
| Output | data/harmonized/<source hierarchy>/<table>.csv; rejects in data/harmonized/_quarantine/ |
| Reports | data/harmonized/_run_report.json, data/harmonized/_plausibility_report.json |
| Plausibility rules | data_model/quality/plausibility_rules.csv |
| On AWS | Glue jobs harmonize and plausibility; notebook aws/notebooks/cdf_raw_to_harmonized.ipynb |
| Column detail | Workbook data_model/CDF_Data_Model_Detailed.xlsx: Raw to Harmonized, Column Changes, Layer Changes |
