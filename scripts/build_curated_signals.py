"""Build the curated SIGNAL tables from the curated domain tables (definitions: data_model/signal_model/).

Reads only curated domain tables (data/curated/customer|engagement|commerce), the content topic catalogue, the
indicator and evidence catalogues, and the curated Google Trends tables (market context). Never raw, harmonized or
the seed manifest. Writes data/curated/signals/<table>.csv:
  customer_web_activity_monthly, customer_content_theme_monthly, customer_purchase_monthly,
  customer_purchase_mix_monthly, customer_signal_change, hs_customer_evidence
Formulas and rules come from the catalogues (indicator formulas and evidence rules are evaluated from their text).
Output validated against data_model/data_schema/curated/signals/*.schema.json; deterministic.

Usage: python scripts/build_curated_signals.py      (run after scripts/build_curated_domain.py)
"""
import csv, json, re, statistics
from collections import Counter, defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

from harmonize import write_valid_and_quarantine

ROOT = Path(__file__).resolve().parent.parent
CUR = ROOT / "data" / "curated"
SM = ROOT / "data_model" / "signal_model"
meta = json.loads((SM / "tables.json").read_text(encoding="utf-8"))
P = meta["parameters"]
AS_OF = P["as_of_date"]


def _months_back(as_of, n0, n1):
    """Calendar months n0..n1 back from the month of as_of (1 = the month before), oldest first, as 'YYYY-MM'."""
    y, m = int(as_of[:4]), int(as_of[5:7])
    out = []
    for k in range(n1, n0 - 1, -1):
        yy, mm = y, m - k
        while mm < 1:
            yy, mm = yy - 1, mm + 12
        out.append(f"{yy:04d}-{mm:02d}")
    return out


# window = the 3 complete months before as_of's month; baseline = the 3 months before the window
WINDOW, BASELINE = _months_back(AS_OF, 1, 3), _months_back(AS_OF, 4, 6)
BASELINE_PERIOD, WINDOW_PERIOD = f"{BASELINE[0]}..{BASELINE[-1]}", f"{WINDOW[0]}..{WINDOW[-1]}"
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}
QUESTION_WORDS = {"is", "how", "can", "what", "why", "should", "does", "which"}

rd = lambda p: list(csv.DictReader((CUR / p).open(encoding="utf-8")))
num = lambda v: float(v) if v not in ("", None) else 0.0
catalog = {r["content_topic"]: (r["signal_theme"] or "none") for r in
           csv.DictReader((ROOT / "data_model/domain_model/engagement/content_topic_catalog.csv").open(encoding="utf-8"))}

# ---------------------------------------------------------------- attribution: curated rows carry customer_id (identity stage)


def nl_search(term):
    w = (term or "").lower().split()
    return len(w) >= 4 or (bool(w) and w[0] in QUESTION_WORDS)


# ---------------------------------------------------------------- web: sessions + events
sessions = {s["session_id"]: s for s in rd("engagement/digital_session.csv")}
events = defaultdict(list)
for e in rd("engagement/digital_event.csv"):
    events[e["session_id"]].append(e)
