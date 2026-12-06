"""Mapping engine: applies source -> canonical mapping files to raw files (shared by apply_mapping.py and harmonize.py).

Everything is driven by configuration: the raw source contract (file pattern, repairs), the mapping file and the
client value maps. Nothing here knows about any particular source. Mapping language: data_model/mappings/README.md.
"""
import csv, json, re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DT_IN = ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%d %H:%M:%S.%f UTC", "%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d", "%b %Y"]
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
        lk = re.fullmatch(r"(\w+)\[(\w+)=([\w-]+)\]", part)  # arr[name=analytics]: element of an object array
        if lk:
            arr = v.get(lk.group(1)) if isinstance(v, dict) else None
            v = next((x for x in (arr or []) if isinstance(x, dict) and str(x.get(lk.group(2))) == lk.group(3)), None)
            continue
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


CALLING_CODES = {"US": "1", "CA": "1", "GB": "44", "IE": "353", "FR": "33", "DE": "49", "ES": "34", "IT": "39", "MX": "52", "AU": "61"}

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
        if s in m:
            return m[s]
        issues[f"value not in map {t['map']}: {s!r}"] += 1     # never replaced by a guess: empty, and reported (PL20)
        return None
    if name == "to_bool":
        return {"true": True, "false": False}.get(s.strip().lower())
    if name in ("to_date", "to_datetime_utc"):
        d = parse_dt(s.strip())
        if d is None:
            issues["unparseable date"] += 1
            return None
        return d.strftime("%Y-%m-%d") if name == "to_date" else d.strftime("%Y-%m-%dT%H:%M:%SZ")
    if name == "to_number":
        try:
            return float(s)
        except ValueError:
            issues["not a number"] += 1
            return None
    if name == "to_int":
        try:
            return int(float(s))
        except ValueError:
            return None
    if name == "e164":
        d = re.sub(r"\D", "", s)
        if s.strip().startswith("+") and 8 <= len(d) <= 15:              # already international
            return "+" + d
        cf = ctx["defaults"].get("e164_country_from")                       # the row's own country, never an assumed one
        country = get(ctx.get("_rec"), cf) if cf else None
        country = ctx["maps"].get("country_name_to_iso2", {}).get(str(country).strip(), country) if country else None
        code = CALLING_CODES.get(str(country).strip().upper()) if country else None
        if code is None:
            issues["phone without a known country: not converted to E.164"] += 1
            return None
        if code == "1" and len(d) == 11 and d.startswith("1"):
            d = d[1:]
        elif code != "1" and d.startswith("0"):                              # national trunk prefix
            d = d[1:]
        if code == "1" and len(d) != 10 or not 8 <= len(code + d) <= 15:
            issues["phone not convertible to E.164"] += 1
            return None
        return "+" + code + d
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
    ctx["_rec"] = rec                     # the current record, for transforms that read another field of it (e164 country)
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
    if "all" in cond:
        return all(holds(c, rec) for c in cond["all"])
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


def as_of_date(contract, path):
    """Extract date from the file name using the contract's file pattern (<yymmdd> or <yyyymmdd>)."""
    rx = re.escape(contract["x-file-pattern"]).replace(re.escape("<yymmdd>"), r"(?P<d6>\d{6})")
    rx = rx.replace(re.escape("<yyyymmdd>"), r"(?P<d8>\d{8})").replace(re.escape("<n>"), r"\d+")
    m = re.fullmatch(rx, path.name)
    if not m:
        return None
    d = m.groupdict().get("d8") or "20" + m.groupdict()["d6"]
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


CAST = {"boolean": lambda v: {"true": True, "false": False}.get(v), "integer": int, "number": float}


def load_harmonized(schema):
    """Read a harmonized table, turning CSV text back into typed values (empty = null)."""
    path = ROOT / schema["x-file"]
    types = {k: p.get("x-harmonized-type") for k, p in schema["properties"].items()}
    with path.open(encoding="utf-8", newline="") as f:
        recs = [{k: (None if v == "" else CAST.get(types.get(k), str)(v)) for k, v in r.items()} for r in csv.DictReader(f)]
    return path, recs, (recs[0].get("as_of_date") if recs else None)


def load_records(m, report):
    """Read the source of a mapping: a harmonized table, or the newest raw file (with the contract's repairs)."""
    if "source_schema" in m:
        return load_harmonized(json.loads((ROOT / m["source_schema"]).read_text(encoding="utf-8")))
    contract = json.loads((ROOT / m["source_contract"]).read_text(encoding="utf-8"))
    stem = contract["x-file-pattern"].split("<")[0]       # any folder under data/raw (as the Glue notebook reads S3)
    found = sorted((p for p in (ROOT / "data" / "raw").rglob(stem + "[0-9]*") if as_of_date(contract, p)), key=lambda p: p.name)
    if not found:
        raise SystemExit(f"no raw file {contract['x-file-pattern']} under data/raw")
    path = found[-1]
    repairs = {r["type"]: r for r in contract.get("x-repairs", [])}
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        header, recs = rows[0], []
        for r in rows[1:]:
            if len(r) == len(header) - 1 and "realign_short_rows" in repairs:
                at = header.index(repairs["realign_short_rows"]["missing_field"])
                r = r[:at] + [""] + r[at:]
                report[f"{path.name}: rows realigned (repair realign_short_rows)"] += 1
            elif len(r) != len(header):
                report[f"{path.name}: rows with wrong field count read as-is (no repair declared)"] += 1
            recs.append(dict(zip(header, r)))
    elif path.suffix == ".ndjson":
        recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        recs = json.loads(path.read_text(encoding="utf-8"))
    return path, recs, as_of_date(contract, path)


