"""Use-case customer stories from the curated layer only (signal tables excluded).

For every use case HS01-HS10: two customers from the use case's audience (seeded positive profile first, users 1 and 2),
and for each one: who they are (customer, individual, contact point, login, loyalty, consent, identity), what they
declared (profile_attribute), what they did in the baseline (May-Jul) vs the window (Aug-Oct) read straight from the
curated domain tables (sales_order, sales_order_line, product, product_claim, digital_session, digital_event,
service_case), a window timeline of the rows that matter, and the market context (search_interest_theme_monthly,
social_theme_monthly, social_post). Each use case opens with which curated tables and columns its evidence reads
(data_model/use_case_mapping/curated_table_use_case_map.csv).

Golden customer_audience is read only to choose the two customers. Nothing under data/curated/signals is read.

Usage: python scripts/build_use_case_customer_stories.py   -> docs/reference/generated/use_case_customer_stories.md
"""
import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/reference/generated/use_case_customer_stories.md"
CUR = "data/curated"
rd = lambda p: list(csv.DictReader((ROOT / p).open(encoding="utf-8")))
N_PER_UC = 2


def by_cust(path):
    d = defaultdict(list)
    for r in rd(path):
        d[r["customer_id"]].append(r)
    return d


# ---- curated domain + intelligence (no signals) -------------------------------------------------------------------
registry = {r["customer_id"]: r for r in rd(f"{CUR}/customer/customer_registry.csv")}
individual = {r["customer_id"]: r for r in rd(f"{CUR}/customer/individual.csv")}
contact = by_cust(f"{CUR}/customer/contact_point.csv")
login = by_cust(f"{CUR}/customer/login.csv")
loyalty = by_cust(f"{CUR}/customer/loyalty_membership.csv")
consent = by_cust(f"{CUR}/customer/consent.csv")
attrs = by_cust(f"{CUR}/customer/profile_attribute.csv")
idmap = by_cust(f"{CUR}/customer/customer_identity_map.csv")
orders = by_cust(f"{CUR}/commerce/sales_order.csv")
lines = defaultdict(list)
for r in rd(f"{CUR}/commerce/sales_order_line.csv"):
    lines[r["order_id"]].append(r)
product = {r["product_id"]: r for r in rd(f"{CUR}/commerce/product.csv")}
claims = defaultdict(list)
for r in rd(f"{CUR}/commerce/product_claim.csv"):
    claims[r["product_id"]].append(r["claim"] or r["claim_type"])
sessions = by_cust(f"{CUR}/engagement/digital_session.csv")
events = by_cust(f"{CUR}/engagement/digital_event.csv")
cases = by_cust(f"{CUR}/engagement/service_case.csv")
posts = {r["social_post_id"]: r for r in rd(f"{CUR}/intelligence/social_intelligence/social_post.csv")}
search_theme = rd(f"{CUR}/intelligence/market_intelligence/search_interest_theme_monthly.csv")
social_theme = rd(f"{CUR}/intelligence/social_intelligence/social_theme_monthly.csv")

# ---- catalogues ---------------------------------------------------------------------------------------------------
uc_cat = {r["use_case"]: r for r in rd("data_model/signal_model/use_case_catalog.csv")}
uc_model = {r["Use case"]: r for r in rd("data_model/data_model_csv/16_use_cases.csv")}
ev_cat = defaultdict(list)
for e in rd("data_model/signal_model/hs_evidence_catalog.csv"):
    ev_cat[e["use_case"]].append(e)
ucmap = defaultdict(list)
for r in rd("data_model/use_case_mapping/curated_table_use_case_map.csv"):
    ucmap[(r["use_case"], r["evidence"])].append(r)
seed = {r["source_id"]: r for r in rd("data/seed/seed_manifest.csv")}
audience = defaultdict(list)
for a in rd("data/golden/customer_audience.csv"):
    audience[a["use_case"]].append(a)

def spec_story(pid):
    """The profile spec's header comment (datagen/specs), as the plain-language story of what the profile does."""
    f = next((ROOT / "datagen/specs").glob(f"{pid}_*.yaml"), None)
    if not f:
        return ""
    head = []
    for l in f.read_text(encoding="utf-8").splitlines()[1:]:
        if not l.startswith("#"):
            break
        head.append(l.lstrip("# ").strip())
    return " ".join(head).strip()


