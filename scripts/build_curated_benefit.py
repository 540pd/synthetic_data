"""Benefit layer of the curated data: what each product offers, and how each customer's benefit response moves.

The CQ 1 / HS01 ontology answers "how are consumers reconciling enjoyment with wellness" from a category response
(still buying treats) against a benefit response (more balance, more portion control). Benefits are read through
one lookup, data_model/signal_model/benefit_lookup.csv: claim, tier, pack format, content topic, declared preference
or market theme -> benefit_code (pleasure, balance, portion_control, sharing, suitability, values, self_care).

Writes
  data/curated/reference/benefit_lookup.csv         the lookup itself (source_table, source_field, source_value -> benefit)
  data/curated/commerce/product_benefit.csv         one row per product x benefit x source (claim, tier, pack)
  data/curated/signals/customer_benefit_monthly.csv one row per customer x month x benefit: units bought, content views

Units count sale orders that are not cancelled, the product the customer chose (not a substitute); a product with two
sources for one benefit (e.g. better-for-you tier and a wholegrain claim) counts once for that benefit. Claims with no
benefit (ingredient facts such as contains_almonds) are listed in the run output, not guessed.

Run after build_curated_domain.py (needs product, product_claim, sales orders, digital events):
    .venv/bin/python scripts/build_curated_benefit.py
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data" / "curated"
LOOKUP = ROOT / "data_model" / "signal_model" / "benefit_lookup.csv"
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}


def rd(rel):
    with (CUR / rel).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(rel, cols, rows):
    path = CUR / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)}: {len(rows)} rows")


def main():
    with LOOKUP.open(newline="", encoding="utf-8") as f:
        lookup = list(csv.DictReader(f))
    write("reference/benefit_lookup.csv", ["source_table", "source_field", "source_value", "benefit_code", "note"], lookup)
    lk = {(r["source_table"], r["source_field"], r["source_value"]): r["benefit_code"] for r in lookup}

    products = rd("commerce/product.csv")
    as_of = products[0]["as_of_date"] if products else ""
    pb, unmapped = {}, set()
    for c in rd("commerce/product_claim.csv"):
        b = lk.get(("commerce/product_claim", "claim", c["claim"]))
        if b:
            pb.setdefault((c["product_id"], b, "claim", c["claim"]), None)
        else:
            unmapped.add(c["claim"])
    for p in products:
        for field in ("indulgence_tier", "pack_size"):
            b = lk.get(("commerce/product", field, p[field]))
            if b:
                pb.setdefault((p["product_id"], b, "tier" if field == "indulgence_tier" else "pack", p[field]), None)
    rows = [{"product_id": k[0], "benefit_code": k[1], "benefit_source": k[2], "source_value": k[3], "as_of_date": as_of}
            for k in sorted(pb)]
    write("commerce/product_benefit.csv", ["product_id", "benefit_code", "benefit_source", "source_value", "as_of_date"], rows)
    if unmapped:
        print(f"claims with no benefit (product facts only): {', '.join(sorted(unmapped))}")
    benefits_of = defaultdict(set)
    for r in rows:
        benefits_of[r["product_id"]].add(r["benefit_code"])

    agg = defaultdict(lambda: {"units": 0.0, "content_views": 0})
    lines = defaultdict(list)
    for l in rd("commerce/sales_order_line.csv"):
        lines[l["order_id"]].append(l)
    for o in rd("commerce/sales_order.csv"):
        if o["order_status"] == "cancelled" or o.get("order_type") in ("return", "credit") or not o["customer_id"]:
            continue
        for l in lines[o["order_id"]]:
            for b in benefits_of[l.get("ordered_product_id") or l["product_id"]]:
                agg[(o["customer_id"], o["ordered_at"][:7], b)]["units"] += float(l["quantity"] or 0)
    for e in rd("engagement/digital_event.csv"):
        if not e["customer_id"] or e["event_type"] != "page_view" or e["content_group"] not in CONTENT_GROUPS:
            continue
        b = lk.get(("engagement/digital_event", "content_topic", e["content_topic"]))
        if b:
            agg[(e["customer_id"], e["event_at"][:7], b)]["content_views"] += 1
    out = [{"customer_id": c, "month": m, "benefit_code": b, "units": round(v["units"], 2), "content_views": v["content_views"],
            "as_of_date": as_of} for (c, m, b), v in sorted(agg.items())]
    write("signals/customer_benefit_monthly.csv", ["customer_id", "month", "benefit_code", "units", "content_views", "as_of_date"], out)


if __name__ == "__main__":
    main()