def type_ok(v, t):
    return {"string": isinstance(v, str), "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool), "boolean": isinstance(v, bool)}[t]


def row_errors(r, schema):
    """Reasons a canonical row breaks its schema (empty list = valid). Resolution-owned columns may be null."""
    props, req = schema["properties"], set(schema["required"]) - set(schema.get("x-resolution-columns", []))
    out = [f"{c}: required but null" for c in sorted(req) if r.get(c) is None]
    for col, v in r.items():
        if v is None:
            continue
        p = props[col]
        t = p["type"] if isinstance(p["type"], str) else p["type"][0]
        if not type_ok(v, t):
            out.append(f"{col}: expected {t}, got {type(v).__name__} {str(v)[:25]!r}")
        elif "enum" in p and v not in p["enum"]:
            out.append(f"{col}: {v!r} not in enum")
        elif "pattern" in p and isinstance(v, str) and not re.match(p["pattern"], v):
            out.append(f"{col}: {v[:30]!r} fails pattern")
    return out


def validate(rows, schema):
    errs = Counter(e for r in rows for e in row_errors(r, schema))
    keys = Counter(tuple(r.get(k) for k in schema["x-primary-key"]) for r in rows)
    dup = sum(n - 1 for n in keys.values() if n > 1)
    if dup:
        errs[f"primary key {schema['x-primary-key']}: {dup} duplicate rows"] += 1
    return errs


def run(client, stage):
    """Apply every mapping of one stage of a client (stage = 'harmonized': raw -> harmonized; 'curated':
    harmonized -> curated domain). Returns (rows by entity, schemas by entity, domain by entity, log lines, report)."""
    produced, schemas, domains, log, report = defaultdict(list), {}, {}, [], Counter()
    for mp in sorted((ROOT / "data_model" / "mappings" / client / stage).rglob("*.mapping.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        ctx = {"maps": json.loads((ROOT / m["value_maps"]).read_text())["maps"], "defaults": m.get("defaults", {})}
        path, recs, as_of = load_records(m, report)
        before = {k: len(v) for k, v in produced.items()}
        for target in m["targets"]:
            ent = target["entity"]
            dom = target.get("canonical_domain", m.get("canonical_domain", "harmonized"))
            if ent not in schemas:
                sp = ROOT / target["schema"] if "schema" in target else ROOT / "data_model/data_schema/curated" / dom / f"{ent}.schema.json"
                schemas[ent] = json.loads(sp.read_text())
                domains[ent] = dom
            cols = schemas[ent]["x-column-order"]
            for emit in target["emit"]:
                allowed = chosen(emit, recs, ctx)
                lin = emit.get("lineage", {})
                start = len(produced[ent])
                for i, rec in enumerate(recs):
                    if allowed is not None and i not in allowed:
                        continue
                    if not holds(emit.get("when"), rec):
                        continue
                    lineage = {"source_system": m["source_system"],
                               "source_object": lin.get("source_object", m["source_object"]),
                               "source_record_id": scalar_text(get(rec, lin.get("record_id", m["record_id"]))),
                               "as_of_date": rec.get("as_of_date") or as_of}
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
                if emit.get("keep_state_changes"):
                    produced[ent][start:] = keep_state_changes(produced[ent][start:], emit["keep_state_changes"])
        made = {k: len(v) - before.get(k, 0) for k, v in produced.items() if len(v) - before.get(k, 0)}
        log.append(f"{mp.relative_to(ROOT)}: {len(recs)} records from {path.name} (as of {as_of}) -> {made}")
    report.update(issues)
    return produced, schemas, domains, log, report


def keep_state_changes(rows, spec):
    """Collapse repeated observations of the same state: per key, ordered by spec['order_by'], keep only the rows where
    the state changes (the first observation of each state) and record the last observation in spec['last_seen'].
    spec = {"key": [...], "order_by": col, "state": [...], "last_seen": col}. Used for web consent: the same purposes are
    re-sent on every visit, but only a change of state is a fact worth a row."""
    if not spec:
        return rows
    k = lambda r: tuple("" if r.get(c) is None else str(r.get(c)) for c in spec["key"])
    o = lambda r: "" if r.get(spec["order_by"]) is None else str(r.get(spec["order_by"]))
    kept, last = [], {}
    for r in sorted(rows, key=lambda r: (k(r), o(r), str(r.get("source_record_id") or ""))):
        state = tuple(r.get(c) for c in spec["state"])
        cur = last.get(k(r))
        if cur is None or cur[0] != state:
            r[spec["last_seen"]] = r.get(spec["order_by"])
            kept.append(r)
            last[k(r)] = (state, r)
        else:
            cur[1][spec["last_seen"]] = r.get(spec["order_by"])
    return kept


def csv_value(v):
    return "true" if v is True else "false" if v is False else v
