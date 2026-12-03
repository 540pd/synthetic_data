"""Check an HS01 folder against the use case: the 'Benefit engagement' ontology (use_case/HS01.jpeg) and the evidence the
brief (use_case/CPG Golden Signal Brief v6.docx, section 4.1) asks to build into the test data, per seeded variant.

Every line reads base tables (orders, lines, events, sessions, cases, posts) independently of the signal layer, except the
signal-change directions it reports. Baseline = 2026-05..07, window = 2026-08..10 (the extract's phases).
Run: .venv/bin/python scripts/check_hs01_alignment.py [folder under data/, default curated_modified]
"""
import csv, re, sys
from collections import Counter, defaultdict
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / (sys.argv[1] if len(sys.argv) > 1 else "curated_modified")
rd = lambda p: list(csv.DictReader((D / p).open(newline="", encoding="utf-8")))
per = lambda m: "B" if "2026-05" <= m <= "2026-07" else "W" if "2026-08" <= m <= "2026-10" else "C"
FOOD = {"cookies", "chocolate"}

var = {r["customer_id"]: r["seeded_profile"].split()[0] for r in rd("reference/customer_variant.csv")}
VARS = sorted(set(var.values()))
cust = sorted(var)
def by_var(pred):
    c = Counter(var[x] for x in cust if pred(x))
    n = Counter(var.values())
    return "  ".join(f"{v} {c[v]}/{n[v]}" for v in VARS) + f"  | all {sum(c.values())}/{len(cust)}"

prod = {p["product_id"]: p for p in rd("commerce/product.csv")}
pben = defaultdict(set)
for c in rd("commerce/product_claim.csv"):
    if c["benefit_code"]:
        pben[c["product_id"]].add(c["benefit_code"])
look = defaultdict(dict)
for r in rd("reference/benefit_lookup.csv"):
    look[r["source_field"]][r["source_value"]] = r["benefit_code"]

print("=== ONTOLOGY ===")
ind = {r["customer_id"] for r in rd("customer/individual.csv")}
reg = {r["customer_id"] for r in rd("customer/customer_registry.csv")}
rank = {r["customer_id"]: r for r in rd("use_case/customer_use_case_rank.csv") if r["use_case"] == "HS01"}
print("consumer: individuals", len(ind), "registry", len(reg), "ranked", len(rank), "variant", len(var), "all same:", ind == reg == set(rank) == set(var))

attrs = defaultdict(lambda: defaultdict(set))
for a in rd("customer/profile_attribute.csv"):
    attrs[a["customer_id"]][a["attribute_name"]].add(a["attribute_value"])
print("consumer -qualifies-> behaviour (declared balanced_lifestyle):", by_var(lambda x: "balanced_lifestyle" in attrs[x]["declared_preference"]))
print("                                 (declared treats):           ", by_var(lambda x: "treats" in attrs[x]["declared_preference"]))

orders = {o["order_id"]: o for o in rd("commerce/sales_order.csv") if o["order_status"] == "fulfilled" and o["order_type"] == "sale"}
lines = [l for l in rd("commerce/sales_order_line.csv") if l["order_id"] in orders]
events = rd("engagement/digital_event.csv")
sessions = rd("engagement/digital_session.csv")
cases = rd("engagement/service_case.csv")
has = lambda rows: {r["customer_id"] for r in rows}
print("engagement (subclass of behaviour): orders", by_var(lambda x: x in has(orders.values())))
print("                                    web sessions", by_var(lambda x: x in has(sessions)))
print("                                    service cases", by_var(lambda x: x in has(cases)))

# product -categorises-> category ; benefit -qualifies-> product ; category <-> benefit
food = [p for p in prod.values() if p["category"] in FOOD]
print("product -categorises-> category: food products", len(food), "without category:", sum(1 for p in prod.values() if not p["category"]))
print("benefit -qualifies-> product: food products without a benefit:", [p["sku"] for p in food if not pben[p["product_id"]]])
mat = Counter((p["category"], b) for p in food for b in pben[p["product_id"]])
for cat in sorted(FOOD):
    print(f"  category {cat:9} <-> benefit:", {b: mat[(cat, b)] for b in ("pleasure", "balance", "portion_control", "sharing")})

# category response (engagement quantifies): units per category, baseline vs window
cu = defaultdict(Counter)   # (cust, period) -> category -> units
bu = defaultdict(Counter)   # (cust, period) -> benefit -> units
for l in lines:
    o = orders[l["order_id"]]; p = prod[l["product_id"]]; k = (o["customer_id"], per(o["ordered_at"][:7]))
    q = int(float(l["quantity"]))
    if p["category"] in FOOD:
        cu[k][p["category"]] += q
        for b in pben[p["product_id"]]:
            bu[k][b] += q