AS_OF = date.fromisoformat(next(iter(registry.values()))["as_of_date"])


def months_back(n_from, n_to):
    out = []
    for k in range(n_to, n_from - 1, -1):
        y, m = AS_OF.year, AS_OF.month - k
        while m <= 0:
            y, m = y - 1, m + 12
        out.append(f"{y:04d}-{m:02d}")
    return out


# the curated signals' own windows: as_of 2026-11-2x -> window Aug-Oct, baseline May-Jul
WINDOW, BASELINE = months_back(1, 3), months_back(4, 6)
period = lambda ts: "B" if ts[:7] in BASELINE else "W" if ts[:7] in WINDOW else None
mname = lambda ms: f"{date.fromisoformat(ms[0] + '-01'):%b}–{date.fromisoformat(ms[-1] + '-01'):%b %Y}"


def pick(uc):
    """Two audience members; the use case's seeded positive profile first, then by profile user number."""
    pos = [p.split()[0] for p in uc_model[uc]["Seeded profiles"].split(";") if "(positive)" in p]
    cand = []
    for a in audience[uc]:
        reg = registry.get(a["customer_id"], {})
        s = seed.get(reg.get("anchor_value", ""), {})
        cand.append((s.get("profile_id", "") not in pos, s.get("profile_id", "~"), int(s.get("profile_user") or 99),
                     a["customer_id"], s))
    cand.sort()
    return [(c[3], c[4]) for c in cand[:N_PER_UC]]


def esc(v):
    return str(v).replace("|", "/").replace("\n", " ")


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return out


def age(bd):
    if not bd:
        return ""
    b = date.fromisoformat(bd)
    return AS_OF.year - b.year - ((AS_OF.month, AS_OF.day) < (b.month, b.day))


# ---- per-customer sections ----------------------------------------------------------------------------------------
def who(c, s):
    reg, ind = registry[c], individual.get(c, {})
    cps = contact[c]
    email = next((p for p in cps if p["channel"] == "email" and p["is_primary"] == "true"), {})
    phone = next((p for p in cps if p["channel"] == "phone" and p["usage"] == "mobile"),
                 next((p for p in cps if p["channel"] == "phone"), {}))
    addr = next((p for p in cps if p["channel"] == "postal_address"), {})
    lg = login[c][0] if login[c] else {}
    ly = loyalty[c][0] if loyalty[c] else {}
    opt = sorted({f'{x["channel"]}/{x["purpose"]}' for x in consent[c] if x["status"] == "opt_in"})
    out_ = sorted({f'{x["channel"]}/{x["purpose"]}' for x in consent[c] if x["status"] == "opt_out"})
    ns = Counter(x["id_namespace"] for x in idmap[c])
    rows = [
        ("customer_id", c, "customer_registry"),
        ("Customer type / anchor", f'{reg["customer_type"]}; {reg["anchor_namespace"]} = {reg["anchor_value"]}', "customer_registry"),
        ("Seeded as", f'{s.get("profile_id", "")} user {s.get("profile_user", "")} – {s.get("notes", "")} ({s.get("seed_role", "")})', "seed manifest (test data only)"),
        ("Name", ind.get("full_name", "(anonymous)"), "individual"),
        ("Born / age / gender", f'{ind.get("birth_date", "")} / {age(ind.get("birth_date"))} / {ind.get("gender_identity", "")}' if ind else "", "individual"),
        ("Language / acquired via", f'{ind.get("preferred_language", "")} / {ind.get("acquisition_channel", "")}' if ind else "", "individual"),
        ("Customer since", ind.get("source_created_at", reg["first_seen_at"])[:10], "individual / customer_registry"),
        ("Lives in", f'{addr.get("city", "")}, {addr.get("state_code", "")} {addr.get("postal_code", "")}, {addr.get("country_code", "")}' if addr else "", "contact_point"),
        ("Email", (email.get("email_address", "") + (f' (bounced {email["bounced_at"][:10]}: {email["bounce_reason"]})' if email.get("is_bounced") == "true" else "")) if email else "", "contact_point"),
        ("Phone", phone.get("phone_number", ""), "contact_point"),
        ("Web login", f'{lg.get("username", "")}; registered {lg.get("registered_at", "")[:10]}; last login {lg.get("last_login_at", "")[:10]}; {lg.get("time_zone", "")}' if lg else "none", "login"),
        ("Loyalty", f'{ly.get("program_code", "")} {ly.get("member_status", "")}, tier {ly.get("tier", "")}, {ly.get("points_balance", "")} points, enrolled {ly.get("enrolled_at", "")}' if ly else "not a member", "loyalty_membership"),
        ("Consent opt-in / opt-out", f'{", ".join(opt) or "-"} / {", ".join(out_) or "-"}', "consent"),
        ("Identifiers linked", f'{reg["identifier_count"]} ({", ".join(f"{k} ×{v}" for k, v in sorted(ns.items()))}); browsers {reg["browser_count"]}', "customer_identity_map"),
    ]
    return table(["Detail", "Value", "Curated table"], [r for r in rows if r[1]])


