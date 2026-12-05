"""Definition-driven use-case membership (shared by build_golden.py and build_use_case_fit.py).

A use case is "defined" when its rules in data_model/signal_model/hs_evidence_catalog.csv carry a definition_role:
  must_have      grouped by definition_group (M1, M2, ...): a group is met when any of its rules fired
  strengthener   adds confidence, never qualifies
  disqualifier   rules the customer out (counter evidence)
  context        market or social evidence: shown with the customer, never counted
Use cases without a definition keep the generic evidence score (build_use_case_fit.py docstring).

Per customer and defined use case:
  qualifies   every must-have group met and no disqualifier fired
  level       member (qualifies) | candidate (the first must-have group met plus at least one other, no disqualifier)
              | weak (some personal evidence) | excluded (a disqualifier fired) | none
  strength    0-1: the largest scaled excess change of the use case's strength indicators (capped at 1)
  confidence  high = 3+ personal sources among the fired must-have and strengthener rules, medium = 2, low = 1

Definition parameters (strength indicators and scales, neighbours that explain a candidate) are in
data_model/signal_model/use_case_definition.json.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SM = ROOT / "data_model" / "signal_model"

with (SM / "hs_evidence_catalog.csv").open(encoding="utf-8") as _f:
    CATALOG = list(csv.DictReader(_f))
PARAMS = json.loads((SM / "use_case_definition.json").read_text(encoding="utf-8"))
PERSONAL = tuple(PARAMS.get("personal_sources", ("orders", "web", "care", "profile")))   # identity = the Salesforce link
ROLE = {e["evidence_code"]: (e.get("definition_role") or "", e.get("definition_group") or "") for e in CATALOG}
DEFINED = sorted({e["use_case"] for e in CATALOG if e.get("definition_role")})
GROUPS = defaultdict(list)                     # use case -> must-have groups in catalogue order
for e in CATALOG:
    if e.get("definition_role") == "must_have" and e["definition_group"] not in GROUPS[e["use_case"]]:
        GROUPS[e["use_case"]].append(e["definition_group"])


def is_defined(uc):
    return uc.upper() in DEFINED


def is_candidate(uc, groups, met):
    """Candidate: the use case's candidate groups all met (candidate_groups in use_case_definition.json, e.g. HS04
    M1 + M3), else the first must-have group plus at least one other."""
    need = PARAMS.get(uc, {}).get("candidate_groups")
    if need:
        return all(g in met for g in need)
    return bool(groups) and groups[0] in met and len(met) >= 2


def evaluate(uc, rows, changes=None):
    """rows: this customer's hs_customer_evidence rows for the use case (supports as 'true'/'false'/'' or bool).
    changes: {indicator_code: excess_change} for the customer (for strength)."""
    uc = uc.upper()
    fired = [r for r in rows if str(r["supports"]).lower() == "true"]
    role = lambda r: ROLE.get(r["evidence_code"], ("", ""))
    met = {role(r)[1] for r in fired if role(r)[0] == "must_have"}
    groups = GROUPS[uc]
    disq = [r["evidence_code"] for r in fired if role(r)[0] == "disqualifier"]
    must = [r for r in fired if role(r)[0] == "must_have"]
    strong = [r for r in fired if role(r)[0] == "strengthener"]
    context = [r["evidence_code"] for r in fired if role(r)[0] == "context"]
    sources = sorted({r["evidence_source"] for r in must + strong if r["evidence_source"] in PERSONAL})
    qualifies = not disq and all(g in met for g in groups)
    if qualifies:
        level = "member"
    elif disq:
        level = "excluded"
    elif is_candidate(uc, groups, met):
        level = "candidate"
    elif must or strong:
        level = "weak"
    else:
        level = "none"
    p = PARAMS.get(uc, {})
    scaled = [max(0.0, min(1.0, float(changes.get(i) or 0) / s)) for i, s in p.get("strength_indicators", {}).items()] if changes else []
    strength = round(max(scaled), 2) if scaled else 0.0
    confidence = "high" if len(sources) >= 3 else "medium" if len(sources) == 2 else "low" if sources else ""
    return {"qualifies": qualifies, "level": level, "strength": strength if (qualifies or level == "candidate") else 0.0,
            "confidence": confidence, "sources": sources,
            "groups_met": [g for g in groups if g in met], "groups_missing": [g for g in groups if g not in met],
            "must_have": [r["evidence_code"] for r in must], "strengtheners": [r["evidence_code"] for r in strong],
            "disqualifiers": disq, "context": context}


def status(result):
    """The golden status of a defined use case: supported / partial / counter / none."""
    return {"member": "supported", "candidate": "partial", "excluded": "counter"}.get(result["level"], "none")


def neighbours(uc):
    return PARAMS.get(uc.upper(), {}).get("neighbours", {})
