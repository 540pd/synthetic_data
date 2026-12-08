"""Build docs/reference/generated/hs01_customer_showcase.html: every HS01 customer in data/curated_modified, ranked, each told
from the folder only. Pick a customer from the ranked list (sortable, filterable) and the whole case file follows.

For each customer: who they are (customer tables), what they bought month by month by benefit and kcal per treat
(orders joined to product_claim and product), what they read and asked (digital_event through benefit_lookup), what
they declared, care contacts, every HS01 evidence check with its observed value (signals/hs_customer_evidence), the
market context for the categories they buy, and the rows each table holds for them. An overview shows the whole folder.
Run: .venv/bin/python scripts/build_hs01_showcase.py
"""
import csv
import re
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "curated_modified"
BEFORE = ROOT / "data" / "curated_HS01"
OUT = ROOT / "docs" / "reference" / "generated" / "hs01_customer_showcase.html"
TEMPLATE = ROOT / "scripts" / "hs01_showcase_template.html"
MONTHS = ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
PHASE = {m: ("before" if m < "2026-08" else "window" if m < "2026-11" else "current") for m in MONTHS}
BEN = ["pleasure", "balance", "portion_control", "sharing"]


def rd(rel, root=D):
    p = root / rel
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    variant = {r["customer_id"]: r["seeded_profile"] for r in rd("reference/customer_variant.csv")}
    ranks = {r["customer_id"]: r for r in rd("use_case/customer_use_case_rank.csv") if r["use_case"] == "HS01"}
    products = {p["product_id"]: p for p in rd("commerce/product.csv")}
    by_sku = {p["sku"]: p for p in products.values()}
    pben = defaultdict(set)
    for r in rd("commerce/product_claim.csv"):
        if r["benefit_code"]:
            pben[r["product_id"]].add(r["benefit_code"])
    lookup = defaultdict(dict)
    for r in rd("reference/benefit_lookup.csv"):
        lookup[r["source_field"]][r["source_value"]] = r["benefit_code"]

    orders = {o["order_id"]: o for o in rd("commerce/sales_order.csv")}
    lines = defaultdict(list)
    for l in rd("commerce/sales_order_line.csv"):
        lines[l["order_id"]].append(l)
    events = defaultdict(list)
    for e in rd("engagement/digital_event.csv"):
        events[e["customer_id"]].append(e)
    attrs = defaultdict(list)
    for r in rd("customer/profile_attribute.csv"):
        attrs[r["customer_id"]].append(r)
    cases = defaultdict(list)
    for r in rd("engagement/service_case.csv"):
        cases[r["customer_id"]].append(r)
    evidence = defaultdict(list)
    for r in rd("signals/hs_customer_evidence.csv"):
        evidence[r["customer_id"]].append(r)
    one = lambda rel: {r["customer_id"]: r for r in rd(rel)}
    ind, reg, loy = one("customer/individual.csv"), one("customer/customer_registry.csv"), one("customer/loyalty_membership.csv")
    addr = {}
    for r in rd("customer/contact_point.csv"):
        if r["channel"] == "postal_address" and r["city"]:
            addr.setdefault(r["customer_id"], r)
    consent = defaultdict(list)
    for r in rd("customer/consent.csv"):
        consent[r["customer_id"]].append(r)

    # market: latest US month, food categories, themes the lookup maps
    themes = {**lookup["primary_theme"], **lookup["signal_theme"]}
    market = []
    for rel, col, src in (("intelligence/market_intelligence/search_interest_theme_monthly.csv", "primary_theme", "Google Trends"),
                          ("intelligence/social_intelligence/social_theme_monthly.csv", "signal_theme", "Social")):
        rows = [r for r in rd(rel) if r["market_code"] == "US" and r["product_category"] in ("cookies", "chocolate")]
        last = max(r["month"] for r in rows)
        market += [{"src": src, "theme": r[col], "cat": r["product_category"], "dir": r["theme_direction"],
                    "ben": themes.get(r[col], "")} for r in rows if r["month"] == last
                   and (r[col] in themes or r[col] == "restriction")]

    raw = re.compile(r"_\d{8}_\d+\.csv$")  # raw intelligence extracts (<dataset>_<date>_<n>.csv) kept beside the tables
    tables = sorted(str(p.relative_to(D))[:-4] for p in D.rglob("*.csv") if not raw.search(p.name))
    table_rows = {t: rd(t + ".csv") for t in tables}

    def customer(cid):
        p, a = ind[cid], attrs[cid]
        av = lambda name: [x for x in a if x["attribute_name"] == name]
        born = date.fromisoformat(p["birth_date"][:10]) if p["birth_date"] else None
        month_units = {m: Counter() for m in MONTHS}
        mix = {m: [0.0, 0.0, 0] for m in MONTHS}  # grams bought, grams of sugar, units (food with nutrition)
        olist, cats = [], set()
        for oid, o in sorted(((k, v) for k, v in orders.items() if v["customer_id"] == cid), key=lambda x: x[1]["ordered_at"]):
            m = o["ordered_at"][:7]
            items, tiers = [], set()
            for l in lines[oid]:
                pr = products[l["product_id"]]
                q = int(float(l["quantity"] or 0))
                items.append({"q": q, "name": pr["product_name"], "sku": pr["sku"], "ben": sorted(pben[pr["product_id"]])})
                tiers.add(pr["indulgence_tier"])
                if o["order_type"] == "sale" and o["order_status"] != "cancelled" and m in month_units:
                    for b in pben[pr["product_id"]]:
                        month_units[m][b] += q
                    if pr.get("sugars_g_per_100g"):
                        grams = q * float(pr["net_quantity"])
                        mix[m][0] += grams; mix[m][1] += grams * float(pr["sugars_g_per_100g"]) / 100; mix[m][2] += q
                    cats.add(pr["category"])
            olist.append({"date": o["ordered_at"][:10], "type": o["order_type"], "status": o["order_status"],
                          "channel": o["sales_channel"], "total": o["total_amount"], "items": items,
                          "co": "indulgent" in tiers and "better_for_you" in tiers, "phase": PHASE.get(m, "")})
        web = {m: Counter() for m in MONTHS}
        searches, pages = [], Counter()
        for e in events[cid]:
            m = e["event_at"][:7]
            if e["event_type"] == "page_view" and e["content_topic"] in lookup["content_topic"] and m in web:
                web[m][lookup["content_topic"][e["content_topic"]]] += 1
                pages[(PHASE[m], e["page_path"])] += 1
            if e["event_type"] == "search" and e["search_term"]:
                searches.append({"date": e["event_at"][:10], "term": e["search_term"]})
        sessions = [r for r in table_rows["engagement/digital_session"] if r["customer_id"] == cid]
        ev = [{"code": r["evidence_code"], "req": r["brief_requirement"], "src": r["evidence_source"],
               "strength": r["evidence_strength"], "obs": r["observed_value"], "ok": r["supports"] == "true",
               "counter": r["is_counter_evidence"] == "true"} for r in evidence[cid]]
        cov = {t: sum(1 for r in table_rows[t] if r.get("customer_id") == cid) for t in tables
               if table_rows[t] and "customer_id" in table_rows[t][0]}
        ad = addr.get(cid, {})
        lm = loy.get(cid, {})
        return {
            "id": cid, "variant": variant[cid], "rank": ranks[cid], "name": p["full_name"], "gender": p["gender_identity"],
            "age": (date(2026, 11, 23) - born).days // 365 if born else None, "city": ad.get("city", ""),
            "state": ad.get("state_code", ""), "since": reg[cid]["first_seen_at"][:10], "channel": p["acquisition_channel"],
            "household": [f"{x['attribute_name']}: {x['attribute_value']}" for x in a if x["attribute_group"] == "household"],
            "declared": [{"v": x["attribute_value"], "d": x["valid_from"][:10]} for x in av("declared_preference")],
            "preferred": [x["attribute_value"] for x in av("preferred_category") + av("preferred_channel")],
            "loyalty": f"{lm.get('tier', '')} ({lm.get('member_status', '')}), since {lm.get('enrolled_at', '')[:10]}",
            "points": lm.get("points_balance", ""),
            "consent": sorted({f"{r['channel']} {r['purpose']}: {r['status']}" for r in consent[cid]}),
            "units": {m: dict(month_units[m]) for m in MONTHS},
            "sugar": {m: round(100 * k[1] / k[0], 1) if k[0] else None for m, k in mix.items()},
            "grams": {m: round(k[0] / k[2]) if k[2] else None for m, k in mix.items()},
            "web": {m: dict(web[m]) for m in MONTHS}, "orders": olist, "searches": searches,
            "pages": [{"phase": k[0], "path": k[1], "n": v} for k, v in sorted(pages.items())],
            "sessions": len(sessions), "cases": [{"date": r["opened_at"][:10], "type": r["case_type"], "reason": r["reason"],
                                                  "status": r["status"], "verbatim": r["verbatim"], "sku": r["product_sku"],
                                                  "channel": r["channel"]} for r in cases[cid]],
            "evidence": ev, "coverage": cov, "cats": sorted(cats),
        }

    # overview: the folder against curated_HS01
    def count(rel, root):
        p = root / rel
        return sum(1 for _ in p.open()) - 1 if p.exists() else 0
    compare = [{"t": t, "before": count(t + ".csv", BEFORE), "after": len(table_rows[t])} for t in tables]
    per_variant = defaultdict(lambda: {"n": 0, "core": 0, "sup": 0})
    for cid, v in variant.items():
        k = v.split(" (")[0]
        per_variant[k]["n"] += 1
        for r in evidence[cid]:
            if r["supports"] == "true" and r["is_counter_evidence"] == "false":
                per_variant[k]["core" if r["evidence_strength"] == "core" else "sup"] += 1
    checks = defaultdict(lambda: [0, "", ""])
    for cid in variant:
        for r in evidence[cid]:
            c = checks[r["evidence_code"]]
            c[1], c[2] = r["brief_requirement"], r["evidence_strength"] + ("; counter" if r["is_counter_evidence"] == "true" else "")
            c[0] += r["supports"] == "true"
    data = {"ranking": sorted(ranks.values(), key=lambda r: int(r["rank"])), "customers": [customer(r["customer_id"]) for r in sorted(ranks.values(), key=lambda r: int(r["rank"]))], "months": MONTHS, "phase": PHASE, "compare": compare,
            "variants": [{"v": k, **v} for k, v in sorted(per_variant.items())], "n": len(variant),
            "checks": [{"code": k, "n": v[0], "req": v[1], "kind": v[2]} for k, v in sorted(checks.items())],
            "market": market, "products": [{"sku": p["sku"], "name": p["product_name"], "tier": p["indulgence_tier"],
                                            "pack": p["pack_size"], "grams": p["net_quantity"],
                                            "sugar": p.get("sugars_g_per_100g", ""), "kcal": p.get("energy_kcal_per_100g", ""), "ben": sorted(pben[p["product_id"]])}
                                           for p in products.values() if p["category"] != "beauty"]}
    OUT.write_text(TEMPLATE.read_text().replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data['customers'])} customers, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