key_tier = {p["product_group_key"]: p["indulgence_tier"] for p in rd("commerce/product.csv")}   # views carry the product key
key_cat = {p["product_group_key"]: p["category"] for p in rd("commerce/product.csv")}
unbought_views = defaultdict(Counter)   # (customer, month) -> category -> product views in visits with no purchase (HS05)
web = defaultdict(lambda: defaultdict(float))
theme = defaultdict(lambda: defaultdict(float))
theme_sessions = defaultdict(set)
post_theme = {"sprinklr.post_id:" + r["social_post_id"]: r["signal_theme"] for r in rd("intelligence/social_intelligence/social_post.csv")}
for sid, s in sessions.items():
    cust = s["customer_id"]                              # stamped by the curated domain from the identity stage
    if not cust:
        continue
    k = (cust, s["session_start_at"][:7])
    evs = events[sid]
    content = [e for e in evs if e["content_group"] in CONTENT_GROUPS]
    themes = {catalog.get(e["content_topic"], "none") for e in content} - {"none"}
    w = web[k]
    w["sessions"] += 1
    w["_days"] = w.get("_days", set()) | {s["session_start_at"][:10]}
    if "self_care" in themes:                     # ISO week of a visit with self-care content (repeated learning)
        w["_care_weeks"] = w.get("_care_weeks", set()) | {date.fromisoformat(s["session_start_at"][:10]).isocalendar()[:2]}
    w["returning_sessions"] += s["is_first_session"] == "false"
    w["anonymous_sessions"] += not any(e["login_ref"] for e in evs)
    w["content_sessions"] += bool(content)
    w["content_views"] += sum(e["event_type"] == "page_view" for e in content)
    w["beginner_content_views"] += sum(e["event_type"] == "page_view" and e.get("content_level") == "beginner" for e in content)
    w["occasion_content_views"] += sum(e["event_type"] == "page_view" and e["content_topic"] == "occasion_ideas" for e in content)
    w["content_engaged_seconds"] += sum(num(e["engagement_time_ms"]) for e in content) / 1000
    w["_topics"] = w.get("_topics", set()) | {e["content_topic"] for e in content if e["content_topic"]}
    w["multi_theme_sessions"] += len(themes) >= 2
    w["searches"] += sum(e["event_type"] == "search" for e in evs)
    w["natural_language_searches"] += sum(e["event_type"] == "search" and nl_search(e["search_term"]) for e in evs)
    w["product_views"] += sum(e["event_type"] == "view_item" for e in evs)
    w["cart_adds"] += sum(e["event_type"] == "add_to_cart" for e in evs)
    bought = any(e["event_type"] == "purchase" for e in evs)
    if not bought:
        unbought_views[k].update(key_cat.get(e["product_key"]) for e in evs if e["event_type"] == "view_item")
    w["abandoned_cart_adds"] += 0 if bought else sum(e["event_type"] == "add_to_cart" for e in evs)
    viewed = {key_tier.get(e["product_key"]) for e in evs if e["event_type"] == "view_item"}
    w["tier_comparison_sessions"] += {"indulgent", "better_for_you"} <= viewed
    w["comparison_sessions"] += not bought and len({e["product_key"] for e in evs if e["event_type"] == "view_item"}) >= 2   # weighing products (HS09)
    w["purchase_sessions"] += any(e["event_type"] == "purchase" for e in evs)
    w["social_values_post_sessions"] += post_theme.get(s["social_post_ref"]) == "values"          # came from a Sprinklr post on the theme
    w["social_self_care_post_sessions"] += post_theme.get(s["social_post_ref"]) == "self_care"
    w["social_wellness_post_sessions"] += post_theme.get(s["social_post_ref"]) == "wellness"
    w["brand_campaign_sessions"] += s["campaign"] in ("monthly_newsletter", "social_amplify")   # the brand's own campaigns (HS08)
    w["campaign_wellness_sessions"] += bool(s["campaign"] or s["social_post_ref"]) and "wellness" in themes   # campaign content on the niche (HS06)
    w["tradition_content_views"] += sum(e["event_type"] == "page_view" and e["content_topic"] in ("recipes", "gifting") for e in content)
    w["_as_of"] = max(w.get("_as_of", ""), s["as_of_date"])
    for e in content:
        th = catalog.get(e["content_topic"], "none")
        t = theme[k + (th,)]
        t["content_views"] += e["event_type"] == "page_view"
        t["engaged_seconds"] += num(e["engagement_time_ms"]) / 1000
        theme_sessions[k + (th,)].add(sid)
        t["_mix"] = t.get("_mix", set()) | ({sid} if themes - {th} and th != "none" else set())
        t["_as_of"] = max(t.get("_as_of", ""), e["as_of_date"])

web_rows = []
for (cust, month), w in sorted(web.items()):
    web_rows.append({"customer_id": cust, "month": month, **{c: int(w[c]) for c in (
        "sessions", "returning_sessions", "anonymous_sessions", "content_sessions", "content_views", "beginner_content_views", "occasion_content_views", "multi_theme_sessions",
        "searches", "natural_language_searches", "product_views", "cart_adds", "abandoned_cart_adds", "comparison_sessions",
        "tier_comparison_sessions", "purchase_sessions", "social_values_post_sessions", "social_self_care_post_sessions",
        "social_wellness_post_sessions", "campaign_wellness_sessions", "brand_campaign_sessions", "tradition_content_views")},
        "active_days": len(w["_days"]), "self_care_weeks": len(w.get("_care_weeks", ())), "content_engaged_seconds": round(w["content_engaged_seconds"], 1),
        "distinct_content_topics": len(w.get("_topics", ())),
        "conversion_session_share": round(w["purchase_sessions"] / w["sessions"], 4), "as_of_date": w["_as_of"]})
month_views = defaultdict(float)
for (cust, month, th), t in theme.items():
    month_views[(cust, month)] += t["content_views"]
theme_rows = [{"customer_id": c, "month": m, "signal_theme": th, "content_views": int(t["content_views"]),
               "engaged_seconds": round(t["engaged_seconds"], 1), "sessions_with_theme": len(theme_sessions[(c, m, th)]),
               "sessions_mixing_themes": len(t.get("_mix", ())),
               "share_of_content_views": round(t["content_views"] / month_views[(c, m)], 4) if month_views[(c, m)] else 0.0,
               "as_of_date": t["_as_of"]} for (c, m, th), t in sorted(theme.items())]

# ---------------------------------------------------------------- commerce: orders + lines + products
products = {p["product_id"]: p for p in rd("commerce/product.csv")}
sourcing = {c["product_id"] for c in rd("commerce/product_claim.csv") if c["claim_type"] == "sourcing"}
# HS07 claim kinds (CQ 7): compatibility = carries a "contains" ingredient claim (nuts, raisins); convenience = snack packs
contains_claim = {c["product_id"] for c in rd("commerce/product_claim.csv") if c["claim"].startswith("contains_")}
snack_pack_claim = {c["product_id"] for c in rd("commerce/product_claim.csv") if c["claim"] == "snack_packs"}
FOOD = ("cookies", "chocolate")
lines = defaultdict(list)
for l in rd("commerce/sales_order_line.csv"):
    lines[l["order_id"]].append(l)
