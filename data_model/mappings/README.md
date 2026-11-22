# Source → canonical mappings

One folder per client. Each `*.mapping.json` maps one raw dataset (its source contract) into
canonical entities (`data_model/data_schema/canonical/<domain>/`). Client value maps live in
`<client>/value_maps.json`. Mappings are declarative: no code changes to onboard a client.

```
data_model/mappings/<client>/
├── value_maps.json                    source value → canonical value
└── <system>/<object>.mapping.json     targets → emits → columns
```

Validate: `python3 scripts/check_mapping.py <client>` (fails on errors; warns on value-map gaps).

## Structure
- `targets[]`: one per canonical entity; `emit[]`: one canonical row per raw record per emit.
- `emit.when`: `{"not_null": F}` · `{"any_not_null": [F…]}` · `{"equals": {"field": F, "value": V}}` · `{"any": [cond…]}`.
- `emit.explode`: `{"from": F, "separator": ";", "as": "value"}` emits one row per value; read it with `{"var": "value"}`.
  `{"array": "consents.purposes", "as": "purpose"}` emits one row per object in an array; read fields with
  `{"var": "purpose.name"}` or `{$purpose.name}` inside a template.
- `emit.distinct_on`: `"visitId"` emits at most one row per distinct value (first record); `{"key": K,
  "prefer_not_null": F}` picks the first record where F is present (e.g. a logged-in event for a browser).
  Used to build sessions from an event stream and to collapse duplicate deliveries.
- `emit.lineage`: `{"source_object": "visit", "record_id": "visitId"}` overrides the lineage of rows that
  describe something other than the raw record (e.g. a session built from events).
- `target.canonical_domain`: lets one mapping feed several domains (clickstream → engagement + customer);
  `canonical_model_version` is then a map `{domain: version}`.
- Lineage (`client_id, source_system, source_object, source_record_id`) is filled automatically.
- `identity_link` mappings emit identifier observations only; `customer_id, is_anchor, match_rule,
  match_confidence` are set by identity resolution.

## Column expressions
| Expression | Meaning |
|---|---|
| `{"from": F, "transform": [...]}` | raw field, then transforms left to right; nested paths `a.b`, key-value entries `arr{key}` |
| `{"const": V}` | literal value |
| `{"template": "salesforce:Contact:{Id}"}` | string built from raw fields (`{a.b}`, `{arr{key}}`, `{$item.field}`); **null if any is null** |
| `{"coalesce": [expr, …]}` | first non-null result |
| `{"var": "value"}` | the current exploded value |

## Transforms (all pass null through unchanged)
| Transform | Effect |
|---|---|
| `trim`, `lower`, `upper` | text clean-up |
| `{"strip": "."}` | remove characters |
| `{"keep_if": "<regex>"}` | null unless the value matches |
| `{"map": "<name>"}` | value map lookup; `_default` for unmatched non-null values, else null |
| `to_bool` | `true`/`false` (case-insensitive) → boolean |
| `to_date`, `to_datetime_utc` | parse source formats → `YYYY-MM-DD` / `YYYY-MM-DDThh:mm:ssZ` |
| `to_number`, `to_int`, `to_string` | type conversion |
| `e164` | phone → E.164 using `defaults.e164_country` |
| `is_not_null` | boolean: the raw value is present |
