"""Build a fully self-contained Glue notebook: curated domain -> curated SIGNALS.
The logic is scripts/build_curated_signals.py verbatim, split into one cell per section; only file reads / writes are
replaced by S3 reads / writes, and the catalogues and schemas are embedded.

    python build_signals_notebook.py <repo_root> <out.ipynb>
"""
import ast, json, pprint, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
LIMIT = 60000   # Glue interactive sessions reject a cell over 68,000 characters
SEP = "# ---------------------------------------------------------------- "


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


def replace_once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


# ---------------------------------------------------------------- the signals script, I/O swapped
src = (ROOT / "scripts" / "build_curated_signals.py").read_text(encoding="utf-8")
src = src[src.index("def _months_back"):]                                   # drop docstring, imports, paths, tables.json
src = replace_once(src, 'rd = lambda p: list(csv.DictReader((CUR / p).open(encoding="utf-8")))',
                   'rd = read_curated                                    # curated table from S3 (see helpers cell)')
src = replace_once(src, 'csv.DictReader((ROOT / "data_model/domain_model/engagement/content_topic_catalog.csv").open(encoding="utf-8"))',
                   'csv.DictReader(io.StringIO(CONTENT_TOPIC_CATALOG))')
src = replace_once(src, 'csv.DictReader((SM / "indicator_catalog.csv").open(encoding="utf-8"))',
                   'csv.DictReader(io.StringIO(INDICATOR_CATALOG))')
src = replace_once(src, 'csv.DictReader((SM / "hs_evidence_catalog.csv").open(encoding="utf-8"))',
                   'csv.DictReader(io.StringIO(HS_EVIDENCE_CATALOG))')
src = src[:src.index(SEP + "write + validate")]                             # replaced by the S3 write cell
sections = [SEP + s if i else s for i, s in enumerate(src.split(SEP))]
TITLES = {"attribution": "Attribution: customer_id for each browser / login / buyer reference",
          "web": "Web: sessions + events -> customer_web_activity_monthly, customer_content_theme_monthly",
          "commerce": "Commerce: orders + lines + products -> customer_purchase_monthly, customer_purchase_mix_monthly",
          "consumer": "Consumer care: service cases -> customer_service_monthly",
          "indicators": "Indicators: 3 vs 3 months -> customer_signal_change",
          "Hidden": "Hidden Signals evidence -> hs_customer_evidence"}
logic_cells = []
for s in sections:
    first = s.strip().splitlines()[0]
    title = next((v for k, v in TITLES.items() if first.startswith(SEP + k)), "Windows: the 3 months compared and the 3 before")
    logic_cells.append((title, s.strip("\n") + "\n"))

# ---------------------------------------------------------------- recent signals (scripts/build_curated_recent_signals.py, I/O swapped)
rsrc = (ROOT / "scripts" / "build_curated_recent_signals.py").read_text(encoding="utf-8")
rsrc = rsrc[rsrc.index(SEP + "rules"):rsrc.index(SEP + "write + validate")]
RECENT_IO = """# ---------------------------------------------------------------- recent signals: pandas readers (S3)
import pandas as pd


def read_curated_frame(path):
    \"\"\"A curated table from S3 as a DataFrame, every value as text (empty cells are NaN).\"\"\"
    key = CURATED_ROOT + path
    if key not in CURATED_KEYS:
        raise SystemExit(f"missing curated table s3://{BUCKET}/{key} - run the harmonized -> curated notebook first")
    body = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()
    return pd.read_csv(io.BytesIO(body), dtype=str, keep_default_na=False, na_values=[""])


def read_content_topic_catalog():
    return pd.read_csv(io.StringIO(CONTENT_TOPIC_CATALOG), dtype=str, keep_default_na=False, na_values=[""])
"""
recent_cells = [("Recent signals: readers", RECENT_IO)]
RECENT_TITLES = {"rules": "Recent signals: rules (OD23, fixed before tuning)",
                 "orders: one row": "Recent signals: order lines and the customer's favourite",
                 "orders: content": "Recent signals: order measures (content reading)",
                 "web: one row per event": "Recent signals: web events",
                 "web: content": "Recent signals: web day measures (content reading)",
                 "content reading": "Recent signals: last 3 vs usual -> customer_recent_content",
                 "timing reading: the dates": "Recent signals: the dates each behaviour happened",
                 "timing reading: gaps": "Recent signals: gaps, pace, overdue -> customer_recent_timing",
                 "plain rows": "Recent signals: plain rows for the validator",
                 "build": "Recent signals: build both tables"}
for part in [SEP + x for x in rsrc.split(SEP) if x.strip()]:
    first = part.strip().splitlines()[0][len(SEP):]
    title = next(v for k, v in RECENT_TITLES.items() if first.startswith(k))
    recent_cells.append((title, part.strip("\n") + "\n"))

