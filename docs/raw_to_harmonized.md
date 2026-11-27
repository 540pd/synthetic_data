# Raw to harmonized

> Snapshot of the "Raw to harmonized" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Harmonize turns each delivered source file into one clean, typed, validated table per source object, and keeps the source's own shape. It never combines sources or decides who a customer is; that happens in curated.

## What happens

Raw files arrive as delivered: Salesforce Contact, Order, OrderItem and Product2 as CSV, User as JSON, the web clickstream as NDJSON, Pega service requests as CSV (since 2026-11-26) the Google Trends export and the Sprinklr export as CSV (since 2026-11-26). Each source goes through the same nine steps.

| Step | What it does | Examples |
| --- | --- | --- |
| 1. Pick and check | Takes the newest file per source and checks it against its raw contract (columns, required fields, picklists) | contact_261124_1.csv, clickstream_events_20261124_1.ndjson |
| 2. Standardise names | Source names become snake_case; a few columns are renamed for clarity | BillToContactId → bill_to_contact_id; Id → contact_id; Birthdate → birth_date |
| 3. Cast types | Text becomes dates, timestamps, numbers and booleans | Dates YYYY-MM-DD; timestamps ISO 8601 UTC; Quantity and TotalAmount numeric |
| 4. Standardise values | Formats made consistent; the original kept next to it where useful | Phones to E.164 with the row's own country (phone_raw keeps the original); emails trimmed and lower-cased; 18-character Salesforce ids handled; picklist values mapped; a value missing from its map stops the run (PL20), it is never guessed |
| 5. Flatten | Nested web events become columns | eventProperties{category} → event_product_category; consent purposes → consent_analytics |
| 6. Drop admin columns | Removes Salesforce plumbing; keeps keys, created and modified dates, is_deleted and as_of_date | 187 raw columns dropped: User preference flags and the User's joined person block, Salesforce housekeeping fields (created / modified by, system modstamp, owner, last viewed), compound address fields whose parts are kept |
| 7. Add load metadata | Every row gets as_of_date (one client per environment: the client is the S3 folder) | 6 added columns, one per table |
| 8. Validate and quarantine | Rows that break the harmonized schema or repeat a primary key go to _quarantine with a reason; nothing is silently dropped | 2 rows quarantined in the current run: the Pega export's repeated request rows, a defect the contract declares |
| 9. Plausibility gate | check_plausibility.py runs 36 business rules on harmonized data (PL21–PL29 check the Pega feed, PL30–PL33 the Google Trends export, PL34–PL36 the Sprinklr export and the web link) | A purchase event matches a web order; order totals equal their lines; a return follows an earlier sale |

The run is deterministic: rows are sorted by primary key, and a rebuild is byte-identical.

## Results per table

In the current run harmonize carries 78–88% of the Contact, Product2, Order, OrderItem and clickstream columns and 7% of the User columns: Salesforce housekeeping, User preference flags and the User's joined person block (which can belong to another person) are dropped.

| Table | Raw columns | Renamed | Flattened | Values transformed | Added | Dropped | Rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| contact | 71 | 3 | 0 | 37 | 7 | 12 | 180 |
| salesforce_user | 165 | 2 | 0 | 7 | 2 | 153 | 184 |
| salesforce_product | 28 | 3 | 0 | 10 | 2 | 5 | 16 |
| salesforce_order | 39 | 1 | 0 | 13 | 3 | 7 | 1,847 |
| salesforce_order_item | 18 | 2 | 0 | 8 | 1 | 4 | 2,483 |
| clickstream_events | 78 | 2 | 59 | 28 | 12 | 9 | 8,861 |
| pega_service_request | 31 | 0 | 0 | 11 | 8 | 0 | 215 |
| google_trends | 9 | 1 | 0 | 7 | 1 | 0 | 1,600 |
| social_interactions | 39 | 4 | 0 | 22 | 4 | 0 | 637 |

The Column Changes sheet of the data model workbook lists every column, with its target and reason.

## What the harmonized layer is for

Harmonized is the trusted copy of each source: clean, typed and validated, with no meaning added yet.

1. **Source-shaped.** One table per source object; no combining sources, no identity decisions. Anyone who knows Salesforce or GA4 recognises the tables.
2. **One place for source quirks.** Formats, nesting, Salesforce ids and admin noise are fixed once, so every later layer can assume clean input.
3. **The quality gate.** Schema validation, quarantine and the plausibility rules run here, catching bad deliveries before they reach customer data or signals.
4. **Decouples sources from the model.** A new Salesforce field, or a new client with a different extract, changes only that source's contract and harmonize spec; the curated domain model stays the same.
5. **The input to curated.** Curated mappings split or combine harmonized tables into domain entities such as individual, sales_order, digital_session and identity_link.
6. **Lineage and replay.** Every row keeps its source record id and as_of_date, so any curated or golden value traces back to a raw record.

**Columns curated does not read (decision OD19, 2026-11-26).** Harmonized keeps them, and each says why: 57 are kept for identity (names, addresses, ids and merge links identity may need), 19 for audit (the raw value next to a value-mapped column) and 14 for later (record dates for incremental loads, recency, bounces). The harmonize spec declares the roles (column_roles); the Column Usage sheet of the data model shows Role, Why kept and Filled. Harmonize also reports a fill rate per column and lists the columns under 5% filled. In synthetic data that list shows what the generator does not fill, so a column is dropped only when the client's real extract confirms the source never delivers it. Contact Description (free text that may hold personal data) and the second address's geocodes (OtherLatitude, OtherLongitude) are dropped at harmonize; they stay in raw.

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
| On AWS | Glue jobs harmonize and plausibility; notebook aws/notebooks/archive/cdf_test_raw2harmonized.ipynb |
| Column detail | Workbook data_model/CDF_Data_Model_Detailed.xlsx: Raw to Harmonized, Column Changes, Layer Changes |
