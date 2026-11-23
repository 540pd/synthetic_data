"""Build curated SIGNAL JSON Schemas (derived per-customer tables) from the signal model definition.

    data_model/signal_model/tables.json            table metadata (domain, grain, keys, sources, parameters, rules)
  + data_model/signal_model/fields.csv             one row per column, with its derivation
  + indicator_catalog.csv / hs_evidence_catalog.csv  catalogues referenced by the signal tables
  = data_model/data_schema/curated/<domain>/<table>.schema.json   (x-schema-kind = curated)

Usage: python scripts/build_signal_schema.py
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data_model" / "signal_model"
OUT = ROOT / "data_model" / "data_schema" / "curated"
JSON_TYPE = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean", "date": "string", "datetime": "string"}
FORMAT = {"date": "date", "datetime": "date-time"}

meta = json.loads((SRC / "tables.json").read_text(encoding="utf-8"))
fields = list(csv.DictReader((SRC / "fields.csv").open(encoding="utf-8-sig")))
read = lambda n: list(csv.DictReader((SRC / n).open(encoding="utf-8-sig")))
indicators, evidence = read("indicator_catalog.csv"), read("hs_evidence_catalog.csv")

unknown = {r["table"] for r in fields} - set(meta["tables"])
if unknown:
    sys.exit(f"fields.csv has tables not in tables.json: {sorted(unknown)}")
known_ind = {i["indicator_code"] for i in indicators}
for e in evidence:
    bad = [i for i in e["indicators"].split(";") if i and i not in known_ind]
    if bad:
        sys.exit(f"{e['evidence_code']}: unknown indicators {bad}")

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
        s.update({"description": r["description"], "x-derivation": r["derivation"], "x-curated-type": r["type"]})
        props[r["column"]] = s
        if r["required"] == "true":
            required.append(r["column"])
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": name,
        "description": t["description"],
        "x-schema-kind": "signal",
        "x-layer": "curated",
        "x-domain": t["domain"],
        "x-model-version": meta["model_version"],
        "x-file": f"data/curated/{t['domain']}/{name}.csv",
        "x-grain": t["grain"],
        "x-primary-key": t["primary_key"],
        "x-source-tables": t["source_tables"],
        "x-parameters": meta["parameters"],
        **({"x-resolution-rules": t["resolution_rules"]} if "resolution_rules" in t else {}),
        **({"x-attribution": t["attribution"]} if "attribution" in t else {}),
        **({"x-indicators": indicators} if name == "customer_signal_change" else {}),
        **({"x-evidence-catalog": evidence} if name == "hs_customer_evidence" else {}),
        "x-conventions": meta["conventions"],
        "x-column-order": [r["column"] for r in cols],
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": props,
    }
    p = OUT / t["domain"] / f"{name}.schema.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{t['domain']:10} {name:32} columns={len(cols):3} pk={pk}")
print(f"catalogues: {len(indicators)} indicators, {len(evidence)} evidence items")
