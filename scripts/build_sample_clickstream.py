"""Generate the web-analytics clickstream raw sample (client cpg_demo) and its seed-manifest rows.

Inputs (stable, versioned):
  Salesforce raw sample (users + contacts)  who can log in, where they live, their persona / HS01 role (seed manifest)
  data/seed/cpg_demo_products.csv           product catalogue (cookies, chocolate, beauty)
  Sprinklr raw sample                       social post ids that social sessions came from
  clickstream raw contract                  delivered leaf paths
Outputs:
  data/sample/.../clickstream_events_20261118_1.ndjson   one event per line, nested, Jan-Jun 2026
  data/seed/seed_manifest.csv                            rows for anonymous visitors (web_analytics / visitor)

Behaviour seeded per HS01 role (Apr-Jun 2026 is the signal window, Jan-Mar the baseline):
  positive          baseline: 1-2 ordinary shop visits with a purchase; window: 4-6 return visits moving between
                    indulgence / occasion, balance and nutrition / portion content, natural-language searches,
                    long engagement, products viewed, at most an abandoned cart - no purchase (no settled path)
  negative_control  restriction_only: nutrition + better-for-you products, purchases (settled)
                    treats_only: indulgence / gifting content, quick indulgent purchases (settled)
                    balance_treats_old: ordinary shopping only, no content mix in the window
  ambiguous         window: return visits mixing sustainability / sourcing, balance and nutrition content (HS04-like)
  background        persona-shaped browsing and buying; lapsed customers stop after February
  anonymous         browsers that never log in (unknown_or_anonymous_visitor persona)
gaClientId is stable per browser across visits; sessionNumber counts that browser's sessions.
Deliberate defects (background records only): a few gaClientId values exported as numbers, a few duplicated events.
Seeded: same inputs -> byte-identical output.

Usage: python scripts/build_sample_clickstream.py
"""
import csv, json, random, sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cpg_demo_baskets as baskets  # noqa: E402
RNG = random.Random(20261118)
SF = ROOT / "data/sample/consumer/user_management/salesforce/user_directory"
OUT = ROOT / "data/sample/consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261118_1.ndjson"
MANIFEST = ROOT / "data/seed/seed_manifest.csv"
HOST = "www.cpg-demo.example"
BASE_START, WINDOW_START, END = date(2026, 1, 2), date(2026, 4, 1), date(2026, 6, 30)
N_ANONYMOUS = 30

# ---------------------------------------------------------------- site map
# path: (title, content_group, content_topic, occasion, page category, page_type, content type)
CONTENT = {
    "/inspiration/treat-yourself-moments": ("Treat yourself moments", "inspiration", "indulgence_treats", "after_dinner", "Chocolate"),
    "/inspiration/mindful-indulgence": ("Mindful indulgence", "inspiration", "mindful_balance", None, "Brand"),
    "/inspiration/balance-not-restriction": ("Balance, not restriction", "inspiration", "mindful_balance", None, "Brand"),
    "/occasions/movie-night-snacks": ("Movie night snacks", "occasions", "indulgence_treats", "tv_evening", "Cookies"),
    "/occasions/coffee-break-treats": ("Coffee break treats", "occasions", "indulgence_treats", "coffee_break", "Cookies"),
    "/occasions/sharing-boxes": ("Sharing boxes", "occasions", "gifting_ideas", "sharing", "Chocolate"),
    "/occasions/gift-ideas": ("Gift ideas", "occasions", "gifting_ideas", "gifting", "Chocolate"),
    "/nutrition/cookies-nutrition": ("Cookies nutrition", "nutrition", "nutrition_facts", None, "Cookies"),
    "/nutrition/chocolate-portion-guide": ("Chocolate portion guide", "nutrition", "portion_guidance", None, "Chocolate"),
    "/nutrition/what-is-in-a-serving": ("What is in a serving", "nutrition", "portion_guidance", None, "Brand"),
    "/nutrition/low-sugar-choices": ("Low sugar choices", "nutrition", "nutrition_facts", None, "Cookies"),
    "/recipes/easy-cookie-recipes": ("Easy cookie recipes", "recipes", "recipes", "sharing", "Cookies"),
    "/sustainability/cocoa-sourcing": ("Cocoa sourcing", "sustainability", "ingredient_sourcing", None, "Chocolate"),
    "/sustainability/our-packaging": ("Our packaging", "sustainability", "sustainability", None, "Brand"),
    "/inspiration/skincare-routine-basics": ("Skincare routine basics", "inspiration", "skincare_routine", None, "Beauty"),
    "/inspiration/daily-sun-care": ("Daily sun care", "inspiration", "sun_care", None, "Beauty"),
}
PAGE_TYPE = {"inspiration": "article", "occasions": "article", "nutrition": "nutrition", "recipes": "recipe", "sustainability": "article"}
INDULGE = ["/inspiration/treat-yourself-moments", "/occasions/movie-night-snacks", "/occasions/coffee-break-treats"]
BALANCE = ["/inspiration/mindful-indulgence", "/inspiration/balance-not-restriction"]
NUTRITION = ["/nutrition/chocolate-portion-guide", "/nutrition/what-is-in-a-serving", "/nutrition/cookies-nutrition"]
RESTRICT = ["/nutrition/low-sugar-choices", "/nutrition/cookies-nutrition"]
GIFTING = ["/occasions/sharing-boxes", "/occasions/gift-ideas", "/inspiration/treat-yourself-moments"]
SOURCING = ["/sustainability/cocoa-sourcing", "/sustainability/our-packaging"]
BEAUTY = ["/inspiration/skincare-routine-basics", "/inspiration/daily-sun-care"]
SEARCH = {
    "hs01": ["is a daily treat ok", "how many cookies is a portion", "snacks for movie night", "treats without guilt",
             "mindful indulgence ideas", "chocolate portion size", "small treat after dinner", "can i still enjoy chocolate"],
    "restrict": ["low sugar cookies", "high protein snack", "sugar free chocolate"],
    "treats": ["chocolate gift box", "best cookies", "chocolate sharing box"],
    "sourcing": ["sustainably sourced chocolate", "what is in your cookies", "balanced snacking", "recyclable packaging"],
    "shop": ["cookies", "dark chocolate", "serum", "sunscreen spf 50", "chocolate"],
}
CAMPAIGNS = {"email": ("newsletter", "spring_treats_newsletter"), "cpc": ("google", "cookies_search_brand"),
             "organic": ("google", None), "none": ("(direct)", None)}