# ---------------------------------------------------------------- market context (scripts/build_curated_market.py, I/O swapped)
msrc = (ROOT / "scripts" / "build_curated_market.py").read_text(encoding="utf-8")
msrc = msrc[msrc.index("kw_schema = json.loads"):]
msrc = replace_once(msrc, '''kw_schema = json.loads((SCHEMA_DIR / "search_interest_monthly.schema.json").read_text(encoding="utf-8"))
th_schema = json.loads((SCHEMA_DIR / "search_interest_theme_monthly.schema.json").read_text(encoding="utf-8"))''',
                    'kw_schema, th_schema = MARKET_SCHEMAS["search_interest_monthly"], MARKET_SCHEMAS["search_interest_theme_monthly"]')
msrc = replace_once(msrc, '''with MAP.open(encoding="utf-8", newline="") as f:
    mapping = {r["keyword"]: r for r in csv.DictReader(f) if r["is_active"] == "true"}''',
                    'mapping = {r["keyword"]: r for r in csv.DictReader(io.StringIO(KEYWORD_THEME_MAP)) if r["is_active"] == "true"}')
msrc = replace_once(msrc, '''with (ROOT / json.loads(H_SCHEMA.read_text(encoding="utf-8"))["x-file"]).open(encoding="utf-8", newline="") as f:
    trends = list(csv.DictReader(f))''', 'trends = read_trends()                    # harmonized google_trends from S3 (the newest extract)')
msrc = replace_once(msrc, '''    (ROOT / schema["x-file"]).parent.mkdir(parents=True, exist_ok=True)
    with (ROOT / schema["x-file"]).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: "" if r.get(c) is None else r[c] for c in cols})''', '''    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: "" if r.get(c) is None else r[c] for c in cols})
    key = CURATED_ROOT + schema["x-file"].split("data/curated/", 1)[1]
    s3.put_object(Bucket=BUCKET, Key=key, Body=f.getvalue().encode("utf-8"))
    CURATED_KEYS.add(key)''')
msrc = replace_once(msrc, '''SOC_DIR = ROOT / "data_model/data_schema/curated/intelligence/social_intelligence"
sp_schema = json.loads((SOC_DIR / "social_post.schema.json").read_text(encoding="utf-8"))
st_schema = json.loads((SOC_DIR / "social_theme_monthly.schema.json").read_text(encoding="utf-8"))
S_SCHEMA = ROOT / "data_model/data_schema/harmonized/intelligence/social_intelligence/sprinklr/social_listening/social_interactions.schema.json"
with (ROOT / json.loads(S_SCHEMA.read_text(encoding="utf-8"))["x-file"]).open(encoding="utf-8", newline="") as f:
    social = list(csv.DictReader(f))
with (ROOT / "data_model/signal_model/social_topic_map.csv").open(encoding="utf-8", newline="") as f:
    topic = {r["hashtag"]: r for r in csv.DictReader(f)}''', '''sp_schema, st_schema = MARKET_SCHEMAS["social_post"], MARKET_SCHEMAS["social_theme_monthly"]
social = read_harmonized("social_intelligence/sprinklr/social_listening/", "social_interactions_")   # Sprinklr posts from S3
topic = {r["hashtag"]: r for r in csv.DictReader(io.StringIO(SOCIAL_TOPIC_MAP))}''')


def market_schema(s):
    keep = ("type", "enum", "minimum", "maximum")
    return {"x-file": s["x-file"], "x-column-order": s["x-column-order"], "x-primary-key": s["x-primary-key"], "required": s["required"],
            **({"x-parameters": s["x-parameters"]} if "x-parameters" in s else {}),
            "properties": {c: {k: v for k, v in p_.items() if k in keep} for c, p_ in s["properties"].items()}}


