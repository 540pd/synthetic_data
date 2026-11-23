"""Statically validate source -> canonical mapping files against both ends.

For every data_model/mappings/<client>/**/*.mapping.json:
  * every source field it reads exists in the raw source contract
  * every target entity / column exists in the canonical schema
  * every required canonical column is produced by each emit
    (lineage columns are automatic; identity_link resolution columns are set by identity resolution)
  * transforms are known, value maps exist
  * constants and value-map outputs are allowed by the canonical enum / type
  * value maps cover every picklist value the raw contract allows (or have a _default)

Usage: python scripts/check_mapping.py [client]       (default: cpg_demo)
Exit code 1 when any error is found; warnings do not fail.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT = sys.argv[1] if len(sys.argv) > 1 else "cpg_demo"
MAPDIR = ROOT / "data_model" / "mappings" / CLIENT  # both stages: harmonized/ (generated) and curated/
LINEAGE = {"client_id", "source_system", "source_object", "source_record_id", "as_of_date"}
TRANSFORMS = {"trim", "lower", "upper", "strip", "keep_if", "map", "to_bool", "to_date", "to_datetime_utc",
              "to_number", "to_int", "to_string", "e164", "is_not_null", "left", "prefix"}
OUT_TYPE = {"to_bool": "boolean", "is_not_null": "boolean", "to_number": "number", "to_int": "integer",
            "to_date": "date", "to_datetime_utc": "datetime", "to_string": "string"}

errors, warnings = [], []


def tname(t):
    return t if isinstance(t, str) else next(iter(t))


PLACEHOLDER = re.compile(r"\{(\$?[A-Za-z_][\w.]*(?:\{\w+\})?)\}")


def walk_expr(expr, fields, maps_used, array=None):
    """Collect source fields read and value maps used by a column expression."""
    if "from" in expr:
        fields.add(expr["from"])
    if "template" in expr:
        for ph in PLACEHOLDER.findall(expr["template"]):
            if ph.startswith("$"):
                walk_expr({"var": ph[1:]}, fields, maps_used, array)
            else:
                fields.add(ph)
    if "var" in expr and "." in expr["var"]:
        if not array:
            errors.append(f"var {expr['var']!r} reads a field but the emit does not explode an array")
        else:
            fields.add(f"{array}[].{expr['var'].split('.', 1)[1]}")
    for sub in expr.get("coalesce", []):
        walk_expr(sub, fields, maps_used, array)
    for t in expr.get("transform", []):
        if tname(t) not in TRANSFORMS:
            errors.append(f"unknown transform {tname(t)!r}")
        if tname(t) == "map":
            maps_used.append((t["map"], expr))


def outputs(expr, vmaps):
    """Possible literal outputs of an expression when knowable (const or final map); else None."""
    if "const" in expr:
        return [expr["const"]]
    if "coalesce" in expr:
        outs = [outputs(s, vmaps) for s in expr["coalesce"]]
        return None if any(o is None for o in outs) else [v for o in outs for v in o]
    tr = expr.get("transform", [])
    if tr and tname(tr[-1]) == "map":
        m = vmaps.get(tr[-1]["map"], {})
        return sorted({v for k, v in m.items()})
    return None


SRC_TYPES = {}  # column -> type of the current mapping's source (harmonized schemas are typed)


def final_type(expr):
    if "const" in expr:
        v = expr["const"]
        return "boolean" if isinstance(v, bool) else "number" if isinstance(v, (int, float)) else "string"
    if "coalesce" in expr:
        types = {final_type(s) for s in expr["coalesce"]}
        return types.pop() if len(types) == 1 else None
    for t in reversed(expr.get("transform", [])):
        if tname(t) in OUT_TYPE:
            return OUT_TYPE[tname(t)]
        if tname(t) in ("map", "prefix", "left", "strip", "trim", "lower", "upper", "keep_if", "e164"):
            return "string"
    if "from" in expr and expr["from"] in SRC_TYPES:
        return SRC_TYPES[expr["from"]]
    return "string"


TYPE_OK = {"string": {"string"}, "date": {"date", "string"}, "datetime": {"datetime", "string"},
           "boolean": {"boolean"}, "number": {"number", "integer"}, "integer": {"integer"}}


def check(path):
    m = json.loads(path.read_text(encoding="utf-8"))
    tag = path.relative_to(ROOT).as_posix()
    contract = json.loads((ROOT / (m.get("source_schema") or m["source_contract"])).read_text(encoding="utf-8"))
    body = contract.get("items", contract)
    src_props = contract.get("x-fields") or body["properties"]
    SRC_TYPES.clear()
    if contract.get("x-schema-kind") == "harmonized":
        SRC_TYPES.update({k: v.get("x-harmonized-type") for k, v in src_props.items()})
    src_cols = set(contract["x-column-order"])
    vmaps = json.loads((ROOT / m["value_maps"]).read_text(encoding="utf-8"))["maps"]
    n_emit = 0
    produced = {}
    for target in m["targets"]:
        ent = target["entity"]
        sp = ROOT / target["schema"] if "schema" in target else \
            ROOT / "data_model" / "data_schema" / "curated" / target.get("canonical_domain", m["canonical_domain"]) / f"{ent}.schema.json"
        if not sp.exists():
            errors.append(f"{tag}: unknown canonical entity {ent!r}")
            continue
        schema = json.loads(sp.read_text(encoding="utf-8"))
        dom = target.get("canonical_domain", m.get("canonical_domain"))
        want = m.get("canonical_model_version")
        want = want if isinstance(want, str) or want is None else want.get(dom)
        if want and schema.get("x-model-version") != want:
            warnings.append(f"{tag}: {ent} written for {dom} model {want}, schema is {schema.get('x-model-version')}")
        props = schema["properties"]
        need = set(schema["required"]) - LINEAGE - set(schema.get("x-resolution-columns", []))
        for i, emit in enumerate(target["emit"]):
            n_emit += 1
            where = f"{tag}: {ent}[{emit.get('label', i)}]"
            fields, maps_used = set(), []
            w = emit.get("when", {})
            for k in ("not_null",):
                if k in w:
                    fields.add(w[k])
            fields.update(w.get("any_not_null", []))
            for c in w.get("any", []):
                fields.update([c.get("not_null")] if "not_null" in c else [c["equals"]["field"]] if "equals" in c else [])
            ex = emit.get("explode", {})
            if "from" in ex:
                fields.add(ex["from"])
            array = ex.get("array")
            d = emit.get("distinct_on")
            if d:
                fields.update([d] if isinstance(d, str) else [d["key"]] + ([d["prefer_not_null"]] if d.get("prefer_not_null") else []))
            if "record_id" in emit.get("lineage", {}):
                fields.add(emit["lineage"]["record_id"])
            cols = emit["columns"]
            for col, expr in cols.items():
                if col not in props:
                    errors.append(f"{where}: target column {col!r} not in canonical {ent}")
                    continue
                if col in LINEAGE:
                    warnings.append(f"{where}: {col} is automatic lineage; mapping it is redundant")
                walk_expr(expr, fields, maps_used, array)
                spec = props[col]
                allowed = spec.get("enum")
                outs = outputs(expr, vmaps)
                if allowed and outs is not None:
                    bad = [o for o in outs if o not in allowed]
                    if bad:
                        errors.append(f"{where}.{col}: values {bad} not allowed by canonical enum")
                ft, ct = final_type(expr), spec.get("x-canonical-type")
                if ft and ct and ct not in TYPE_OK.get(ft, {ft}) and not (ct == "integer" and ft == "number"):
                    errors.append(f"{where}.{col}: produces {ft}, canonical type is {ct}")
            missing = need - set(cols)
            if missing:
                errors.append(f"{where}: required canonical columns not produced: {sorted(missing)}")
            for f in sorted(f for f in fields - src_cols if re.sub(r"\[\w+=[\w-]+\]", "[]", f).rsplit(".", 1)[0] + "[]" not in
                            {c.rsplit(".", 1)[0] + "[]" if "[]" in c else c for c in src_cols} or "[" not in f):
                errors.append(f"{where}: source field {f!r} not in raw contract {contract['title']}")
            for name, expr in maps_used:
                if name not in vmaps:
                    errors.append(f"{where}: value map {name!r} not defined")
                    continue
                src = src_props.get(expr.get("from"), {})
                src_vals = src.get("x-picklist-values") or src.get("enum") or []
                gaps = [v for v in src_vals if v is not None and v not in vmaps[name]] if "_default" not in vmaps[name] else []
                if gaps:
                    warnings.append(f"{where}: value map {name!r} has no entry for raw values {gaps}")
            produced.setdefault(ent, 0)
            produced[ent] += 1
    print(f"{tag}: {n_emit} emits -> " + ", ".join(f"{k}x{v}" for k, v in produced.items()))


files = sorted(MAPDIR.rglob("*.mapping.json"))
if not files:
    sys.exit(f"no mapping files under {MAPDIR}")
for p in files:
    check(p)
for w in warnings:
    print("  WARN ", w)
for e in errors:
    print("  ERROR", e)
print(f"{len(errors)} errors, {len(warnings)} warnings")
sys.exit(1 if errors else 0)