products = list(csv.DictReader((ROOT / "data/seed/cpg_demo_products.csv").open(encoding="utf-8")))
P = {p["sub_brand"]: p for p in products}
INDULGENT = [p for p in products if p["indulgence_tier"] in ("indulgent", "classic")]
WELLNESS = [P["Cookies_SB_Wellness"], P["Chocolate_SB_Classic"]]
BEAUTY_P = [p for p in products if p["category"] == "Beauty"]
FOOD = [p for p in products if p["category"] != "Beauty"]

posts = sorted(({"id": r["post_id"], "msg": r["sn_msg_id"], "platform": r["platform"], "at": r["created_at"][:19]}
                for r in csv.DictReader((ROOT / "data/sample/intelligence/social_intelligence/sprinklr/social_listening/social_interactions_20261118_1.csv").open(encoding="utf-8-sig"))),
               key=lambda x: x["at"])

contacts = {r[0]: r for r in csv.reader((SF / "contact_261119_1.csv").open(encoding="utf-8"))}
c_header = contacts.pop("Id")
ci = {h: i for i, h in enumerate(c_header)}
users = json.loads((SF / "salesforce_user_261119_1.json").read_text(encoding="utf-8"))
manifest = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
seed = {r["source_id"]: r for r in manifest if r["source_system"] == "salesforce"}

# platform user ids (WEB-xxxxx) are frozen in the people seed; people without one get the next free id
people = {r["login_user_id"]: r for r in csv.DictReader((ROOT / "data/seed/cpg_demo_people.csv").open(encoding="utf-8"))}
old_ids = {k: r["web_user_id"] for k, r in people.items() if r["web_user_id"]}


def rdt(d0, d1):
    d = d0 + timedelta(days=RNG.randint(0, (d1 - d0).days))
    return datetime(d.year, d.month, d.day, RNG.randint(6, 22), RNG.randint(0, 59), RNG.randint(0, 59))


def ga_client_id():
    return f"{RNG.randint(100000000, 1999999999)}.{RNG.randint(1735000000, 1751000000)}"


