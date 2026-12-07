"""Build a fully self-contained Glue notebook: harmonized -> curated DOMAIN layer (customer / commerce / engagement +
identity resolution). Engine functions are copied verbatim from the repo scripts; mappings and schemas become cells.

    python build_curated_notebook.py <repo_root> <out.ipynb>
"""
import ast, json, pprint, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
MAPDIR = ROOT / "data_model" / "mappings" / "cpg_demo" / "curated"
LIMIT = 60000   # Glue interactive sessions reject a cell over 68,000 characters


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


def lit(obj):
    return pprint.pformat(obj, width=118, sort_dicts=False)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def extract(script, names):
    """Source of top-level functions / assignments from a repo script, verbatim and in file order."""
    src = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    out, found = [], set()
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            defined = {node.name}
        elif isinstance(node, ast.Assign):
            t = node.targets[0]
            defined = {t.id} if isinstance(t, ast.Name) else {e.id for e in getattr(t, "elts", []) if isinstance(e, ast.Name)}
        else:
            continue
        if defined & set(names):
            out.append(ast.get_source_segment(src, node))
            found |= defined
    assert set(names) <= found, (script, set(names) - found)
    return "\n\n\n".join(out)


def trim_schema(s, domain):
    keep = ("type", "enum", "pattern", "description")
    return {"domain": domain, "primary_key": s["x-primary-key"], "column_order": s["x-column-order"],
            "required": s["required"], "resolution_columns": s.get("x-resolution-columns", []), "published": s.get("x-published", True),
            "properties": {c: {k: v for k, v in p.items() if k in keep} for c, p in s["properties"].items()}}


# ---------------------------------------------------------------- mappings (in the engine's order) + schemas
mapping_cells, schemas, value_maps_rel = [], {}, None
IDMAPDIR = MAPDIR.parent / "identity"                              # identity stage mappings run first
for mp in sorted(IDMAPDIR.rglob("*.mapping.json")) + sorted(MAPDIR.rglob("*.mapping.json")):
    m = load(mp.relative_to(ROOT))
    value_maps_rel = m["value_maps"]
    hs = load(m["source_schema"])                                  # harmonized source table
    source_table = Path(hs["x-file"]).stem
    targets = []
    for t in m["targets"]:
        dom = t.get("canonical_domain", m.get("canonical_domain", "harmonized"))
        ent = t["entity"]
        if ent not in schemas:                                     # first mapping that feeds an entity sets its schema
            sp = t["schema"] if "schema" in t else f"data_model/data_schema/curated/{dom}/{ent}.schema.json"
            schemas[ent] = trim_schema(load(sp), dom)
        targets.append({"entity": ent, "emit": t["emit"]})
    raw_file = load(hs["x-source-contract"])["x-file-pattern"].split("<")[0].rstrip("_")   # harmonized files keep the raw file's name
    entry = {"source_table": source_table, "source_file": raw_file,
             "source_types": {c: p.get("x-harmonized-type") for c, p in hs["properties"].items()},
             "client": m["client"], "source_system": m["source_system"], "source_object": m["source_object"],
             "record_id": m["record_id"], "defaults": m.get("defaults", {}), "targets": targets}
    name = mp.relative_to(MAPDIR.parent).as_posix().replace(".mapping.json", "")   # identity/... or curated/...
    head = (f"# ---------------------------------------------------------------- mapping: {name}\n"
            f"# harmonized {source_table} ({m['source_system']} {m['source_object']}) -> "
            f"{', '.join(t['entity'] for t in targets)}\n"
            f"# targets[].emit[]: one block of rules per kind of output row. 'when' = which rows, 'explode' = one row per\n"
            f"#   list item, 'distinct_on' = one row per key; columns: 'from' / 'template' / 'coalesce' / 'const' / 'var'\n")
    mapping_cells.append(code(head + f'MAPPINGS["{name}"] = ' + lit(entry) + "\n"))
