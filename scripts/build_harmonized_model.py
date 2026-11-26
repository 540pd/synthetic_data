"""Build the harmonized (standardised, source-shaped) layer definition for a client.

For every spec  data_model/mappings/<client>/harmonized/<system>/<object>.harmonize.json  it generates
  * data_model/data_schema/harmonized/<raw_path>/<dataset>.schema.json   (x-schema-kind = harmonized)
  * data_model/mappings/<client>/harmonized/<system>/<object>.mapping.json  (GENERATED raw -> harmonized mapping)

Harmonized = the raw source object cleaned and standardised, still one row per source record:
snake_case names, typed values, UTC timestamps, lower-case emails, E.164 phones, flattened nested fields,
identifiers normalised, client values mapped to the shared value lists (taxonomy mapping), exact duplicate
deliveries collapsed. It never combines sources, splits a record into several entities or derives anything.

Every delivered raw field becomes a column by default (type-driven cleaning). The spec only says what differs:
  exclude / exclude_groups   raw fields (or contract groups) not carried
  rename                     raw field -> column name (default: snake_case of the field / path)
  columns                    explicit columns (mapping expression + type [+ allowed_values]) that replace or
                             add to the defaults, e.g. a value-mapped canonical code next to the raw code
  column_roles               why a column is kept although curated may not read it: {"identity" | "reserved":
                             {"why": ..., "columns": [...]}}. "audit" is derived: the raw value kept next to a mapped column.
                             Written as x-role / x-role-reason; the data model shows them (Column Usage).
Usage: python scripts/build_harmonized_model.py [--client cpg_demo]
"""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPE = {"boolean": "boolean", "int": "integer", "double": "number", "date": "date", "datetime": "datetime", "month": "date"}
CAST = {"boolean": ["to_bool"], "int": ["to_int"], "double": ["to_number"], "date": ["to_date"], "datetime": ["to_datetime_utc"], "month": ["trim", "to_date"],
        "email": ["trim", "lower"], "phone": ["e164"], "ga_client_id": ["to_string", "trim"]}
JSON_TYPE = {"string": "string", "integer": "integer", "number": "number", "boolean": "boolean", "date": "string", "datetime": "string"}
FORMAT = {"date": "date", "datetime": "date-time"}
STANDARD = {"as_of_date": ("date", "Extract (snapshot) date of the raw file")}   # one client per environment: no client_id column


def snake(name):
    s = re.sub(r"__c$", "", name)
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", s)
    return re.sub(r"_+", "_", s).lower().strip("_")


def column_name(path):
    """session.startTime -> session_start_time; page.pageUrl -> page_url; eventProperties{sku} -> event_sku."""
    m = re.fullmatch(r"(?:(\w+)\.)?(\w+)\{(\w+)\}", path)
    if m:
        prefix = {"userProperties": "user", "eventProperties": "event", "pageProperties": "page"}.get(m.group(2), snake(m.group(2)))
        return f"{prefix}_{snake(m.group(3))}"
    parts = [snake(p) for p in path.split(".")]
    out = parts[0]
    for p in parts[1:]:
        out = p if p.startswith(out + "_") else f"{out}_{p}"
    return out