# ---------------------------------------------------------------- people on the site
visitors = []
next_web = max([int(v[4:]) for v in old_ids.values()] + [0]) + 1
for u in sorted((u for u in users if u.get("contactid")), key=lambda x: x["Id"]):
    c = contacts[u["contactid"]]
    s = seed[u["contactid"]]
    note = s["notes"]
    variant = ("restriction_only" if "restriction-only" in note else "treats_only" if "treats only" in note
               else "balance_treats_old" if "2024-25" in note else None)
    if u["Id"] not in old_ids:
        old_ids[u["Id"]] = f"WEB-{next_web:05d}"
        next_web += 1
    devices = [("mobile", "Android", "15", 412.0, 915.0)] if RNG.random() < 0.5 else [("desktop", "Windows", "11", 1920.0, 1080.0)]
    if RNG.random() < 0.35:
        devices.append(("tablet", "Android", "14", 820.0, 1180.0))
    visitors.append({
        "kind": "known", "login": u["Id"], "web_id": old_ids[u["Id"]], "role": s["seed_role"], "variant": variant,
        "persona": s["seed_persona"], "beauty": "beauty" in c[ci["Preferred_Category__c"]],
        "city": c[ci["MailingCity"]], "region": c[ci["MailingState"]],
        "country": "United States" if c[ci["MailingCountryCode"]] in ("US", "") and c[ci["MailingCountry"]] != "Canada" else "Canada",
        "market": "CA" if c[ci["MailingCountry"]] == "Canada" else "US",
        "devices": [{"type": t, "os": o, "osv": v, "w": w, "h": h, "ga": ga_client_id(), "rd": None, "n": 0} for t, o, v, w, h in devices],
        "anon_first": False,
    })
for v in visitors:
    for d in v["devices"]:
        d["rd"] = f"RD-{RNG.randint(10000, 99999)}"
background_known = [v for v in visitors if v["role"] == "none"]
for v in RNG.sample(background_known, 4):  # browse anonymously first, log in on a later visit (identity stitching test)
    v["anon_first"] = True
for i in range(N_ANONYMOUS):
    visitors.append({"kind": "anonymous", "login": None, "web_id": None, "role": "none", "variant": None,
                     "persona": "unknown_or_anonymous_visitor", "beauty": RNG.random() < 0.3,
                     "city": RNG.choice(["Seattle", "Austin", "Chicago", "Atlanta", "Denver", "Boston", "Miami"]),
                     "region": None, "country": "United States", "market": "US",
                     "devices": [{"type": "mobile", "os": "iOS", "osv": "18", "w": 390.0, "h": 844.0, "ga": ga_client_id(),
                                  "rd": None, "n": 0}], "anon_first": False})
REGION = {"Seattle": "WA", "Austin": "TX", "Chicago": "IL", "Atlanta": "GA", "Denver": "CO", "Boston": "MA", "Miami": "FL"}
for v in visitors:
    if v["kind"] == "anonymous":
        v["region"] = REGION[v["city"]]


# ---------------------------------------------------------------- visit plans
BUY = {"shop_buy", "treats_buy", "restrict_buy", "beauty_buy", "hs01_buy", "values_buy"}


def plan(v):
    """List of (start datetime, visit kind, in signal window) for one visitor."""
    role, persona, var = v["role"], v["persona"], v["variant"]
    base = lambda n, k: [(rdt(BASE_START, WINDOW_START - timedelta(days=1)), k) for _ in range(n)]
    win = lambda n, k: [(rdt(WINDOW_START, END), k) for _ in range(n)]
    if role == "positive":  # keeps buying (smaller packs + better-for-you) while exploring without settling
        visits = base(RNG.randint(1, 2), "shop_buy") + win(RNG.randint(3, 4), "hs01_explore") + win(RNG.randint(1, 2), "hs01_buy")
    elif role == "ambiguous":
        visits = base(RNG.randint(0, 1), "shop_buy") + win(RNG.randint(2, 4), "values_explore") + win(1, "values_buy")
    elif role == "negative_control":
        k0, k1 = {"restriction_only": ("treats_buy", "restrict_buy"), "treats_only": ("treats_buy", "treats_buy"),
                  "balance_treats_old": ("shop_buy", "shop_buy")}[var]
        visits = base(RNG.randint(1, 2), k0) + win(RNG.randint(1, 3), k1)
    elif persona == "unknown_or_anonymous_visitor":
        visits = [(rdt(BASE_START, END), RNG.choice(["social_browse", "shop_browse", "content_browse"])) for _ in range(RNG.randint(1, 3))]
    elif persona == "lapsed_customer":
        visits = base(RNG.randint(0, 1), "shop_browse")
    elif persona == "at_risk_customer":
        visits = base(RNG.randint(2, 3), "shop_buy") + [(rdt(WINDOW_START, date(2026, 4, 30)), "shop_browse")]
    elif persona == "socially_influenced_prospect":
        visits = [(rdt(BASE_START, END), "social_browse") for _ in range(RNG.randint(1, 3))]
    else:
        k = "beauty_buy" if v["beauty"] and RNG.random() < 0.5 else (
            "restrict_buy" if persona == "health_and_wellness_seeker" else "treats_buy" if persona == "indulgence_seeker" else "shop_buy")
        visits = [(rdt(BASE_START, END), k if RNG.random() < 0.7 else "shop_browse") for _ in range(RNG.randint(1, 4))]
    return [(t, k, t.date() >= WINDOW_START) for t, k in visits]