buy = defaultdict(lambda: defaultdict(float))
mix = defaultdict(lambda: defaultdict(float))
mix_orders = defaultdict(set)
BALANCE_QUESTION_REASONS = {"product_comparison", "ingredients_nutrition"}   # how a treat compares; what is in it (not price)
PREFERENCE_REASONS = {"did_not_suit", "skin_reaction", "changed_mind"}   # the product did not fit the person (vs service failures)
seen_sku, seen_sub = defaultdict(set), defaultdict(set)      # per customer, in order time: first purchase vs repeat
cust_tz = {}                                                  # the customer's own time zone (web login), for local order times (HS10)
for lg in rd("customer/login.csv"):
    if lg["customer_id"] and lg["time_zone"]:
        cust_tz.setdefault(lg["customer_id"], lg["time_zone"])
for o in sorted(rd("commerce/sales_order.csv"), key=lambda o: o["ordered_at"]):
    if o["order_status"] == "cancelled":
        continue
    cust = o["customer_id"]
    if not cust:
        continue
    k = (cust, o["ordered_at"][:7])
    ls = [(l, products[l.get("ordered_product_id") or l["product_id"]]) for l in lines[o["order_id"]]]   # what the customer chose (not a substitute)
    tiers = {p["indulgence_tier"] for _, p in ls}
    b = buy[k]
    if o.get("order_type") in ("return", "credit") and o.get("return_reason") == "out_of_stock":
        b["refund_amount"] += -num(o["total_amount"])    # wanted but not shipped: spend nets, preference (units, mix) does not
        b["spend"] += num(o["total_amount"])
        b["out_of_stock_units"] += -sum(num(l["quantity"]) for l, _ in ls)
        b["return_orders"] += 1
        b["_as_of"] = max(b.get("_as_of", ""), o["as_of_date"])
        continue
    if o.get("order_type") in ("return", "credit"):      # reduction order: nets spend and units in its own month, never an order
        qty = -sum(num(l["quantity"]) for l, _ in ls)
        b["return_orders"] += 1
        b["returned_units"] += qty
        b["preference_returned_units"] += qty if o.get("return_reason") in PREFERENCE_REASONS else 0
        b["refund_amount"] += -num(o["total_amount"])
        b["spend"] += num(o["total_amount"])
        b["units"] -= qty
        b["_as_of"] = max(b.get("_as_of", ""), o["as_of_date"])
        for l, p in ls:
            mk = k + (p["category"], p["brand"], p["indulgence_tier"], p["pack_size"])
            mix[mk]["units"] += num(l["quantity"])
            mix[mk]["spend"] += num(l["line_amount"])
            mix[mk]["_as_of"] = max(mix[mk].get("_as_of", ""), o["as_of_date"])
        continue
    b["orders"] += 1
    b["substituted_lines"] += sum(str(l.get("is_substitution")).lower() == "true" for l, _ in ls)
    b["spend"] += num(o["total_amount"])
    b["units"] += sum(num(l["quantity"]) for l, _ in ls)
    b[f"{o['sales_channel']}_orders"] += 1
    local = datetime.fromisoformat(o["ordered_at"].replace("Z", "+00:00")).astimezone(ZoneInfo(cust_tz.get(cust, "America/New_York")))
    b["late_orders"] += local.hour >= 21 or local.hour < 6            # placed late at night, local time
    b["weekend_orders"] += local.weekday() >= 5
    b["promotion_orders"] += bool(o["promotion_code"])
    b["indulgent_orders"] += "indulgent" in tiers
    subs = {p["sub_brand"] for _, p in ls}
    b["new_sub_brands"] += len(subs - seen_sub[cust])
    b["repeat_sku_lines"] += sum(p["sku"] in seen_sku[cust] for _, p in ls)
    seen_sub[cust] |= subs
    seen_sku[cust] |= {p["sku"] for _, p in ls}
    b["family_pack_orders"] += any(p["pack_size"] == "family" for _, p in ls)
    b["small_format_snack_orders"] += any(p["pack_size"] in ("mini", "single") and p["category"] in ("cookies", "chocolate") for _, p in ls)
    b["indulgent_small_pack_units"] += sum(num(l["quantity"]) for l, p in ls if p["indulgence_tier"] == "indulgent" and p["pack_size"] in ("mini", "single"))
    b["indulgent_large_pack_units"] += sum(num(l["quantity"]) for l, p in ls if p["indulgence_tier"] == "indulgent" and p["pack_size"] in ("sharing", "family"))
    b["better_for_you_units"] += sum(num(l["quantity"]) for l, p in ls if p["indulgence_tier"] == "better_for_you")
    b["indulgent_with_better_for_you_orders"] += {"indulgent", "better_for_you"} <= tiers
    b["better_for_you_orders"] += "better_for_you" in tiers
    b["sourcing_claim_units"] += sum(num(l["quantity"]) for l, p in ls if p["product_id"] in sourcing)
    food = [(l, p) for l, p in ls if p["category"] in FOOD]                     # the ritual's products (HS07)
    b["treat_orders"] += bool(tiers & {"indulgent", "classic"})
    b["food_units"] += sum(num(l["quantity"]) for l, _ in food)
    b["food_spend"] += sum(num(l["line_amount"]) for l, _ in food)
    b["contains_free_units"] += sum(num(l["quantity"]) for l, p in food if p["product_id"] not in contains_claim)
    b["convenience_units"] += sum(num(l["quantity"]) for l, p in food if p["product_id"] in snack_pack_claim or p["pack_size"] in ("single", "mini"))
    b["_as_of"] = max(b.get("_as_of", ""), o["as_of_date"])
    for l, p in ls:
        mk = k + (p["category"], p["brand"], p["indulgence_tier"], p["pack_size"])
        mix[mk]["units"] += num(l["quantity"])
        mix[mk]["spend"] += num(l["line_amount"])
        mix[mk]["_as_of"] = max(mix[mk].get("_as_of", ""), o["as_of_date"])
        mix_orders[mk].add(o["order_id"])
