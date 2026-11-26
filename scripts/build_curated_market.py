"""Curated market context from Google Trends: harmonized google_trends + the keyword theme map -> curated tables.

Tables (data/curated/intelligence/market_intelligence/):
  * search_interest_monthly        - keyword x market x month, for the keywords of the theme map
  * search_interest_theme_monthly  - primary_theme x product_category x market x month

Inputs: harmonized google_trends (one row per keyword x market x month, the Trends export) and the catalogue
data_model/signal_model/keyword_theme_map.csv (keyword -> theme, category, personas; is_active, valid_from).
Every derived column is computed as `x-derivation` in the curated schemas says: the 1- and 3-month changes, direction,
6-month volatility, then the theme rollup. Keywords outside the theme map stay in harmonized only. The extract's current
month is kept and flagged is_partial = true: its changes are provisional (signals read the last complete window month).

Market data, no person in it: signals join it to customers by market and product category, never by identity.
Usage:
    python scripts/build_curated_market.py
"""
import csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
MAP = ROOT / "data_model/signal_model/keyword_theme_map.csv"
H_SCHEMA = ROOT / "data_model/data_schema/harmonized/intelligence/market_intelligence/google_trends/search_trends/google_trends.schema.json"
SCHEMA_DIR = ROOT / "data_model/data_schema/curated/intelligence/market_intelligence"
OUT = ROOT / "data/curated/intelligence/market_intelligence"
OUT.mkdir(parents=True, exist_ok=True)

kw_schema = json.loads((SCHEMA_DIR / "search_interest_monthly.schema.json").read_text(encoding="utf-8"))
th_schema = json.loads((SCHEMA_DIR / "search_interest_theme_monthly.schema.json").read_text(encoding="utf-8"))
P = kw_schema["x-parameters"]

with MAP.open(encoding="utf-8", newline="") as f:
    mapping = {r["keyword"]: r for r in csv.DictReader(f) if r["is_active"] == "true"}
with (ROOT / json.loads(H_SCHEMA.read_text(encoding="utf-8"))["x-file"]).open(encoding="utf-8", newline="") as f:
    trends = list(csv.DictReader(f))

series = defaultdict(list)            # (keyword, market) -> rows in month order; only mapped keywords from their valid_from
for r in sorted(trends, key=lambda r: (r["keyword"], r["market_code"], r["month"])):
    m = mapping.get(r["keyword"])
    if m and r["month"] >= m["valid_from"]:
        series[(r["keyword"], r["market_code"])].append(r)

# ------------------------------------------------------------------ keyword-level table
kw_cols = kw_schema["x-column-order"]
kw_rows = []
for (keyword, market), rs in sorted(series.items()):
    m = mapping[keyword]
    idx = [int(r["search_volume_index"]) for r in rs]
    for i, r in enumerate(rs):
        hist = i + 1
        c1 = idx[i] - idx[i - 1] if i >= 1 else None
        c3 = round(statistics.mean(idx[i - 2:i + 1]) - statistics.mean(idx[i - 5:i - 2]), 2) if i >= 5 else None
        if hist < P["min_months_for_direction"] or c3 is None:
            direction = "insufficient_history"
        elif c3 >= P["rising_threshold_pts"]:
            direction = "rising"
        elif c3 <= P["declining_threshold_pts"]:
            direction = "declining"
        else:
            direction = "stable"
        vol = round(statistics.stdev(idx[i - 5:i + 1]), 2) if i >= 5 else None
        kw_rows.append({
            "keyword": keyword, "market_code": market, "month": r["month"],
            "primary_theme": m["primary_theme"], "secondary_theme": m["secondary_theme"] or None,
            "product_category": m["product_category"], "persona_relevance": m["persona_relevance"] or None,
            "interest_index": idx[i], "trend_score": int(r["trend_score"]), "magnitude": int(r["magnitude"]),
            "change_1m_pts": c1, "change_3m_pts": c3, "trend_direction": direction,
            "volatility_6m": vol, "months_of_history": hist, "is_partial": r["is_partial"],
        })

# ------------------------------------------------------------------ theme rollup
th_cols = th_schema["x-column-order"]
groups = {}
for r in kw_rows:
    groups.setdefault((r["primary_theme"], r["product_category"], r["market_code"], r["month"]), []).append(r)
th_rows = []
for (theme, cat, market, month), rs in sorted(groups.items()):
    n = len(rs)
    cnt = lambda d: sum(x["trend_direction"] == d for x in rs)
    usable = n - cnt("insufficient_history")
    rising_share = round(cnt("rising") / usable, 3) if usable else None
    if rising_share is None:
        tdir = "mixed"
    elif rising_share >= 0.5:
        tdir = "rising"
    elif cnt("declining") / usable >= 0.5:
        tdir = "declining"
    elif cnt("stable") / usable >= 0.5:
        tdir = "stable"
    else:
        tdir = "mixed"
    c3s = [x["change_3m_pts"] for x in rs if x["change_3m_pts"] is not None]
    th_rows.append({
        "primary_theme": theme, "product_category": cat, "market_code": market, "month": month,
        "keyword_count": n, "rising_keyword_count": cnt("rising"), "stable_keyword_count": cnt("stable"),
        "declining_keyword_count": cnt("declining"), "rising_share": rising_share,
        "avg_change_3m_pts": round(statistics.mean(c3s), 2) if c3s else None,
        "avg_trend_score": round(statistics.mean(x["trend_score"] for x in rs), 2),
        "avg_magnitude": round(statistics.mean(x["magnitude"] for x in rs), 2),
        "theme_direction": tdir,
    })


# ------------------------------------------------------------------ validate against schema & write
def validate(rows, schema):
    errs = []
    req, props = set(schema["required"]), schema["properties"]
    pk = schema["x-primary-key"]
    if len({tuple(r[k] for k in pk) for r in rows}) != len(rows):
        errs.append("primary key not unique")
    for r in rows:
        for c, spec in props.items():
            v = r.get(c)
            if v is None:
                if c in req:
                    errs.append(f"{c} null but required")
                continue
            if "enum" in spec and v not in spec["enum"]:
                errs.append(f"{c}={v!r} not in enum")
            if "minimum" in spec and float(v) < spec["minimum"] or "maximum" in spec and float(v) > spec["maximum"]:
                errs.append(f"{c}={v} out of range")
    return sorted(set(errs))


def write(name, cols, rows, schema):
    errs = validate(rows, schema)
    if errs:
        raise SystemExit(f"{name}: schema validation failed: {errs[:5]}")
    with (OUT / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: "" if r.get(c) is None else r[c] for c in cols})
    print(f"{name:32} rows={len(rows):4} cols={len(cols)}  schema-valid")


write("search_interest_monthly", kw_cols, kw_rows, kw_schema)
write("search_interest_theme_monthly", th_cols, th_rows, th_schema)
