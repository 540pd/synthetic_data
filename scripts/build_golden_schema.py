"""Build GOLDEN JSON Schemas from the golden model definition.

    data_model/golden_model/tables.json      table metadata (grain, keys, sources, conventions)
  + data_model/golden_model/fields.csv       one row per column: type, key, PII, group, curated source, rule
  + data_model/golden_model/audiences.csv    audience definitions (rows, not code)
  = data_model/data_schema/golden/<table>.schema.json   (x-schema-kind = golden)

Usage: python scripts/build_golden_schema.py
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data_model" / "golden_model"
OUT = ROOT / "data_model" / "data_schema" / "golden"
JSON_TYPE = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean", "date": "string", "datetime": "string"}
FORMAT = {"date": "date", "datetime": "date-time"}

meta = json.loads((SRC / "tables.json").read_text(encoding="utf-8"))
fields = list(csv.DictReader((SRC / "fields.csv").open(encoding="utf-8-sig")))
audiences = list(csv.DictReader((SRC / "audiences.csv").open(encoding="utf-8-sig")))

unknown = {r["table"] for r in fields} - set(meta["tables"])
if unknown:
    sys.exit(f"fields.csv has tables not in tables.json: {sorted(unknown)}")
status_cols = {r["column"] for r in fields if r["table"] == "customer_360"}
for a in audiences:
    if a["status_column"] not in status_cols:
        sys.exit(f"audience {a['audience_id']}: status_column {a['status_column']} is not a customer_360 column")

for name, t in meta["tables"].items():
    cols = [r for r in fields if r["table"] == name]
    pk = [r["column"] for r in cols if r["primary_key"] == "true"]
    if pk != t["primary_key"]:
        sys.exit(f"{name}: primary_key in tables.json {t['primary_key']} != fields.csv {pk}")
    props, required = {}, []
    for r in cols:
        jt = JSON_TYPE[r["type"]]
        s = {"type": jt if r["required"] == "true" else [jt, "null"]}
        if r["type"] in FORMAT:
            s["format"] = FORMAT[r["type"]]
        if r["allowed_values"]:
            s["enum"] = r["allowed_values"].split(";") + ([] if r["required"] == "true" else [None])
        s.update({"description": r["description"], "x-derivation": f"from {r['source']}: {r['derivation']}",
                  "x-golden-type": r["type"], "x-pii": r["pii"], "x-group": r["group"]})
        props[r["column"]] = s
        if r["required"] == "true":
            required.append(r["column"])
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": name,
        "description": t["description"],
        "x-schema-kind": "golden",
        "x-layer": "golden",
        "x-model-version": meta["model_version"],
        "x-file": f"data/golden/{name}.csv",
        "x-grain": t["grain"],
        "x-primary-key": t["primary_key"],
        "x-source-tables": t["source_tables"],
        "x-parameters": meta["parameters"],
        "x-conventions": meta["conventions"],
        **({"x-audiences": audiences} if name == "customer_audience" else {}),
        "x-column-order": [r["column"] for r in cols],
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": props,
    }
    p = OUT / f"{name}.schema.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"golden {name:20} columns={len(cols):3} pk={pk}")
print(f"audiences: {len(audiences)}")
