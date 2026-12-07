"""Audit: can every curated signal and golden column be traced to curated (and so to raw), and do the stored values
match an independent recomputation from their sources?

    python scripts/audit_downstream_lineage.py      (after scripts/audit_lineage.py, which audits the curated domain)

1. Column lineage. Every signal column (data_model/signal_model/fields.csv) and golden column
   (data_model/golden_model/fields.csv) lists its source_columns. Each reference must exist (table and column), and the
   chain is followed down to raw: curated domain columns through data_model/lineage/curated_lineage_audit.csv, signal
   columns recursively. A column whose sources are only catalogue rules or run parameters is classed accordingly.
2. Values, recomputed here from the curated tables without the build code:
   - customer_purchase_monthly: orders, spend, units, channel orders, promotion orders, returns, refunds
   - customer_purchase_mix_monthly: units add up to the monthly units
   - customer_web_activity_monthly: sessions, purchase sessions, searches, product views, cart adds
   - customer_signal_change: every sum-based indicator's baseline and window value from the monthly tables
   - hs_customer_evidence: every (use case, evidence code) in the catalogue, with its strength and counter flag
   - customer_360: customer type, order and spend totals, returns, refunds, first / last order, loyalty member
   - customer_features: every indicator triple equals customer_signal_change
   - customer_recent_timing / customer_recent_content (OD23): order and visit dates, last-order units, overdue status
   - every customer_id in signals and golden exists in customer_registry; customer_360 has every customer once
Writes data_model/lineage/downstream_lineage_audit.csv; exit 1 on any unresolved reference or value mismatch.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CUR, GOLD = ROOT / "data/curated", ROOT / "data/golden"
_GT = lambda *c: {f"google_trends.{x}" for x in c}
_SERIES = _GT("keyword", "market_code", "date", "search_volume_index")
MARKET_RAW = {   # curated market tables (build_curated_market.py, from harmonized google_trends): column -> raw Trends fields
    "search_interest_monthly": {"keyword": _GT("keyword"), "market_code": _GT("market_code"), "month": _GT("date"), "trend_score": _GT("trend_score"),
                                "magnitude": _GT("magnitude"), "is_partial": _GT("is_partial"), "*": _SERIES},
    "search_interest_theme_monthly": {"market_code": _GT("market_code"), "month": _GT("date"), "avg_trend_score": _GT("trend_score"),
                                      "avg_magnitude": _GT("magnitude"), "*": _SERIES},
    # Sprinklr: social_post is one row per post; social_theme_monthly counts posts by theme (hashtags), perspective and month
    "social_post": {c: {f"social_interactions.{r}"} for c, r in (("social_post_id", "post_id"), ("platform", "platform"), ("perspective", "perspective"),
                    ("post_type", "post_type"), ("published_at", "created_at"), ("month", "created_at"), ("market_code", "country"),
                    ("signal_theme", "hashtags"), ("product_category", "hashtags"), ("hashtags", "hashtags"), ("sentiment_label", "sentiment_label"),
                    ("sentiment_score", "snt_score"), ("reach", "reach"), ("earned_engagement", "earned_engagement"))} | {"*": {"social_interactions.post_id"}},
    "social_theme_monthly": {"*": {"social_interactions.post_id", "social_interactions.hashtags", "social_interactions.perspective",
                                   "social_interactions.created_at", "social_interactions.country"},
                             "positive_share_3m": {"social_interactions.sentiment_label", "social_interactions.hashtags", "social_interactions.created_at"}},
}
CATALOGS = {"indicator_catalog": "data_model/signal_model/indicator_catalog.csv", "hs_evidence_catalog": "data_model/signal_model/hs_evidence_catalog.csv",
            "use_case_catalog": "data_model/signal_model/use_case_catalog.csv", "audiences": "data_model/golden_model/audiences.csv",
            "content_topic_catalog": "data_model/domain_model/engagement/content_topic_catalog.csv"}
num = lambda v: float(v) if v not in ("", None) else 0.0


def rd(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table_files():
    out = {}
    for p in list(CUR.rglob("*.csv")) + list(GOLD.glob("*.csv")):
        if "_quarantine" not in p.parts:
            out[p.stem] = p
    for name, rel in CATALOGS.items():
        out[name] = ROOT / rel
    return out


def headers(files):
    return {t: next(csv.reader(p.open(encoding="utf-8"))) for t, p in files.items()}


def refs(text):
    return [t.strip() for t in re.split(r";\s*", text or "") if t.strip()]


# ---------------------------------------------------------------- 1. column lineage
def column_lineage():
    files = table_files()
    head = headers(files)
    cur_audit = {(r["Table"], r["Column"]): r for r in rd(ROOT / "data_model/lineage/curated_lineage_audit.csv")}
    model = [("Signals", r) for r in rd(ROOT / "data_model/signal_model/fields.csv")] + [("Golden", r) for r in rd(ROOT / "data_model/golden_model/fields.csv")]
    by_key = {(r["table"], r["column"]): r for _, r in model}
    memo = {}

    def raw_of(ref, seen=()):
        """Raw fields a reference reaches, plus the kinds of non-raw sources on the way."""
        if ref.startswith("("):
            return set(), {"parameter"}
        t, _, c = ref.partition(".")
        c = c.split("[")[0]
        if t in CATALOGS:
            return set(), {"catalogue"}
        if t in MARKET_RAW:                                 # traced to raw google_trends (+ the keyword theme map catalogue)
            return MARKET_RAW[t].get(c, MARKET_RAW[t]["*"]), {"catalogue"}
        if seen and (t, c) == seen[0]:
            return set(), {"previous run"}                 # carried from the previous golden partition (e.g. entered_at)
        if (t, c) in cur_audit:
            a = cur_audit[(t, c)]
            fields = {x for x in a["Raw fields"].split("; ") if x}
            return fields, ({"derived"} if a["Class"] == "derived" else set()) | ({"lineage"} if a["Class"] == "lineage" else set())
        if (t, c) in by_key and (t, c) not in seen:
            key = (t, c)
            if key not in memo:
                fs, ks = set(), set()
                for r2 in refs(by_key[key]["source_columns"]):
                    f2, k2 = raw_of(r2, seen + (key,))
                    fs |= f2
                    ks |= k2
                memo[key] = (fs, ks)
            return memo[key]
        return set(), {"unknown"}

    rows, issues = [], []
    for layer, r in model:
        srcs = refs(r["source_columns"])
        problems = []
        for s in srcs:
            if s.startswith("("):
                continue
            t, _, c = s.partition(".")
            c = c.split("[")[0]
            if t not in head:
                problems.append(f"table {t} not found")
            elif c not in head[t] and not c.startswith("("):
                problems.append(f"{t}.{c} not found")
        fields, kinds = set(), set()
        for s in srcs:
            f, k = raw_of(s, ((r["table"], r["column"]),))
            fields |= f
            kinds |= k
        if not srcs:
            problems.append("no source_columns")
        cls = ("traced to raw" if fields else "catalogue / parameter" if kinds & {"catalogue", "parameter"} and not kinds - {"catalogue", "parameter"}
               else "previous run" if kinds == {"previous run"} else "derived" if kinds else "unresolved")
        if cls == "unresolved" or "unknown" in kinds:
            problems.append("chain does not reach raw, a catalogue or a parameter")
        if r["column"] not in head.get(r["table"], []):
            problems.append("column missing from the built table")
        rows.append({"Layer": layer, "Table": r["table"], "Column": r["column"], "Class": cls, "Source columns": r["source_columns"],
                     "Raw fields reached": "; ".join(sorted(fields))[:400], "Issue": " | ".join(problems)})
        if problems:
            issues.append(f"{r['table']}.{r['column']}: {' | '.join(problems)}")
    return rows, issues


# ---------------------------------------------------------------- 2. values recomputed from curated
def periods():
    sc = rd(CUR / "signals/customer_signal_change.csv")[0]
    expand = lambda p: [f"{y:04d}-{m:02d}" for y, m in month_range(p)]
    return expand(sc["baseline_period"]), expand(sc["window_period"])


def month_range(p):
    a, b = p.split("..")
    y, m = int(a[:4]), int(a[5:7])
    while (y, m) <= (int(b[:4]), int(b[5:7])):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def close(a, b, tol=0.011):
    return abs(num(a) - num(b)) <= tol


def recent_signals_check(orders, lines, checked):
    """customer_recent_timing / customer_recent_content recomputed without the build code.

    - timing 'order': the dates of sale orders (not cancelled, with lines, up to as_of) -> times_total and last three dates
    - timing 'visit': the dates of web events -> times_total and last date
    - timing status: overdue exactly when days_since_last_1 >= 2 x usual_gap (with enough history)
    - content 'units' of an order: the units of the customer's latest order
    """
    mism = []
    timing = {(r["customer_id"], r["behaviour"]): r for r in rd(CUR / "signals/customer_recent_timing.csv")}
    content = {(r["customer_id"], r["occurrence_type"], r["measure"]): r for r in rd(CUR / "signals/customer_recent_content.csv")}
    as_of = next(iter(timing.values()))["as_of_date"]

    order_dates, order_units = defaultdict(set), defaultdict(lambda: defaultdict(float))
    for o in orders:
        ok = o["customer_id"] and o["order_type"] == "sale" and o["order_status"] != "cancelled" and lines[o["order_id"]]
        if ok and o["ordered_at"][:10] <= as_of:
            order_dates[o["customer_id"]].add(o["ordered_at"][:10])
            order_units[o["customer_id"]][(o["ordered_at"], o["order_id"])] += sum(num(l["quantity"]) for l in lines[o["order_id"]])
    for cust, dates in order_dates.items():
        newest = sorted(dates, reverse=True)
        r = timing.get((cust, "order"))
        checked["customer_recent_timing order rows"] += 1
        if r is None:
            mism.append(f"customer_recent_timing missing order behaviour for {cust}")
            continue
        want = [str(len(dates))] + (newest + ["", ""])[:3]
        got = [r["times_total"], r["last_1_on"], r["last_2_on"], r["last_3_on"]]
        if got != want:
            mism.append(f"customer_recent_timing {cust} order: stored {got} recomputed {want}")
        latest = max(order_units[cust])
        c = content.get((cust, "order", "units"))
        checked["customer_recent_content last order units"] += 1
        if c is None or not close(c["last_1"], order_units[cust][latest]):
            mism.append(f"customer_recent_content {cust} units last_1: stored {c and c['last_1']} recomputed {order_units[cust][latest]}")

    visit_dates = defaultdict(set)
    for e in rd(CUR / "engagement/digital_event.csv"):
        if e["customer_id"] and e["event_at"][:10] <= as_of:
            visit_dates[e["customer_id"]].add(e["event_at"][:10])
    for cust, dates in visit_dates.items():
        r = timing.get((cust, "visit"))
        checked["customer_recent_timing visit rows"] += 1
        if r is None or [r["times_total"], r["last_1_on"]] != [str(len(dates)), max(dates)]:
            mism.append(f"customer_recent_timing {cust} visit: stored {r and [r['times_total'], r['last_1_on']]} recomputed {[len(dates), max(dates)]}")

    for (cust, behaviour), r in timing.items():
        if r["timing_status"] == "too_little_history":
            continue
        checked["customer_recent_timing status rows"] += 1
        overdue = num(r["days_since_last_1"]) >= 2 * num(r["usual_gap"])
        if overdue != (r["timing_status"] == "overdue"):
            mism.append(f"customer_recent_timing {cust} {behaviour}: status {r['timing_status']} but open gap {r['days_since_last_1']} vs usual {r['usual_gap']}")
    return mism


def recompute():
    mism, checked = [], Counter()
    orders = rd(CUR / "commerce/sales_order.csv")
    lines = defaultdict(list)
    for l in rd(CUR / "commerce/sales_order_line.csv"):
        lines[l["order_id"]].append(l)
    exp = defaultdict(Counter)
    for o in orders:
        if not o["customer_id"]:
            continue
        k = (o["customer_id"], o["ordered_at"][:7])
        if o["order_type"] == "sale" and o["order_status"] == "cancelled":
            continue                                   # a cancelled sale is no order: no month row of its own
        e = exp[k]
        if o["order_type"] in ("return", "credit"):
            e["spend"] += num(o["total_amount"])
            e["refund_amount"] += -num(o["total_amount"])
            e["return_orders"] += 1
            if o["return_reason"] != "out_of_stock":
                e["units"] += sum(num(l["quantity"]) for l in lines[o["order_id"]])
            continue
        if o["order_status"] == "cancelled":
            continue
        e["orders"] += 1
        e["spend"] += num(o["total_amount"])
        e["units"] += sum(num(l["quantity"]) for l in lines[o["order_id"]])
        e[f"{o['sales_channel']}_orders"] += 1
        e["promotion_orders"] += bool(o["promotion_code"])
    pm = {(r["customer_id"], r["month"]): r for r in rd(CUR / "signals/customer_purchase_monthly.csv")}
    for k, e in exp.items():
        r = pm.get(k)
        checked["customer_purchase_monthly rows"] += 1
        if r is None:
            mism.append(f"customer_purchase_monthly missing {k}")
            continue
        for c in ("orders", "spend", "units", "web_orders", "app_orders", "customer_care_orders", "promotion_orders", "return_orders", "refund_amount"):
            if not close(r[c], e[c]):
                mism.append(f"customer_purchase_monthly {k} {c}: stored {r[c]} recomputed {round(e[c], 2)}")
    if set(pm) - set(exp):
        mism.append(f"customer_purchase_monthly rows with no orders behind them: {sorted(set(pm) - set(exp))[:3]}")
    mix = defaultdict(float)
    for r in rd(CUR / "signals/customer_purchase_mix_monthly.csv"):
        mix[(r["customer_id"], r["month"])] += num(r["units"])
    for k, r in pm.items():
        checked["customer_purchase_mix_monthly customer-months"] += 1
        if not close(mix.get(k, 0), r["units"]):
            mism.append(f"customer_purchase_mix_monthly {k}: units {mix.get(k, 0)} vs monthly {r['units']}")
    # web
    sessions = {s["session_id"]: s for s in rd(CUR / "engagement/digital_session.csv")}
    wexp = defaultdict(Counter)
    for s in sessions.values():
        if s["customer_id"]:
            wexp[(s["customer_id"], s["session_start_at"][:7])]["sessions"] += 1
    bought = set()
    for e in rd(CUR / "engagement/digital_event.csv"):
        s = sessions.get(e["session_id"])
        if not s or not s["customer_id"]:
            continue
        k = (s["customer_id"], s["session_start_at"][:7])
        t = e["event_type"]
        wexp[k][{"search": "searches", "view_item": "product_views", "add_to_cart": "cart_adds"}.get(t, "_")] += 1
        if t == "purchase" and e["session_id"] not in bought:
            bought.add(e["session_id"])
            wexp[k]["purchase_sessions"] += 1
    wm = {(r["customer_id"], r["month"]): r for r in rd(CUR / "signals/customer_web_activity_monthly.csv")}
    for k, e in wexp.items():
        checked["customer_web_activity_monthly rows"] += 1
        r = wm.get(k)
        if r is None:
            mism.append(f"customer_web_activity_monthly missing {k}")
            continue
        for c in ("sessions", "purchase_sessions", "searches", "product_views", "cart_adds"):
            if not close(r[c], e[c]):
                mism.append(f"customer_web_activity_monthly {k} {c}: stored {r[c]} recomputed {e[c]}")
    # consumer care: cases by kind and reason from curated service_case
    cexp = defaultdict(Counter)
    first_fail = {}     # (customer, order number or case) -> first month: a failure is reported to care, refunded, or both
    sold = {o["order_id"]: o["order_number"] for o in rd(CUR / "commerce/sales_order.csv")}
    for o in rd(CUR / "commerce/sales_order.csv"):
        if o["customer_id"] and o["order_type"] == "credit" and o["return_reason"] in ("damaged_in_transit", "missing_item", "wrong_item", "melted", "quality_issue"):
            k = (o["customer_id"], sold.get(o["original_order_id"]) or o["order_id"])
            first_fail[k] = min(first_fail.get(k, "9999"), o["ordered_at"][:7])
    for c in rd(CUR / "engagement/service_case.csv"):
        if not c["customer_id"]:
            continue
        e = cexp[(c["customer_id"], c["opened_at"][:7])]
        e["cases"] += 1
        e["open_cases"] += c["status"] not in ("resolved", "withdrawn")
        e["reopened_cases"] += bool(c["last_reopened_at"]) and int(c["reopen_count"]) > 0
        if c["case_type"] == "complaint":
            e["complaints"] += 1
            e[f"{c['reason_category']}_complaints"] += 1
            if c["reason_category"] == "delivery" or c["reason"] in ("melted", "stale"):
                k = (c["customer_id"], c["order_number_ref"] or "case:" + c["case_id"])
                first_fail[k] = min(first_fail.get(k, "9999"), c["opened_at"][:7])
                if c["last_reopened_at"]:                       # a reopened case: its fix failed, a second failure
                    first_fail[(c["customer_id"], "reopen:" + c["case_id"])] = c["last_reopened_at"][:7]
        elif c["case_type"] == "enquiry" and c["reason_category"] in ("product_information", "price"):
            e["product_questions"] += 1
        elif c["case_type"] == "enquiry":
            e[{"sustainability": "sourcing_questions", "suitability": "suitability_questions", "case_status": "follow_ups"}.get(c["reason_category"], "other_enquiries")] += 1
        elif c["case_type"] == "compliment":
            e["compliments"] += 1
    for (cid, _), m in first_fail.items():
        cexp[(cid, m)]["service_failures"] += 1
    cm = {(r["customer_id"], r["month"]): r for r in rd(CUR / "signals/customer_service_monthly.csv")}
    for k, e in cexp.items():
        checked["customer_service_monthly rows"] += 1
        r = cm.get(k)
        if r is None:
            mism.append(f"customer_service_monthly missing {k}")
            continue
        for c in ("cases", "open_cases", "complaints", "delivery_complaints", "quality_complaints", "packaging_complaints", "service_failures", "product_questions",
                  "sourcing_questions", "suitability_questions", "compliments", "follow_ups", "reopened_cases"):
            if not close(r[c], e[c]):
                mism.append(f"customer_service_monthly {k} {c}: stored {r[c]} recomputed {e[c]}")
    if set(cm) - set(cexp):
        mism.append(f"customer_service_monthly rows with no case or failure behind them: {sorted(set(cm) - set(cexp))[:3]}")
    # indicators: every sum-based formula from the monthly tables
    base, win = periods()
    monthly = {t: defaultdict(list) for t in ("customer_web_activity_monthly", "customer_content_theme_monthly", "customer_purchase_monthly", "customer_purchase_mix_monthly",
                                              "customer_service_monthly")}
    for t in monthly:
        for r in rd(CUR / f"signals/{t}.csv"):
            monthly[t][r["customer_id"]].append(r)
    ind = {r["indicator_code"]: r for r in rd(ROOT / CATALOGS["indicator_catalog"])}

    def period_sum(rows, expr, months):
        m = re.fullmatch(r"(\w+) where (\w+) = (\w+)", expr.strip())
        rows = [r for r in rows if r["month"] in months]
        if m:
            return sum(num(r[m.group(1)]) for r in rows if r[m.group(2)] == m.group(3))
        return sum(sum(num(r[c.strip()]) for c in expr.split("+")) for r in rows)

    def evaluate(spec, rows, months):
        """The catalogue formula, with its minimum denominator; rounded as documented (shares / ratios 4, '/ 60' 2, sums 6)."""
        formula = spec["formula"]
        parts = re.findall(r"sum\(([^)]*)\)", formula)
        vals = [round(period_sum(rows, p, months), 6) for p in parts]
        if " / sum(" in formula:
            return round(vals[0] / vals[1], 4) if vals[1] >= num(spec["min_denominator"]) else None
        m = re.search(r"\)\s*/\s*(\d+)$", formula)
        return round(vals[0] / float(m.group(1)), 2) if m else vals[0]

    for r in rd(CUR / "signals/customer_signal_change.csv"):
        spec = ind[r["indicator_code"]]
        if not spec["formula"].startswith("sum("):
            continue
        rows = monthly[spec["source_table"]].get(r["customer_id"], [])
        for col, months in (("baseline_value", base), ("window_value", win)):
            checked["customer_signal_change values (sum-based indicators)"] += 1
            v = evaluate(spec, rows, months)
            stored = r[col]
            if (v is None) != (stored in ("", None)) or (v is not None and not close(stored, v, 0.0011 + abs(v) * 1e-6)):
                mism.append(f"customer_signal_change {r['customer_id']} {r['indicator_code']} {col}: stored {stored!r} recomputed {v!r}")
    # evidence against the catalogue
    cat = {(r["use_case"], r["evidence_code"]): r for r in rd(ROOT / CATALOGS["hs_evidence_catalog"])}
    for r in rd(CUR / "signals/hs_customer_evidence.csv"):
        checked["hs_customer_evidence rows"] += 1
        c = cat.get((r["use_case"], r["evidence_code"]))
        if c is None:
            mism.append(f"hs_customer_evidence code not in catalogue: {r['use_case']} {r['evidence_code']}")
        elif r["evidence_strength"] != c["strength"] or r["is_counter_evidence"] != c["is_counter_evidence"]:
            mism.append(f"hs_customer_evidence {r['evidence_code']}: strength / counter flag differ from the catalogue")
    # golden
    reg = {r["customer_id"]: r for r in rd(CUR / "customer/customer_registry.csv")}
    c360 = rd(GOLD / "customer_360.csv")
    if sorted(r["customer_id"] for r in c360) != sorted(reg):
        mism.append("customer_360 does not hold exactly one row per registered customer")
    per = defaultdict(list)
    for r in pm.values():
        per[r["customer_id"]].append(r)
    loyal = {l["customer_id"] for l in rd(CUR / "customer/loyalty_membership.csv") if l["member_status"] == "active"}
    sales = defaultdict(list)
    for o in orders:
        if o["customer_id"] and o["order_type"] == "sale" and o["order_status"] != "cancelled":
            sales[o["customer_id"]].append(o["ordered_at"])
    svc, my_cases = defaultdict(list), defaultdict(list)
    for r in rd(CUR / "signals/customer_service_monthly.csv"):
        svc[r["customer_id"]].append(r)
    for c in rd(CUR / "engagement/service_case.csv"):
        if c["customer_id"]:
            my_cases[c["customer_id"]].append(c)
    for g in c360:
        cid = g["customer_id"]
        checked["customer_360 rows"] += 1
        rows = per.get(cid, [])
        want = {"customer_type": reg[cid]["customer_type"],
                "orders_lifetime": sum(num(r["orders"]) for r in rows), "spend_lifetime": round(sum(num(r["spend"]) for r in rows), 2),
                "orders_window": sum(num(r["orders"]) for r in rows if r["month"] in win),
                "spend_window": round(sum(num(r["spend"]) for r in rows if r["month"] in win), 2),
                "returns_window": sum(num(r["return_orders"]) for r in rows if r["month"] in win),
                "refund_amount_window": round(sum(num(r["refund_amount"]) for r in rows if r["month"] in win), 2),
                "first_order_at": min(sales[cid], default=""), "last_order_at": max(sales[cid], default=""),
                "is_loyalty_member": "true" if cid in loyal else "false",
                "care_follow_ups_window": sum(num(r["follow_ups"]) for r in svc.get(cid, []) if r["month"] in win),
                "care_compliments_window": sum(num(r["compliments"]) for r in svc.get(cid, []) if r["month"] in win),
                "care_reopened_cases_window": sum(num(r["reopened_cases"]) for r in svc.get(cid, []) if r["month"] in win),
                "open_care_cases": sum(c["status"] in ("open", "pending") for c in my_cases.get(cid, [])),
                "has_open_complaint": "true" if any(c["status"] in ("open", "pending") and c["case_type"] == "complaint" for c in my_cases.get(cid, [])) else "false"}
        for c, v in want.items():
            got = g[c]
            ok = close(got, v) if isinstance(v, (int, float)) else (got or "") == (v or "")
            if not ok:
                mism.append(f"customer_360 {cid} {c}: stored {got!r} recomputed {v!r}")
    g360 = {g["customer_id"]: g for g in c360}
    for a in rd(GOLD / "customer_audience.csv"):
        checked["customer_audience rows"] += 1
        g = g360[a["customer_id"]]
        chans = [c for c, f in (("email", "can_email"), ("sms", "can_sms"), ("web", "can_personalize")) if g[f] == "true"]
        why = ("anonymous" if g["customer_type"] != "known" else "no_consented_channel" if not chans
               else "open_care_complaint" if g["has_open_complaint"] == "true" else "")
        if (a["suppression_reason"] or "") != why or a["is_activatable"] != ("true" if not why else "false"):
            mism.append(f"customer_audience {a['audience_id']} {a['customer_id']}: suppression {a['suppression_reason']!r} / {a['is_activatable']} recomputed {why!r}")
    sc = {(r["customer_id"], r["indicator_code"]): r for r in rd(CUR / "signals/customer_signal_change.csv")}
    for f in rd(GOLD / "customer_features.csv"):
        for code in ind:
            for suffix, col in (("baseline", "baseline_value"), ("window", "window_value"), ("direction", "direction")):
                key = f"{code}_{suffix}"
                if key not in f:
                    continue
                checked["customer_features values"] += 1
                s = sc.get((f["customer_id"], code))
                want = s[col] if s else ""
                if not ((f[key] or "") == (want or "") or (suffix != "direction" and want not in ("", None) and close(f[key], want, 1e-6))):
                    mism.append(f"customer_features {f['customer_id']} {key}: {f[key]!r} vs signal_change {want!r}")
    # market context: recomputed from harmonized google_trends and the keyword theme map, then the market evidence from it
    kmap = {r["keyword"]: r for r in rd(ROOT / "data_model/signal_model/keyword_theme_map.csv") if r["is_active"] == "true"}
    ser = defaultdict(list)
    for r in sorted(rd(ROOT / "data/harmonized/intelligence/market_intelligence/google_trends/search_trends/google_trends.csv"),
                    key=lambda r: r["month"]):
        if r["keyword"] in kmap and r["month"] >= kmap[r["keyword"]]["valid_from"]:
            ser[(r["keyword"], r["market_code"])].append(int(r["search_volume_index"]))
    cur_kw = {(r["keyword"], r["market_code"], r["month"]): r for r in rd(CUR / "intelligence/market_intelligence/search_interest_monthly.csv")}
    months_of = defaultdict(list)
    for (k, m, mo) in cur_kw:
        months_of[(k, m)].append(mo)
    want_dir = {}
    for key, v in ser.items():
        for i, mo in enumerate(sorted(months_of[key])):
            checked["search_interest_monthly rows"] += 1
            r = cur_kw[(key[0], key[1], mo)]
            c3 = (sum(v[i - 2:i + 1]) / 3 - sum(v[i - 5:i - 2]) / 3) if i >= 5 else None
            d = "insufficient_history" if c3 is None else "rising" if c3 >= 5 - 1e-9 else "declining" if c3 <= -5 + 1e-9 else "stable"
            want_dir[(key[0], key[1], mo)] = d
            if not close(r["interest_index"], v[i]) or r["trend_direction"] != d or (c3 is not None and not close(r["change_3m_pts"], c3, 0.011)):
                mism.append(f"search_interest_monthly {key} {mo}: stored {r['interest_index']}/{r['change_3m_pts']}/{r['trend_direction']} recomputed {v[i]}/{c3}/{d}")
    if len(cur_kw) != sum(len(v) for v in ser.values()):
        mism.append(f"search_interest_monthly: {len(cur_kw)} rows, harmonized mapped series have {sum(len(v) for v in ser.values())}")
    grp = defaultdict(list)
    for (k, m, mo), d in want_dir.items():
        grp[(kmap[k]["primary_theme"], kmap[k]["product_category"], m, mo)].append(d)
    for r in rd(CUR / "intelligence/market_intelligence/search_interest_theme_monthly.csv"):
        checked["search_interest_theme_monthly rows"] += 1
        ds = grp.get((r["primary_theme"], r["product_category"], r["market_code"], r["month"]), [])
        usable = [d for d in ds if d != "insufficient_history"]
        share = lambda x: sum(d == x for d in usable) / len(usable) if usable else 0
        want = ("mixed" if not usable else "rising" if share("rising") >= 0.5 else "declining" if share("declining") >= 0.5
                else "stable" if share("stable") >= 0.5 else "mixed")
        if r["theme_direction"] != want or int(r["keyword_count"]) != len(ds):
            mism.append(f"search_interest_theme_monthly {r['primary_theme']}/{r['product_category']}/{r['market_code']}/{r['month']}: {r['theme_direction']} vs {want}")
    country = {cp["individual_id"].split(":")[-1]: cp["country_code"] for cp in rd(CUR / "customer/contact_point.csv")
               if cp["channel"] == "postal_address" and cp["usage"] == "mailing"}
    contact = {r["customer_id"]: r["id_value"] for r in rd(CUR / "customer/customer_identity_map.csv")
               if r["is_anchor"] == "true" and r["id_namespace"] == "salesforce.contact_id"}
    base, win = periods()
    cats = defaultdict(set)
    for r in rd(CUR / "signals/customer_purchase_mix_monthly.csv"):
        if r["month"] in base + win and num(r["units"]):
            cats[r["customer_id"]].add(r["category"])
    theme_at = defaultdict(list)
    for (th, cat, m, mo), ds in grp.items():
        if mo.startswith(win[-1]):
            usable = [d for d in ds if d != "insufficient_history"]
            share = lambda x: sum(d == x for d in usable) / len(usable) if usable else 0
            theme_at[(m, cat)].append((th, "mixed" if not usable else "rising" if share("rising") >= 0.5 else "declining" if share("declining") >= 0.5
                                       else "stable" if share("stable") >= 0.5 else "mixed"))
    for r in rd(CUR / "signals/hs_customer_evidence.csv"):
        if r["evidence_source"] != "market" or r["evidence_code"] != "HS01_MARKET_BALANCE_RISING":
            continue
        checked["market evidence rows"] += 1
        mkt = country.get(contact.get(r["customer_id"]))
        if not mkt or not any(m == mkt for m, _ in theme_at):
            want = ""
        elif not cats[r["customer_id"]]:
            want = ""
        else:
            def ok(c):
                d = defaultdict(list)
                for th, x in theme_at[(mkt, c)]:
                    d[th].append(x)
                return (any(x == "rising" for th in ("balance", "mindful_indulgence", "self_permission") for x in d[th]) and bool(d["treat_occasion"])
                        and all(x in ("stable", "rising") for x in d["treat_occasion"]) and "rising" not in d["restriction"])
            want = "true" if any(ok(c) for c in cats[r["customer_id"]]) else "false"
        if r["supports"] != want:
            mism.append(f"market evidence {r['customer_id']}: stored {r['supports']!r} recomputed {want!r}")
    # social conversation: social_theme_monthly recomputed from social_post (3-month consumer shares), then HS01_SOCIAL_BALANCE_TALK
    sp = rd(CUR / "intelligence/social_intelligence/social_post.csv")
    mons = sorted({r["month"] for r in sp})
    cons = defaultdict(list)
    for r in sp:
        if r["perspective"] == "Consumer" and r["signal_theme"] and r["product_category"]:
            cons[(r["product_category"], r["market_code"])].append(r)
    talk_dir = {}
    for r in rd(CUR / "intelligence/social_intelligence/social_theme_monthly.csv"):
        checked["social_theme_monthly rows"] += 1
        i = mons.index(r["month"])
        pool = cons[(r["product_category"], r["market_code"])]
        now = [p for p in pool if p["month"] in mons[max(0, i - 2):i + 1]]
        before = [p for p in pool if i >= 3 and p["month"] in mons[max(0, i - 5):i - 2]]
        share = lambda ps: sum(p["signal_theme"] == r["signal_theme"] for p in ps) / len(ps) if ps else None
        ok = i >= 5 and len(now) >= 6 and len(before) >= 6
        chg = 100 * (share(now) - share(before)) if ok else None
        want = "insufficient" if not ok else "rising" if chg >= 5 - 1e-9 else "declining" if chg <= -5 + 1e-9 else "stable"
        talk_dir[(r["signal_theme"], r["product_category"], r["market_code"], r["month"])] = want
        if r["theme_direction"] != want or int(r["consumer_posts_3m"]) != sum(p["signal_theme"] == r["signal_theme"] for p in now):
            mism.append(f"social_theme_monthly {r['signal_theme']}/{r['product_category']}/{r['month']}: {r['theme_direction']} vs {want}")
    for r in rd(CUR / "signals/hs_customer_evidence.csv"):
        if r["evidence_code"] != "HS01_SOCIAL_BALANCE_TALK":
            continue
        checked["social evidence rows"] += 1
        mkt = country.get(contact.get(r["customer_id"]))
        at = lambda th, c: talk_dir.get((th, c, mkt, f"{win[-1]}-01"))
        holds = lambda c: at("balance", c) == "rising" and at("treat_occasion", c) not in ("declining", None) and at("restriction", c) != "rising"
        if not mkt or not any(k[2] == mkt for k in talk_dir) or not cats[r["customer_id"]]:
            want = ""
        else:
            want = "true" if any(holds(c) for c in cats[r["customer_id"]]) else "false"
        if r["supports"] != want:
            mism.append(f"social evidence {r['customer_id']}: stored {r['supports']!r} recomputed {want!r}")
    # recent signals (OD23), recomputed from the domain tables: order and visit dates, last-order units, overdue
    mism += recent_signals_check(orders, lines, checked)
    # every customer id resolves
    for t in ("customer_web_activity_monthly", "customer_content_theme_monthly", "customer_purchase_monthly", "customer_purchase_mix_monthly",
              "customer_service_monthly", "customer_signal_change", "hs_customer_evidence",
              "customer_recent_content", "customer_recent_timing"):
        bad = {r["customer_id"] for r in rd(CUR / f"signals/{t}.csv")} - set(reg)
        checked["customer ids resolved"] += 1
        if bad:
            mism.append(f"{t}: customer ids not in customer_registry: {sorted(bad)[:3]}")
    for t in ("customer_need_state", "customer_audience", "customer_features"):
        bad = {r["customer_id"] for r in rd(GOLD / f"{t}.csv")} - set(reg)
        checked["customer ids resolved"] += 1
        if bad:
            mism.append(f"{t}: customer ids not in customer_registry: {sorted(bad)[:3]}")
    return mism, checked


def main():
    rows, issues = column_lineage()
    out = ROOT / "data_model/lineage/downstream_lineage_audit.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("column lineage:", dict(Counter((r["Layer"], r["Class"]) for r in rows)))
    for i in issues[:20]:
        print("  ", i)
    market = [r for r in rd(CUR / "signals/hs_customer_evidence.csv") if r["evidence_source"] == "market"]
    used = sum(r["supports"] in ("true", "false") for r in market)
    print(f"market evidence: {len(market)} rows, {used} with a value, {sum(r['supports'] == 'true' for r in market)} supporting")
    mism, checked = recompute()
    print("values recomputed from curated:", dict(checked))
    print(f"value mismatches: {len(mism)}")
    for m in mism[:20]:
        print("  ", m)
    print(f"{len(rows)} signal and golden columns -> {out.relative_to(ROOT)}; unresolved: {len(issues)}")
    sys.exit(1 if issues or mism else 0)


if __name__ == "__main__":
    main()
