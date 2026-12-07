"""Build a fully self-contained Glue notebook: curated (domain + signals) -> GOLDEN.
The logic is scripts/build_golden.py verbatim, split into one cell per section; only file reads / writes are replaced
by S3 reads / writes, and the golden model files and schemas are embedded.

    python build_golden_notebook.py <repo_root> <out.ipynb>
"""
import ast, csv, io, json, pprint, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
LIMIT = 60000   # Glue interactive sessions reject a cell over 68,000 characters
SEP = "# ---------------------------------------------------------------- "
TABLES = ("customer_360", "customer_audience", "customer_features", "customer_need_state", "customer_hidden_signal")


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


def lit(obj):
    return pprint.pformat(obj, width=118, sort_dicts=False)


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text_of(rel):
    t = (ROOT / rel).read_text(encoding="utf-8")
    assert "'''" not in t and not t.endswith("\\"), rel
    return t


def extract(script, names):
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


def trim_schema(s):
    keep = ("type", "enum", "pattern", "description")
    return {"primary_key": s["x-primary-key"], "column_order": s["x-column-order"], "required": s["required"],
            "resolution_columns": s.get("x-resolution-columns", []),
            "properties": {c: {k: v for k, v in p.items() if k in keep} for c, p in s["properties"].items()}}


def replace(s, old, new, count=1):
    assert s.count(old) == count, (old, s.count(old))
    return s.replace(old, new)


# ---------------------------------------------------------------- the golden script, I/O swapped
src = (ROOT / "scripts" / "build_golden.py").read_text(encoding="utf-8")
src = src[src.index("rd = lambda p:"):]                                      # drop docstring, imports, paths, parameters
src = replace(src, 'rd = lambda p: list(csv.DictReader((CUR / p).open(encoding="utf-8")))',
              'rd = read_curated                                    # curated table from S3 (see helpers cell)')
src = replace(src, 'csv.DictReader((GM / "fields.csv").open(encoding="utf-8"))', 'csv.DictReader(io.StringIO(GOLDEN_FIELDS))')
src = replace(src, 'csv.DictReader((ROOT / "data_model/signal_model/use_case_catalog.csv").open(encoding="utf-8"))',
              'csv.DictReader(io.StringIO(USE_CASE_CATALOG))', count=2)
src = replace(src, 'prev_path = GOLD / "customer_audience.csv"\nif prev_path.exists():\n'
                   '    for r in csv.DictReader(prev_path.open(encoding="utf-8")):',
              'prev_rows = read_previous_audience()                  # last run\'s customer_audience from S3 (keeps entered_at)\n'
              'if prev_rows:\n    for r in prev_rows:')
src = replace(src, 'csv.DictReader((GM / "audiences.csv").open(encoding="utf-8"))', 'csv.DictReader(io.StringIO(AUDIENCES))', count=2)
src = replace(src, 'prev_hs_path = GOLD / "customer_hidden_signal.csv"\nif prev_hs_path.exists():\n'
                   '    for r in csv.DictReader(prev_hs_path.open(encoding="utf-8")):',
              'prev_hs_rows = read_previous_golden("customer_hidden_signal")   # last run\'s rows from S3 (persistence)\n'
              'if prev_hs_rows:\n    for r in prev_hs_rows:')
src = src[:src.index(SEP + "write + validate")]
assert "ROOT" not in src and "GOLD /" not in src and ".open(" not in src, "a file read is left in the golden logic"
sections = [SEP + s if i else s for i, s in enumerate(src.split(SEP))]
TITLES = {"identity": "Identity: every curated row reaches a customer through the identity map",
          "rules": "Rules: consent, age band, Hidden Signal status, top category / theme",
          "customer_360": "customer_360: one row per customer (profile, reachability, loyalty, orders, web, HS statuses)",
          "customer_need_state": "customer_need_state: primary reading, confidence, alternative",
          "customer_audience": "customer_audience: who is in each audience, and can they be reached",
          "customer_features": "customer_features: baseline / window / direction per indicator",
          "customer_hidden_signal": "customer_hidden_signal: per customer x use case - fit level, shift / continuity / reason, guards, persistence",
          "recent reading": "customer_hidden_signal: recent reading (OD23) - each facet read again from customer_recent_content / customer_recent_timing"}
logic_cells = []
for s in sections:
    first = s.strip().splitlines()[0]
    title = next((v for k, v in TITLES.items() if first.startswith(SEP + k)), "Readers and the window (same rule as the signal model)")
    logic_cells.append((title, s.strip("\n") + "\n"))

