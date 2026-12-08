"""Build data/curated_modified: an HS01 dataset generated from the variant in datagen/variants/hs01_modified.

Why: in data/curated_HS01 all ten HS01 customers are the same P01 pattern (same switch month, same pack shift, same
declared preferences, balance only in cookies). The variant generates a more varied HS01 world through the real
pipeline, so every table in the folder agrees with every other one (raw -> harmonized -> curated -> signals):

- products: the product catalogue data/client_input/product.csv (Oreo, belVita, Cadbury, CLIF, Neutrogena) replaces the generic
  seed products. datagen/variants/hs01_modified/seed/product_catalogue_map.csv classifies each catalogue SKU in the
  CDF product taxonomy (category, indulgence tier, pack format, claims) and names the generic SKUs it replaces; every
  generic SKU code in the specs and the generator config is rewritten through that crosswalk. Gaps take the nearest
  catalogue product (Oreo Thins for smaller indulgent cookies, Cadbury singles for chocolate minis, CLIF Builders as
  the better-for-you choice of a chocolate buyer). The curated product table keeps the catalogue's company_name and
  catalogue_category alongside, and approximate nutrition (seed/product_nutrition.csv).
- P01 Mindful Treater: some small packs already before the shift (the mix changes, it does not appear from nothing)
- P24 Chocolate Mindful Treater, P25 Gradual Rebalancer (never declares a preference), P26 Family Rebalancer

Steps: a temporary git worktree of the working tree's tracked files (HEAD plus uncommitted changes, via git stash
create; untracked files are not included), the variant copied over it, the generator and every pipeline stage run in
it, then the HS01 customers cut out with the same code as curated_HS01 (scripts/build_curated_hs01.py):
  fit tier strong or good for HS01 AND golden need state primary_use_case = HS01 with high or medium confidence.
On top of the cut: the benefit layer (product_claim.benefit_code / benefit_source, reference/benefit_lookup) and
nutrition columns on product from the variant's product_nutrition.csv (product information data, not in raw), and
use_case/customer_use_case_rank.csv (the HS01 rows of the use-case rank, see build_curated_hs01.write_rank).
The raw intelligence extracts of the same run (Sprinklr social listening, Google Trends) are kept flat in their area
folder (intelligence/<area>/<dataset>_<date>_<n>.csv), next to the curated intelligence tables, which are then rebuilt
from them by scripts/build_curated_modified_intelligence.py. They are frozen (since 2026-12-03): a rebuild keeps the
extracts already in the folder, so product changes do not reach the market and social data.
The main data/ folders are not touched.

The variant may also add rows to the signal model (model/<catalogue>_add.csv appended to data_model/signal_model/
<catalogue>.csv, then the signal schemas rebuilt): HS01_CARE_PORTION_QUESTIONS, the brief's Pega evidence for HS01, exists
in this variant only, so the tagged main world is unchanged.

Run: .venv/bin/python scripts/build_curated_hs01_modified.py
"""
import csv
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_curated_hs01 as hs01  # noqa: E402
import json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VARIANT = ROOT / "datagen" / "variants" / "hs01_modified"
OUT = ROOT / "data" / "curated_modified"
STAGES = ["harmonize", "check_plausibility", "build_identity", "build_curated_domain", "build_curated_market",
          "build_curated_signals", "build_golden_schema", "build_golden", "build_customer_use_case_links",
          "build_use_case_fit"]


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout


UNIT = {"oz": ("g", 28.3495), "fl_oz": ("ml", 29.5735)}   # the raw Product2 contract takes g / ml


def catalogue(root):
    """The product catalogue (data/client_input/product.csv) joined to the variant's map: one row per SKU, in catalogue order."""
    rd = lambda p: list(csv.DictReader(Path(p).open(newline="", encoding="utf-8")))
    cmap = {r["sku"]: r for r in rd(VARIANT / "seed" / "product_catalogue_map.csv")}
    rows = rd(root / "data" / "client_input" / "product.csv")
    missing = [r["sku"] for r in rows if r["sku"] not in cmap]
    if missing:
        raise SystemExit(f"product_catalogue_map.csv has no row for {missing}")
    return [{**r, **{f"map_{k}": v for k, v in cmap[r["sku"]].items()}} for r in rows]