COUNT_COLS = ("orders", "web_orders", "app_orders", "late_orders", "weekend_orders", "customer_care_orders", "promotion_orders", "indulgent_orders", "treat_orders",
              "indulgent_with_better_for_you_orders", "better_for_you_orders", "family_pack_orders", "small_format_snack_orders",
              "new_sub_brands", "repeat_sku_lines", "return_orders", "substituted_lines")
buy_rows = [{"customer_id": c, "month": m, **{x: int(b[x]) for x in COUNT_COLS}, "spend": round(b["spend"], 2),
             **{x: b[x] for x in ("units", "indulgent_small_pack_units", "indulgent_large_pack_units", "better_for_you_units",
                                  "sourcing_claim_units", "food_units", "contains_free_units", "convenience_units", "returned_units", "preference_returned_units", "out_of_stock_units")}, "refund_amount": round(b["refund_amount"], 2), "food_spend": round(b["food_spend"], 2),
             "as_of_date": b["_as_of"]} for (c, m), b in sorted(buy.items())]
base_cat = defaultdict(lambda: defaultdict(float))
for (c, m, cat, _, _, _), v in mix.items():
    if m in BASELINE:
        base_cat[c][cat] += v["units"]
FAVOURITE_SHARE = 0.6        # a clear favourite: at least 60% of the customer's baseline units
favourite = {c: max(v, key=lambda k: (v[k], k)) for c, v in base_cat.items()}
favourite = {c: k for c, k in favourite.items() if base_cat[c][k] >= FAVOURITE_SHARE * sum(base_cat[c].values())}
for r in buy_rows:
    fav = favourite.get(r["customer_id"])
    r["favourite_category_orders"] = len(set().union(*[o for (c, m, cat, _, _, _), o in mix_orders.items()
                                                      if c == r["customer_id"] and m == r["month"] and cat == fav])) if fav else 0
for r in web_rows:        # looking at the favourite's products without buying them (HS05 reconsidering)
    fav = favourite.get(r["customer_id"])
    r["favourite_unbought_views"] = unbought_views[(r["customer_id"], r["month"])][fav] if fav else 0
mix_rows = [{"customer_id": c, "month": m, "category": cat, "brand": brand, "indulgence_tier": tier, "pack_size": pack,
             "orders": len(mix_orders[k]), "units": v["units"], "spend": round(v["spend"], 2), "as_of_date": v["_as_of"]}
            for k, v in sorted(mix.items()) for (c, m, cat, brand, tier, pack) in [k]]

# ---------------------------------------------------------------- consumer care: service cases (Pega)
PRODUCT_QUALITY_REASONS = {"taste_changed", "bloom"}     # the product itself disappointed
SERVICE_FAILURE_REASONS = {"melted", "stale"}            # quality reasons caused by the order's journey (heat, age)
CREDIT_FAILURE_REASONS = {"damaged_in_transit", "missing_item", "wrong_item", "melted", "quality_issue"}   # Salesforce credit reasons
by_sku = {p["sku"]: p for p in products.values()}
care = defaultdict(Counter)
failures = {}       # (customer, order number or case) -> [month, on the favourite, as_of]: one failure, whether reported or refunded


def note_failure(cust, key, month, fav, as_of):
    f = failures.setdefault((cust, key), [month, False, as_of])
    f[0], f[1] = min(f[0], month), f[1] or fav
for c in rd("engagement/service_case.csv"):
    if not c["customer_id"]:
        continue                                       # consumers not in the CRM: no customer
    k = (c["customer_id"], c["opened_at"][:7])
    s = care[k]
    p = by_sku.get(c["product_sku"]) or {}
    s["cases"] += 1
    s["open_cases"] += c["status"] in ("open", "pending")      # withdrawn cases are closed
    s["reopened_cases"] += int(c["reopen_count"] or 0) > 0     # resolved, then reopened: the first fix failed
    if c["case_type"] == "complaint":
        s["complaints"] += 1
        s[f"{c['reason_category']}_complaints"] += 1
        # a failure of the order (delivery, or arriving melted / stale) vs a complaint about the product itself
        if c["reason_category"] == "delivery" or c["reason"] in SERVICE_FAILURE_REASONS:
            on_fav = p.get("category") is not None and p.get("category") == favourite.get(c["customer_id"])
            note_failure(c["customer_id"], c["order_number_ref"] or "case:" + c["case_id"], c["opened_at"][:7], on_fav, c["as_of_date"])
            if c["last_reopened_at"]:                          # the fix failed (e.g. the refund never arrived): a second failure, when reopened
                note_failure(c["customer_id"], "reopen:" + c["case_id"], c["last_reopened_at"][:7], on_fav, c["as_of_date"])
        s["favourite_quality_complaints"] += (c["reason"] in PRODUCT_QUALITY_REASONS and p.get("category") is not None
                                              and p.get("category") == favourite.get(c["customer_id"]))
        s["large_pack_packaging_complaints"] += c["reason_category"] == "packaging" and p.get("pack_size") in ("family", "sharing")
    elif c["case_type"] == "enquiry" and c["reason_category"] in ("product_information", "price"):
        s["product_questions"] += 1
        s["favourite_questions"] += p.get("category") is not None and p.get("category") == favourite.get(c["customer_id"])
        s["niche_questions"] += p.get("indulgence_tier") == "better_for_you"                 # about a better-for-you product (HS06)
        s["balance_questions"] += c["reason"] in BALANCE_QUESTION_REASONS   # treat vs lighter version, sugar, nutrition (HS01)
    elif c["case_type"] == "enquiry" and c["reason_category"] == "sustainability":
        s["sourcing_questions"] += 1
    elif c["case_type"] == "enquiry" and c["reason_category"] == "suitability":
        s["suitability_questions"] += 1
    elif c["case_type"] == "enquiry" and c["reason_category"] == "case_status":
        s["follow_ups"] += 1                                   # the consumer chasing an earlier case
    elif c["case_type"] == "compliment":
        s["compliments"] += 1
    care_as_of = c["as_of_date"]