# golden fields: only the rows the logic reads (customer_360 HS status columns); the full file is 72 KB
rows = list(csv.DictReader(io.StringIO(text_of("data_model/golden_model/fields.csv"))))
used = [r for r in rows if r["table"] == "customer_360" and r["column"].endswith("_status") and r["column"].startswith("hs")]
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
w.writeheader()
w.writerows(used)
fields_text = buf.getvalue()
assert "'''" not in fields_text

params = load("data_model/signal_model/tables.json")["parameters"]

SESSION = """
%idle_timeout 30
%glue_version 5.0
%worker_type G.1X
%number_of_workers 2
"""

SETTINGS = f"""
# ---------------------------------------------------------------- settings
BUCKET    = "cpg-cdf"
PREFIX    = "test"
LOAD_DATE = "2026-11-24"          # only names the run report
AS_OF     = "{params['as_of_date']}"          # same reference date as the signals notebook (data_model/signal_model/tables.json)

CURATED_ROOT = f"{{PREFIX}}/curated/"
GOLDEN_ROOT  = f"{{PREFIX}}/golden/"
"""

MODEL = ("# ---------------------------------------------------------------- golden model (data_model/...)\n"
         "# audiences: one row per audience - the customer_360 status column / value that qualifies, rule version\n"
         f"AUDIENCES = r'''{text_of('data_model/golden_model/audiences.csv')}'''\n\n"
         "# use case catalogue: each Hidden Signal's understanding need, brand act and any required evidence\n"
         f"USE_CASE_CATALOG = r'''{text_of('data_model/signal_model/use_case_catalog.csv')}'''\n\n"
         "# golden fields: the customer_360 Hidden Signal status columns (rows of data_model/golden_model/fields.csv)\n"
         f"GOLDEN_FIELDS = r'''{fields_text}'''\n")

schema_cells = []
for t in TABLES:
    head = (f"# ---------------------------------------------------------------- schema: golden.{t}\n"
            f"# Every output row is validated against this (failures go to _quarantine with a reason)\n")
    prefix = "SCHEMAS = {}\n" if t == TABLES[0] else ""
    sch = trim_schema(load(f"data_model/data_schema/golden/{t}.schema.json"))
    text = head + prefix + f'SCHEMAS["{t}"] = ' + lit(sch) + "\n"
    if len(text) <= LIMIT:
        schema_cells.append(code(text))
        continue
    props, cols = sch["properties"], list(sch["properties"])            # too big for one Glue cell: properties in parts
    parts = [cols[i:i + 40] for i in range(0, len(cols), 40)]
    first = {**sch, "properties": {c: props[c] for c in parts[0]}}
    schema_cells.append(code(head + prefix + f'SCHEMAS["{t}"] = ' + lit(first) + "\n"))
    for k, part in enumerate(parts[1:], 2):
        schema_cells.append(code(f"# schema: golden.{t} (part {k} of {len(parts)}: more columns)\n"
                                 f'SCHEMAS["{t}"]["properties"].update(' + lit({c: props[c] for c in part}) + ")\n"))

HELPERS = ("# ---------------------------------------------------------------- helpers: S3 read / validate / write\n"
           "# row_errors, type_ok, csv_value, sort_key: copied verbatim from scripts/mapping_engine.py and scripts/harmonize.py\n"
           "import csv, io, json, re\n"
           "from collections import defaultdict\n"
           "from datetime import date\n"
           "import boto3\n\n"
           + extract("mapping_engine.py", ["type_ok", "row_errors", "csv_value"]) + "\n\n\n"
           + extract("harmonize.py", ["sort_key"]) + r'''


s3 = boto3.client("s3")


def list_keys(prefix):
    keys = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix):
        keys += [o["Key"] for o in page.get("Contents", []) if not o["Key"].endswith("/")]
    return keys


CURATED_KEYS = set(list_keys(CURATED_ROOT))


def read_csv_key(key):
    return list(csv.DictReader(io.StringIO(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode("utf-8"))))


def read_curated(path):
    """A curated table from S3 as a list of dicts (all values text, like csv.DictReader on the file)."""
    key = CURATED_ROOT + path
    if key not in CURATED_KEYS:
        raise SystemExit(f"missing curated table s3://{BUCKET}/{key} - run the curated and signals notebooks first")
    return read_csv_key(key)


def read_previous_golden(table):
    """A golden table written by the previous golden run (None on the first run)."""
    key = f"{GOLDEN_ROOT}{table}.csv"
    return read_csv_key(key) if key in set(list_keys(GOLDEN_ROOT)) else None


def read_previous_audience():
    """The customer_audience written by the previous golden run (None on the first run)."""
    return read_previous_golden("customer_audience")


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

print(len(CURATED_KEYS), "curated files found under", f"s3://{BUCKET}/{CURATED_ROOT}")
''')

