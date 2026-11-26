"""Build a fully self-contained Glue notebook (raw -> harmonized): engine, mappings, schemas and value lists as
notebook cells; raw read from S3 into memory, harmonized CSVs written straight to S3 (no local files, no subprocess).

    python build_harmonize_notebook.py <repo_root> <out.ipynb>
"""
import json, pprint, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
MAPDIR = ROOT / "data_model" / "mappings" / "cpg_demo" / "harmonized"


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


def lit(obj):
    return pprint.pformat(obj, width=118, sort_dicts=False)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- table cells (one per raw source object)
table_cells, value_maps_rel = [], None
for mp in sorted(MAPDIR.rglob("*.mapping.json")):
    m = load(mp.relative_to(ROOT))
    value_maps_rel = m["value_maps"]
    contract = load(m["source_contract"])
    assert len(m["targets"]) == 1, mp
    tgt = m["targets"][0]
    schema = load(tgt["schema"])
    entity = tgt["entity"]
    keep_prop = ("type", "enum", "pattern", "description")
    table = {
        "raw_file_pattern": contract["x-file-pattern"],
        "raw_repairs": contract.get("x-repairs", []),
        "mapping": {
            "client": m["client"], "source_system": m["source_system"], "source_object": m["source_object"],
            "record_id": m["record_id"], "defaults": m.get("defaults", {}),
            "emit": tgt["emit"],
        },
        "schema": {
            "primary_key": schema["x-primary-key"],
            "column_order": schema["x-column-order"],
            "required": schema["required"],
            "resolution_columns": schema.get("x-resolution-columns", []),
            "properties": {c: {k: v for k, v in p.items() if k in keep_prop} for c, p in schema["properties"].items()},
        },
    }
    head = (f"# ---------------------------------------------------------------- table: {entity}\n"
            f"# Source: {m['source_system']} {m['source_object']}, raw file {contract['x-file-pattern']}\n"
            f"# mapping.emit[].columns: harmonized column -> rule ('from' = raw field, 'transform' = cleaning steps,\n"
            f"#   'map' = look-up in VALUE_MAPS, 'template' / 'coalesce' / 'const' = derived values)\n"
            f"# schema: what every output row is validated against (failures go to _quarantine with a reason)\n")
    table_cells.append(code(head + f'TABLES["{entity}"] = ' + lit(table) + "\n"))

value_maps = load(value_maps_rel)["maps"]