# a service failure is a fact about the order: also counted when only its refund is known (the case may not be tied to the customer)
order_no = {o["order_id"]: o["order_number"] for o in rd("commerce/sales_order.csv")}
for o in rd("commerce/sales_order.csv"):
    if o["order_type"] == "credit" and o["return_reason"] in CREDIT_FAILURE_REASONS and o["customer_id"]:
        fav = any(products.get(l.get("ordered_product_id") or l["product_id"], {}).get("category") == favourite.get(o["customer_id"])
                  for l in lines[o["order_id"]])
        note_failure(o["customer_id"], order_no.get(o["original_order_id"]) or o["order_id"], o["ordered_at"][:7], fav, o["as_of_date"])
for (cid, _), (m, fav, as_of) in failures.items():
    s = care[(cid, m)]
    s["service_failures"] += 1
    s["favourite_service_failures"] += fav
    care_as_of = as_of
service_rows = [{"customer_id": cid, "month": m, **{x: int(s[x]) for x in ("cases", "complaints", "delivery_complaints", "quality_complaints",
                 "packaging_complaints", "service_failures", "favourite_service_failures", "product_questions", "favourite_questions", "niche_questions", "balance_questions", "favourite_quality_complaints", "large_pack_packaging_complaints",
                 "sourcing_questions", "suitability_questions", "compliments", "follow_ups", "reopened_cases", "open_cases")},
                 "as_of_date": care_as_of} for (cid, m), s in sorted(care.items())]

# ---------------------------------------------------------------- indicators: 3 vs 3 months
TABLES = {"customer_web_activity_monthly": web_rows, "customer_content_theme_monthly": theme_rows, "customer_purchase_monthly": buy_rows,
          "customer_purchase_mix_monthly": mix_rows, "customer_service_monthly": service_rows}
indicators = list(csv.DictReader((SM / "indicator_catalog.csv").open(encoding="utf-8")))


def period_value(ind, cust, months):
    """Evaluate an indicator formula over a set of months: sum(col) [/ 60] | sum(col where c = v) | sum(a) / sum(b) | sum(a) / sum(a + b)."""
    rows = [r for r in TABLES[ind["source_table"]] if r["customer_id"] == cust and r["month"] in months]

    def total(expr):   # rounded so float summation order (Python 3.9 on Glue vs 3.12) never changes a result
        m = re.fullmatch(r"(\w+) where (\w+) = (\w+)", expr.strip())
        if m:
            return round(sum(num(r[m.group(1)]) for r in rows if r[m.group(2)] == m.group(3)), 6)
        return round(sum(sum(num(r[c.strip()]) for c in expr.split("+")) for r in rows), 6)

    ms = re.fullmatch(r"mix_shift\(([\w;]+), (\w+)\)", ind["formula"])
    if ms:  # total variation distance between the baseline and window mix (0 = same mix, 1 = nothing in common)
        if months == BASELINE:
            return 0.0
        keys, val = ms.group(1).split(";"), ms.group(2)
        def dist(period):
            d = defaultdict(float)
            for r in TABLES[ind["source_table"]]:
                if r["customer_id"] == cust and r["month"] in period:
                    d[tuple(r[k] for k in keys)] += num(r[val])
            tot = sum(d.values())
            return {k: v / tot for k, v in d.items()} if tot else None
        b, w = dist(BASELINE), dist(WINDOW)
        return None if b is None or w is None else round(sum(abs(b.get(k, 0) - w.get(k, 0)) for k in set(b) | set(w)) / 2, 4)
    rb = re.fullmatch(r"ritual_brand\((\w+), (\w+) = (\w+), (\w+)\)", ind["formula"])
    if rb:   # HS02: the brands bought in the established format (e.g. pack_size = family) in the baseline. Baseline: their
        # units in any format; window: their units in other formats (the ritual's brand kept in a new form)
        key, fld, est, val = rb.groups()
        own = [r for r in TABLES[ind["source_table"]] if r["customer_id"] == cust]
        ritual = {r[key] for r in own if r["month"] in BASELINE and r[fld] == est and num(r[val]) > 0}
        if months == BASELINE:
            return round(sum(num(r[val]) for r in own if r["month"] in BASELINE and r[key] in ritual), 2)
        return round(sum(num(r[val]) for r in own if r["month"] in months and r[key] in ritual and r[fld] != est), 2)
    g = re.fullmatch(r"gap_return\((\w+), (\d+)\)", ind["formula"])
    if g:   # sequence over baseline + window: activity, then >= n consecutive empty months, then a return in the window
        if months == BASELINE:
            return 0
        by_month = {r["month"]: num(r[g.group(1)]) for r in TABLES[ind["source_table"]] if r["customer_id"] == cust}
        seq = [by_month.get(m, 0) for m in BASELINE + WINDOW]
        n, nb = int(g.group(2)), len(BASELINE)
        for k in range(nb, len(seq)):                       # a return month in the window ...
            last = max((i for i in range(k) if seq[i] > 0), default=None)
            if seq[k] > 0 and any(seq[:nb]) and last is not None and k - last - 1 >= n:   # ... after n+ empty months
                return 1
        return 0
    parts = re.findall(r"sum\(([^)]*)\)", ind["formula"])
    if " / sum(" in ind["formula"]:
        den = total(parts[1])
        minimum = num(ind["min_denominator"])          # indicator_catalog: a share needs 3 orders / units / sessions, a ratio 1
        return round(total(parts[0]) / den, 4) if den >= minimum else None       # too little data -> insufficient
    v = total(parts[0])
    m = re.search(r"\)\s*/\s*(\d+)$", ind["formula"])
    return round(v / float(m.group(1)), 2) if m else v


