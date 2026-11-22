"""Harmonize raw sample data into the canonical CDP model (contract + mapping driven).

For a client, applies every mapping in data_model/mappings/<client>/ (engine: scripts/mapping_engine.py):
  raw file (newest per source contract) -> declared repairs -> mapping -> canonical rows -> schema validation
Valid rows are written to   data/harmonized/<domain>/<entity>.csv   (all sources combined; lineage columns say where
each row came from; sorted by primary key, so output is deterministic). Rows that still break their canonical schema,
or repeat a primary key, go to data/harmonized/_quarantine/<entity>.csv with a _reason column - never silently dropped.
A run summary is written to data/harmonized/_run_report.json.

Sources without a contract + mapping yet (Pega, Sprinklr, Google Trends) are not touched; their earlier files stay
where scripts/harmonize_legacy.py left them.

Usage: python scripts/harmonize.py [--client cpg_demo]
"""
import argparse, csv, json, shutil
from collections import Counter
from pathlib import Path

from mapping_engine import csv_value, row_errors, run

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "harmonized"
DOMAINS = ("customer", "engagement", "commerce")


def sort_key(row, pk):
    return tuple("" if row.get(k) is None else str(row.get(k)) for k in pk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    produced, schemas, domains, log, report = run(a.client)
    print("\n".join(log) + "\n")
    for d in DOMAINS + ("_quarantine",):  # rebuilt from scratch every run
        shutil.rmtree(OUT / d, ignore_errors=True)
    summary = {"client_id": a.client, "entities": {}, "load_notes": dict(report)}
    for ent in sorted(produced, key=lambda e: (domains[e], e)):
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
        path = OUT / domains[ent] / f"{ent}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows([{k: csv_value(v) for k, v in r.items()} for r, _ in good])
        if bad:
            q = OUT / "_quarantine" / f"{ent}.csv"
            q.parent.mkdir(parents=True, exist_ok=True)
            with q.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols + ["_reason"], lineterminator="\n")
                w.writeheader()
                w.writerows([{**{k: csv_value(v) for k, v in r.items()}, "_reason": "; ".join(why)} for r, why in bad])
        by_source = Counter(f"{r['source_system']}:{r['source_object']}" for r, _ in good)
        summary["entities"][ent] = {"domain": domains[ent], "model_version": schema.get("x-model-version"),
                                    "rows": len(good), "quarantined": len(bad), "by_source": dict(sorted(by_source.items())),
                                    "file": str(path.relative_to(ROOT))}
        print(f"{domains[ent]:10} {ent:18} rows={len(good):5} quarantined={len(bad):3}  {dict(sorted(by_source.items()))}")
    (OUT / "_run_report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report:
        print("\nload notes:", dict(report))
    q = sum(e["quarantined"] for e in summary["entities"].values())
    print(f"\n{sum(e['rows'] for e in summary['entities'].values())} rows written, {q} quarantined -> {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
