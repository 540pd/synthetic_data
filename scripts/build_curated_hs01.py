"""Build data/curated_HS01: the curated layer cut down to the customers with a strong fit for HS01.

- customers: the HS01 rows of data/use_case/use_case_customer_fit.csv with fit_tier == "strong"
- per-customer tables (with a customer_id column) keep only those customers;
  hs_customer_evidence also keeps only its HS01 rows
- tables without a customer (product, product_claim, market and social intelligence) are copied whole
- every column is kept; the folder layout matches data/curated
- working data (folders starting with "_", run reports) is left out

Then the benefit layer (HS01 only, not in data/curated):
- commerce/product_claim gets benefit_code and benefit_source, plus one row per benefit read from the product's
  indulgence_tier and pack_size (benefit_source = tier / pack; the brand's own claims are benefit_source = claim).
  Tables with a product id (sales_order_line, digital_event, service_case) reach benefits through it.
- use_case/customer_use_case_rank.csv ranks the folder's customers by how well they fit each use case, one block of
  rows per use_case (HS01 today; see write_rank).
- reference/benefit_lookup.csv maps values that name a benefit without a product (web content topic, declared
  preference, Google Trends and social themes) to a benefit_code.

Run: .venv/bin/python scripts/build_curated_hs01.py
"""
import csv
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "curated"
OUT = ROOT / "data" / "curated_HS01"
FIT = ROOT / "data" / "use_case" / "use_case_customer_fit.csv"
USE_CASE = "HS01"
FOOD = {"cookies", "chocolate"}

# HS01 benefits: pleasure, balance, portion_control, sharing
CLAIM_BENEFIT = {"reduced_sugar": "balance", "low_sugar": "balance", "source_of_fibre": "balance", "wholegrain": "balance",
                 "high_protein": "balance"}
TIER_BENEFIT = {"indulgent": "pleasure", "classic": "pleasure", "better_for_you": "balance"}
PACK_BENEFIT = {"single": "portion_control", "mini": "portion_control", "sharing": "sharing", "family": "sharing"}
LOOKUP = [  # source_table, source_field, source_value, benefit_code
    ("engagement/digital_event", "content_topic", "indulgence", "pleasure"),
    ("engagement/digital_event", "content_topic", "balance", "balance"),
    ("engagement/digital_event", "content_topic", "nutrition", "balance"),
    ("engagement/digital_event", "content_topic", "portion", "portion_control"),
    ("engagement/digital_event", "content_topic", "gifting", "sharing"),
    ("engagement/digital_event", "content_topic", "occasion_ideas", "sharing"),
    ("customer/profile_attribute", "declared_preference", "treats", "pleasure"),
    ("customer/profile_attribute", "declared_preference", "balanced_lifestyle", "balance"),
    ("intelligence/market_intelligence/search_interest_monthly", "primary_theme", "treat_occasion", "pleasure"),
    ("intelligence/market_intelligence/search_interest_monthly", "primary_theme", "self_permission", "pleasure"),
    ("intelligence/market_intelligence/search_interest_monthly", "primary_theme", "balance", "balance"),
    ("intelligence/market_intelligence/search_interest_monthly", "primary_theme", "wellness", "balance"),
    ("intelligence/market_intelligence/search_interest_monthly", "primary_theme", "mindful_indulgence", "portion_control"),
    ("intelligence/social_intelligence/social_post", "signal_theme", "treat_occasion", "pleasure"),
    ("intelligence/social_intelligence/social_post", "signal_theme", "balance", "balance"),
    ("intelligence/social_intelligence/social_post", "signal_theme", "wellness", "balance"),
]


def strong_customers():
    with FIT.open(newline="") as f:
        return {r["customer_id"] for r in csv.DictReader(f)
                if r["use_case"] == USE_CASE and r["fit_tier"] == "strong"}