MIN_POPULATION = 5   # fewer comparable customers than this -> no seasonal adjustment (expected change 0)


def comparable(ind, b, w):
    """Customers whose change can be judged: shares with values in both periods; counts active in both periods."""
    return (b is not None and w is not None) if ind["value_type"] in ("share", "ratio") else bool(b) and bool(w)


def direction(ind, b, w, expected=0.0):
    """new / stopped / no_activity / insufficient_data on raw activity; rising / declining / stable on the change
    beyond `expected` (the seasonal baseline) for seasonally adjusted indicators."""
    thr = float(ind["threshold"])
    if ind["value_type"] in ("share", "ratio"):
        if b is None or w is None:
            return "insufficient_data"
    else:
        if not b and not w:
            return "no_activity"
        if not b:
            return "new"
        if not w:
            return "stopped"
    ch = (w - b) - expected
    return "rising" if ch >= thr else "declining" if ch <= -thr else "stable"


active = sorted({r["customer_id"] for t in TABLES.values() for r in t if r["month"] in BASELINE + WINDOW})
values = {(cust, ind["indicator_code"]): (period_value(ind, cust, BASELINE), period_value(ind, cust, WINDOW))
          for cust in active for ind in indicators}
# seasonal baseline: the median change of comparable customers over the same months, per indicator
expected_change = {}
for ind in indicators:
    if ind["seasonal_adjust"] != "true":
        continue
    changes = [w - b for (c, code), (b, w) in values.items() if code == ind["indicator_code"] and comparable(ind, b, w)]
    expected_change[ind["indicator_code"]] = round(statistics.median(changes), 4) if len(changes) >= MIN_POPULATION else 0.0
change_rows = []
for cust in active:
    for ind in indicators:
        code = ind["indicator_code"]
        b, w = values[(cust, code)]
        ch = round(w - b, 4) if b is not None and w is not None else None
        exp = expected_change.get(code)
        change_rows.append({"customer_id": cust, "indicator_code": code, "source_domain": ind["source_domain"],
                            "baseline_value": b, "window_value": w, "change": ch, "expected_change": exp,
                            "excess_change": round(ch - exp, 4) if ch is not None and exp is not None else ch,
                            "seasonal_adjusted": code in expected_change,
                            "direction": direction(ind, b, w, exp or 0.0), "threshold": float(ind["threshold"]),
                            "baseline_period": BASELINE_PERIOD, "window_period": WINDOW_PERIOD, "as_of_date": AS_OF})
print("seasonal baseline (expected change, window vs baseline):", {k: v for k, v in expected_change.items()})

# ---------------------------------------------------------------- Hidden Signals evidence
evidence = list(csv.DictReader((SM / "hs_evidence_catalog.csv").open(encoding="utf-8")))
chg = {(r["customer_id"], r["indicator_code"]): r for r in change_rows}
has_source = {d: {r["customer_id"] for r in TABLES[t] if r["month"] in BASELINE + WINDOW}
              for d, t in (("web", "customer_web_activity_monthly"), ("orders", "customer_purchase_monthly"))}
contact_of = {r["customer_id"]: r["id_value"] for r in rd("customer/customer_identity_map.csv")
              if r["is_anchor"] == "true" and r["id_namespace"] == "salesforce.contact_id"}
prefs = defaultdict(list)                       # every profile attribute, per contact
for a in rd("customer/profile_attribute.csv"):
    prefs[a["individual_id"].split(":")[-1]].append(a)
country = {cp["individual_id"].split(":")[-1]: cp["country_code"] for cp in rd("customer/contact_point.csv")
           if cp["channel"] == "postal_address" and cp["usage"] == "mailing"}
