"""Build data/curated_HS01: the curated layer cut down to the customers with a strong fit for HS01.

- customers: the HS01 rows of data/use_case/use_case_customer_fit.csv with fit_tier == "strong"
- per-customer tables (with a customer_id column) keep only those customers;
  hs_customer_evidence also keeps only its HS01 rows
- tables without a customer (product, product_claim, market and social intelligence) are copied whole
- every column is kept; the folder layout matches data/curated
- working data (folders starting with "_", run reports) is left out

Run: .venv/bin/python scripts/build_curated_hs01.py
"""
import csv
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "curated"
OUT = ROOT / "data" / "curated_HS01"
FIT = ROOT / "data" / "use_case" / "use_case_customer_fit.csv"
USE_CASE = "HS01"


def strong_customers():
    with FIT.open(newline="") as f:
        return {r["customer_id"] for r in csv.DictReader(f)
                if r["use_case"] == USE_CASE and r["fit_tier"] == "strong"}


def main():
    customers = strong_customers()
    print(f"{USE_CASE}: {len(customers)} strong-fit customers")
    if OUT.exists():
        shutil.rmtree(OUT)

    for src in sorted(CURATED.rglob("*.csv")):
        rel = src.relative_to(CURATED)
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
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(kept)
        print(f"{str(rel):62} {len(kept):6} of {len(rows):6} rows")


if __name__ == "__main__":
    main()