CUSTOMER_RESOLUTION = {e: s["customer_resolution"] for d in ("customer", "engagement", "commerce")
                       for e, s in load(f"data_model/domain_model/{d}/entities.json")["entities"].items() if "customer_resolution" in s}
for ent in ("customer_identity_map", "customer_registry"):         # written by identity resolution
    schemas[ent] = trim_schema(load(f"data_model/data_schema/curated/customer/{ent}.schema.json"), "customer")

schema_cells = []
for ent in sorted(schemas, key=lambda e: (schemas[e]["domain"], e)):
    head = (f"# ---------------------------------------------------------------- schema: {schemas[ent]['domain']}.{ent}\n"
            f"# Every output row is validated against this (failures go to _quarantine with a reason)\n")
    schema_cells.append(code(head + f'SCHEMAS["{ent}"] = ' + lit(schemas[ent]) + "\n"))

value_maps = load(value_maps_rel)["maps"]

# ---------------------------------------------------------------- engine, copied from the repo scripts
ENGINE = ("# ---------------------------------------------------------------- engine\n"
          "# Copied verbatim from scripts/mapping_engine.py, scripts/harmonize.py, scripts/build_identity.py and scripts/build_curated_domain.py\n"
          "import csv, io, json, re, uuid\n"
          "from collections import Counter, defaultdict\n"
          "from datetime import datetime, timezone\n\n"
          + extract("mapping_engine.py", ["DT_IN", "PLACEHOLDER", "issues", "get", "parse_dt", "CALLING_CODES", "transform", "scalar_text",
                                          "evaluate", "holds", "chosen", "CAST", "type_ok", "row_errors", "keep_state_changes", "csv_value"])
          + "\n\n\n" + extract("harmonize.py", ["sort_key"])
          + "\n\n\n" + extract("build_identity.py", ["NAMESPACE", "HOP", "FLOOR", "customer_id", "resolve"])
          + "\n\n\n" + extract("build_curated_domain.py", ["stamp", "IDENTITY_LEVELS", "identity_levels"])
          + "\n\n\n# customer_resolution rules of each curated entity (data_model/domain_model/*/entities.json)\n"
          + "CUSTOMER_RESOLUTION = " + lit(CUSTOMER_RESOLUTION) + "\n\n\ndef entity_rules():\n    return CUSTOMER_RESOLUTION\n"
          + "\n\nprint('engine ready')\n")

ENGINE_NB = r'''
# ---------------------------------------------------------------- notebook glue: in-memory read / map / validate / write
def read_harmonized(data, types):
    """Harmonized CSV bytes -> typed records (empty = null), like mapping_engine.load_harmonized."""
    recs = [{k: (None if v == "" else CAST.get(types.get(k), str)(v)) for k, v in r.items()}
            for r in csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))]
    return recs, (recs[0].get("as_of_date") if recs else None)


def apply_mapping(m, recs, as_of, produced):
    """One mapping: harmonized records -> rows for each target entity (same logic as mapping_engine.run)."""
    ctx = {"maps": VALUE_MAPS, "defaults": m["defaults"]}
    made = Counter()
    for target in m["targets"]:
        ent = target["entity"]
        cols = SCHEMAS[ent]["column_order"]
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
            made[ent] += len(produced[ent]) - start
    return dict(made)


def split_valid(rows, schema):
    """Sort by primary key; rows breaking the schema or repeating a key go to quarantine (like harmonize.py)."""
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

print("notebook helpers ready")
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

HARM_ROOT    = f"{PREFIX}/harmonized/"
CURATED_ROOT = f"{PREFIX}/curated/"
MAPPINGS, SCHEMAS = {}, {}        # filled by the cells below
"""

RUN = r'''
# ---------------------------------------------------------------- harmonized -> curated domain (S3 -> memory -> S3)
import boto3
s3 = boto3.client("s3")
DATED = re.compile(r"_(\d{6}|\d{8})_\d+$")          # <table>_<yymmdd|yyyymmdd>_<n>


