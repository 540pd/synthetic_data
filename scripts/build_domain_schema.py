"""Build curated DOMAIN JSON Schemas (customer / engagement / commerce) from the domain model definition.

    data_model/domain_model/<domain>/entities.json   entity metadata (grain, keys, Data Cloud equivalent)
  + data_model/domain_model/<domain>/fields.csv      one row per entity column
  = data_model/data_schema/curated/<domain>/<entity>.schema.json   (x-schema-kind = domain)

The domain model is client-agnostic: clients map into it, they never change it.
profile_attribute names/values are governed by profile_attribute_catalog.csv in the same folder.

Usage: python scripts/build_domain_schema.py [domain]      (default: customer)
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = sys.argv[1] if len(sys.argv) > 1 else "customer"
SRC = ROOT / "data_model" / "domain_model" / DOMAIN
OUT = ROOT / "data_model" / "data_schema" / "curated" / DOMAIN

JSON_TYPE = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean",
             "date": "string", "datetime": "string"}
FORMAT = {"date": "date", "datetime": "date-time"}

meta = json.loads((SRC / "entities.json").read_text(encoding="utf-8"))
with (SRC / "fields.csv").open(encoding="utf-8-sig", newline="") as f:
    fields = list(csv.DictReader(f))

unknown = {r["entity"] for r in fields} - set(meta["entities"])
if unknown:
    sys.exit(f"fields.csv has entities not in entities.json: {sorted(unknown)}")

OUT.mkdir(parents=True, exist_ok=True)
for name, ent in meta["entities"].items():
    cols = [r for r in fields if r["entity"] == name]
    pk = [r["column"] for r in cols if r["primary_key"] == "true"]
    if pk != ent["primary_key"]:
        sys.exit(f"{name}: primary_key in entities.json {ent['primary_key']} != fields.csv {pk}")
    props, required, fks = {}, [], []
    for r in cols:
        t = JSON_TYPE[r["type"]]
        s = {"type": t if r["required"] == "true" else [t, "null"]}
        if r["type"] in FORMAT:
            s["format"] = FORMAT[r["type"]]
        if r["allowed_values"]:
            s["enum"] = r["allowed_values"].split(";") + ([] if r["required"] == "true" else [None])
        if r["pattern"]:
            s["pattern"] = r["pattern"]
        s.update({"description": r["description"], "x-canonical-type": r["type"], "x-pii": r["pii"]})
        if r.get("derivation"):
            s["x-derivation"] = r["derivation"]
        if r["references"]:
            s["x-references"] = r["references"]
            fks.append({"column": r["column"], "references": r["references"]})
        props[r["column"]] = s
        if r["required"] == "true":
            required.append(r["column"])
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": name,
        "description": ent["description"],
        "x-schema-kind": "domain",
        "x-layer": "curated",
        "x-file": f"data/curated/{DOMAIN}/{name}.csv",
        "x-domain": DOMAIN,
        "x-model-version": meta["model_version"],
        "x-composed-from": [f"data_model/domain_model/{DOMAIN}/entities.json",
                            f"data_model/domain_model/{DOMAIN}/fields.csv"],
        "x-grain": ent["grain"],
        "x-primary-key": ent["primary_key"],
        "x-foreign-keys": fks,
        "x-data-cloud-equivalent": ent["data_cloud_equivalent"],
        "x-fed-by": ent.get("fed_by_cpg_demo", []),
        **({"x-resolution-columns": ent["resolution_columns"]} if "resolution_columns" in ent else {}),
        **({"x-resolution-rules": ent["resolution_rules"]} if "resolution_rules" in ent else {}),
        **({"x-published": False, "x-location": ent["location"]} if ent.get("published") is False else {}),
        "x-conventions": meta["conventions"],
        "x-column-order": [r["column"] for r in cols],
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": props,
    }
    p = OUT / f"{name}.schema.json"
    p.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name:18} columns={len(cols):3} required={len(required):2} pk={pk} -> {p.relative_to(ROOT)}")
