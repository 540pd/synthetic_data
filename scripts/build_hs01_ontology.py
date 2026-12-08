"""Build docs/reference/use_cases/hs01_ontology.html: the 'Benefit engagement' ontology (use_case/HS01.jpeg) filled from an HS01 folder.

Every node and relation of the slide is mapped to the folder's tables. Benefits come from product_claim
(benefit_code / benefit_source) and reference/benefit_lookup, which build_curated_hs01*.py write.
Run: .venv/bin/python scripts/build_hs01_ontology.py [folder under data/, default curated_modified]
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / (sys.argv[1] if len(sys.argv) > 1 else "curated_modified")
OUT = ROOT / "docs" / "reference" / "use_cases" / "hs01_ontology.html"
FOOD = {"cookies", "chocolate"}

BENEFITS = [
    ("pleasure", "Pleasure", "emotional", "The treat itself: taste, indulgence, a moment for me"),
    ("balance", "Balance", "functional", "Better-for-you: reduced sugar, fibre, wholegrain, fits a balanced life"),
    ("portion_control", "Portion control", "functional", "Small or single packs that make a treat a set amount"),
    ("sharing", "Sharing", "social", "Sharing and family packs, gifting"),
]
CODES = [b[0] for b in BENEFITS]


def read(rel):
    with (D / rel).open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    products = read("commerce/product.csv")
    claims = defaultdict(set)
    pb = defaultdict(dict)  # product_id -> benefit_code -> how we know
    for r in read("commerce/product_claim.csv"):
        if r["benefit_source"] == "claim":
            claims[r["product_id"]].add(r["claim"])
        if r["benefit_code"]:
            how = f"{r['benefit_source']} {r['claim']}"
            pb[r["product_id"]][r["benefit_code"]] = (pb[r["product_id"]].get(r["benefit_code"], "") + "; " + how).strip("; ")
    lookup = defaultdict(dict)  # source_field -> value -> benefit_code
    for r in read("reference/benefit_lookup.csv"):
        lookup[r["source_field"]][r["source_value"]] = r["benefit_code"]
    TOPIC, DECLARED, TREND = lookup["content_topic"], lookup["declared_preference"], {}
    for f in ("primary_theme", "signal_theme"):
        for k, v in lookup[f].items():
            TREND.setdefault(k, set()).add(v)
    TREND = {k: sorted(v) for k, v in TREND.items()}
    by_id = {p["product_id"]: p for p in products}
    by_sku = {p["sku"]: p for p in products}
    by_group = defaultdict(list)
    for p in products:
        by_group[p["product_group_key"]].append(p)

    people = {r["customer_id"]: r for r in read("customer/individual.csv")}
    rank = ({r["customer_id"]: r for r in read("use_case/customer_use_case_rank.csv") if r["use_case"] == "HS01"}
            if (D / "use_case/customer_use_case_rank.csv").exists() else {})
    variant = ({r["customer_id"]: r["seeded_profile"].split(" (")[0] for r in read("reference/customer_variant.csv")}
               if (D / "reference/customer_variant.csv").exists() else {})
    cust_ids = sorted(people)
    # customer x benefit x month -> {units, web, declared, care}; customer x category x month -> {units, web}
    ben = defaultdict(lambda: Counter())
    cat = defaultdict(lambda: Counter())
    eng = Counter()

    orders = {r["order_id"]: r for r in read("commerce/sales_order.csv")}
    good = {k for k, o in orders.items() if o["order_type"] == "sale" and o["order_status"] != "cancelled"}
    eng["sales orders"] = len(good)
    for r in read("commerce/sales_order_line.csv"):
        if r["order_id"] not in good or r["product_id"] not in by_id:
            continue
        q = int(float(r["quantity"] or 0))
        m = orders[r["order_id"]]["ordered_at"][:7]
        p = by_id[r["product_id"]]
        eng["order lines"] += 1
        cat[(r["customer_id"], p["category"], m)]["units"] += q
        for b in pb[p["product_id"]]:
            ben[(r["customer_id"], b, m)]["units"] += q

    for e in read("engagement/digital_event.csv"):
        t = e["event_type"]
        if t == "scroll":
            continue
        eng["web events"] += 1
        m, c = e["event_at"][:7], e["customer_id"]
        hit, cats = set(), set()
        if t == "page_view":
            if e["content_topic"] in TOPIC:
                hit.add(TOPIC[e["content_topic"]])
        if t == "view_item":
            for p in by_group.get(e["product_key"], []):
                cats.add(p["category"])
                hit |= {b for b in pb[p["product_id"]] if b in ("pleasure", "balance")}  # group key: no pack
        if t == "add_to_cart" and e["product_sku"] in by_sku:
            p = by_sku[e["product_sku"]]
            cats.add(p["category"])
            hit |= set(pb[p["product_id"]])
        if t == "search":
            s = e["search_term"].lower()
            cats |= {x for x in FOOD if x.rstrip("s") in s}
        if e["product_category"]:
            cats.add(e["product_category"])
        for b in hit:
            ben[(c, b, m)]["web"] += 1
        for x in cats:
            cat[(c, x, m)]["web"] += 1

    declared = defaultdict(set)
    for r in read("customer/profile_attribute.csv"):
        if r["attribute_name"] == "declared_preference":
            eng["declared preferences"] += 1
            if r["attribute_value"] in DECLARED:
                b = DECLARED[r["attribute_value"]]
                declared[r["customer_id"]].add(b)
                ben[(r["customer_id"], b, (r["valid_from"] or "2026-05")[:7])]["declared"] += 1
    for r in read("engagement/service_case.csv"):
        eng["service cases"] += 1
        p = by_sku.get(r["product_sku"])
        for b in (pb[p["product_id"]] if p else {}):
            ben[(r["customer_id"], b, r["opened_at"][:7])]["care"] += 1

    def sig(c):
        return c["units"] + c["web"] + c["declared"] + c["care"]

    customers = []
    for cid in cust_ids:
        row = {b: Counter() for b in CODES}
        for (c, b, _m), v in ben.items():
            if c == cid:
                row[b].update(v)
        tot = sum(sig(v) for v in row.values()) or 1
        cats = Counter()
        for (c, x, _m), v in cat.items():
            if c == cid:
                cats[x] += v["units"] + v["web"]
        p = people[cid]
        customers.append({"id": cid, "name": p["full_name"], "variant": variant.get(cid, ""), "rank": rank.get(cid, {}),
                          "ben": {b: {**row[b], "share": round(sig(row[b]) / tot, 3)} for b in CODES},
                          "cat": dict(cats)})

    customers.sort(key=lambda c: int(c["rank"].get("rank", 0) or 0))
    months = sorted({m for (_c, _b, m) in ben} | {m for (_c, _x, m) in cat})
    months = [m for m in months if m >= "2026-05"]
    monthly = []
    for m in months:
        u = Counter(); w = Counter()
        for (c, b, mm), v in ben.items():
            if mm == m:
                u[b] += v["units"]; w[b] += v["web"]
        cu = Counter()
        for (c, x, mm), v in cat.items():
            if mm == m:
                cu[x] += v["units"]
        monthly.append({"month": m, "units": dict(u), "web": dict(w), "cat_units": dict(cu)})

    # market context: latest US month per mapped theme (Google Trends theme table + social theme table)
    market = []
    for rel, col in (("intelligence/market_intelligence/search_interest_theme_monthly.csv", "primary_theme"),
                     ("intelligence/social_intelligence/social_theme_monthly.csv", "signal_theme")):
        rows = [r for r in read(rel) if r["market_code"] == "US" and r[col] in TREND
                and r["product_category"] in FOOD]
        last = max(r["month"] for r in rows)
        for r in rows:
            if r["month"] == last:
                market.append({"source": "Google Trends" if "search" in rel else "Sprinklr social",
                               "theme": r[col], "category": r["product_category"], "month": last[:7],
                               "direction": r["theme_direction"], "benefits": TREND[r[col]]})

    prods = [{"id": p["product_id"], "sku": p["sku"], "name": p["product_name"], "category": p["category"],
              "tier": p["indulgence_tier"], "pack": p["pack_size"], "claims": sorted(claims[p["product_id"]]),
              "ben": pb[p["product_id"]]} for p in products]
    catben = defaultdict(Counter)
    for p in prods:
        for b in p["ben"]:
            catben[p["category"]][b] += 1
    allcats = sorted({p["category"] for p in prods})
    n_pb = sum(len(p["ben"]) for p in prods)
    n_br = len({k for k in ben})
    n_cr = len({k for k in cat})
    n_cb = sum(len(v) for v in catben.values())
    n_eng = sum(eng.values())

    nodes = {
        "consumer": {"label": "consumer", "state": "exists", "count": len(cust_ids), "unit": "customers",
                     "tables": ["customer/individual", "customer/customer_registry", "customer/profile_attribute",
                                "customer/loyalty_membership"],
                     "note": f"The {len(cust_ids)} HS01 customers in {D.name}" + (
                         " (" + ", ".join(f"{n} {v}" for v, n in sorted(Counter(variant.values()).items())) + ")." if variant else ".")},
        "behavior": {"label": "consumer behavior", "state": "exists", "count": n_eng, "unit": "records",
                     "tables": ["commerce/sales_order", "commerce/sales_order_line", "engagement/digital_event",
                                "engagement/digital_session", "engagement/service_case"],
                     "note": "Everything the customer does or says. Engagement is the measured part of it.",
                     "parts": dict(eng)},
        "engagement": {"label": "engagement", "state": "exists", "count": n_eng, "unit": "records",
                       "tables": ["engagement/digital_event (scroll left out)", "commerce/sales_order_line",
                                  "engagement/service_case", "customer/profile_attribute (declared_preference)"],
                       "note": "Purchases, web events, care contacts and declared preferences.", "parts": dict(eng)},
        "cat_resp": {"label": "category response", "state": "derived", "count": n_cr,
                     "unit": "customer x category x month rows",
                     "tables": ["signals/customer_purchase_mix_monthly (purchases only)", "derived here: + web"],
                     "note": "Units bought and web touches per category. Mostly in curated already."},
        "ben_resp": {"label": "benefit response", "state": "new", "count": n_br,
                     "unit": "customer x benefit x month rows",
                     "tables": ["derived here, no table: joins through product_claim and benefit_lookup"],
                     "note": "Units bought, web touches, declared preferences and care contacts per benefit."},
        "category": {"label": "category", "state": "exists", "count": len(allcats), "unit": "categories",
                     "tables": ["commerce/product.category"],
                     "note": ", ".join(allcats) + ". Beauty is bought now and then but carries no HS01 benefit."},
        "benefit": {"label": "benefit", "state": "new", "count": len(BENEFITS), "unit": "benefits (draft)",
                    "tables": ["commerce/product_claim.benefit_code (new column)", "reference/benefit_lookup (new)"],
                    "note": "Four HS01 benefits. Products carry them in product_claim; content, declared preferences and market themes reach them through benefit_lookup."},
        "product": {"label": "product", "state": "exists", "count": len(prods), "unit": "products",
                    "tables": ["commerce/product", "commerce/product_claim"],
                    "note": f"{sum(1 for p in prods if p['claims'])} of {len(prods)} products carry a claim."},
        "market": {"label": "market theme", "state": "exists", "count": len(market), "unit": "US themes, latest month",
                   "tables": ["intelligence/market_intelligence/search_interest_theme_monthly",
                              "intelligence/social_intelligence/social_theme_monthly"],
                   "note": "Not on the slide: market context that is about the same benefits."},
    }
    edges = [
        ("consumer", "behavior", "qualifies", f"{len(cust_ids)} customers", "customer_id on every engagement table"),
        ("engagement", "behavior", "subclass of", f"{n_eng} records", "engagement = the recorded part of behaviour"),
        ("behavior", "cat_resp", "determines", f"{n_cr} rows", "engagement grouped by customer, category, month"),
        ("behavior", "ben_resp", "determines", f"{n_br} rows", "product id -> product_claim, content_topic / declared_preference -> benefit_lookup"),
        ("cat_resp", "engagement", "quantifies", "units + web touches", "share of a customer's engagement per category"),
        ("ben_resp", "engagement", "quantifies", "units + web + declared + care", "share per benefit"),
        ("cat_resp", "category", "about", f"{len(allcats)} categories", "product.category"),
        ("ben_resp", "benefit", "about", f"{len(BENEFITS)} benefits", "benefit_mapping"),
        ("category", "product", "categorizes", f"{len(prods)} products", "product.category"),
        ("benefit", "product", "qualifies", f"{n_pb} product-benefit pairs", "product_claim.benefit_code, benefit_source = claim / tier / pack"),
        ("category", "benefit", "qualifies (both ways)", f"{n_cb} category-benefit pairs", "product.category joined to product_claim (no table)"),
        ("market", "benefit", "about", f"{len(market)} themes", "benefit_lookup on primary_theme / signal_theme"),
    ]
    data = {"nodes": nodes, "edges": [dict(zip(("a", "b", "rel", "count", "rule"), e)) for e in edges],
            "benefits": [dict(zip(("code", "name", "group", "desc"), b)) for b in BENEFITS],
            "map": [{"table": r["source_table"], "field": r["source_field"], "value": r["source_value"], "ben": [r["benefit_code"]]} for r in read("reference/benefit_lookup.csv")] + [{"table": "commerce/product_claim", "field": f"benefit_source = {k}", "value": ", ".join(sorted({r["claim"] for r in read("commerce/product_claim.csv") if r["benefit_source"] == k and r["benefit_code"] == b})), "ben": [b]} for k in ("claim", "tier", "pack") for b in CODES if any(r["benefit_source"] == k and r["benefit_code"] == b for r in read("commerce/product_claim.csv"))],
            "products": prods, "catben": {k: dict(v) for k, v in catben.items()}, "customers": customers,
            "monthly": monthly, "market": market}
    claim_rows = read("commerce/product_claim.csv")
    lookup_rows = read("reference/benefit_lookup.csv")
    bal = sorted({by_id[pid]["category"] for pid, bs in pb.items() if "balance" in bs})
    facts = {
        "__FOLDER__": D.name, "__N__": str(len(cust_ids)),
        "__CLAIMS__": f"{len(claim_rows)} rows",
        "__LOOKUP__": str(len(lookup_rows)),
        "__BALANCE__": ("balance shows up in " + " and ".join(bal) + "." if len(bal) > 1 else
                        f"only {bal[0]} has a better-for-you product, so balance shows up only there." if bal else ""),
    }
    tpl = (ROOT / "scripts" / "hs01_ontology_template.html").read_text()
    for k, v in facts.items():
        tpl = tpl.replace(k, v)
    OUT.write_text(tpl.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))
    print(f"wrote {OUT.relative_to(ROOT)}: {n_eng} engagement records, {n_br} benefit-response rows, "
          f"{n_pb} product-benefit pairs")


if __name__ == "__main__":
    main()