def list_keys(prefix):
    keys = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        keys += [o["Key"] for o in page.get("Contents", []) if not o["Key"].endswith("/")]
    return keys


def harmonized_file(table):
    """The harmonized file of a table for LOAD_DATE (anywhere under HARM_ROOT, ignoring _quarantine / _reports)."""
    d8 = LOAD_DATE.replace("-", "")
    hits = []
    for k in list_keys(HARM_ROOT):
        if "/_" in k[len(HARM_ROOT) - 1:]:
            continue
        stem = k.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        m = DATED.search(stem)
        if m and DATED.sub("", stem) == table and m.group(1) in (d8, d8[2:]):
            hits.append(k)
    return sorted(hits)[-1] if hits else None


def curated_key(ent):
    """Curated table file: one per entity, no date in the name (each run replaces it). Stage working data
    (identity_link) goes to _identity/."""
    if not SCHEMAS[ent].get("published", True):
        return f"{CURATED_ROOT}_identity/{ent}.csv"
    return f"{CURATED_ROOT}{SCHEMAS[ent]['domain']}/{ent}.csv"


# 1. apply every mapping to its harmonized table
produced, report = defaultdict(list), Counter()
issues.clear()
for name, m in MAPPINGS.items():
    key = harmonized_file(m["source_file"])
    if not key:
        raise SystemExit(f"no harmonized {m['source_table']} dated {LOAD_DATE} under s3://{BUCKET}/{HARM_ROOT}")
    recs, as_of = read_harmonized(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read(), m["source_types"])
    made = apply_mapping(m, recs, as_of, produced)
    print(f"  {name:28} {len(recs):5} records from {key.rsplit('/', 1)[-1]} -> {made}")

# 2. identity resolution: one customer_id per person across Contact, User, orders and web ids
#    "cpg_demo" is only the fixed seed inside customer_id (uuid5); changing it would change every customer_id
imap, registry, result = resolve("cpg_demo", produced["identity_link"], produced["individual"])
for r in produced["identity_link"]:
    cid, _, is_anchor, rule, conf, _ = result[(r["id_namespace"], r["id_value"])]
    r.update({"customer_id": cid, "is_anchor": is_anchor, "match_rule": rule, "match_confidence": conf})
produced["customer_identity_map"], produced["customer_registry"] = imap, registry

# 2b. stamp customer_id and identity_match_rule on every customer-level curated table
resolved = {(r["id_namespace"], r["id_value"]): (r["customer_id"], r["match_rule"]) for r in imap if r["customer_id"]}
stamped = stamp(produced, SCHEMAS, resolved)
print("customer_id stamped: " + ", ".join(f"{e} {n}/{t}" for e, (n, t) in sorted(stamped.items())))

# 2c. web visits and events: how strongly each one is tied to its customer (identity_level)
levels = identity_levels(produced, imap, registry)
print("identity level: " + ", ".join(f"{e} {lvl} {n}" for (e, lvl), n in levels.items()))

# 3. validate and write each entity
d8 = LOAD_DATE.replace("-", "")
summary, written = {}, {}
print()
for ent in sorted(produced, key=lambda e: (SCHEMAS[e]["domain"], e)):
    schema = SCHEMAS[ent]
    good, bad = split_valid(produced[ent], schema)
    key = curated_key(ent)
    s3.put_object(Bucket=BUCKET, Key=key, Body=to_csv(good, schema["column_order"]))
    written[ent] = key
    if bad:
        qkey = f"{CURATED_ROOT}_quarantine/{ent}.csv"
        s3.put_object(Bucket=BUCKET, Key=qkey, Body=to_csv(bad, schema["column_order"], with_reason=True))
    summary[ent] = {"rows": len(good), "quarantined": len(bad), "file": key,
                    "by_source": dict(sorted(Counter(f"{r.get('source_system')}:{r.get('source_object')}"
                                                     for r, _ in good).items()))}
    print(f"  {schema['domain']:10} {ent:22} rows={len(good):5} quarantined={len(bad):3}  s3://{BUCKET}/{key}")

