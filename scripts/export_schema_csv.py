"""Collate JSON Schemas into one flat CSV data dictionary (one row per dataset column).

Reads every source contract under data_model/data_schema/raw (x-schema-kind = source_contract)
plus data_model/data_schema/seed/*.schema.json and writes
data_model/data_schema/schema_dictionary.csv.

Usage: python scripts/export_schema_csv.py
"""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "data_model" / "data_schema"
OUT = SCHEMAS / "schema_dictionary.csv"

COLS = ["layer", "schema_kind", "client_id", "source_system", "source_object", "dataset", "contract_version",
        "column_position", "column_name", "sf_api_name", "sf_type", "json_type", "required", "primary_key",
        "origin", "pii", "group", "references", "allowed_values", "pattern", "derivation", "description", "schema_file"]


def rows_for(path):
    s = json.loads(path.read_text(encoding="utf-8"))
    kind = s.get("x-schema-kind")
    if kind not in ("source_contract", "seed_manifest", "seed_master", "harmonized", "domain", "signal", "golden"):
        return []
    body = s.get("items", s)
    props = s.get("x-fields") or body["properties"]  # nested contracts keep a flat leaf-path map in x-fields
    req = set(body.get("required", [])) if "x-fields" not in s else {
        c for c, p in props.items() if "null" not in (p["type"] if isinstance(p["type"], list) else [p["type"]])}
    order = s.get("x-column-order") or list(props)
    pk = set(s.get("x-primary-key", []))
    out = []
    for i, col in enumerate(order, 1):
        p = props[col]
        t = p.get("type")
        values = p.get("enum") or p.get("x-picklist-values") or []
        out.append({
            "layer": s.get("x-layer"), "schema_kind": kind, "client_id": s.get("x-client-id", ""),
            "source_system": s.get("x-source-system", ""), "source_object": s.get("x-source-object", ""),
            "dataset": s["title"], "contract_version": s.get("x-contract-version", ""),
            "column_position": i, "column_name": col, "sf_api_name": p.get("x-sf-api-name", ""),
            "sf_type": p.get("x-sf-type", "") or p.get("x-canonical-type", "") or p.get("x-curated-type", "") or p.get("x-golden-type", ""), "json_type": "|".join(t) if isinstance(t, list) else t,
            "required": col in req, "primary_key": col in pk, "origin": p.get("x-origin", ""),
            "pii": p.get("x-pii", ""), "group": p.get("x-group", ""), "references": p.get("x-references", ""),
            "allowed_values": ";".join(v for v in values if v is not None), "pattern": "" if p.get("x-picklist-values") else p.get("pattern", ""),
            "derivation": p.get("x-derivation", ""), "description": p.get("description", ""), "schema_file": path.relative_to(ROOT).as_posix(),
        })
    return out


rows = []
for path in sorted(SCHEMAS.rglob("*.schema.json")):
    rows += rows_for(path)
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
by = {}
for r in rows:
    by[r["dataset"]] = by.get(r["dataset"], 0) + 1
print(f"{len(rows)} rows {by} -> {OUT.relative_to(ROOT)}")
