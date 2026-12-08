"""Build the generator's product seed from the client's product catalogue.

    data/client_input/product.csv        the catalogue: Product2 ids, SKUs, names, brands, pack counts, prices
  + data/client_input/product_claim.csv  on-pack claims, one row per product x claim (the Product_Claim extract)
  + data/seed/product_catalogue_map.csv  each SKU in the CDF product taxonomy: category, product line,
                                         indulgence tier, pack format (the generator's pools are built on these)
  = data/seed/cpg_demo_skus.csv          one row per SKU (generator input; Product2 raw rows are emitted from it)
  + data/seed/cpg_demo_products.csv      one row per sub-brand (product page, product group)

Claims: nutrition_claims / sourcing_claims in the SKU seed are read from product_claim.csv (types nutrition and
sourcing), so the generator's 'sourced' pool follows the client's claims. The claims themselves reach the pipeline
only through the Product_Claim extract, never through Product2 fields.

Units: the raw Product2 contract takes g / ml, so oz and fl_oz are converted (rounded to whole units).

Run: .venv/bin/python scripts/build_seed_from_catalogue.py
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "seed"
UNIT = {"oz": ("g", 28.3495), "fl_oz": ("ml", 29.5735)}


def rd(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, cols, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    cat = rd(ROOT / "data" / "client_input" / "product.csv")
    cmap = {r["sku"]: r for r in rd(SEED / "product_catalogue_map.csv")}
    missing = [r["sku"] for r in cat if r["sku"] not in cmap]
    if missing:
        raise SystemExit(f"product_catalogue_map.csv has no row for {missing}")
    claims = {}
    for c in rd(ROOT / "data" / "client_input" / "product_claim.csv"):
        claims.setdefault((c["product_id"], c["claim_type"].strip()), []).append(c["claim"].strip())
    slug = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

    skus, products = [], {}
    for r in cat:
        m = cmap[r["sku"]]
        unit, factor = UNIT[r["net_unit"]]
        skus.append({"product2_id": r["product_id"], "sku": r["sku"], "product_key": r["product_group_key"], "brand": r["brand"],
                     "sub_brand": r["sub_brand"], "category": m["category"], "product_line": m["product_line"],
                     "product_name": r["product_name"], "indulgence_tier": m["indulgence_tier"], "pack_size": m["pack_size"],
                     "pack_count": r["pack_count"], "net_quantity": str(round(float(r["net_quantity"]) * factor)), "net_unit": unit,
                     "list_price_usd": f"{float(r['list_price']):.2f}",
                     "nutrition_claims": ";".join(claims.get((r["product_id"], "nutrition"), [])),
                     "sourcing_claims": ";".join(claims.get((r["product_id"], "sourcing"), []))})
        p = products.setdefault(r["sub_brand"], {
            "product_key": r["product_group_key"], "brand": r["brand"], "sub_brand": r["sub_brand"], "category": m["category"],
            "product_line": m["product_line"], "product_name": f"{r['brand']} {r['sub_brand']}",
            "indulgence_tier": m["indulgence_tier"], "price_usd": f"{float(r['list_price']):.2f}",
            "page_path": "/products/" + slug(f"{r['brand']} {r['sub_brand']}")})
        if p["indulgence_tier"] != m["indulgence_tier"]:
            raise SystemExit(f"{r['sub_brand']}: one indulgence tier per sub-brand (the taxonomy sits on the sub-brand)")

    for name, rows in (("cpg_demo_skus", skus), ("cpg_demo_products", list(products.values()))):
        path = SEED / f"{name}.csv"
        cols = list(rows[0])
        write(path, cols, rows)
        schema = ROOT / "data_model" / "data_schema" / "seed" / f"{name}.schema.json"     # enums follow the seed
        sch = json.loads(schema.read_text(encoding="utf-8"))
        for col, spec in sch["properties"].items():
            if col in ("brand", "sub_brand", "category", "product_line") and "enum" in spec:
                spec["enum"] = sorted({r[col] for r in rows})
            if col in ("sku", "product_key") and "pattern" in spec:
                spec.pop("pattern")                                    # catalogue SKUs and group keys are free text
        schema.write_text(json.dumps(sch, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}: {len(rows)} rows")


if __name__ == "__main__":
    main()
