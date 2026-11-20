"""Generate synthetic data for the curated layer, following the curated schemas.

Current tables (data/curated/intelligence/market_intelligence/):
  * search_interest_monthly        - keyword x market x month
  * search_interest_theme_monthly  - primary_theme x product_category x market x month

The harmonized google_trends sample does not yet contain the keywords in
keyword_theme_map, so the monthly interest series is synthesized here with a
seeded pattern; every derived column is then computed exactly as specified by
`x-derivation` in data_model/data_schema/curated/... . Themes / categories /
personas come from the real harmonized keyword_theme_map.

Small, quality-first volume: a hand-picked keyword set per market, 9 months of
history generated internally (so 3m / 6m measures are real), and only the last
3 months (OUTPUT_FROM onwards) written to curated.

Seeded scenarios
  US : HS01 pattern - balance / mindful_indulgence / self_permission rising,
       treat_occasion stable, restriction flat-to-declining, self_care stable,
       wellness rising (HS04 ambiguity case).
  GB : negative control - restriction rising, treat_occasion declining,
       mindful_indulgence flat.

Deterministic (fixed random seed). Usage:
    python scripts/build_curated_synthetic.py
"""
import csv, json, math, random, statistics, sys
from datetime import date
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
MAP = ROOT / "data/harmonized/intelligence/market_intelligence/google_trends/search_trends/keyword_theme_map.csv"
SCHEMA_DIR = ROOT / "data_model/data_schema/curated/intelligence/market_intelligence"
OUT = ROOT / "data/curated/intelligence/market_intelligence"
OUT.mkdir(parents=True, exist_ok=True)

random.seed(20261120)
MONTHS = [date(2025 + (m // 12), m % 12 + 1, 1) for m in range(9, 18)]  # 2025-10 .. 2026-06 (history)
RAMP_START = 3            # 2026-01: month index where the shift begins
OUTPUT_FROM = date(2026, 4, 1)  # curated keeps the latest 3 months
SCOPE = {
    "US": ["mindful indulgence", "balanced eating", "treat yourself", "cookies with coffee",
           "chocolate gift box", "guilt free treats", "dark chocolate benefits", "self care routine"],
    "GB": ["mindful indulgence", "guilt free treats", "chocolate gift box"],
}

kw_schema = json.loads((SCHEMA_DIR / "search_interest_monthly.schema.json").read_text(encoding="utf-8"))
th_schema = json.loads((SCHEMA_DIR / "search_interest_theme_monthly.schema.json").read_text(encoding="utf-8"))
P = kw_schema["x-parameters"]

with MAP.open(encoding="utf-8", newline="") as f:
    mapping = [r for r in csv.DictReader(f) if r["is_active"] == "true"]


# ------------------------------------------------------------------ synthetic base series
def ramp(i, start, total):
    """0 before start, linear to `total` by the last month."""
    if i < start:
        return 0.0
    return total * (i - start + 1) / (len(MONTHS) - start)


def series(theme, keyword, market):
    base = random.randint(38, 62)
    out = []
    for i, m in enumerate(MONTHS):
        if market == "US":
            shift = {"balance": ramp(i, RAMP_START, 26), "mindful_indulgence": ramp(i, RAMP_START, 30),
                     "self_permission": ramp(i, RAMP_START, 22), "restriction": -ramp(i, RAMP_START, 9),
                     "wellness": ramp(i, RAMP_START, 18), "self_care": ramp(i, RAMP_START, 3),
                     "treat_occasion": 0.0}[theme]
        else:  # GB negative control
            shift = {"balance": 0.0, "mindful_indulgence": 0.0, "self_permission": -ramp(i, RAMP_START, 4),
                     "restriction": ramp(i, RAMP_START, 24), "wellness": ramp(i, RAMP_START, 6),
                     "self_care": 0.0, "treat_occasion": -ramp(i, RAMP_START, 14)}[theme]
        seasonal = 0.0  # no seasonal bumps: short-term (3 vs 3 month) view would misread them as decline
        noise = random.uniform(-1.5, 1.5)
        out.append(max(0, min(100, round(base + shift + seasonal + noise))))
    return out


# ------------------------------------------------------------------ keyword-level table
kw_cols = kw_schema["x-column-order"]
kw_rows = []
for market, keywords in SCOPE.items():
    for r in (m for m in mapping if m["keyword"] in keywords):
        idx = series(r["primary_theme"], r["keyword"], market)
        for i, m in enumerate(MONTHS):
            if m < OUTPUT_FROM:
                continue
            hist = i + 1
            c1 = idx[i] - idx[i - 1] if i >= 1 else None
            c3 = (round(statistics.mean(idx[i - 2:i + 1]) - statistics.mean(idx[i - 5:i - 2]), 2)
                  if i >= 5 else None)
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
                "keyword": r["keyword"], "market_code": market, "month": m.isoformat(),
                "primary_theme": r["primary_theme"], "secondary_theme": r["secondary_theme"] or None,
                "product_category": r["product_category"], "persona_relevance": r["persona_relevance"] or None,
                "interest_index": idx[i],
                # source-provided metrics, synthesized to resemble the raw feed:
                # magnitude ~ index - 100, trend_score ~ momentum score 0-100
                "trend_score": max(0, min(100, round(50 + 2.5 * (c1 or 0) + random.uniform(-3, 3)))),
                "magnitude": idx[i] - 100 + random.choice([-1, 0, 0, 1]),
                "change_1m_pts": c1, "change_3m_pts": c3, "trend_direction": direction,
                "volatility_6m": vol, "months_of_history": hist, "is_partial": "false",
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