WRITE = r'''
# ---------------------------------------------------------------- write + validate -> S3
produced = {"customer_360": c360, "customer_audience": audience_rows, "customer_features": features,
            "customer_need_state": need_state, "customer_hidden_signal": hidden_signal}
d8 = LOAD_DATE.replace("-", "")
summary, written = {}, {}
for t in sorted(produced):
    schema = SCHEMAS[t]
    good, bad = split_valid(produced[t], schema)
    key = f"{GOLDEN_ROOT}{t}.csv"
    s3.put_object(Bucket=BUCKET, Key=key, Body=to_csv(good, schema["column_order"]))
    written[t] = key
    if bad:
        qkey = f"{GOLDEN_ROOT}_quarantine/{t}.csv"
        s3.put_object(Bucket=BUCKET, Key=qkey, Body=to_csv(bad, schema["column_order"], with_reason=True))
    summary[t] = {"rows": len(good), "quarantined": len(bad), "file": key}
    print(f"{t:20} rows={len(good):5} quarantined={len(bad):3}  s3://{BUCKET}/{key}")

report_key = f"{GOLDEN_ROOT}_reports/golden_run_report_{d8}.json"
s3.put_object(Bucket=BUCKET, Key=report_key, Body=json.dumps(
    {"load_date": LOAD_DATE, "as_of_date": AS_OF, "stage": "golden", "tables": summary},
    indent=2).encode())
print(f"report s3://{BUCKET}/{report_key}")
'''

CHECK = """
# ---------------------------------------------------------------- check
for k in list_keys(GOLDEN_ROOT):
    print(k)

aud = spark.read.option("header", True).csv(f"s3://{BUCKET}/" + written["customer_audience"])
aud.groupBy("audience_id").agg({"customer_id": "count"}).orderBy("audience_id").show(20, truncate=False)

ns = spark.read.option("header", True).csv(f"s3://{BUCKET}/" + written["customer_need_state"])
ns.groupBy("primary_use_case", "confidence").count().orderBy("primary_use_case", "confidence").show(40)
"""

# use-case definition cards (scripts/use_case_definition.py): build_golden.py imports it as `ucd`. The module and the
# two files it reads are embedded and the module runs in its own namespace, so its names cannot clash with the logic's.
usrc = (ROOT / "scripts" / "use_case_definition.py").read_text(encoding="utf-8")
usrc = usrc[usrc.index("ROOT = Path(__file__)"):]                              # drop docstring and imports
usrc = replace(usrc, 'ROOT = Path(__file__).resolve().parents[1]\nSM = ROOT / "data_model" / "signal_model"\n\n', "")
usrc = replace(usrc, 'with (SM / "hs_evidence_catalog.csv").open(encoding="utf-8") as _f:\n    CATALOG = list(csv.DictReader(_f))',
               "CATALOG = list(csv.DictReader(io.StringIO(HS_EVIDENCE_CATALOG)))")
usrc = replace(usrc, 'PARAMS = json.loads((SM / "use_case_definition.json").read_text(encoding="utf-8"))',
               "PARAMS = json.loads(USE_CASE_DEFINITION)")
assert "ROOT" not in usrc and "SM /" not in usrc and ".open(" not in usrc, "a file read is left in use_case_definition"
# fit levels (scripts/use_case_levels.py): build_golden.py imports it as `lv`; load_links (a local file read) is not used
lsrc = (ROOT / "scripts" / "use_case_levels.py").read_text(encoding="utf-8")
lsrc = lsrc[lsrc.index("ROOT = Path(__file__)"):lsrc.index("def load_links")].rstrip() + "\n"
lsrc = replace(lsrc, 'ROOT = Path(__file__).resolve().parents[1]\nCFG = json.loads((ROOT / "data_model/signal_model/use_case_levels.json").read_text(encoding="utf-8"))',
               "CFG = json.loads(USE_CASE_LEVELS)")