def write_seed(wt, cat):
    """Replace the generator's product seed with the catalogue (Product2 ids, SKUs, names, prices from data/client_input/product.csv;
    taxonomy from the map). Returns the crosswalk generic SKU -> catalogue SKU."""
    slug = lambda t: re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")
    skus, products, cross = [], {}, {}
    for r in cat:
        unit, factor = UNIT[r["net_unit"]]
        skus.append({"product2_id": r["product_id"], "sku": r["sku"], "product_key": r["product_group_key"], "brand": r["brand"],
                     "sub_brand": r["sub_brand"], "category": r["map_category"], "product_line": r["map_product_line"],
                     "product_name": r["product_name"], "indulgence_tier": r["map_indulgence_tier"], "pack_size": r["map_pack_size"],
                     "pack_count": r["pack_count"], "net_quantity": str(round(float(r["net_quantity"]) * factor)), "net_unit": unit,
                     "list_price_usd": f"{float(r['list_price']):.2f}", "nutrition_claims": r["map_nutrition_claims"],
                     "sourcing_claims": r["map_sourcing_claims"]})
        p = products.setdefault(r["sub_brand"], {"product_key": r["product_group_key"], "brand": r["brand"], "sub_brand": r["sub_brand"],
                                                 "category": r["map_category"], "product_line": r["map_product_line"],
                                                 "product_name": f"{r['brand']} {r['sub_brand']}", "indulgence_tier": r["map_indulgence_tier"],
                                                 "price_usd": f"{float(r['list_price']):.2f}",
                                                 "page_path": "/products/" + slug(f"{r['brand']} {r['sub_brand']}")})
        if p["indulgence_tier"] != r["map_indulgence_tier"]:
            raise SystemExit(f"{r['sub_brand']}: one indulgence tier per sub-brand (taxonomy on sub-brand)")
        for old in filter(None, r["map_replaces"].split(";")):
            cross[old] = r["sku"]
    for name, rows in (("cpg_demo_skus", skus), ("cpg_demo_products", list(products.values()))):
        path = wt / "data" / "seed" / f"{name}.csv"
        with path.open(newline="", encoding="utf-8") as f:
            cols = csv.DictReader(f).fieldnames
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        schema = wt / "data_model" / "data_schema" / "seed" / f"{name}.schema.json"   # documentation: enums follow the seed
        sch = json.loads(schema.read_text(encoding="utf-8"))
        for col, spec in sch["properties"].items():
            if "enum" in spec and col in ("brand", "sub_brand", "category", "product_line"):
                spec["enum"] = sorted({r[col] for r in rows})
            if col in ("sku", "product_key") and "pattern" in spec:
                spec.pop("pattern")
        schema.write_text(json.dumps(sch, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return cross


def rewrite_skus(path, cross):
    """Generic SKU codes -> catalogue SKUs in a spec / config file; a flat list keeps each SKU once."""
    text = path.read_text(encoding="utf-8")
    new = re.sub(r"\b(?:CKI|CHO|SER|SUN)-[A-Z]{3}-[A-Z]{3}-\d{3}\b", lambda m: cross[m.group(0)], text)
    def dedupe(m):
        items = [x.strip() for x in m.group(1).split(",")]
        return "[" + ", ".join(dict.fromkeys(items)) + "]" if all(x in cross.values() for x in items) else m.group(0)
    new = re.sub(r"\[([^\[\]]+)\]", dedupe, new)
    if new != text:
        path.write_text(new, encoding="utf-8")


def apply_variant(wt):
    for spec in (VARIANT / "specs").glob("P*.yaml"):
        shutil.copy(spec, wt / "datagen" / "specs" / spec.name)
    cross = write_seed(wt, catalogue(wt))
    for path in [*sorted((wt / "datagen" / "specs").glob("P*.yaml")), wt / "datagen" / "config.yaml"]:
        rewrite_skus(path, cross)
    for add in sorted((VARIANT / "model").glob("*_add.csv")):       # signal-model rows of the variant (header line skipped)
        cat = wt / "data_model" / "signal_model" / add.name.replace("_add.csv", ".csv")
        body = cat.read_text(encoding="utf-8")
        rows = add.read_text(encoding="utf-8").splitlines()[1:]
        cat.write_text(body + ("" if body.endswith("\n") else "\n") + "\n".join(rows) + "\n", encoding="utf-8")


VARIANT_PROFILES = {"P01", "P24", "P25", "P26", "P27"}


def select(wt):
    rd = lambda p: list(csv.DictReader((wt / p).open(newline="")))
    need = {r["customer_id"]: r for r in rd("data/golden/customer_need_state.csv")}
    picked = {}
    for r in rd("data/use_case/use_case_customer_fit.csv"):
        n = need.get(r["customer_id"], {})
        if (r["use_case"] == hs01.USE_CASE and r["fit_tier"] in ("strong", "good")
                and n.get("primary_use_case") == hs01.USE_CASE and n.get("confidence") in ("high", "medium")):
            picked[r["customer_id"]] = r["seeded_profile"]
        elif r["use_case"] == hs01.USE_CASE and r["seeded_profile"][:3] in VARIANT_PROFILES:   # why a variant user is out
            print(f"  not picked: {r['seeded_profile']} {r['customer_id']}: HS01 {r['fit_tier']} {r.get('fit_score', '')} missing {r.get('missing_core_evidence')}, "
                  f"primary {n.get('primary_use_case')} ({n.get('confidence')}), alternative {n.get('alternative_use_case')} {n.get('alternative_status')}")
    return picked


def add_nutrition(out):
    cat = {r["sku"]: r for r in csv.DictReader((ROOT / "data" / "client_input" / "product.csv").open(newline="", encoding="utf-8"))}
    nut = {r["sku"]: r for r in csv.DictReader((VARIANT / "seed" / "product_nutrition.csv").open(newline=""))}
    path = out / "commerce" / "product.csv"
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        extra = ["company_name", "catalogue_category", "energy_kcal_per_100g", "sugars_g_per_100g", "portion_g",
                 "kcal_per_portion", "sugars_g_per_portion"]
        columns = reader.fieldnames + extra
        rows = list(reader)
    for r in rows:
        c = cat.get(r["sku"], {})
        r.update({"company_name": c.get("company_name", ""), "catalogue_category": c.get("category", "")})
        n = nut.get(r["sku"])
        if n:
            g = float(n["portion_g"])
            r.update({"energy_kcal_per_100g": n["energy_kcal_per_100g"], "sugars_g_per_100g": n["sugars_g_per_100g"],
                      "portion_g": n["portion_g"], "kcal_per_portion": round(float(n["energy_kcal_per_100g"]) * g / 100),
                      "sugars_g_per_portion": round(float(n["sugars_g_per_100g"]) * g / 100, 1)})
    hs01.write("commerce/product.csv", columns, rows, out)
    print(f"commerce/product.csv: nutrition on {sum(1 for r in rows if r['sku'] in nut)} of {len(rows)} products")


def frozen_intelligence():
    """The raw intelligence extracts already in the folder: frozen since 2026-12-03 (market and social data cannot be
    traced to a customer), so a rebuild keeps them byte for byte. {relative path: bytes}"""
    src = OUT / "intelligence"
    return {f.relative_to(OUT): f.read_bytes() for f in sorted(src.rglob("*.csv")) if re.search(r"_\d{8}_\d+\.csv$", f.name)} \
        if src.exists() else {}


def copy_raw_intelligence(wt, frozen):
    if frozen:                                            # keep the frozen extracts; the run's own are not used
        for rel, data in frozen.items():
            (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
            (OUT / rel).write_bytes(data)
            print(f"raw {rel} (frozen, kept)")
        return
    src = wt / "data" / "sample" / "intelligence"
    for f in sorted(src.rglob("*.csv")):
        dest = OUT / "intelligence" / f.relative_to(src).parts[0] / f.name  # flat: intelligence/<area>/<file>
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, dest)
        print(f"raw {dest.relative_to(OUT)}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        wt = Path(tmp) / "wt"
        base = run(["git", "stash", "create"], ROOT).strip() or "HEAD"    # the working tree's tracked files, not only HEAD
        run(["git", "worktree", "add", "--detach", str(wt), base], ROOT)
        try:
            apply_variant(wt)
            py = sys.executable
            run([py, "scripts/build_signal_schema.py"], wt)
            print(run([py, "-m", "datagen.build"], wt).splitlines()[0])
            for stage in STAGES:
                run([py, f"scripts/{stage}.py"], wt)
                print(f"  {stage} ok")
            picked = select(wt)
            by_profile = {}
            for p in picked.values():
                by_profile[p.split()[0]] = by_profile.get(p.split()[0], 0) + 1
            print(f"HS01 customers: {len(picked)} {dict(sorted(by_profile.items()))}")
            frozen = frozen_intelligence()
            hs01.cut(wt / "data" / "curated", OUT, set(picked))
            hs01.add_benefits(OUT)
            add_nutrition(OUT)
            hs01.write_rank(OUT, wt / "data/use_case/use_case_customer_fit.csv", wt / "data/golden/customer_need_state.csv")
            copy_raw_intelligence(wt, frozen)
            run([py, str(ROOT / "scripts" / "build_curated_modified_intelligence.py")], ROOT)
            hs01.write("reference/customer_variant.csv", ["customer_id", "seeded_profile"],
                       [{"customer_id": c, "seeded_profile": p} for c, p in sorted(picked.items(), key=lambda x: (x[1], x[0]))], OUT)
        finally:
            run(["git", "worktree", "remove", "--force", str(wt)], ROOT)


if __name__ == "__main__":
    main()
