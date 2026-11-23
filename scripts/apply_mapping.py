"""Dry run of the source -> canonical mappings: apply them, write one CSV per entity to --out, report violations.

Same engine as scripts/harmonize.py (scripts/mapping_engine.py), but writes to a scratch folder and never
quarantines: it shows every violation. Usage: python scripts/apply_mapping.py --out <dir> [--stage harmonized|curated] [--client cpg_demo]
"""
import argparse, csv
from pathlib import Path

from mapping_engine import csv_value, run, validate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    ap.add_argument("--out", required=True)
    ap.add_argument("--stage", default="curated", choices=["harmonized", "curated"],
                    help="harmonized: raw -> harmonized; curated: harmonized -> domain (reads data/harmonized)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    produced, schemas, _, log, report = run(a.client, a.stage)
    print("\n".join(log) + "\n")
    total_err = 0
    for ent, rows in produced.items():
        with (out / f"{ent}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=schemas[ent]["x-column-order"], lineterminator="\n")
            w.writeheader()
            w.writerows([{k: csv_value(v) for k, v in r.items()} for r in rows])
        errs = validate(rows, schemas[ent])
        total_err += sum(errs.values())
        print(f"{ent:18} rows={len(rows):5}  " + ("valid" if not errs else f"{sum(errs.values())} violations"))
        for e, n in errs.most_common(8):
            print(f"    {n:4}x {e}")
    if report:
        print("\nload / transform notes:")
        for e, n in report.most_common(12):
            print(f"    {n:4}x {e}")
    print(f"\n{total_err} schema violations; output in {out}")


if __name__ == "__main__":
    main()