# ---------------------------------------------------------------- engine (scripts/mapping_engine.py + harmonize.py, in memory)
ENGINE = r'''
# ---------------------------------------------------------------- mapping engine (from scripts/mapping_engine.py)
import csv, io, json, re
from collections import Counter
from datetime import datetime, timezone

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
        issues[f"value not in map {t['map']}: {s!r}"] += 1     # never replaced by a guess: empty, and reported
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
    """Indices of records an emit with distinct_on may use: one per distinct key (first, or first with prefer_not_null)."""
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


def pattern_regex(file_pattern):
    """'contact_<yymmdd>_<n>.csv' -> regex with the date captured."""
    rx = re.escape(file_pattern).replace(re.escape("<yymmdd>"), r"(?P<d6>\d{6})")
    return re.compile(rx.replace(re.escape("<yyyymmdd>"), r"(?P<d8>\d{8})").replace(re.escape("<n>"), r"\d+"))


def file_date(file_pattern, name):
    """Extract date (YYYY-MM-DD) from a raw file name using its pattern; None if the name does not match."""
    m = pattern_regex(file_pattern).fullmatch(name)
    if not m:
        return None
    d = m.groupdict().get("d8") or "20" + m.groupdict()["d6"]
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def parse_raw(name, data, repairs, report):
    """Raw bytes -> list of records (CSV with declared repairs, NDJSON, or a JSON array)."""
    repairs = {r["type"]: r for r in repairs}
    if name.endswith(".csv"):
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
        header, recs = rows[0], []
        for r in rows[1:]:
            if len(r) == len(header) - 1 and "realign_short_rows" in repairs:
                at = header.index(repairs["realign_short_rows"]["missing_field"])
                r = r[:at] + [""] + r[at:]
                report[f"{name}: rows realigned (repair realign_short_rows)"] += 1
            elif len(r) != len(header):
                report[f"{name}: rows with wrong field count read as-is (no repair declared)"] += 1
            recs.append(dict(zip(header, r)))
        return recs
    text = data.decode("utf-8")
    if name.endswith(".ndjson"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def type_ok(v, t):
    return {"string": isinstance(v, str), "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool), "boolean": isinstance(v, bool)}[t]


def row_errors(r, schema):
    """Reasons a row breaks its schema (empty list = valid)."""
    props, req = schema["properties"], set(schema["required"]) - set(schema["resolution_columns"])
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


def apply_mapping(table, recs, as_of):
    """Raw records -> harmonized rows (one emit pass per rule block)."""
    m, cols = table["mapping"], table["schema"]["column_order"]
    ctx = {"maps": VALUE_MAPS, "defaults": m["defaults"]}
    rows = []
    for emit in m["emit"]:
        allowed = chosen(emit, recs, ctx)
        lin = emit.get("lineage", {})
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
                rows.append(row)
    return rows


# ---------------------------------------------------------------- validate + write (from scripts/harmonize.py)
def csv_value(v):
    return "true" if v is True else "false" if v is False else v


def sort_key(row, pk):
    return tuple("" if row.get(k) is None else str(row.get(k)) for k in pk)


SPARSE = 0.05


def fill_profile(rows, cols):
    """Share of rows with a value per column, and the columns filled in fewer than SPARSE of the rows."""
    n = len(rows) or 1
    fill = {c: round(sum(r.get(c) not in (None, "") for r, _ in rows) / n, 3) for c in cols}
    return fill, [c for c in cols if fill[c] < SPARSE]


def split_valid(rows, schema):
    """Sort by primary key; rows breaking the schema or repeating a key go to quarantine with reasons."""
    pk = schema["primary_key"]
    good, bad, seen = [], [], set()
    for r in sorted(rows, key=lambda r: sort_key(r, pk)):
        reasons = row_errors(r, schema)
        key = sort_key(r, pk)
        if key in seen:
            reasons.append(f"duplicate primary key {pk}")
        seen.add(key)
        (bad if reasons else good).append((r, reasons))
    return good, bad


def to_csv(rows, cols, with_reason=False):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols + (["_reason"] if with_reason else []), lineterminator="\n")
    w.writeheader()
    for r, why in rows:
        out = {k: csv_value(v) for k, v in r.items()}
        if with_reason:
            out["_reason"] = "; ".join(why)
        w.writerow(out)
    return buf.getvalue().encode("utf-8")

print("engine ready")
'''

SESSION = """
%idle_timeout 30
%glue_version 5.0
%worker_type G.1X
%number_of_workers 2
"""

SETTINGS = """
# ---------------------------------------------------------------- settings
BUCKET    = "cpg-cdf"
PREFIX    = "test"
LOAD_DATE = "2026-11-24"

RAW_ROOT  = f"{PREFIX}/raw/"
HARM_ROOT = f"{PREFIX}/harmonized/"
TABLES = {}          # filled by the table cells below
"""