assert "ROOT" not in lsrc and ".open(" not in lsrc, "a file read is left in use_case_levels"
levels_text = text_of("data_model/signal_model/use_case_levels.json")
catalog_text, ucdef_text = text_of("data_model/signal_model/hs_evidence_catalog.csv"), text_of("data_model/signal_model/use_case_definition.json")
assert "'''" not in catalog_text + ucdef_text + usrc + lsrc + levels_text
UCD = ("# ---------------------------------------------------------------- use-case definition cards (ucd)\n"
       "# scripts/use_case_definition.py with its two inputs embedded: data_model/signal_model/hs_evidence_catalog.csv\n"
       "# (evidence roles: must_have / strengthener / disqualifier / context) and use_case_definition.json (parameters).\n"
       "# Runs in its own namespace `ucd`, as the golden logic imports it.\n"
       "import types\n\n"
       f"HS_EVIDENCE_CATALOG = r'''{catalog_text}'''\n\n"
       f"USE_CASE_DEFINITION = r'''{ucdef_text}'''\n\n"
       f"UCD_SOURCE = r'''{usrc}'''\n\n"
       'ucd = types.ModuleType("use_case_definition")\n'
       "ucd.__dict__.update(csv=csv, io=io, json=json, defaultdict=defaultdict,\n"
       "                    HS_EVIDENCE_CATALOG=HS_EVIDENCE_CATALOG, USE_CASE_DEFINITION=USE_CASE_DEFINITION)\n"
       'exec(compile(UCD_SOURCE, "use_case_definition", "exec"), ucd.__dict__)\n'
       'print(f"use-case definitions: {len(ucd.DEFINED)} defined use cases ({\', \'.join(ucd.DEFINED)})")\n')
LEVELS = ("# ---------------------------------------------------------------- fit levels (lv)\n"
          "# scripts/use_case_levels.py (fit level 1-10 / X) with data_model/signal_model/use_case_levels.json, as `lv`\n"
          f"USE_CASE_LEVELS = r'''{levels_text}'''\n\n"
          f"LEVELS_SOURCE = r'''{lsrc}'''\n\n"
          'lv = types.ModuleType("use_case_levels")\n'
          "lv.__dict__.update(csv=csv, json=json, math=__import__('math'), defaultdict=defaultdict, USE_CASE_LEVELS=USE_CASE_LEVELS)\n"
          'exec(compile(LEVELS_SOURCE, "use_case_levels", "exec"), lv.__dict__)\n'
          'print(f"fit levels: {\' \'.join(lv.ORDER)}")\n')

nb_cells = [
    md("""
# CDF: curated -> golden

Reads the curated domain and signal tables under `s3://<BUCKET>/<PREFIX>/curated/` and builds the five golden tables:
`customer_360` (one row per customer), `customer_need_state` (primary Hidden Signal reading, confidence, alternative),
`customer_audience` (audience membership and whether each member can be reached), `customer_features`
(baseline / window / direction per indicator) and `customer_hidden_signal` (per customer and use case: fit level,
what shifts / holds / explains it, guards, persistence). Writes `s3://<BUCKET>/<PREFIX>/golden/<table>.csv` (replaced on each run).

The logic is `scripts/build_golden.py`, one cell per section; the golden model and schemas are embedded.
No local files. Run the curated and signals notebooks first, then these cells in order.
"""),
    md("**1. Session**"), code(SESSION),
    md("**2. Settings**"), code(SETTINGS),
    md("**3. Golden model** - audiences, use case catalogue, Hidden Signal status columns"), code(MODEL),
    md("**4. Schemas** - one cell per golden table"), *schema_cells,
    md("**5. Helpers** - read curated tables from S3, validate, write CSV"), code(HELPERS),
    md("**Use-case definition cards** - must-have groups, disqualifiers, strength, recent conditions (`scripts/use_case_definition.py`)"), code(UCD),
    md("**Fit levels** - level 1-10 / X from the card result (`scripts/use_case_levels.py`)"), code(LEVELS),
    md("**6. Golden logic** (from `scripts/build_golden.py`)"),
]
for title, body in logic_cells:
    nb_cells += [md(f"**{title}**"), code(body)]
nb_cells += [md("**7. Write the golden tables to S3**"), code(WRITE), md("**8. Check the output**"), code(CHECK)]

nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"name": "glue_pyspark", "display_name": "Glue PySpark", "language": "python"},
                   "language_info": {"name": "Python_Glue_Session", "pygments_lexer": "python3",
                                     "file_extension": ".py", "mimetype": "text/x-python"}},
      "cells": nb_cells}
sizes = []
for c in nb["cells"]:
    n = len("".join(c["source"]))
    sizes.append(n)
    assert n <= LIMIT, f"cell too large for Glue ({n} chars): {c['source'][0][:60]}"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB; {len(logic_cells)} logic cells; largest cell {max(sizes)} chars)")
for t, _ in logic_cells:
    print("  ", t)
