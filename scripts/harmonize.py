"""Harmonize: raw -> harmonized (cleaned, standardised, still source-shaped).

For a client, applies the GENERATED raw -> harmonized mappings in data_model/mappings/<client>/harmonized/
(built from the *.harmonize.json specs by scripts/build_harmonized_model.py; engine: scripts/mapping_engine.py):
  newest raw file per source contract -> declared repairs -> standardisation -> schema validation
Valid rows go to the file named by each harmonized schema (x-file), i.e. data/harmonized/<source hierarchy>/<dataset>.csv,
one table per source object, sorted by primary key (deterministic). Rows that break their harmonized schema or repeat
a primary key go to data/harmonized/_quarantine/<dataset>.csv with a _reason column - never silently dropped.
Summary: data/harmonized/_run_report.json.

Combining sources into domain entities happens in the curated layer (scripts/build_curated_domain.py).
Sources without a contract yet (Pega, Sprinklr, Google Trends) are not touched.

Usage: python scripts/harmonize.py [--client cpg_demo]
"""
import argparse, csv, json, shutil
from collections import Counter
from pathlib import Path

from mapping_engine import csv_value, row_errors, run

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "harmonized"


def sort_key(row, pk):
    return tuple("" if row.get(k) is None else str(row.get(k)) for k in pk)


def write_valid_and_quarantine(produced, schemas, path_for, quarantine_dir):
    """Validate rows, write valid ones to path_for(entity) and the rest to quarantine. Returns per-entity summary."""
    summary = {}
    shutil.rmtree(quarantine_dir, ignore_errors=True)
    for ent in sorted(produced):
        schema, rows = schemas[ent], produced[ent]
        pk, cols = schema["x-primary-key"], schema["x-column-order"]
        good, bad, seen = [], [], set()
        for r in sorted(rows, key=lambda r: sort_key(r, pk)):
            reasons = row_errors(r, schema)
            key = sort_key(r, pk)
            if key in seen:
                reasons.append(f"duplicate primary key {pk}")
            seen.add(key)
            (bad if reasons else good).append((r, reasons))
        path = path_for(ent)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows([{k: csv_value(v) for k, v in r.items()} for r, _ in good])
        if bad:
            q = quarantine_dir / f"{ent}.csv"
            q.parent.mkdir(parents=True, exist_ok=True)
            with q.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols + ["_reason"], lineterminator="\n")
                w.writeheader()
                w.writerows([{**{k: csv_value(v) for k, v in r.items()}, "_reason": "; ".join(why)} for r, why in bad])
        summary[ent] = {"rows": len(good), "quarantined": len(bad), "file": str(path.relative_to(ROOT)),
                        "by_source": dict(sorted(Counter(f"{r.get('source_system', schema.get('x-source-system'))}:"
                                                         f"{r.get('source_object', schema.get('x-source-object'))}" for r, _ in good).items()))}
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    produced, schemas, _, log, report = run(a.client, "harmonized")
    print("\n".join(log) + "\n")
    for d in ("customer", "engagement", "commerce"):  # earlier layout (domain entities in harmonized) - now curated
        shutil.rmtree(OUT / d, ignore_errors=True)
    summary = write_valid_and_quarantine(produced, schemas, lambda e: ROOT / schemas[e]["x-file"], OUT / "_quarantine")
    for ent, s in summary.items():
        print(f"{ent:24} rows={s['rows']:5} quarantined={s['quarantined']:3}  -> {s['file']}")
    (OUT / "_run_report.json").write_text(json.dumps({"client_id": a.client, "stage": "harmonized", "tables": summary,
                                                       "load_notes": dict(report)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report:
        print("\nload notes:", dict(report))
    print(f"\n{sum(s['rows'] for s in summary.values())} rows written, {sum(s['quarantined'] for s in summary.values())} quarantined")


if __name__ == "__main__":
    main()