def declared(c):
    rows = [(a["attribute_group"], a["attribute_name"], a["attribute_value"], a["valid_from"][:10],
             "in window" if period(a["valid_from"]) == "W" else "") for a in attrs[c]]
    if not rows:
        return ["No profile attributes."]
    return table(["Group", "Attribute", "Value", "Valid from", ""], sorted(rows))


def line_products(o):
    return [(l, product.get(l["product_id"], {})) for l in lines[o["order_id"]]]


def behaviour(c):
    """Baseline vs window, counted straight from curated rows."""
    B, W = Counter(), Counter()
    cnt = {"B": B, "W": W}
    for o in orders[c]:
        p = period(o["ordered_at"])
        if not p or o["is_deleted"] == "true" or o["order_status"] == "cancelled":
            continue
        k = cnt[p]
        if o["order_type"] == "return":
            k["Returns (sales_order.order_type = return)"] += 1
            if o["return_reason"]:
                k[f'  return reason: {o["return_reason"]}'] += 1
            continue
        k["Orders"] += 1
        k["Spend (sales_order.total_amount)"] += float(o["total_amount"] or 0)
        k[f'  channel: {o["sales_channel"]}'] += 1
        if o["promotion_code"]:
            k["  orders with a promotion code"] += 1
        for l, pr in line_products(o):
            q = int(float(l["quantity"] or 0))
            k["Units"] += q
            k[f'  units – {pr.get("category", "?")} / {pr.get("indulgence_tier", "?")} / {pr.get("pack_size", "?")}'] += q
            if claims.get(l["product_id"]):
                k["  units with a product claim"] += q
            if l["is_substitution"] == "true":
                k["  substituted lines"] += 1
    for s_ in sessions[c]:
        p = period(s_["session_start_at"])
        if not p:
            continue
        k = cnt[p]
        k["Web sessions (digital_session)"] += 1
        if s_["is_first_session"] == "false":
            k["  returning sessions"] += 1
        if s_["social_post_ref"]:
            post = posts.get(s_["social_post_ref"], {})
            k[f'  sessions from a social post: {post.get("signal_theme", s_["social_post_ref"])}'] += 1
    for e in events[c]:
        p = period(e["event_at"])
        if not p:
            continue
        k = cnt[p]
        et = e["event_type"]
        if et == "page_view" and e["content_topic"] and e["content_group"] not in ("shop", "product", ""):
            k[f'  content views: {e["content_topic"]}'] += 1
        elif et == "search":
            k["  searches"] += 1
        elif et == "view_item":
            k["  product views"] += 1
        elif et == "add_to_cart":
            k["  cart adds"] += 1
        elif et == "purchase":
            k["  web purchases"] += 1
    for cs in cases[c]:
        p = period(cs["opened_at"])
        if not p:
            continue
        cnt[p]["Service cases (service_case)"] += 1
        cnt[p][f'  {cs["case_type"]}: {cs["reason_category"]}'] += 1
    keys = sorted(set(B) | set(W), key=lambda k: (order_key(k), k))
    fmt = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    rows = [(k, fmt(B.get(k, 0)), fmt(W.get(k, 0))) for k in keys]
    return table(["Measure (curated rows)", f"Baseline {mname(BASELINE)}", f"Window {mname(WINDOW)}"], rows) if rows else ["No activity in baseline or window."]