def steps(kind, v, window):
    """Ordered page / event steps for one visit: (event, path, extra)."""
    prod = lambda pool: ("view_item", pool["page_path"], {"product": pool})
    content = lambda path: [("page_view", path, {}), ("scroll", path, {"scroll": RNG.choice([50, 75, 90])})]
    if kind == "hs01_explore":
        s = []
        for pool in RNG.sample([INDULGE, BALANCE, NUTRITION], 3)[: RNG.randint(2, 3)]:
            s += content(RNG.choice(pool))
        if RNG.random() < 0.7:
            s.append(("search", "/search", {"term": RNG.choice(SEARCH["hs01"])}))
        sku = RNG.choice(baskets.INDULGENT_SMALL + baskets.WELLNESS)
        s.append(prod(P[sku["sub_brand"]]))
        if RNG.random() < 0.25:  # abandoned cart
            s.append(("add_to_cart", s[-1][1], {"product": P[sku["sub_brand"]], "sku": sku, "qty": 1, "discount": 0.0}))
        return s
    if kind == "values_explore":
        s = content(RNG.choice(SOURCING)) + content(RNG.choice(BALANCE + NUTRITION))
        if RNG.random() < 0.6:
            s.append(("search", "/search", {"term": RNG.choice(SEARCH["sourcing"])}))
        return s + [prod(RNG.choice(FOOD))]
    if kind in BUY:
        lead = {"hs01_buy": lambda: content(RNG.choice(INDULGE + BALANCE)),
                "values_buy": lambda: content(RNG.choice(SOURCING)),
                "restrict_buy": lambda: content(RNG.choice(RESTRICT)) + [("search", "/search", {"term": RNG.choice(SEARCH["restrict"])})],
                "treats_buy": lambda: (content(RNG.choice(GIFTING)) if RNG.random() < 0.6
                                       else [("search", "/search", {"term": RNG.choice(SEARCH["treats"])})]),
                "beauty_buy": lambda: content(RNG.choice(BEAUTY)),
                "shop_buy": lambda: [("page_view", "/shop", {})]}[kind]()
        items = baskets.basket(RNG, v["role"], v["variant"], v["persona"], window, beauty=(kind == "beauty_buy"))
        cart = []
        for sku, qty, disc in items:
            p = P[sku["sub_brand"]]
            cart += [prod(p), ("add_to_cart", p["page_path"], {"product": p, "sku": sku, "qty": qty, "discount": disc})]
        return lead + cart + [("purchase", "/checkout", {"basket": items})]
    if kind == "content_browse":
        return content(RNG.choice(INDULGE + GIFTING + BEAUTY)) + [("page_view", "/shop", {})]
    if kind == "social_browse":
        return [("page_view", RNG.choice(INDULGE + GIFTING), {}), prod(RNG.choice(products))]
    s = [("page_view", "/shop", {})]
    if RNG.random() < 0.5:
        s.append(("search", "/search", {"term": RNG.choice(SEARCH["shop"])}))
    return s + [prod(RNG.choice(products))]


# ---------------------------------------------------------------- events
def kv(pairs):
    return [{"key": k, "value": None if val is None else str(val)} for k, val in pairs if val is not None]