RUN = r'''
# ---------------------------------------------------------------- raw -> harmonized (in memory: S3 -> rows -> S3)
import boto3
s3 = boto3.client("s3")


def list_keys(prefix):
    keys = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        keys += [o["Key"] for o in page.get("Contents", []) if not o["Key"].endswith("/")]
    return keys


def harmonized_key(raw_key):
    """Same path as the raw file, with raw/ -> harmonized/ and the extension -> .csv."""
    return HARM_ROOT + raw_key[len(RAW_ROOT):].rsplit(".", 1)[0] + ".csv"


raw_keys = list_keys(RAW_ROOT)
d8 = LOAD_DATE.replace("-", "")
report, summary, written = Counter(), {}, {}
issues.clear()

for entity, table in TABLES.items():
    matches = sorted(k for k in raw_keys if file_date(table["raw_file_pattern"], k.rsplit("/", 1)[-1]) == LOAD_DATE)
    if not matches:
        print(f"  WARNING {entity:22} no raw file {table['raw_file_pattern']} dated {LOAD_DATE}: skipped")
        continue
    raw_key = matches[-1]                                      # newest extract number for the date
    name = raw_key.rsplit("/", 1)[-1]
    recs = parse_raw(name, s3.get_object(Bucket=BUCKET, Key=raw_key)["Body"].read(), table["raw_repairs"], report)
    rows = apply_mapping(table, recs, LOAD_DATE)
    good, bad = split_valid(rows, table["schema"])
    cols = table["schema"]["column_order"]

    key = harmonized_key(raw_key)
    s3.put_object(Bucket=BUCKET, Key=key, Body=to_csv(good, cols))
    written[entity] = key
    if bad:
        qkey = f"{HARM_ROOT}_quarantine/{entity}_{d8}.csv"
        s3.put_object(Bucket=BUCKET, Key=qkey, Body=to_csv(bad, cols, with_reason=True))
    fill, sparse = fill_profile(good, cols)
    summary[entity] = {"raw_file": raw_key, "harmonized_file": key, "records": len(recs), "rows": len(good),
                       "quarantined": len(bad), "sparse_columns": sparse, "fill_rate": fill}
    print(f"  {entity:22} {len(recs):5} records -> rows={len(good):5} quarantined={len(bad):3}  s3://{BUCKET}/{key}")
    if sparse:
        print(f"    sparse (<{SPARSE:.0%} filled): {', '.join(sparse)}")

for k in raw_keys:
    if not any(file_date(t["raw_file_pattern"], k.rsplit("/", 1)[-1]) for t in TABLES.values()):
        print(f"  skip    {k}  (no mapping in this notebook)")

report.update(issues)
report_key = f"{HARM_ROOT}_reports/harmonize_run_report_{d8}.json"
s3.put_object(Bucket=BUCKET, Key=report_key, Body=json.dumps(
    {"load_date": LOAD_DATE, "stage": "harmonized", "tables": summary, "load_notes": dict(report)}, indent=2).encode())
print(f"\n{sum(s['rows'] for s in summary.values())} rows written, "
      f"{sum(s['quarantined'] for s in summary.values())} quarantined; report s3://{BUCKET}/{report_key}")
if report:
    print("load notes:", dict(report))
unmapped = {k: v for k, v in report.items() if k.startswith("value not in map")}
if unmapped:                     # a raw value no value map knows: never guessed, the run stops (add it to value_maps)
    raise SystemExit(f"raw values not in their value map: {unmapped}")
'''

CHECK = """
# ---------------------------------------------------------------- check
for k in list_keys(HARM_ROOT):
    print(k)

df = spark.read.option("header", True).csv(f"s3://{BUCKET}/" + written["contact"])
print(df.count(), "contact rows")
df.show(5, truncate=False)
"""

nb = {
    "nbformat": 4, "nbformat_minor": 5,
    "metadata": {"kernelspec": {"name": "glue_pyspark", "display_name": "Glue PySpark", "language": "python"},
                 "language_info": {"name": "Python_Glue_Session", "pygments_lexer": "python3",
                                   "file_extension": ".py", "mimetype": "text/x-python"}},
    "cells": [
        md("""
# CDF: raw -> harmonized

Reads the raw extracts under `s3://<BUCKET>/<PREFIX>/raw/` for one `LOAD_DATE`, applies each table's mapping rules,
validates every row against the table's schema, and writes each harmonized table to the raw file's path with `raw/`
replaced by `harmonized/` (as `.csv`). Rows that fail go to `harmonized/_quarantine/` with the reason.

Everything is in this notebook: the engine, the value lists, and one cell per table with its mapping and schema.
Nothing is read from or written to local files. Run the cells in order.
"""),
        md("**1. Session** (small and cheap)"), code(SESSION),
        md("**2. Settings**"), code(SETTINGS),
        md("**3. Shared value lists** - standard values the mappings look up (`{\"map\": \"<name>\"}`)"),
        code("# ---------------------------------------------------------------- value lists (value_maps.json)\n"
             "VALUE_MAPS = " + lit(value_maps) + "\n"),
        md("**4. Tables** - one cell per raw source object: raw file pattern, mapping rules, harmonized schema"),
        *table_cells,
        md("**5. Engine** - applies the mappings (same logic as `scripts/mapping_engine.py` and `scripts/harmonize.py`)"),
        code(ENGINE),
        md("**6. Run raw -> harmonized**"), code(RUN),
        md("**7. Check the output**"), code(CHECK),
    ],
}
LIMIT = 60000   # Glue interactive sessions reject a cell over 68,000 characters
for c in nb["cells"]:
    n = len("".join(c["source"]))
    assert n <= LIMIT, f"cell too large for Glue ({n} chars): {c['source'][0][:60]}"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB; {len(table_cells)} table cells)")
