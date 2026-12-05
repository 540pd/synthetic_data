"""How well every customer fits every use case: a 0-100 fit score, a fit tier and a rank, for picking customer subsets.

Writes
  data/use_case/use_case_customer_fit.csv  one row per use case x customer (10 x 230), ranked within the use case
  data/use_case/customer_fit_matrix.csv    one row per customer: fit score and tier per use case, best and second fit
  data/use_case/use_case_fit_summary.csv   per use case: customers per tier, and how the tiers line up with the seeding

Fit score (0-100), comparable across use cases because each part is a share of what the use case can have:
  evidence     60 x (2 x core fired + supporting fired) / (2 x core + supporting in the use case's catalogue)
  convergence  20 x sources the fired evidence comes from / sources the use case's evidence can come from
  focus        20 if the use case is the customer's primary reading, 10 if the alternative, 0 otherwise
  counter      -20 for each counter-evidence item that fired
  floor 0; capped at 30 when the use case reads 'none' (supporting evidence only, or HS10 without its required evidence)

Fit tier (rule-based, so it can be explained; the score orders customers within a tier):
  strong    supported, primary reading, confidence high
  good      supported otherwise (primary with medium/low confidence, alternative, or other)
  possible  partial: some core evidence, but not both web and orders
  weak      no core evidence, some supporting evidence fired
  not_a_fit counter evidence fired, or nothing fired

Inputs: golden customer_360 / customer_need_state / customer_audience, curated signals hs_customer_evidence, curated
customer tables, the evidence catalogue and (test data) the seed manifest. Changes nothing else.
Usage: python scripts/build_use_case_fit.py
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import use_case_definition as ucd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/use_case"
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
seed = {r["source_id"]: r for r in rd("data/seed/seed_manifest.csv")}
uc_cat = {r["use_case"]: r for r in rd("data_model/signal_model/use_case_catalog.csv")}
cat = defaultdict(list)
for e in rd("data_model/signal_model/hs_evidence_catalog.csv"):
    cat[e["use_case"]].append(e)
changes = defaultdict(dict)
for r in rd("data/curated/signals/customer_signal_change.csv"):
    changes[r["customer_id"]][r["indicator_code"]] = r["excess_change"] or None
ev = defaultdict(list)
for e in rd("data/curated/signals/hs_customer_evidence.csv"):
    ev[(e["customer_id"], e["use_case"])].append(e)

TIERS = ["strong", "good", "possible", "weak", "not_a_fit"]


def possible(uc):
    pos = [e for e in cat[uc] if e["is_counter_evidence"] == "false"]
    core = [e["evidence_code"] for e in pos if e["strength"] == "core"]
    supp = [e["evidence_code"] for e in pos if e["strength"] == "supporting"]
    return core, supp, {e["evidence_source"] for e in pos}


LEVEL_TIER = {"candidate": "possible", "weak": "weak", "excluded": "not_a_fit", "none": "not_a_fit"}


def defined_fit(cust, uc):
    """A use case with a definition card (use_case_definition.py): tier from the definition, score from what it measures.
    score = 50 x must-have groups met / groups + 25 x strength + 25 x personal sources (max 3) / 3; 0 when excluded."""
    es = ev[(cust, uc)]
    d = ucd.evaluate(uc, es, changes.get(cust, {}))
    status = c360[cust].get(f"{uc.lower()}_status", "none")
    n = need.get(cust, {})
    role = "primary" if n.get("primary_use_case") == uc else "alternative" if n.get("alternative_use_case") == uc else "other"
    # separators: a neighbour use case the customer is supported for explains a partial pattern (candidate -> weak);
    # a member that also fits a neighbour stays a member and the overlap is reported
    also = {nb: why for nb, why in ucd.neighbours(uc).items() if c360[cust].get(f"{nb.lower()}_status") == "supported"}
    separated = d["level"] == "candidate" and bool(also)
    if separated:
        d = {**d, "level": "weak", "strength": 0.0}
    groups = ucd.GROUPS[uc]
    met = 50 * len(d["groups_met"]) / len(groups)
    strength_pts = 25 * d["strength"]
    conv = 25 * min(len(d["sources"]), 3) / 3
    score = 0.0 if d["level"] == "excluded" else round(met + strength_pts + conv, 1)
    if d["level"] == "member":
        tier = "strong" if d["confidence"] == "high" and role == "primary" else "good"
    else:
        tier = LEVEL_TIER[d["level"]]
    brief = {e["evidence_code"]: e["brief_requirement"] for e in cat[uc]}
    gname = ucd.PARAMS.get(uc, {}).get("groups", {})
    if d["level"] == "excluded":
        reason = "excluded: " + "; ".join(f"{c} ({brief[c]})" for c in d["disqualifiers"])
    else:
        reason = (f"{d['level']}; must-haves met {', '.join(d['groups_met']) or 'none'}"
                  + (f", missing {', '.join(f'{g} {gname.get(g, g)}' for g in d['groups_missing'])}" if d["groups_missing"] else "")
                  + f"; strength {d['strength']}; {d['confidence'] or 'no'} confidence from {', '.join(d['sources']) or 'no personal source'}"
                  + f"; {role} reading")
        if also:
            reason += ("; explained by " if separated else "; also fits ") + "; ".join(f"{nb} ({why})" for nb, why in also.items())
    core_all, supp_all, src_all = possible(uc)
    musts = [e for e in cat[uc] if e.get("definition_role") == "must_have"]
    return {
        "fit_score": score, "fit_tier": tier, "fit_reason": reason, "status": status, "role": role,
        "confidence": d["confidence"] if d["level"] in ("member", "candidate") else "",
        "score_evidence": round(met, 1), "score_convergence": round(conv, 1), "score_focus": round(strength_pts, 1),
        "score_counter_penalty": 0 if d["level"] != "excluded" else -100,
        "core_fired": f"{len(d['must_have'])}/{len(musts)}", "supporting_fired": f"{len(d['strengtheners'])}/{sum(e.get('definition_role') == 'strengthener' for e in cat[uc])}",
        "sources_fired": f"{len(d['sources'])}/{len(ucd.PERSONAL)}", "counter_fired": len(d["disqualifiers"]),
        "core_evidence": "; ".join(d["must_have"]), "supporting_evidence": "; ".join(d["strengtheners"]),
        "missing_core_evidence": "; ".join(d["groups_missing"]), "counter_evidence": "; ".join(d["disqualifiers"]),
        "definition_level": d["level"], "qualifies": d["qualifies"], "strength": d["strength"],
        "must_haves_met": "; ".join(d["groups_met"]), "must_haves_missing": "; ".join(d["groups_missing"]),
        "context_evidence": "; ".join(d["context"]), "neighbour_use_cases": "; ".join(also),
    }


BLANK_DEF = {"definition_level": "", "qualifies": "", "strength": "", "must_haves_met": "", "must_haves_missing": "",
             "context_evidence": "", "neighbour_use_cases": ""}


def fit(cust, uc):
    if ucd.is_defined(uc):
        return defined_fit(cust, uc)
    core_all, supp_all, src_all = possible(uc)
    es = ev[(cust, uc)]
    fired = [e for e in es if e["supports"] == "true" and e["is_counter_evidence"] == "false"]
    counter = [e for e in es if e["supports"] == "true" and e["is_counter_evidence"] == "true"]
    core = [e["evidence_code"] for e in fired if e["evidence_strength"] == "core"]
    supp = [e["evidence_code"] for e in fired if e["evidence_strength"] == "supporting"]
    srcs = {e["evidence_source"] for e in fired}
    status = c360[cust].get(f"{uc.lower()}_status", "none")
    n = need.get(cust, {})
    role = "primary" if n.get("primary_use_case") == uc else "alternative" if n.get("alternative_use_case") == uc else "other"
    conf = n.get("confidence", "") if role == "primary" else ""

    evidence = 60 * (2 * len(core) + len(supp)) / (2 * len(core_all) + len(supp_all))
    convergence = 20 * len(srcs) / len(src_all)
    focus = {"primary": 20, "alternative": 10}.get(role, 0) if status in ("supported", "partial") else 0
    score = max(0.0, evidence + convergence + focus - 20 * len(counter))
    if status == "none":
        score = min(score, 30.0)

    if status == "counter" or (not fired):
        tier = "not_a_fit"
    elif status == "supported" and role == "primary" and conf == "high":
        tier = "strong"
    elif status == "supported":
        tier = "good"
    elif status == "partial":
        tier = "possible"
    else:
        tier = "weak"

    missing = [c for c in core_all if c not in core]
    if tier == "not_a_fit":
        reason = f"counter evidence: {', '.join(e['evidence_code'] for e in counter)}" if counter else "no evidence fired"
    else:
        reason = (f"{status}; {len(core)}/{len(core_all)} core, {len(supp)}/{len(supp_all)} supporting from "
                  f"{', '.join(sorted(srcs))}; {role} reading" + (f" ({conf} confidence)" if conf else "")
                  + (f"; missing core: {', '.join(missing)}" if missing else ""))
        if status == "none" and uc_cat[uc].get("required_evidence") and uc_cat[uc]["required_evidence"] not in core + supp:
            reason += f"; required {uc_cat[uc]['required_evidence']} did not fire"
    return {
        "fit_score": round(score, 1), "fit_tier": tier, "fit_reason": reason,
        "status": status, "role": role, "confidence": conf,
        "score_evidence": round(evidence, 1), "score_convergence": round(convergence, 1), "score_focus": focus,
        "score_counter_penalty": -20 * len(counter),
        "core_fired": f"{len(core)}/{len(core_all)}", "supporting_fired": f"{len(supp)}/{len(supp_all)}",
        "sources_fired": f"{len(srcs)}/{len(src_all)}", "counter_fired": len(counter),
        "core_evidence": "; ".join(core), "supporting_evidence": "; ".join(supp),
        "missing_core_evidence": "; ".join(missing), "counter_evidence": "; ".join(e["evidence_code"] for e in counter),
        **BLANK_DEF,
    }


rows, by_cust = [], defaultdict(dict)
for cust in sorted(c360):
    r_ = reg.get(cust, {})
    s = seed.get(r_.get("anchor_value", ""), {})
    i, a = ind.get(cust, {}), addr.get(cust, {})
    who = {"customer_id": cust, "customer_type": r_.get("customer_type", ""), "full_name": i.get("full_name", ""),
           "age_band": c360[cust].get("age_band", ""), "city": a.get("city", ""), "country": a.get("country_code", ""),
           "loyalty_status": c360[cust].get("loyalty_status", ""), "top_category": c360[cust].get("top_category", "")}
    for uc in sorted(uc_cat):
        f = fit(cust, uc)
        au = aud.get((cust, uc), {})
        row = {"use_case": uc, "use_case_name": uc_cat[uc]["name"], "rank": 0, **who, **f,
               "in_audience": bool(au), "audience_id": au.get("audience_id", ""),
               "is_activatable": au.get("is_activatable", ""), "eligible_channels": au.get("eligible_channels", ""),
               "seeded_profile": f'{s.get("profile_id", "")} {s.get("notes", "")}'.strip(),
               "seeded_use_case": s.get("use_case", ""), "seeded_role": s.get("seed_role", ""),
               "built_to_fit": s.get("use_case", "") == uc and s.get("seed_role", "") in ("positive", "ambiguous")}
        rows.append(row)
        by_cust[cust][uc] = row

order = lambda r: (r["use_case"], TIERS.index(r["fit_tier"]), -r["fit_score"], r["customer_id"])
rows.sort(key=order)
n = Counter()
for r in rows:
    n[r["use_case"]] += 1
    r["rank"] = n[r["use_case"]]

OUT.mkdir(parents=True, exist_ok=True)
with (OUT / "use_case_customer_fit.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# customer x use case matrix
with (OUT / "customer_fit_matrix.csv").open("w", newline="", encoding="utf-8") as fh:
    ucs = sorted(uc_cat)
    w = csv.writer(fh)
    w.writerow(["customer_id", "customer_type", "full_name", "seeded_profile", "best_fit", "best_fit_tier", "best_fit_score",
                "second_fit", "second_fit_tier", "second_fit_score", "use_cases_strong_or_good"]
               + [f"{u}_score" for u in ucs] + [f"{u}_tier" for u in ucs])
    for cust, d in sorted(by_cust.items()):
        ranked = sorted(d.values(), key=lambda r: (TIERS.index(r["fit_tier"]), -r["fit_score"]))
        b = ranked[0] if ranked[0]["fit_tier"] != "not_a_fit" else None
        s2 = ranked[1] if len(ranked) > 1 and ranked[1]["fit_tier"] not in ("not_a_fit", "weak") else None
        any_ = next(iter(d.values()))
        w.writerow([cust, any_["customer_type"], any_["full_name"], any_["seeded_profile"],
                    b["use_case"] if b else "", b["fit_tier"] if b else "not_a_fit", b["fit_score"] if b else 0,
                    s2["use_case"] if s2 else "", s2["fit_tier"] if s2 else "", s2["fit_score"] if s2 else "",
                    "; ".join(r["use_case"] for r in ranked if r["fit_tier"] in ("strong", "good"))]
                   + [d[u]["fit_score"] for u in ucs] + [d[u]["fit_tier"] for u in ucs])

# summary per use case
with (OUT / "use_case_fit_summary.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["use_case", "use_case_name", *TIERS, "strong_or_good", "in_audience",
                "built_to_fit", "built_to_fit_in_strong_or_good", "strong_or_good_not_built_to_fit", "top_score"])
    for uc in sorted(uc_cat):
        rs = [r for r in rows if r["use_case"] == uc]
        t = Counter(r["fit_tier"] for r in rs)
        sg = [r for r in rs if r["fit_tier"] in ("strong", "good")]
        built = [r for r in rs if r["built_to_fit"]]
        w.writerow([uc, uc_cat[uc]["name"], *[t[x] for x in TIERS], len(sg), sum(r["in_audience"] for r in rs),
                    len(built), sum(r["built_to_fit"] for r in sg), sum(not r["built_to_fit"] for r in sg),
                    max(r["fit_score"] for r in rs)])
print(f"wrote {len(rows)} fit rows, {len(by_cust)} customers -> data/use_case/")