def page_block(path, prod, referrer, market):
    if path in CONTENT:
        title, group, topic, occasion, cat = CONTENT[path]
        ctype, ptype, name, sub, brand = "content", PAGE_TYPE[group], title, None, "CPG Demo" if cat == "Brand" else f"Brand_{cat}"
        if cat == "Beauty":
            brand = "Brand_Serum" if "skincare" in path else "Brand_Sunscreen"
    elif path.startswith("/products/"):
        title, group, topic, occasion, cat = prod["product_name"], "product", "product_range", None, prod["category"]
        ctype, ptype, name, sub, brand = "product", "product_detail", prod["product_name"], prod["sub_brand"], prod["brand"]
    else:
        label = {"/shop": "Shop", "/search": "Search results", "/checkout": "Checkout"}[path]
        title, group, topic, occasion, cat = label, "shop", "product_range", None, "Brand"
        ctype = {"/shop": "listing", "/search": "search", "/checkout": "checkout"}[path]
        ptype = {"/shop": "product_listing", "/search": "search_results", "/checkout": "checkout"}[path]
        name, sub, brand = label, None, "CPG Demo"
    page = {"pageUrl": f"https://{HOST}{path}", "pageTitle": f"{title} | CPG Demo", "pageReferrer": referrer, "pagePath": path,
            "pageHostname": HOST, "pageLanguage": "en-CA" if market == "CA" else "en-US",
            "pageLoadTime": round(RNG.uniform(0.6, 3.2), 2), "pageContentType": ctype, "pageName": name, "environment": "production"}
    props = kv([("brand", brand), ("market", market), ("category", cat), ("sub_brand", sub), ("content_group", group),
                ("content_topic", topic), ("occasion", occasion)])
    return page, props, ptype


events, anon_rows = [], []
visit_no, event_no = 0, 0
for v in visitors:
    visits = plan(v)
    if v["anon_first"] and len(visits) < 2:  # needs a later logged-in visit to be stitchable
        visits += [(t, "shop_browse", t.date() >= WINDOW_START) for t in (rdt(BASE_START, END) for _ in range(2 - len(visits)))]
    visits = sorted(visits, key=lambda x: x[0])
    for vi, (start, kind, window) in enumerate(visits):
        dev = RNG.choice(v["devices"])
        if v["anon_first"] and vi < 2:  # same browser anonymous first, then logged in: stitchable by gaClientId
            dev = v["devices"][0]
        dev["n"] += 1
        visit_no += 1
        logged_in = v["kind"] == "known" and not (v["anon_first"] and vi == 0)
        medium = ("social" if kind == "social_browse" else "email" if kind in ("shop_buy", "treats_buy") and RNG.random() < 0.4
                  else RNG.choice(["organic", "organic", "none", "cpc"]))
        post = None
        if medium == "social":
            cand = [p for p in posts if p["at"] < start.strftime("%Y-%m-%d %H:%M:%S")]
            post = RNG.choice(cand[-25:] or posts[:5])
            source, campaign, content, referrer = post["platform"].lower(), "social_listening_amplify", post["id"], f"https://{post['platform'].lower()}.com/"
        else:
            source, campaign = CAMPAIGNS[medium]
            content = f"EMAIL_{campaign.upper()}" if medium == "email" else None
            referrer = {"organic": "https://www.google.com/", "cpc": "https://www.google.com/"}.get(medium)
        plan_steps = steps(kind, v, window)
        session = {"startTime": start.strftime("%Y-%m-%d %H:%M:%S+00:00"), "sessionNumber": dev["n"], "source": source,
                   "medium": medium, "campaign": campaign, "content": content, "firstPage": plan_steps[0][1],
                   "firstTimeUser": dev["n"] == 1}
        ts = start
        deep = kind in ("hs01_explore", "values_explore")
        for si, (ev, path, extra) in enumerate(plan_steps):
            event_no += 1
            prod = extra.get("product")
            page, pprops, ptype = page_block(path, prod, referrer if si == 0 else f"https://{HOST}{plan_steps[si - 1][1]}", v["market"])
            dwell = RNG.randint(45000, 210000) if deep and path in CONTENT else RNG.randint(4000, 40000)
            eprops = [("page_type", ptype)]
            if ev == "search":
                eprops += [("search_term", extra["term"]), ("results_count", RNG.randint(0, 14))]
            if ev == "scroll":
                eprops += [("percent_scrolled", extra["scroll"])]
            if ev in ("page_view", "scroll") and path in CONTENT:
                eprops += [("content_id", path.split("/")[-1])]
            if prod:
                eprops += [("product_id", prod["sub_brand"]), ("product_name", prod["product_name"]), ("category", prod["category"]),
                           ("product_family", prod["brand"]), ("order_product_key", prod["product_key"]),
                           ("price", prod["price_usd"]), ("currency", "CAD" if v["market"] == "CA" else "USD")]
            if ev == "add_to_cart":
                sku = extra["sku"]
                eprops = [x for x in eprops if x[0] != "price"] + [
                    ("sku", sku["sku"]), ("item_variant", sku["pack_size"]), ("price", sku["list_price_usd"]), ("quantity", extra["qty"])]
                if extra["discount"]:
                    eprops += [("coupon", baskets.PROMO_CODE), ("discount", f"{extra['discount']:.2f}")]
            if ev == "purchase":
                items = extra["basket"]
                total = sum(float(sk["list_price_usd"]) * q - d for sk, q, d in items)
                eprops += [("transaction_id", f"WEBORD-{event_no:06d}"), ("value", f"{total:.2f}"),
                           ("currency", "CAD" if v["market"] == "CA" else "USD")]
                if baskets.promo_code(items):
                    eprops += [("coupon", baskets.PROMO_CODE)]
            if si == 0 and post:
                eprops += [("social_post_id", post["id"]), ("social_message_id", post["msg"]), ("social_platform", post["platform"])]
            eprops += [("engagement_time_msec", dwell)]
            cat = {"page_view": "navigation", "scroll": "engagement", "search": "discovery", "view_item": "discovery",
                   "add_to_cart": "commerce", "purchase": "commerce"}[ev]
            purposes = [("analytics", True), ("personalization", True), ("advertising", RNG.random() < 0.7)]
            e = {
                "event_ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "userId": v["web_id"] if logged_in else None, "customerId": v["web_id"] if logged_in else None,
                "gaClientId": dev["ga"], "visitId": f"VIS-{visit_no:07d}", "eventId": f"EVT-{event_no:08d}",
                "rdUserId": dev["rd"], "eventName": ev, "eventCategory": cat, "eventHitCount": 1,
                "ingestion_ts": (ts + timedelta(seconds=RNG.randint(20, 90))).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "session": session, "page": page,
                "device": {"browser": "Safari" if dev["os"] == "iOS" else "Chrome", "browserversion": "18.1" if dev["os"] == "iOS" else "130.0",
                           "deviceType": dev["type"], "os": dev["os"], "osVersion": dev["osv"], "screenHeight": dev["h"], "screenWidth": dev["w"]},
                "geo": {"country": v["country"], "region": v["region"], "city": v["city"]},
                "userProperties": kv([("userid", v["login"] if logged_in else None)]),
                "eventProperties": kv(eprops),
                "consents": {"status": "granted" if all(c for _, c in purposes) else "partial",
                             "vendors": [{"name": "Analytics Platform", "isConsented": True, "id": "vendor-analytics"}],
                             "purposes": [{"name": n, "isConsented": c, "id": f"purpose-{n}"} for n, c in purposes]},
                "pageProperties": pprops,
            }
            events.append((v, e))
            ts += timedelta(milliseconds=dwell + RNG.randint(1000, 8000))
    if v["kind"] == "anonymous":
        anon_rows.append(v["devices"][0]["ga"])

