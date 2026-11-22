"""Reference interpreter for source -> canonical mapping files (dry run + validation).

Applies every data_model/mappings/<client>/**/*.mapping.json to the newest matching sample file,
writes one CSV per canonical entity to --out, and validates every produced row against the
canonical JSON Schema (type, enum, pattern, required, primary-key uniqueness).

It knows nothing about any source: everything comes from the mapping, the contract and the value maps.
Seed of the generic harmonize engine (step 5). Mapping language: data_model/mappings/README.md.

Usage: python scripts/apply_mapping.py --out <dir> [--client cpg_demo]
"""
import argparse, csv, json, re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DT_IN = ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%d %H:%M:%S.%f UTC", "%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d"]
PLACEHOLDER = re.compile(r"\{(\$?[A-Za-z_][\w.]*(?:\{\w+\})?)\}")
issues = Counter()


def get(rec, path):
    """Read a raw field: 'a', 'a.b' (nested object) or 'arr{key}' / 'a.arr{key}' (key-value array)."""
    if rec is None:
        return None
    key = None
    m = re.fullmatch(r"(.+)\{(\w+)\}", path)
    if m:
        path, key = m.group(1), m.group(2)
    v = rec
    for part in path.split("."):
        if not isinstance(v, dict):
            return None
        v = v.get(part)
    if key is not None:
        return next((x.get("value") for x in (v or []) if isinstance(x, dict) and x.get("key") == key), None)
    return None if v == "" else v


def parse_dt(v):
    for f in DT_IN:
        try:
            return datetime.strptime(v, f)
        except ValueError:
            pass
    try:
        d = datetime.fromisoformat(v)
        return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d
    except ValueError:
        return None


def transform(v, t, ctx):
    name = t if isinstance(t, str) else next(iter(t))
    if v is None:
        return None
    if name == "to_string" or isinstance(v, bool):
        s = ("true" if v else "false") if isinstance(v, bool) else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
        if name == "to_string":
            return s
    else:
        s = v if isinstance(v, str) else str(v)
    if name == "trim":
        return s.strip() or None
    if name == "lower":
        return s.lower()
    if name == "upper":
        return s.upper()
    if name == "strip":
        return s.replace(t["strip"], "")
    if name == "keep_if":
        return s if re.match(t["keep_if"], s) else None
    if name == "map":
        m = ctx["maps"][t["map"]]
        return m.get(s, m.get("_default"))
    if name == "to_bool":
        return {"true": True, "false": False}.get(s.strip().lower())
    if name in ("to_date", "to_datetime_utc"):
        d = parse_dt(s.strip())
        if d is None:
            issues[f"unparseable date: {s[:30]!r}"] += 1
            return None
        return d.strftime("%Y-%m-%d") if name == "to_date" else d.strftime("%Y-%m-%dT%H:%M:%SZ")
    if name == "to_number":
        try:
            return float(s)
        except ValueError:
            issues[f"not a number: {s[:30]!r}"] += 1
            return None
    if name == "to_int":
        try:
            return int(float(s))
        except ValueError:
            return None
    if name == "e164":
        d = re.sub(r"\D", "", s)
        if len(d) == 10 and ctx["defaults"].get("e164_country") in ("US", "CA"):
            return "+1" + d
        if len(d) == 11 and d.startswith("1"):
            return "+" + d
        issues[f"phone not convertible to E.164: {s[:20]!r}"] += 1
        return None
    if name == "is_not_null":
        return True
    if name == "left":
        return s[: t["left"]]
    if name == "prefix":
        return t["prefix"] + s
    raise ValueError(name)