SECTION = ["Orders", "Spend", "Units", "  channel", "  orders with", "  units", "  substituted", "Returns", "  return reason",
           "Web sessions", "  returning", "  sessions from", "  content", "  searches", "  product", "  cart", "  web",
           "Service", "  "]


def order_key(k):
    return next((i for i, s in enumerate(SECTION) if k.startswith(s)), len(SECTION))


def timeline(c):
    ev = []
    for o in orders[c]:
        if period(o["ordered_at"]) != "W" or o["is_deleted"] == "true":
            continue
        prods = "; ".join(f'{int(float(l["quantity"] or 0))}× {pr.get("product_name", l["product_id"])}'
                          f' [{pr.get("indulgence_tier", "")}, {pr.get("pack_size", "")}'
                          f'{", " + "/".join(claims[l["product_id"]]) if claims.get(l["product_id"]) else ""}]'
                          f'{" (substitute)" if l["is_substitution"] == "true" else ""}'
                          for l, pr in line_products(o))
        extra = [o["sales_channel"], f'{o["total_amount"]} {o["currency"]}']
        if o["promotion_code"]:
            extra.append(f'promo {o["promotion_code"]}')
        if o["order_type"] == "return":
            extra.append(f'RETURN ({o["return_reason"]})')
        ev.append((o["ordered_at"], "sales_order / line", f'Order {o["order_number"]}: {prods or "-"} ({", ".join(extra)})'))
    for s_ in sessions[c]:
        if period(s_["session_start_at"]) == "W" and s_["social_post_ref"]:
            post = posts.get(s_["social_post_ref"], {})
            ev.append((s_["session_start_at"], "digital_session + social_post",
                       f'Visit from {s_["traffic_source"]} post {s_["social_post_ref"]} '
                       f'(theme {post.get("signal_theme", "?")}, {post.get("sentiment_label", "")}) landing {s_["landing_page_path"]}'))
    for e in events[c]:
        if period(e["event_at"]) != "W":
            continue
        if e["event_type"] == "page_view" and e["content_topic"] and e["content_group"] not in ("shop", "product", ""):
            ev.append((e["event_at"], "digital_event",
                       f'Read {e["content_group"]} content "{e["content_topic"]}"{" (" + e["occasion"] + ")" if e["occasion"] else ""}'
                       f'{", level " + e["content_level"] if e["content_level"] else ""} {e["page_path"]}'))
        elif e["event_type"] == "search":
            ev.append((e["event_at"], "digital_event", f'Searched "{e["search_term"]}" ({e["search_results_count"]} results)'))
    for cs in cases[c]:
        if period(cs["opened_at"]) == "W":
            ev.append((cs["opened_at"], "service_case",
                       f'{cs["case_type"]} via {cs["channel"]} – {cs["reason_category"]}/{cs["reason"]}: "{cs["verbatim"]}" '
                       f'→ {cs["resolution"]} ({cs["status"]}{", reopened " + cs["reopen_count"] + "×" if cs["reopen_count"] not in ("", "0") else ""})'))
    ev.sort()
    if not ev:
        return ["Nothing notable in the window."]
    return table(["When", "Curated table", "What happened"], [(t[:10], src, txt) for t, src, txt in ev])


def bought_categories(c):
    cats = set()
    for o in orders[c]:
        if period(o["ordered_at"]):
            cats |= {product.get(l["product_id"], {}).get("category") for l in lines[o["order_id"]]}
    return {x for x in cats if x}