# deliberate defects on background (role none) records only
bg = [i for i, (v, e) in enumerate(events) if v["role"] == "none"]
numeric_ga = set(RNG.sample(bg, 12))
dupes = set(RNG.sample(bg, 6))
lines = []
for i, (v, e) in enumerate(sorted(events, key=lambda x: x[1]["event_ts"])):
    if i in numeric_ga:
        e = {**e, "gaClientId": float(e["gaClientId"])}
    lines.append(json.dumps(e, ensure_ascii=False))
    if i in dupes:
        lines.append(json.dumps(e, ensure_ascii=False))
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

# seed manifest: replace this generator's rows (anonymous visitors), keep everything else
cols = list(manifest[0].keys())
rows = [r for r in manifest if r["source_system"] != "web_analytics"]
rows += [{"client_id": "cpg_demo", "source_system": "web_analytics", "source_object": "visitor", "source_id": ga,
          "use_case": "none", "seed_role": "none", "alternative_use_case": "", "seed_persona": "unknown_or_anonymous_visitor",
          "expected_understanding_need": "", "expected_brand_act": "", "notes": "Anonymous browser (gaClientId); never logs in."}
         for ga in anon_rows]
with MANIFEST.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

by_role = defaultdict(lambda: [0, 0])
for v, e in events:
    by_role[v["role"] if v["kind"] == "known" else "anonymous"][0] += 1
print(f"events={len(lines)} (incl. {len(dupes)} duplicates) visits={visit_no} known visitors={len(visitors) - N_ANONYMOUS} anonymous={N_ANONYMOUS}")
print("events by role:", {k: v[0] for k, v in by_role.items()})
print(f"deliberate defects: numeric gaClientId={len(numeric_ga)}, duplicated events={len(dupes)}, anonymous-then-login visitors=4")