def scalar_text(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def evaluate(expr, rec, var, ctx):
    if "const" in expr:
        return expr["const"]
    if "coalesce" in expr:
        for sub in expr["coalesce"]:
            v = evaluate(sub, rec, var, ctx)
            if v is not None:
                return v
        return None
    if "template" in expr:
        vals = {p: (get(var, p.split(".", 1)[1]) if p.startswith("$") else get(rec, p)) for p in PLACEHOLDER.findall(expr["template"])}
        if any(v in (None, "") for v in vals.values()):
            return None
        v = PLACEHOLDER.sub(lambda m: scalar_text(vals[m.group(1)]), expr["template"])
    elif "var" in expr:
        name, _, rest = expr["var"].partition(".")
        v = get(var, rest) if rest else var
    else:
        v = get(rec, expr["from"])
    for t in expr.get("transform", []):
        v = transform(v, t, ctx)
    return v


def holds(cond, rec):
    nn = lambda f: get(rec, f) not in (None, "")
    if not cond:
        return True
    if "not_null" in cond:
        return nn(cond["not_null"])
    if "any_not_null" in cond:
        return any(nn(f) for f in cond["any_not_null"])
    if "equals" in cond:
        return scalar_text(get(rec, cond["equals"]["field"])).lower() == str(cond["equals"]["value"]).lower()
    if "any" in cond:
        return any(holds(c, rec) for c in cond["any"])
    raise ValueError(cond)


def chosen(emit, recs, ctx):
    """Indices of records an emit with distinct_on may use: one per distinct key (first, or first with prefer_not_null).
    The key can be normalised first: {"key": F, "transform": [...]} (e.g. 18-char ids cut to 15)."""
    d = emit.get("distinct_on")
    if not d:
        return None
    d = {"key": d} if isinstance(d, str) else d
    key, prefer, tr = d["key"], d.get("prefer_not_null"), d.get("transform", [])
    pick = {}
    for i, r in enumerate(recs):
        k = get(r, key)
        for t in tr:
            k = transform(k, t, ctx)
        k = scalar_text(k)
        if k not in pick or (prefer and get(recs[pick[k]], prefer) is None and get(r, prefer) is not None):
            pick[k] = i
    return set(pick.values())


def load_records(m):
    contract = json.loads((ROOT / m["source_contract"]).read_text(encoding="utf-8"))
    raw_dir = ROOT / "data" / "sample" / Path(m["source_contract"]).parent.relative_to("data_model/data_schema/raw")
    stem = contract["x-file-pattern"].split("<")[0]
    path = sorted(raw_dir.glob(stem + "[0-9]*"))[-1]
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        header = rows[0]
        bad = sum(1 for r in rows[1:] if len(r) != len(header))
        if bad:
            issues[f"{path.name}: {bad} rows with wrong field count read as-is (no source repair configured)"] += 1
        return path, [dict(zip(header, r)) for r in rows[1:]]
    if path.suffix == ".ndjson":
        return path, [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return path, json.loads(path.read_text(encoding="utf-8"))


def type_ok(v, t):
    return {"string": isinstance(v, str), "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool), "boolean": isinstance(v, bool)}[t]


def validate(rows, schema):
    props, req = schema["properties"], set(schema["required"]) - set(schema.get("x-resolution-columns", []))
    errs = Counter()
    for r in rows:
        for col in req:
            if r.get(col) is None:
                errs[f"{col}: required but null"] += 1
        for col, v in r.items():
            if v is None:
                continue
            p = props[col]
            t = p["type"] if isinstance(p["type"], str) else p["type"][0]
            if not type_ok(v, t):
                errs[f"{col}: expected {t}, got {type(v).__name__} {str(v)[:25]!r}"] += 1
            elif "enum" in p and v not in p["enum"]:
                errs[f"{col}: {v!r} not in enum"] += 1
            elif "pattern" in p and isinstance(v, str) and not re.match(p["pattern"], v):
                errs[f"{col}: {v[:30]!r} fails pattern"] += 1
    keys = Counter(tuple(r.get(k) for k in schema["x-primary-key"]) for r in rows)
    dup = sum(n - 1 for n in keys.values() if n > 1)
    if dup:
        errs[f"primary key {schema['x-primary-key']}: {dup} duplicate rows"] += 1
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    produced, schemas = defaultdict(list), {}
    for mp in sorted((ROOT / "data_model" / "mappings" / a.client).rglob("*.mapping.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        ctx = {"maps": json.loads((ROOT / m["value_maps"]).read_text())["maps"], "defaults": m.get("defaults", {})}
        path, recs = load_records(m)
        before = {k: len(v) for k, v in produced.items()}
        for target in m["targets"]:
            ent = target["entity"]
            dom = target.get("canonical_domain", m["canonical_domain"])
            if ent not in schemas:
                schemas[ent] = json.loads((ROOT / "data_model/data_schema/canonical" / dom / f"{ent}.schema.json").read_text())
            cols = schemas[ent]["x-column-order"]
            for emit in target["emit"]:
                allowed = chosen(emit, recs, ctx)
                lin = emit.get("lineage", {})
                for i, rec in enumerate(recs):
                    if allowed is not None and i not in allowed:
                        continue
                    if not holds(emit.get("when"), rec):
                        continue
                    lineage = {"client_id": m["client_id"], "source_system": m["source_system"],
                               "source_object": lin.get("source_object", m["source_object"]),
                               "source_record_id": scalar_text(get(rec, lin.get("record_id", m["record_id"])))}
                    ex = emit.get("explode")
                    if ex and "array" in ex:
                        values = [x for x in (get(rec, ex["array"]) or []) if isinstance(x, dict)]
                    elif ex:
                        values = [x for x in (get(rec, ex["from"]) or "").split(ex["separator"]) if x.strip()]
                    else:
                        values = [None]
                    for var in values:
                        row = {c: None for c in cols}
                        row.update({k: v for k, v in lineage.items() if k in row})
                        for col, expr in emit["columns"].items():
                            row[col] = evaluate(expr, rec, var, ctx)
                        produced[ent].append(row)
        made = {k: len(v) - before.get(k, 0) for k, v in produced.items() if len(v) - before.get(k, 0)}
        print(f"{mp.relative_to(ROOT)}: {len(recs)} records from {path.name} -> {made}")
    total_err = 0
    print()
    for ent, rows in produced.items():
        with (out / f"{ent}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=schemas[ent]["x-column-order"], lineterminator="\n")
            w.writeheader()
            w.writerows([{k: ("true" if v is True else "false" if v is False else v) for k, v in r.items()} for r in rows])
        errs = validate(rows, schemas[ent])
        total_err += sum(errs.values())
        print(f"{ent:18} rows={len(rows):5}  " + ("valid" if not errs else f"{sum(errs.values())} violations"))
        for e, n in errs.most_common(8):
            print(f"    {n:4}x {e}")
    if issues:
        print("\ntransform issues:")
        for e, n in issues.most_common(12):
            print(f"    {n:4}x {e}")
    print(f"\n{total_err} schema violations; output in {out}")


if __name__ == "__main__":
    main()
