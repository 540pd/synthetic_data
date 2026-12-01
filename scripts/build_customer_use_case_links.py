"""Customer -> use case links, one row per customer x use case with a reading (supported, partial or counter).

Columns: who the customer is (curated customer tables + golden customer_360), the use case (catalogue), the reading
(golden customer_360 status, score = 2 x core + supporting as in build_golden.py), its role and confidence
(golden customer_need_state for the primary reading; the same rule applied to the others), the evidence that fired
(curated signals hs_customer_evidence), the audience (golden customer_audience), the use case's features
(golden customer_features: baseline, window and direction of every indicator its evidence reads; blank for indicators
other use cases use, plus a readable summary column) and, in test data, what the customer
was seeded as (seed manifest).

Confidence per row:
  primary      -> customer_need_state.confidence (high: supported, no credible alternative; medium: supported with a
                  partial alternative; low: two supported readings, or the primary is only partial)
  alternative  -> low (a credible second reading: has core web evidence of its own)
  other        -> low if supported or partial (a stronger reading exists), none if counter

Usage: python scripts/build_customer_use_case_links.py -> data/use_case/customer_use_case_links.csv
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/use_case/customer_use_case_links.csv"
rd = lambda p: list(csv.DictReader((ROOT / p).open(encoding="utf-8")))

c360 = {r["customer_id"]: r for r in rd("data/golden/customer_360.csv")}
need = {r["customer_id"]: r for r in rd("data/golden/customer_need_state.csv")}
aud = {(r["customer_id"], r["use_case"]): r for r in rd("data/golden/customer_audience.csv")}
reg = {r["customer_id"]: r for r in rd("data/curated/customer/customer_registry.csv")}
ind = {r["customer_id"]: r for r in rd("data/curated/customer/individual.csv")}
addr = {}
for r in rd("data/curated/customer/contact_point.csv"):
    if r["channel"] == "postal_address":
        addr.setdefault(r["customer_id"], r)
uc_cat = {r["use_case"]: r for r in rd("data_model/signal_model/use_case_catalog.csv")}
seed = {r["source_id"]: r for r in rd("data/seed/seed_manifest.csv")}
ev = defaultdict(list)
for e in rd("data/curated/signals/hs_customer_evidence.csv"):
    ev[(e["customer_id"], e["use_case"])].append(e)

# use-case features: the indicators each use case's evidence reads (hs_evidence_catalog), values from golden customer_features
feat = {r["customer_id"]: r for r in rd("data/golden/customer_features.csv")}
ind_desc = {r["indicator_code"]: r["description"] for r in rd("data_model/signal_model/indicator_catalog.csv")}
uc_ind = defaultdict(list)
for e in rd("data_model/signal_model/hs_evidence_catalog.csv"):
    for x in e["indicators"].split(";"):
        x = x.strip()
        if x and x not in uc_ind[e["use_case"]]:
            uc_ind[e["use_case"]].append(x)
ALL_IND = sorted({x for v in uc_ind.values() for x in v})


def features(cust, uc):
    f = feat.get(cust, {})
    cols, summ = {}, []
    for x in ALL_IND:
        used = x in uc_ind[uc]
        b, w, d = (f.get(f"{x}_{k}", "") for k in ("baseline", "window", "direction"))
        cols[f"{x}_baseline"], cols[f"{x}_window"], cols[f"{x}_direction"] = (b, w, d) if used else ("", "", "")
        if used:
            summ.append(f"{ind_desc.get(x, x)} [{x}]: {b or 0} -> {w or 0} ({d or 'no_activity'})")
    return {"use_case_indicators": "; ".join(uc_ind[uc]), "use_case_features": " | ".join(summ),
            "baseline_period": f.get("baseline_period", ""), "window_period": f.get("window_period", ""), **cols}


rank = {"supported": 0, "partial": 1, "counter": 2}
rows = []
for cust, c in c360.items():
    n = need.get(cust, {})
    r_ = reg.get(cust, {})
    s = seed.get(r_.get("anchor_value", ""), {})
    i, a = ind.get(cust, {}), addr.get(cust, {})
    for uc in sorted(uc_cat):
        status = c.get(f"{uc.lower()}_status", "none")
        if status not in rank:
            continue
        es = ev[(cust, uc)]
        fired = [e for e in es if e["supports"] == "true" and e["is_counter_evidence"] == "false"]
        counter = [e for e in es if e["supports"] == "true" and e["is_counter_evidence"] == "true"]
        core = [e for e in fired if e["evidence_strength"] == "core"]
        supp = [e for e in fired if e["evidence_strength"] == "supporting"]
        if n.get("primary_use_case") == uc:
            role, conf = "primary", n["confidence"]
            why = f"primary reading; {n['rationale']}"
        elif n.get("alternative_use_case") == uc:
            role, conf, why = "alternative", "low", f"credible alternative to {n['primary_use_case']}"
        else:
            role = "other"
            conf = "none" if status == "counter" else "low"
            why = "counter evidence outweighs it" if status == "counter" else \
                f"weaker than the primary reading {n.get('primary_use_case') or '-'}"
        au = aud.get((cust, uc), {})
        u = uc_cat[uc]
        rows.append({
            "customer_id": cust, "customer_type": r_.get("customer_type", ""),
            "anchor": f'{r_.get("anchor_namespace", "")}={r_.get("anchor_value", "")}',
            "full_name": i.get("full_name", ""), "age_band": c.get("age_band", ""), "gender": i.get("gender_identity", ""),
            "city": a.get("city", ""), "state": a.get("state_code", ""), "country": a.get("country_code", ""),
            "loyalty_status": c.get("loyalty_status", ""), "top_category": c.get("top_category", ""),
            "use_case": uc, "use_case_name": u["name"], "signal_type": u["signal_type"],
            "understanding_need": f'{u["understanding_need"]} {u["understanding_need_name"]}',
            "brand_act": f'{u["brand_act"]} {u["brand_act_name"]}',
            "status": status, "role": role, "confidence": conf, "confidence_reason": why,
            "score": 2 * len(core) + len(supp),
            "core_evidence_count": len(core), "supporting_evidence_count": len(supp), "counter_evidence_count": len(counter),
            "sources_converging": c.get(f"{uc.lower()}_sources_converging", ""),
            "evidence_sources": "; ".join(sorted({e["evidence_source"] for e in fired})),
            "core_evidence": "; ".join(e["evidence_code"] for e in core),
            "supporting_evidence": "; ".join(e["evidence_code"] for e in supp),
            "counter_evidence": "; ".join(e["evidence_code"] for e in counter),
            "evidence_detail": " | ".join(f'{e["evidence_code"]}: {e["observed_value"]}' for e in fired + counter),
            "in_audience": bool(au), "audience_id": au.get("audience_id", ""), "is_activatable": au.get("is_activatable", ""),
            "eligible_channels": au.get("eligible_channels", ""), "suppression_reason": au.get("suppression_reason", ""),
            "seeded_profile": f'{s.get("profile_id", "")} {s.get("notes", "")}'.strip(),
            "seeded_use_case": s.get("use_case", ""), "seeded_role": s.get("seed_role", ""),
            "matches_seed": s.get("use_case", "") == uc,
            "as_of_date": n.get("as_of_date", ""),
            **features(cust, uc),
        })

rows.sort(key=lambda r: (r["customer_id"], {"primary": 0, "alternative": 1, "other": 2}[r["role"]], rank[r["status"]], r["use_case"]))
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} rows, {len({r['customer_id'] for r in rows})} customers")
