# Source contracts (raw layer)

A raw schema is the contract with a source system: what it delivers, as delivered.
It is composed from reusable parts so a new client changes configuration, not code.

```
<system>/standard/<object>.fields.csv              shared by every client on that system
<system>/clients/<client>/<object>.custom_fields.csv  client's custom (__c) fields   (optional)
<system>/clients/<client>/<object>.extract.json       delivered columns, aliases, picklist overrides,
                                                       encoding, known delivery issues
        │  python scripts/build_raw_contract.py [--client X] [--check]
        ▼
data_model/data_schema/raw/<raw_path>/<dataset>.schema.json   (x-schema-kind = source_contract)
```

In scope for cpg_demo (nothing parked since 2026-11-26):

| System | Objects (dataset) | Delivery |
| --- | --- | --- |
| salesforce | contact, user, order, order_item, product2 | daily full extracts (CSV; User as JSON); merged-away Contacts included with MasterRecordId |
| web_analytics | event (clickstream_events) | daily NDJSON, nested; social visits name their Sprinklr post |
| pega | service_request (pega_service_request) | daily full extract (CSV); reopen count and dates on the case; duplicate export rows declared |
| google_trends | search_trends (google_trends) | monthly full extract, 24 months; month as text, current month partial |
| sprinklr | social_interactions | monthly full export of 12 months of posts; earned engagement with a thousands separator |

Field dictionary columns: `api_name, sf_type, required, pii (direct|quasi|none), group, references,
picklist_values (;-separated), description`. An `api_name` ending in `*` is a family
(e.g. `UserPreferences*`) that matches any delivered column with that prefix.

**Onboarding another Salesforce client:** copy `clients/cpg_demo/` to `clients/<new_client>/`,
replace the custom fields, set `column_order` / `field_aliases` / `picklist_overrides` / `delivery`
from their extract, run with `--client <new_client> --check`.

`--check` validates the sample file against the contract. Violations are expected where the
sample deliberately keeps source defects (see `known_delivery_issues`).

Seed ground truth (persona / scenario) is never part of a raw contract; it lives in
`data/seed/seed_manifest.csv` (schema `data_model/data_schema/seed/seed_manifest.schema.json`).