MARKET = ("# ---------------------------------------------------------------- market context: Google Trends and Sprinklr -> curated tables\n"
          "# keyword theme map and social topic map (data_model/signal_model/) and the four curated schemas, embedded\n"
          f"KEYWORD_THEME_MAP = r'''{text_of('data_model/signal_model/keyword_theme_map.csv')}'''\n"
          f"SOCIAL_TOPIC_MAP = r'''{text_of('data_model/signal_model/social_topic_map.csv')}'''\n"
          "MARKET_SCHEMAS = " + lit({t: market_schema(load(f"data_model/data_schema/curated/intelligence/{d}/{t}.schema.json"))
                                    for d, t in (("market_intelligence", "search_interest_monthly"), ("market_intelligence", "search_interest_theme_monthly"),
                                                 ("social_intelligence", "social_post"), ("social_intelligence", "social_theme_monthly"))}) + "\n\n\n"
          + '''def read_harmonized(folder, stem):
    """The newest harmonized extract under intelligence/<folder> named <stem>... (written by the raw -> harmonized notebook)."""
    prefix = f"{PREFIX}/harmonized/intelligence/{folder}"
    keys = sorted(k for k in list_keys(prefix) if k.rsplit("/", 1)[-1].startswith(stem))
    if not keys:
        raise SystemExit(f"missing harmonized {stem}* under s3://{BUCKET}/{prefix} - run the raw -> harmonized notebook first")
    return list(csv.DictReader(io.StringIO(s3.get_object(Bucket=BUCKET, Key=keys[-1])["Body"].read().decode("utf-8"))))


def read_trends():
    """The newest harmonized Google Trends extract."""
    return read_harmonized("market_intelligence/google_trends/search_trends/", "google_trends_")


''' + msrc)

schemas = {t: trim_schema(load(f"data_model/data_schema/curated/signals/{t}.schema.json")) for t in
           ("customer_web_activity_monthly", "customer_content_theme_monthly", "customer_purchase_monthly",
            "customer_purchase_mix_monthly", "customer_service_monthly", "customer_signal_change", "hs_customer_evidence",
            "customer_recent_content", "customer_recent_timing")}
RECENT_TABLES = ("customer_recent_content", "customer_recent_timing")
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
AS_OF     = "{params['as_of_date']}"          # signal reference date (data_model/signal_model/tables.json):
                                  #   window   = the 3 complete months before AS_OF's month  ({params['window'].split('-> ')[-1].rstrip(')')})
                                  #   baseline = the 3 months before the window           ({params['baseline'].split('(')[-1].rstrip(')')})

CURATED_ROOT = f"{{PREFIX}}/curated/"
"""

CATALOGS = ("# ---------------------------------------------------------------- catalogues (data_model/...)\n"
            "# content_topic_catalog: web content topic -> signal theme\n"
            f"CONTENT_TOPIC_CATALOG = r'''{text_of('data_model/domain_model/engagement/content_topic_catalog.csv')}'''\n")
INDICATORS = ("# ---------------------------------------------------------------- indicator catalogue (data_model/signal_model)\n"
              "# One row per indicator: source table, formula (evaluated from its text), threshold, seasonal adjustment\n"
              f"INDICATOR_CATALOG = r'''{text_of('data_model/signal_model/indicator_catalog.csv')}'''\n")
EVIDENCE = ("# ---------------------------------------------------------------- Hidden Signals evidence catalogue\n"
            "# One row per evidence item per use case (HS01-HS10): source, rule (evaluated from its text), strength\n"
            f"HS_EVIDENCE_CATALOG = r'''{text_of('data_model/signal_model/hs_evidence_catalog.csv')}'''\n")
SCHEMA_CELL = ("# ---------------------------------------------------------------- schemas of the signal tables\n"
               "# Every output row is validated against these (failures go to _quarantine with a reason)\n"
               "SCHEMAS = " + lit({t: v for t, v in schemas.items() if t not in RECENT_TABLES}) + "\n")
RECENT_SCHEMA_CELL = ("# ---------------------------------------------------------------- schemas of the recent signal tables (OD23)\n"
                      "SCHEMAS.update(" + lit({t: v for t, v in schemas.items() if t in RECENT_TABLES}) + ")\n")

HELPERS = ("# ---------------------------------------------------------------- helpers: S3 read / validate / write\n"
           "# row_errors, type_ok, csv_value, sort_key: copied verbatim from scripts/mapping_engine.py and scripts/harmonize.py\n"
           "import csv, io, json, re, statistics\n"
           "from collections import Counter, defaultdict\n"
           "from datetime import date, datetime\n"
           "from zoneinfo import ZoneInfo\n"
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
OPTIONAL = set()                                    # every input is required (the market tables are built in step 6)


def read_curated(path):
    """A curated table from S3 as a list of dicts (all values text, like csv.DictReader on the file)."""
    key = CURATED_ROOT + path
    if key not in CURATED_KEYS:
        if path in OPTIONAL:
            print(f"  note: {key} not found - market evidence will read 'no market data'")
            return []
        raise SystemExit(f"missing curated table s3://{BUCKET}/{key} - run the harmonized -> curated notebook first")
    return list(csv.DictReader(io.StringIO(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode("utf-8"))))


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
produced = {"customer_web_activity_monthly": web_rows, "customer_content_theme_monthly": theme_rows,
            "customer_purchase_monthly": buy_rows, "customer_purchase_mix_monthly": mix_rows, "customer_service_monthly": service_rows,
            "customer_signal_change": change_rows, "hs_customer_evidence": ev_rows,
            "customer_recent_content": plain_rows(recent_content, SCHEMAS["customer_recent_content"]),
            "customer_recent_timing": plain_rows(recent_timing, SCHEMAS["customer_recent_timing"])}
d8 = LOAD_DATE.replace("-", "")
summary, written = {}, {}
for t in sorted(produced):
    schema = SCHEMAS[t]
    good, bad = split_valid(produced[t], schema)
    key = f"{CURATED_ROOT}signals/{t}.csv"
    s3.put_object(Bucket=BUCKET, Key=key, Body=to_csv(good, schema["column_order"]))
    written[t] = key
    if bad:
        qkey = f"{CURATED_ROOT}_quarantine/{t}.csv"
        s3.put_object(Bucket=BUCKET, Key=qkey, Body=to_csv(bad, schema["column_order"], with_reason=True))
    summary[t] = {"rows": len(good), "quarantined": len(bad), "file": key}
    print(f"{t:32} rows={len(good):5} quarantined={len(bad):3}  s3://{BUCKET}/{key}")

report_key = f"{CURATED_ROOT}_reports/curated_signals_run_report_{d8}.json"
s3.put_object(Bucket=BUCKET, Key=report_key, Body=json.dumps(
    {"load_date": LOAD_DATE, "as_of_date": AS_OF, "stage": "curated_signals", "window": WINDOW_PERIOD,
     "baseline": BASELINE_PERIOD, "tables": summary, "expected_change": expected_change}, indent=2).encode())
print(f"report s3://{BUCKET}/{report_key}")
'''

CHECK = """
# ---------------------------------------------------------------- check
for k in list_keys(f"{CURATED_ROOT}signals/"):
    print(k)