def write(rel, columns, rows, out=OUT):
    dst = out / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def add_benefits(out=OUT):
    with (out / "commerce/product.csv").open(newline="") as f:
        products = list(csv.DictReader(f))
    with (out / "commerce/product_claim.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames + ["benefit_code", "benefit_source"]
        claims = [{**r, "benefit_code": CLAIM_BENEFIT.get(r["claim"], ""), "benefit_source": "claim"} for r in reader]
    for p in products:
        if p["category"] not in FOOD:
            continue
        base = {"product_id": p["product_id"], "source_system": p["source_system"],
                "source_object": p["source_object"], "source_record_id": p["source_record_id"],
                "as_of_date": p["as_of_date"]}
        for kind, value, table in (("tier", p["indulgence_tier"], TIER_BENEFIT), ("pack", p["pack_size"], PACK_BENEFIT)):
            if value in table:
                claims.append({**base, "claim_type": kind, "claim": value, "benefit_code": table[value],
                               "benefit_source": kind})
    order = {p["product_id"]: i for i, p in enumerate(products)}
    claims.sort(key=lambda r: (order[r["product_id"]], ["claim", "tier", "pack"].index(r["benefit_source"])))
    write("commerce/product_claim.csv", columns, claims, out)
    print(f"commerce/product_claim.csv: {len(claims)} rows with benefit_code / benefit_source")
    write("reference/benefit_lookup.csv", ["source_table", "source_field", "source_value", "benefit_code"],
          [dict(zip(("source_table", "source_field", "source_value", "benefit_code"), r)) for r in LOOKUP], out)
    print(f"reference/benefit_lookup.csv: {len(LOOKUP)} rows")


TIERS = ["strong", "good", "possible", "weak", "not_a_fit"]
SHIFT = ["indulgent_small_pack_share", "indulgent_with_bfy_share"]   # the two core HS01 order indicators


RANK_FILE = "use_case/customer_use_case_rank.csv"   # one file for every use case: use_case column


def write_rank(out, fit_csv, need_csv):
    """Rank the folder's customers for one use case (USE_CASE) in use_case/customer_use_case_rank.csv: fit tier, then
    fit score (0-100, scripts/build_use_case_fit.py), then shift strength = the change beyond the seasonal expectation
    (customer_signal_change.excess_change) of the use case's core order indicators (SHIFT; for HS01 small-pack share
    and treat + better-for-you co-purchase). Many customers score 100, so the shift strength is what orders them.
    The file holds one block of rows per use_case (primary key use_case + customer_id; rank counts within the use
    case); writing a use case replaces only its own rows, so other use cases can be added alongside."""
    with (out / "customer/individual.csv").open(newline="") as f:
        people = {r["customer_id"]: r["full_name"] for r in csv.DictReader(f)}
    with Path(fit_csv).open(newline="") as f:
        fit = {r["customer_id"]: r for r in csv.DictReader(f) if r["use_case"] == USE_CASE and r["customer_id"] in people}
    with Path(need_csv).open(newline="") as f:
        need = {r["customer_id"]: r for r in csv.DictReader(f)}
    excess = defaultdict(dict)
    with (out / "signals/customer_signal_change.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r["indicator_code"] in SHIFT:
                excess[r["customer_id"]][r["indicator_code"]] = float(r["excess_change"] or 0)
    rows = []
    for cid, r in fit.items():
        e = excess[cid]
        rows.append({"customer_id": cid, "full_name": people[cid], "seeded_profile": r["seeded_profile"],
                     "fit_tier": r["fit_tier"], "fit_score": r["fit_score"], "core_fired": r["core_fired"],
                     "supporting_fired": r["supporting_fired"], "need_state_confidence": need.get(cid, {}).get("confidence", ""),
                     "shift_indicators": "; ".join(f"{k}={e.get(k, 0):+.4f}" for k in SHIFT),
                     "shift_strength": round(sum(e.get(k, 0) for k in SHIFT), 4), "fit_reason": r["fit_reason"]})
    rows.sort(key=lambda r: (TIERS.index(r["fit_tier"]), -float(r["fit_score"]), -r["shift_strength"], r["customer_id"]))
    for n, r in enumerate(rows, 1):
        r["rank"], r["use_case"] = n, USE_CASE
    cols = ["use_case", "rank", "customer_id", "full_name", "seeded_profile", "fit_tier", "fit_score", "core_fired",
            "supporting_fired", "need_state_confidence", "shift_indicators", "shift_strength", "fit_reason"]
    path = out / RANK_FILE
    if path.exists():                                   # keep the other use cases' rows
        with path.open(newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["use_case"] != USE_CASE] + rows
    rows.sort(key=lambda r: (r["use_case"], int(r["rank"])))
    write(RANK_FILE, cols, rows, out)
    print(f"{RANK_FILE}: {sum(r['use_case'] == USE_CASE for r in rows)} {USE_CASE} customers ranked")


def cut(curated, out, customers):
    """Copy curated to out, keeping only these customers (and the HS01 rows of use-case tables)."""
    if out.exists():
        shutil.rmtree(out)
    for src in sorted(curated.rglob("*.csv")):
        rel = src.relative_to(curated)
        if any(part.startswith("_") for part in rel.parts):
            continue
        with src.open(newline="") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames
            rows = list(reader)
        kept = rows
        if "customer_id" in columns:
            kept = [r for r in kept if r["customer_id"] in customers]
        if "use_case" in columns:
            kept = [r for r in kept if r["use_case"] == USE_CASE]
        write(rel, columns, kept, out)
        print(f"{str(rel):62} {len(kept):6} of {len(rows):6} rows")


def main():
    customers = strong_customers()
    print(f"{USE_CASE}: {len(customers)} strong-fit customers")
    cut(CURATED, OUT, customers)
    add_benefits()
    write_rank(OUT, FIT, ROOT / "data" / "golden" / "customer_need_state.csv")


if __name__ == "__main__":
    main()