status = Counter(r["resolution_status"] for r in imap)
print(f"\nidentity: {len(imap)} identifiers -> {dict(status)}; customers: "
      f"{sum(r['customer_type'] == 'known' for r in registry)} known, "
      f"{sum(r['customer_type'] == 'anonymous' for r in registry)} anonymous")

report.update(issues)
report_key = f"{CURATED_ROOT}_reports/curated_domain_run_report_{d8}.json"
s3.put_object(Bucket=BUCKET, Key=report_key, Body=json.dumps(
    {"load_date": LOAD_DATE, "stage": "curated_domain", "tables": summary,
     "identity_status": dict(status), "load_notes": dict(report)}, indent=2).encode())
print(f"report s3://{BUCKET}/{report_key}")
unmapped = {k: v for k, v in report.items() if k.startswith("value not in map")}
if unmapped:                     # a raw value no value map knows: never guessed, the run stops (add it to value_maps)
    raise SystemExit(f"raw values not in their value map: {unmapped}")
'''

CHECK = """
# ---------------------------------------------------------------- check
for k in list_keys(CURATED_ROOT):
    print(k)

df = spark.read.option("header", True).csv(f"s3://{BUCKET}/" + written["customer_registry"])
print(df.count(), "customers")
df.groupBy("customer_type").count().show()
"""

nb = {
    "nbformat": 4, "nbformat_minor": 5,
    "metadata": {"kernelspec": {"name": "glue_pyspark", "display_name": "Glue PySpark", "language": "python"},
                 "language_info": {"name": "Python_Glue_Session", "pygments_lexer": "python3",
                                   "file_extension": ".py", "mimetype": "text/x-python"}},
    "cells": [
        md("""
# CDF: harmonized -> curated (domain layer)

Reads the harmonized tables under `s3://<BUCKET>/<PREFIX>/harmonized/` for one `LOAD_DATE`, maps them into the
customer, commerce and engagement domain model, resolves identity (one `customer_id` per person across Contact, User,
orders and web ids), validates every row and writes one file per entity to
`s3://<BUCKET>/<PREFIX>/curated/<domain>/<entity>.csv` (replaced on each run). Failing rows go to `curated/_quarantine/`.

Everything is in this notebook: value lists, mappings, schemas and the engine. No local files. Run the cells in order.
Run the raw -> harmonized notebook first.
"""),
        md("**1. Session**"), code(SESSION),
        md("**2. Settings**"), code(SETTINGS),
        md("**3. Shared value lists**"),
        code("# ---------------------------------------------------------------- value lists (value_maps.json)\n"
             "VALUE_MAPS = " + lit(value_maps) + "\n"),
        md("**4. Mappings** - one cell per harmonized source table: how its rows become domain entities"),
        *mapping_cells,
        md("**5. Schemas** - one cell per curated entity: column order, primary key, types and allowed values"),
        *schema_cells,
        md("**6. Engine** - mapping engine, validation and identity resolution (copied from the repo scripts)"),
        code(ENGINE), code(ENGINE_NB),
        md("**7. Run harmonized -> curated**"), code(RUN),
        md("**8. Check the output**"), code(CHECK),
    ],
}
for c in nb["cells"]:
    n = len("".join(c["source"]))
    assert n <= LIMIT, f"cell too large for Glue ({n} chars): {c['source'][0][:60]}"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
sizes = sorted((len("".join(c["source"])), "".join(c["source"]).splitlines()[0][:70]) for c in nb["cells"] if c["cell_type"] == "code")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB; {len(mapping_cells)} mapping + {len(schema_cells)} schema cells; "
      f"largest cell {sizes[-1][0]} chars)")