trends = [r for r in rd("intelligence/market_intelligence/search_interest_theme_monthly.csv") if r["month"].startswith(WINDOW[-1])]
bought_cats = defaultdict(set)                  # the categories a customer bought in baseline or window: market context is read per category
for r in mix_rows:
    if r["month"] in BASELINE + WINDOW and r["units"]:
        bought_cats[r["customer_id"]].add(r["category"])
BALANCE_FAMILY = ("balance", "mindful_indulgence", "self_permission")
talk = [r for r in rd("intelligence/social_intelligence/social_theme_monthly.csv") if r["month"].startswith(WINDOW[-1])]


def niche(rows):
    """HS06 market context in one category (Trends or Sprinklr): the wellness theme rising, restriction not rising."""
    d = {r.get("primary_theme") or r.get("signal_theme"): r["theme_direction"] for r in rows}
    return d.get("wellness") == "rising" and d.get("restriction") != "rising"


def on_the_go(rows):
    """HS02 market context in one category (Trends): portable / on-the-go interest rising, treat occasions holding."""
    d = defaultdict(list)
    for r in rows:
        d[r["primary_theme"]].append(r["theme_direction"])
    return "rising" in d["on_the_go"] and all(x in ("stable", "rising") for x in d["treat_occasion"])


def ritual_talk(rows):
    """HS02 conversation in one category (Sprinklr): ritual nostalgia / 'no time' talk rising."""
    return {r["signal_theme"]: r["theme_direction"] for r in rows}.get("ritual") == "rising"


def routine_start(rows):
    """HS03 market context in one category (Trends): beginner / starter routine searches rising."""
    return any(r["primary_theme"] == "routine_start" and r["theme_direction"] == "rising" for r in rows)


def treat_occasion_holds(rows):
    """HS05 market context in one category (Trends): treat-occasion interest holding (stable or rising)."""
    return any(r["primary_theme"] == "treat_occasion" and r["theme_direction"] in ("stable", "rising") for r in rows)


def treat_talk_holds(rows):
    """HS05 conversation in one category (Sprinklr): treat-occasion talk holding (stable or rising)."""
    return {r["signal_theme"]: r["theme_direction"] for r in rows}.get("treat_occasion") in ("stable", "rising")


def values_search(rows):
    """HS04 market context in one category (Trends): sourced / fair-trade / recyclable searches rising."""
    return any(r["primary_theme"] == "values" and r["theme_direction"] == "rising" for r in rows)


def values_talk(rows):
    """HS04 conversation in one category (Sprinklr): sourcing / fair-trade talk rising."""
    return {r["signal_theme"]: r["theme_direction"] for r in rows}.get("values") == "rising"


def tradition(rows):
    """HS07 market context in one category (Trends): occasion-adaptation searches rising."""
    return any(r["primary_theme"] == "tradition" and r["theme_direction"] == "rising" for r in rows)


MARKET_RULE = {"HS07_MARKET_TRADITION": ("trends", tradition), "HS05_MARKET_TREAT_OCCASION_HOLDS": ("trends", treat_occasion_holds), "HS05_SOCIAL_TREAT_TALK_HOLDS": ("talk", treat_talk_holds),
               "HS04_MARKET_VALUES_SEARCH": ("trends", values_search), "HS04_SOCIAL_VALUES_TALK": ("talk", values_talk),
               "HS03_MARKET_ROUTINE_START": ("trends", routine_start), "HS02_MARKET_ON_THE_GO": ("trends", on_the_go), "HS02_SOCIAL_RITUAL_TALK": ("talk", ritual_talk),
               "HS01_MARKET_BALANCE_RISING": ("trends", None), "HS01_SOCIAL_BALANCE_TALK": ("talk", None),
               "HS06_MARKET_NICHE_RISING": ("trends", niche), "HS06_SOCIAL_NICHE_TALK": ("talk", niche)}   # rule functions set below


def social_hs01(rows):
    """HS01 conversation in one category: balance talk rising, treat talk not declining, restriction talk not rising."""
    d = {r["signal_theme"]: r["theme_direction"] for r in rows}
    return d.get("balance") == "rising" and d.get("treat_occasion") not in ("declining", None) and d.get("restriction") != "rising"


def market_hs01(rows):
    """HS01 market context in one category: a balance-family theme rising, treat occasions stable or rising, restriction not rising."""
    d = defaultdict(list)
    for r in rows:
        d[r["primary_theme"]].append(r["theme_direction"])
    return (any(x == "rising" for th in BALANCE_FAMILY for x in d[th]) and bool(d["treat_occasion"])
            and all(x in ("stable", "rising") for x in d["treat_occasion"]) and "rising" not in d["restriction"])


def eval_rule(rule, cust):
    """window(x) / baseline(x) / direction(x) / change(x) (excess change), comparisons, 'in (a; b)', AND / OR -> Python, evaluated on this customer."""
    vals = {}

    def val(kind, code):
        r = chg.get((cust, code))
        v = None if r is None else (r["direction"] if kind == "direction" else r["excess_change"] if kind == "change"
                                    else r[f"{kind}_value"])
        vals[f"{kind}({code})"] = v
        return f"V[{kind + '(' + code + ')'!r}]"
    expr = re.sub(r"(window|baseline|direction|change)\((\w+)\)", lambda m: val(m.group(1), m.group(2)), rule)
    expr = re.sub(r"in \(([^)]*)\)", lambda m: "in (" + ", ".join(repr(x.strip()) for x in m.group(1).split(";")) + ",)", expr)
    expr = re.sub(r"(?<![<>=!])=(?!=)\s*(\w+)", r"== '\1'", expr).replace(" AND ", " and ").replace(" OR ", " or ")
    if any(v is None for v in vals.values()):
        return None, vals
    return bool(eval(expr, {"__builtins__": {}}, {"V": vals})), vals  # noqa: S307 - expression built only from the catalogue