ev = spark.read.option("header", True).csv(f"s3://{BUCKET}/" + written["hs_customer_evidence"])
ev.filter("supports = 'true'").groupBy("use_case").count().orderBy("use_case").show(20)
"""

nb_cells = [
    md("""
# CDF: curated domain -> curated signals

Reads the curated domain tables under `s3://<BUCKET>/<PREFIX>/curated/` and the harmonized Google Trends extract,
builds the two curated market tables (`curated/intelligence/market_intelligence/`), then the nine signal tables:
monthly web activity, content themes, purchases and purchase mix per customer; the change of every indicator between
the window (3 months) and the baseline (3 months before); and the Hidden Signals (HS01-HS10) evidence per customer; and the recent readings (last 3 vs usual: content and timing, OD23).
Writes `s3://<BUCKET>/<PREFIX>/curated/signals/<table>.csv` (replaced on each run).

The logic is `scripts/build_curated_signals.py`, one cell per section; catalogues and schemas are embedded.
No local files. Run the harmonized -> curated notebook first, then these cells in order.
"""),
    md("**1. Session**"), code(SESSION),
    md("**2. Settings**"), code(SETTINGS),
    md("**3. Catalogues** - content themes, indicator formulas, Hidden Signals evidence rules"),
    code(CATALOGS), code(INDICATORS), code(EVIDENCE),
    md("**4. Schemas**"), code(SCHEMA_CELL), code(RECENT_SCHEMA_CELL),
    md("**5. Helpers** - read curated tables from S3, validate, write CSV"), code(HELPERS),
    md("**6. Market context** - harmonized Google Trends and Sprinklr + the keyword and social topic maps -> curated market and social tables (from `scripts/build_curated_market.py`)"),
    code(MARKET),
    md("**7. Signal logic** (from `scripts/build_curated_signals.py`)"),
]
for title, body in logic_cells:
    nb_cells += [md(f"**{title}**"), code(body)]
nb_cells += [md("**8. Recent signals** (OD23: last 3 vs usual, from `scripts/build_curated_recent_signals.py`, pandas)")]
for title, body in recent_cells:
    nb_cells += [md(f"**{title}**"), code(body)]
nb_cells += [md("**9. Write the signal tables to S3**"), code(WRITE), md("**10. Check the output**"), code(CHECK)]

nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"name": "glue_pyspark", "display_name": "Glue PySpark", "language": "python"},
                   "language_info": {"name": "Python_Glue_Session", "pygments_lexer": "python3",
                                     "file_extension": ".py", "mimetype": "text/x-python"}},
      "cells": nb_cells}
for c in nb["cells"]:
    n = len("".join(c["source"]))
    assert n <= LIMIT, f"cell too large for Glue ({n} chars): {c['source'][0][:60]}"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
largest = max(len("".join(c["source"])) for c in nb["cells"])
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB; {len(logic_cells)} logic cells; largest cell {largest} chars)")
for t, _ in logic_cells:
    print("  ", t)
