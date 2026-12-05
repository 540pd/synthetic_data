"""Build data/curated/use_case/customer_use_case_map.csv: which use cases each customer belongs to.

Many to many: one row per customer x use case the customer fits, so a customer appears once for every use case whose
evidence fits them. Read from the use-case fit (data/use_case/use_case_customer_fit.csv, built by build_use_case_fit.py)
and the golden need state (data/golden/customer_need_state.csv: the customer's primary reading).

  membership  member     fit tier strong or good: the evidence supports the use case
              candidate  fit tier possible: partial evidence, worth watching; not in an audience
  Tiers weak and not_a_fit are left out (no row).
  A use case with a definition card (HS01; scripts/use_case_definition.py) also fills qualifies, strength (0-1),
  evidence_confidence (personal sources), must_haves_met / must_haves_missing and context_evidence (market signals,
  shown, never counted); for the other use cases these are empty.

Grain: one row per customer_id x use_case. Primary key (customer_id, use_case); customer_id -> customer_registry.

Run after build_use_case_fit.py: .venv/bin/python scripts/build_curated_use_case_map.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIT = ROOT / "data" / "use_case" / "use_case_customer_fit.csv"
NEED = ROOT / "data" / "golden" / "customer_need_state.csv"
OUT = ROOT / "data" / "curated" / "use_case" / "customer_use_case_map.csv"
MEMBERSHIP = {"strong": "member", "good": "member", "possible": "candidate"}
TIER_ORDER = {"strong": 0, "good": 1, "possible": 2}
COLUMNS = ["customer_id", "use_case", "use_case_name", "membership", "fit_tier", "fit_score", "rank_in_use_case", "role",
           "is_primary_use_case", "need_state_confidence", "in_audience", "audience_id", "core_fired", "supporting_fired",
           "sources_fired", "core_evidence", "qualifies", "strength", "evidence_confidence", "must_haves_met",
           "must_haves_missing", "context_evidence", "fit_reason", "as_of_date"]


def rd(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    need = {r["customer_id"]: r for r in rd(NEED)}
    rows = []
    for r in rd(FIT):
        if r["fit_tier"] not in MEMBERSHIP:
            continue
        n = need.get(r["customer_id"], {})
        rows.append({
            "customer_id": r["customer_id"], "use_case": r["use_case"], "use_case_name": r["use_case_name"],
            "membership": MEMBERSHIP[r["fit_tier"]], "fit_tier": r["fit_tier"], "fit_score": r["fit_score"],
            "rank_in_use_case": r["rank"], "role": r["role"],
            "is_primary_use_case": str(n.get("primary_use_case") == r["use_case"]).lower(),
            "need_state_confidence": n.get("confidence", "") if n.get("primary_use_case") == r["use_case"] else "",
            "in_audience": str(r["in_audience"] == "True").lower(), "audience_id": r["audience_id"],
            "core_fired": r["core_fired"], "supporting_fired": r["supporting_fired"], "sources_fired": r["sources_fired"],
            "core_evidence": r["core_evidence"],
            "qualifies": r["qualifies"].lower(), "strength": r["strength"],
            "evidence_confidence": r["confidence"] if r["definition_level"] else "",
            "must_haves_met": r["must_haves_met"], "must_haves_missing": r["must_haves_missing"],
            "context_evidence": r["context_evidence"], "fit_reason": r["fit_reason"], "as_of_date": n.get("as_of_date", "")})
    rows.sort(key=lambda x: (x["customer_id"], TIER_ORDER[x["fit_tier"]], -float(x["fit_score"] or 0), x["use_case"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    per = {}
    for x in rows:
        per.setdefault(x["customer_id"], []).append(x["membership"])
    multi = sum(1 for v in per.values() if len(v) > 1)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} rows, {len(per)} customers "
          f"({sum(1 for x in rows if x['membership'] == 'member')} member rows; {multi} customers in more than one use case)")


if __name__ == "__main__":
    main()