ev_rows = []
for cust in active:
    cid = contact_of.get(cust)
    for e in evidence:
        src = e["evidence_source"]
        if src in ("web", "orders", "care", "identity"):
            supports, vals = eval_rule(e["rule"], cust)
            data = "web" if src == "identity" else src            # identity (the Salesforce link) is observed through web visits
            if src != "care" and cust not in has_source[data]:    # no web / order data -> unknown; no care case is a real "no"
                supports = None
            observed = "; ".join(f"{k}={v}" for k, v in vals.items())
            prov = f"curated.signals.customer_signal_change[{e['indicators'].replace(';', ', ')}]"
        elif src == "profile" and "has the favourite category" in e["rule"]:
            # catalogue rule: "profile_attribute <name> has the favourite category": the current declared value includes the
            # customer's favourite (>= 60% of baseline units), whenever it was declared (HS05: the attachment is still declared)
            attr = re.search(r"profile_attribute (\w+) has", e["rule"]).group(1)
            held = {a["attribute_value"] for a in prefs.get(cid, []) if a["attribute_name"] == attr}
            fav = favourite.get(cust)
            supports = None if not cid else bool(fav) and fav in held
            observed = f"{attr}=" + ";".join(sorted(held)) + f"; favourite={fav or 'none'}" if cid else "no contact (anonymous customer)"
            prov = f"curated.customer.profile_attribute[individual_id=salesforce:Contact:{cid}]" if cid else "none"
        elif src == "profile":
            # catalogue rule: "profile_attribute <name> has a AND b OR c with valid_from in the window" -> any OR-group fully present
            attr, terms = re.search(r"profile_attribute (\w+) has (.+?) with valid_from in the window", e["rule"]).groups()
            recent = {a["attribute_value"] for a in prefs.get(cid, []) if a["attribute_name"] == attr and a["valid_from"][:7] in WINDOW}
            groups = [{x.strip() for x in g.split(" AND ")} for g in terms.split(" OR ")]
            supports = None if not cid else (bool(recent) if terms.strip() == "any value" else any(g <= recent for g in groups))
            observed = f"{attr}(window)=" + ";".join(sorted(recent)) if cid else "no contact (anonymous customer)"
            prov = f"curated.customer.profile_attribute[individual_id=salesforce:Contact:{cid}]" if cid else "none"
        else:
            mkt, cats = country.get(cid), sorted(bought_cats.get(cust, ()))
            src_, fn_ = MARKET_RULE[e["evidence_code"]]
            fn_ = fn_ or (social_hs01 if src_ == "talk" else market_hs01)
            social_ = src_ == "talk"
            rows = [r for r in (talk if social_ else trends) if r["market_code"] == mkt]
            if not rows:
                supports, observed = None, f"no market data for {mkt or 'unknown market'}"
            elif not cats:
                supports, observed = None, f"market={mkt}; no purchases in baseline or window (no category to read the market for)"
            else:
                per = {c: fn_([r for r in rows if r["product_category"] == c]) for c in cats}
                supports = any(per.values())
                observed = f"market={mkt}; " + "; ".join(f"{c}={'yes' if v else 'no'}" for c, v in per.items())
            table_ = "social_intelligence.social_theme_monthly" if social_ else "market_intelligence.search_interest_theme_monthly"
            prov = (f"curated.intelligence.{table_}[market_code={mkt}, month={WINDOW[-1]}, "
                    f"product_category in ({', '.join(cats) or 'none'})]")
        ev_rows.append({"customer_id": cust, "use_case": e["use_case"], "evidence_code": e["evidence_code"], "evidence_source": src,
                        "evidence_level": e["evidence_level"], "brief_requirement": e["brief_requirement"], "observed_value": observed,
                        "supports": supports, "is_counter_evidence": e["is_counter_evidence"] == "true",
                        "evidence_strength": e["strength"], "provenance": prov,
                        "as_of_date": AS_OF})

# ---------------------------------------------------------------- write + validate
produced = {"customer_web_activity_monthly": web_rows, "customer_content_theme_monthly": theme_rows,
            "customer_purchase_monthly": buy_rows, "customer_purchase_mix_monthly": mix_rows, "customer_service_monthly": service_rows,
            "customer_signal_change": change_rows, "hs_customer_evidence": ev_rows}
schemas = {t: json.loads((ROOT / "data_model/data_schema/curated/signals" / f"{t}.schema.json").read_text()) for t in produced}
summary = write_valid_and_quarantine(produced, schemas, lambda t: CUR / "signals" / f"{t}.csv", CUR / "signals" / "_quarantine")
for t, s in summary.items():
    print(f"{t:32} rows={s['rows']:5} quarantined={s['quarantined']:3}")