treat = lambda x, pd: sum(cu[(x, pd)].values())
print("category response: buys treats in baseline AND window (no exit):", by_var(lambda x: treat(x, "B") > 0 and treat(x, "W") > 0))
print("                   window treat units >= 50% of baseline:     ", by_var(lambda x: treat(x, "B") and treat(x, "W") >= 0.5 * treat(x, "B")))
share = lambda x, pd, b: bu[(x, pd)][b] / treat(x, pd) if treat(x, pd) else 0
print("benefit response (orders): balance unit share up B->W:        ", by_var(lambda x: share(x, "W", "balance") > share(x, "B", "balance")))
print("                           portion_control share up B->W:     ", by_var(lambda x: share(x, "W", "portion_control") > share(x, "B", "portion_control")))
print("                           balance OR portion up:             ", by_var(lambda x: share(x, "W", "balance") > share(x, "B", "balance") or share(x, "W", "portion_control") > share(x, "B", "portion_control")))
print("                           pleasure still bought in window:   ", by_var(lambda x: bu[(x, "W")]["pleasure"] > 0))
print("  per variant mean shares B -> W:")
for v in VARS:
    xs = [x for x in cust if var[x] == v]
    f = lambda pd, b: sum(share(x, pd, b) for x in xs) / len(xs)
    print(f"    {v}: " + "  ".join(f"{b} {f('B', b):.2f}->{f('W', b):.2f}" for b in ("pleasure", "balance", "portion_control", "sharing")))
    cats = Counter(); [cats.update(cu[(x, "W")]) for x in xs]
    print(f"        window treat units by category: {dict(cats)}")

cv = defaultdict(Counter)  # (cust, period) -> benefit -> content views
for e in events:
    b = look["content_topic"].get(e["content_topic"])
    if b and e["customer_id"]:
        cv[(e["customer_id"], per(e["event_at"][:7]))][b] += 1
print("benefit response (content): views balance content in window:  ", by_var(lambda x: cv[(x, "W")]["balance"] > 0))
print("                            views pleasure content in window: ", by_var(lambda x: cv[(x, "W")]["pleasure"] > 0))
print("                            balance views up B->W:            ", by_var(lambda x: cv[(x, "W")]["balance"] > cv[(x, "B")]["balance"]))

print("determines (declared balance -> balance or portion response in orders):",
      by_var(lambda x: "balanced_lifestyle" in attrs[x]["declared_preference"] and (share(x, "W", "balance") > share(x, "B", "balance") or share(x, "W", "portion_control") > share(x, "B", "portion_control"))))

print("\n=== BRIEF EVIDENCE ===")
th = rd("intelligence/market_intelligence/search_interest_theme_monthly.csv")
last = "2026-10-01"
print("Google Trends, US, month", last, "(last complete):")
for r in th:
    if r["market_code"] == "US" and r["month"] == last and r["product_category"] in FOOD | {"other"}:
        print(f"   {r['primary_theme']:20} {r['product_category']:10} {r['theme_direction']:10} avg_change_3m {r['avg_change_3m_pts']}")
kw = rd("intelligence/market_intelligence/search_interest_monthly.csv")
print("   keywords:", sorted({(r["keyword"], r["primary_theme"], r["trend_direction"]) for r in kw if r["market_code"] == "US" and r["month"] == last and r["primary_theme"] in ("balance", "mindful_indulgence", "treat_occasion", "self_permission", "restriction")}))

st = rd("intelligence/social_intelligence/social_theme_monthly.csv")
print("Sprinklr social themes, US,", last, ":")
for r in st:
    if r["month"] == last:
        print(f"   {r['signal_theme']:15} {r['product_category']:10} {r['theme_direction']:12} share {r['theme_share_3m']} change {r['change_3m_pts']} posts {r['consumer_posts_3m']}")
raw = next((D / "intelligence/social_intelligence").glob("social_interactions_*.csv"))
posts = list(csv.DictReader(raw.open(newline="", encoding="utf-8")))
words = {"enjoy": r"enjoy", "guilt": r"guilt", "balance": r"balanc", "treat": r"treat", "restriction fatigue": r"restrict|diet|cut out|banned|off-limits|deprive",
         "self-permission": r"permission|allow myself|deserve|no guilt|guilt-free|without guilt"}
