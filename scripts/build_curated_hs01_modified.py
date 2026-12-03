"""Build data/curated_modified: an HS01 dataset generated from the variant in datagen/variants/hs01_modified.

Why: in data/curated_HS01 all ten HS01 customers are the same P01 pattern (same switch month, same pack shift, same
declared preferences, balance only in cookies). The variant generates a more varied HS01 world through the real
pipeline, so every table in the folder agrees with every other one (raw -> harmonized -> curated -> signals):

- seed: a better-for-you chocolate (Chocolate SB Balance: dark minis and bar, reduced sugar)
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
from them by scripts/build_curated_modified_intelligence.py. They are the variant run's raw files, not data/sample's.
The main data/ folders are not touched.

The variant may also add rows to the signal model (model/<catalogue>_add.csv appended to data_model/signal_model/
<catalogue>.csv, then the signal schemas rebuilt): HS01_CARE_PORTION_QUESTIONS, the brief's Pega evidence for HS01, exists
in this variant only, so the tagged main world is unchanged.

Run: .venv/bin/python scripts/build_curated_hs01_modified.py
"""
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_curated_hs01 as hs01  # noqa: E402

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


def apply_variant(wt):
    for spec in (VARIANT / "specs").glob("P*.yaml"):
        shutil.copy(spec, wt / "datagen" / "specs" / spec.name)
    for name in ("cpg_demo_skus", "cpg_demo_products"):
        add = (VARIANT / "seed" / f"{name}_add.csv").read_text()
        seed = wt / "data" / "seed" / f"{name}.csv"
        seed.write_text(seed.read_text() + add)
        schema = wt / "data_model" / "data_schema" / "seed" / f"{name}.schema.json"
        new_subs = {line.split(",")[4 if name == "cpg_demo_skus" else 2] for line in add.splitlines() if line}
        text = schema.read_text()
        for sub in sorted(new_subs):
            if f'"{sub}"' not in text:
                text = text.replace('"Chocolate_SB_Classic",', f'"{sub}",\n        "Chocolate_SB_Classic",', 1)
        schema.write_text(text)
    for add in sorted((VARIANT / "model").glob("*_add.csv")):       # signal-model rows of the variant (header line skipped)
        cat = wt / "data_model" / "signal_model" / add.name.replace("_add.csv", ".csv")
        body = cat.read_text(encoding="utf-8")
        rows = add.read_text(encoding="utf-8").splitlines()[1:]
        cat.write_text(body + ("" if body.endswith("\n") else "\n") + "\n".join(rows) + "\n", encoding="utf-8")


def select(wt):
    rd = lambda p: list(csv.DictReader((wt / p).open(newline="")))
    need = {r["customer_id"]: r for r in rd("data/golden/customer_need_state.csv")}
    picked = {}
    for r in rd("data/use_case/use_case_customer_fit.csv"):
        n = need.get(r["customer_id"], {})
        if (r["use_case"] == hs01.USE_CASE and r["fit_tier"] in ("strong", "good")
                and n.get("primary_use_case") == hs01.USE_CASE and n.get("confidence") in ("high", "medium")):
            picked[r["customer_id"]] = r["seeded_profile"]
    return picked


def add_nutrition(out):
    nut = {r["sku"]: r for r in csv.DictReader((VARIANT / "seed" / "product_nutrition.csv").open(newline=""))}
    path = out / "commerce" / "product.csv"
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        extra = ["energy_kcal_per_100g", "sugars_g_per_100g", "portion_g", "kcal_per_portion", "sugars_g_per_portion"]
        columns = reader.fieldnames + extra
        rows = list(reader)
    for r in rows:
        n = nut.get(r["sku"])
        if n:
            g = float(n["portion_g"])
            r.update({"energy_kcal_per_100g": n["energy_kcal_per_100g"], "sugars_g_per_100g": n["sugars_g_per_100g"],
                      "portion_g": n["portion_g"], "kcal_per_portion": round(float(n["energy_kcal_per_100g"]) * g / 100),
                      "sugars_g_per_portion": round(float(n["sugars_g_per_100g"]) * g / 100, 1)})
    hs01.write("commerce/product.csv", columns, rows, out)
    print(f"commerce/product.csv: nutrition on {sum(1 for r in rows if r['sku'] in nut)} of {len(rows)} products")


def copy_raw_intelligence(wt):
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
            hs01.cut(wt / "data" / "curated", OUT, set(picked))
            hs01.add_benefits(OUT)
            add_nutrition(OUT)
            hs01.write_rank(OUT, wt / "data/use_case/use_case_customer_fit.csv", wt / "data/golden/customer_need_state.csv")
            copy_raw_intelligence(wt)
            run([py, str(ROOT / "scripts" / "build_curated_modified_intelligence.py")], ROOT)
            hs01.write("reference/customer_variant.csv", ["customer_id", "seeded_profile"],
                       [{"customer_id": c, "seeded_profile": p} for c, p in sorted(picked.items(), key=lambda x: (x[1], x[0]))], OUT)
        finally:
            run(["git", "worktree", "remove", "--force", str(wt)], ROOT)


if __name__ == "__main__":
    main()