def build(spec_path, client):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    contract = json.loads((ROOT / spec["source_contract"]).read_text(encoding="utf-8"))
    leaf = contract.get("x-fields") or contract.get("items", contract)["properties"]
    excl, groups, rename = set(spec.get("exclude", [])), set(spec.get("exclude_groups", [])), spec.get("rename", {})
    explicit = spec.get("columns", {})
    cols = {k: {"type": t, "description": d, "required": True, "expr": None} for k, (t, d) in STANDARD.items()}
    replaced = {c.get("replaces") for c in explicit.values() if c.get("replaces")}
    for raw in contract["x-column-order"]:
        p = leaf[raw]
        if raw in excl or p.get("x-group") in groups or "[]" in raw or p.get("x-origin") == "envelope" or p.get("x-sf-type") in ("address", "object"):
            continue
        if raw in replaced:
            continue
        name = rename.get(raw) or column_name(raw)
        if name in cols and cols[name].get("raw") not in (None, raw):           # two raw fields, one column: refuse, never overwrite
            raise SystemExit(f"{spec['dataset']}: {raw} and {cols[name]['raw']} both map to '{name}'; add a rename to the harmonize spec")
        t = p.get("x-sf-type", "string")
        nullable = isinstance(p["type"], list) and "null" in p["type"]
        steps = CAST.get(t, ["trim"])
        cols[name] = {"type": TYPE.get(t, "string"), "description": p.get("description", ""), "required": not nullable,
                      "expr": {"from": raw, "transform": steps}, "raw": raw,
                      "allowed": None, "raw_allowed": p.get("enum") if t == "picklist" else None}
    for name, c in explicit.items():
        cols[name] = {"type": c["type"], "description": c.get("description", ""), "required": c.get("required", False),
                      "expr": c["expr"], "raw": c.get("replaces"), "allowed": c.get("allowed_values")}
    order = [k for k in STANDARD] + [k for k in cols if k not in STANDARD]
    pk = spec["primary_key"]
    roles = {}
    for name, c in explicit.items():                      # audit: the raw value next to its value-mapped column
        for e in (c["expr"].get("coalesce") or [c["expr"]]):
            if any(isinstance(s_, dict) and "map" in s_ for s_ in e.get("transform", [])):
                raw_col = rename.get(e["from"]) or column_name(e["from"])
                if raw_col in cols and raw_col not in explicit:
                    roles[raw_col] = ("audit", f"Raw value kept next to the value-mapped {name}: audits the value map (PL20)")
    for role, grp in spec.get("column_roles", {}).items():
        if role not in ("identity", "reserved"):
            raise SystemExit(f"{spec['dataset']}: unknown column role {role!r} (identity | reserved)")
        for col in grp["columns"]:
            if col not in cols:
                raise SystemExit(f"{spec['dataset']}: column_roles.{role} names {col!r}, which is not a harmonized column")
            roles[col] = (role, grp["why"])

    props = {}
    for k in order:
        c = cols[k]
        jt = JSON_TYPE[c["type"]]
        s = {"type": jt if c["required"] or k in pk else [jt, "null"]}
        if c["type"] in FORMAT:
            s["format"] = FORMAT[c["type"]]
        if c.get("allowed"):
            vals = [v for v in c["allowed"] if v is not None]
            s["enum"] = vals + ([] if c["required"] else [None])
        s.update({"description": c["description"], "x-harmonized-type": c["type"]})
        if c.get("raw"):
            s["x-raw-field"] = c["raw"]
        if c.get("raw_allowed"):  # informational: the contract's list; not enforced here (mapped columns carry the enforced lists)
            s["x-raw-allowed-values"] = [v for v in c["raw_allowed"] if v is not None]
        if c["expr"] is not None:
            s["x-standardization"] = c["expr"]
        if k in roles:
            s["x-role"], s["x-role-reason"] = roles[k]
        props[k] = s
    raw_path = contract["x-file-pattern"]
    sub = Path(spec["source_contract"]).parent.relative_to("data_model/data_schema/raw")
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": spec["dataset"],
        "description": f"Harmonized (cleaned, standardised) {contract['x-source-system']} {contract['x-source-object']}: one row per source record.",
        "x-schema-kind": "harmonized",
        "x-layer": "harmonized",
        "x-client": client,
        "x-source-system": contract["x-source-system"],
        "x-source-object": contract["x-source-object"],
        "x-source-contract": spec["source_contract"],
        "x-composed-from": [str(spec_path.relative_to(ROOT)), spec["source_contract"]],
        "x-file": f"data/harmonized/{sub.as_posix()}/{spec['dataset']}.csv",
        "x-grain": spec.get("grain", "one row per source record"),
        "x-primary-key": pk,
        **({"x-deduplication": f"exact duplicate deliveries collapsed on {spec['distinct_on']}"} if spec.get("distinct_on") else {}),
        "x-column-order": order,
        "type": "object",
        "additionalProperties": False,
        "required": [k for k in order if props[k]["type"] in JSON_TYPE.values()],
        "properties": props,
    }
    out = ROOT / "data_model" / "data_schema" / "harmonized" / sub / f"{spec['dataset']}.schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    emit = {"columns": {k: cols[k]["expr"] for k in order if cols[k]["expr"] is not None}}
    if spec.get("distinct_on"):
        emit["distinct_on"] = spec["distinct_on"]
    mapping = {
        "_generated": f"GENERATED by scripts/build_harmonized_model.py from {spec_path.name} - do not edit; edit the spec.",
        "client": client, "source_system": contract["x-source-system"], "source_object": contract["x-source-object"],
        "dataset": spec["dataset"], "stage": "harmonized", "source_contract": spec["source_contract"],
        "record_id": spec["record_id"], "value_maps": f"data_model/mappings/{client}/value_maps.json",
        "defaults": spec.get("defaults", {}),
        "targets": [{"entity": spec["dataset"], "schema": str(out.relative_to(ROOT)), "emit": [emit]}],
    }
    mp = spec_path.with_name(spec_path.name.replace(".harmonize.json", ".mapping.json"))
    mp.write_text(json.dumps(mapping, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{spec['dataset']:22} columns={len(order):3} (explicit {len(explicit):2}) pk={pk} -> {out.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    for sp in sorted((ROOT / "data_model" / "mappings" / a.client / "harmonized").rglob("*.harmonize.json")):
        build(sp, a.client)


if __name__ == "__main__":
    main()