def market(c, uc):
    country = next((p["country_code"] for p in contact[c] if p["channel"] == "postal_address" and p["country_code"]), "")
    if not country:
        country = next((s_["market"] for s_ in sessions[c] if s_["market"]), "")
    last = WINDOW[-1]
    cats = bought_categories(c)
    themes = {"HS01": {"balance", "mindful_indulgence", "self_permission", "treat_occasion", "restriction"},
              "HS06": {"wellness", "restriction"}}.get(uc)
    rows = []
    for r in search_theme:
        if r["market_code"] == country and r["month"][:7] == last and r["product_category"] in cats and (not themes or r["primary_theme"] in themes):
            rows.append(("Google Trends (search_interest_theme_monthly)", r["product_category"], r["primary_theme"], r["theme_direction"],
                         f'rising {r["rising_keyword_count"]}/{r["keyword_count"]} keywords, avg 3m change {r["avg_change_3m_pts"]} pts'))
    for r in social_theme:
        if r["market_code"] == country and r["month"][:7] == last and r["product_category"] in cats and (not themes or r["signal_theme"] in themes):
            rows.append(("Sprinklr (social_theme_monthly)", r["product_category"], r["signal_theme"], r["theme_direction"],
                         f'share {r["theme_share_3m"]}, 3m change {r["change_3m_pts"]} pts, {r["consumer_posts_3m"]} consumer posts'))
    if not rows:
        return [f"No market rows for market {country or '?'} in {last} for the categories bought ({', '.join(sorted(cats)) or 'none'})."]
    return [f"Market {country}, {last}, categories the customer bought ({', '.join(sorted(cats))}):", ""] + \
        table(["Source", "Category", "Theme", "Direction", "Detail"], sorted(rows))


# ---- document -----------------------------------------------------------------------------------------------------
md = ["# Use-case customer stories (curated layer)", "",
      f"Two customers per use case, told only from the curated domain and intelligence tables — no signal tables. "
      f"Baseline = {mname(BASELINE)}, window = {mname(WINDOW)} (the same periods the signals use), as of {AS_OF}. "
      "Customers are the first two members of the use case's audience (golden customer_audience), seeded positive profile first. "
      "Generated by scripts/build_use_case_customer_stories.py; do not edit by hand.", ""]
md += ["## Contents", ""] + [f"- [{uc} — {uc_cat[uc]['name']}](#{uc.lower()})" for uc in sorted(uc_cat)] + [""]

for uc in sorted(uc_cat):
    u, m = uc_cat[uc], uc_model[uc]
    md += [f'<a id="{uc.lower()}"></a>', f"## {uc} — {u['name']}", "",
           f"**Signal type:** {u['signal_type']} · **Understanding need:** {u['understanding_need']} {u['understanding_need_name']} · "
           f"**Brand act:** {u['brand_act']} {u['brand_act_name']} · **Audience:** {m['Audience']} ({len(audience[uc])} customers) · "
           f"**Seeded profiles:** {m['Seeded profiles']}", "",
           ]
    pos = [p.split()[0] for p in m["Seeded profiles"].split(";") if "(positive)" in p] or [m["Seeded profiles"].split()[0]]
    story = spec_story(pos[0])
    if story:
        md += [f"**In plain words ({pos[0]} profile spec):** {story}", ""]
    md += ["### What the curated layer must show", ""]
    rows = []
    for e in ev_cat[uc]:
        cur = ucmap.get((uc, e["evidence_code"]), [])
        reads = "; ".join(f'{r["curated_table"]}({r["curated_columns"]})' for r in cur)
        kind = "counter" if e["is_counter_evidence"] == "true" else e["strength"]
        rows.append((e["evidence_code"], kind, e["brief_requirement"], reads))
    md += table(["Evidence", "Kind", "What it looks for", "Curated table (columns) it reads"], rows) + [""]
    for i, (c, s) in enumerate(pick(uc), 1):
        name = individual.get(c, {}).get("full_name", "anonymous browser")
        md += [f"### {uc} customer {i}: {name} — `{c}`", "", "**Who they are**", ""] + who(c, s) + [""]
        md += ["**What they declared** (profile_attribute)", ""] + declared(c) + [""]
        md += ["**Baseline vs window** (counted from sales_order, sales_order_line, product, product_claim, digital_session, digital_event, service_case)", ""] + behaviour(c) + [""]
        md += [f"**Window timeline** ({mname(WINDOW)}: orders, social-post visits, content read, searches, service cases)", ""] + timeline(c) + [""]
        md += ["**Market context** (search_interest_theme_monthly, social_theme_monthly)", ""] + market(c, uc) + [""]

OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} ({len(md)} lines)")