cons = [p for p in posts if p["perspective"] == "Consumer"]
text = lambda p: (p["title"] + " " + p["message"]).lower()
print("   consumer posts", len(cons), "mentioning:", {k: sum(1 for p in cons if re.search(rx, text(p))) for k, rx in words.items()})
print("   posts combining enjoyment/treat AND balance/guilt:", sum(1 for p in cons if re.search("enjoy|treat|indulg", text(p)) and re.search("balanc|guilt|mindful", text(p))))
print("   placeholder '{product}' in title/message:", sum(1 for p in posts if "{" in p["title"] + p["message"]))
print("   web sessions arriving from a social post (social_post_ref):", sum(1 for s in sessions if s["social_post_ref"]))

topics_by_sess = defaultdict(set)
for e in events:
    if e["content_topic"] and e["content_topic"] != "product_info":
        topics_by_sess[e["session_id"]].add(e["content_topic"])
cust_topics = defaultdict(set)
sess_c = {s["session_id"]: s["customer_id"] for s in sessions}
for sid, t in topics_by_sess.items():
    cust_topics[sess_c.get(sid)].update(t)
occ = defaultdict(int)
for e in events:
    if e["occasion"] or e["content_topic"] in ("occasion_ideas", "gifting", "recipes"):
        occ[e["customer_id"]] += 1
print("Web/App: indulgence content AND occasion/serving content AND nutrition/balance content:",
      by_var(lambda x: "indulgence" in cust_topics[x] and occ[x] > 0 and cust_topics[x] & {"nutrition", "balance"}))
mix_sess = Counter(sess_c.get(sid) for sid, t in topics_by_sess.items() if "indulgence" in t and t & {"nutrition", "balance", "portion"})
print("         sessions mixing indulgence with nutrition/balance/portion (>=1):", by_var(lambda x: mix_sess[x] > 0))
ws = defaultdict(list)
for s in sessions:
    ws[s["customer_id"]].append(s)
sc = {(r["customer_id"], r["indicator_code"]): r for r in rd("signals/customer_signal_change.csv")}
print("         return visits (>=3 sessions in window):", by_var(lambda x: sum(1 for s in ws[x] if per(s["session_start_at"][:7]) == "W") >= 3))
print("         abandoned cart adds in window:",
      by_var(lambda x: float(sc[(x, "abandoned_cart_adds")]["window_value"] or 0) > 0))

print("Orders: pack-mix shift (indulgent_small_pack_share up):", by_var(lambda x: sc[(x, "indulgent_small_pack_share")]["direction"] in ("up", "increase", "rising")))
print("        directions seen:", Counter(r["direction"] for (c, k), r in sc.items() if k == "indulgent_small_pack_share"))
print("        co-purchase (indulgent with bfy share) directions:", Counter(r["direction"] for (c, k), r in sc.items() if k == "indulgent_with_bfy_share"))
print("        order frequency change (orders_total) directions:", Counter(r["direction"] for (c, k), r in sc.items() if k == "orders_total"))

print("Pega: cases", len(cases), "customers", len(has(cases)), Counter((c["case_type"], c["reason"]) for c in cases))
print("      portion / suitability / comparison cases:", sum(1 for c in cases if re.search("portion|pack_too|suitab|nutrition|sugar|ingredient|compar", c["reason"] + c["reason_category"])))
for k in ("care_suitability_questions", "care_product_questions"):
    print(f"      {k} window>0:", by_var(lambda x: float(sc[(x, k)]["window_value"] or 0) > 0))

ev = Counter((h["customer_id"], h["evidence_code"]) for h in rd("signals/hs_customer_evidence.csv") if h["supports"] == "true")
print("      HS01_CARE_PORTION_QUESTIONS fired:", by_var(lambda x: ev[(x, "HS01_CARE_PORTION_QUESTIONS")] > 0))
print("Keep-out (not 'lower-sugar cookies'): customers whose window shift is portion-led, not balance-led:",
      by_var(lambda x: (share(x, "W", "portion_control") - share(x, "B", "portion_control")) > (share(x, "W", "balance") - share(x, "B", "balance"))))
print("   customers with a balance shift in chocolate (not cookies):",
      by_var(lambda x: any(prod[l["product_id"]]["category"] == "chocolate" and "balance" in pben[l["product_id"]] and orders[l["order_id"]]["customer_id"] == x and per(orders[l["order_id"]]["ordered_at"][:7]) == "W" for l in lines)))
