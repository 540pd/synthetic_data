"""Fit level 1-10 (and X) per customer x use case, from the definition card and an evidence score.

Band (from the definition card, scripts/use_case_definition.py):
  member     every must-have group met, no disqualifier       -> levels 1-4
  candidate  the use case's candidate groups met             -> levels 5-6
  partial    two must-have groups (not the candidate pair)   -> level 7
             one must-have group                             -> levels 8-9
  none       no must-have group met                          -> level 10
  excluded   a disqualifier fired                            -> X (not ranked; the reason is shown)

Evidence score 0-100 (orders customers within a band), weights in data_model/signal_model/use_case_levels.json:
  depth    40 x hidden signals fired (must-have 1, strengthener 0.5) / the use case's signals (same weights)
  breadth  30 x distinct personal sources of the fired signals (capped at 4) / 4
  quality  30 x mean over fired signals of: kind (declared profile 1.0 > care 0.9 > orders 0.85 > web 0.7)
                x identity link (the best match_confidence of the customer's ids observed in that source system)
                x rule strength (core 1.0, supporting 0.8)
Market context and disqualifiers are not personal evidence and do not count.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "data_model/signal_model/use_case_levels.json").read_text(encoding="utf-8"))
W = CFG["weights"]
ROLE_W = CFG["depth"]["role_weight"]
KIND = CFG["quality"]["kind"]
RULE = CFG["quality"]["rule_strength"]
LINK_IN = CFG["quality"]["link_observed_in"]
ORDER = CFG["level_order"]
TIER = CFG["tier"]


def signal_catalog(catalog):
    """{evidence_code: (use_case, role, source, strength)} for the hidden signals (must-haves and strengtheners), and the
    weighted number of signals per use case."""
    sig, avail = {}, defaultdict(float)
    for e in catalog:
        if e.get("definition_role") in ROLE_W:
            sig[e["evidence_code"]] = (e["use_case"], e["definition_role"], e["evidence_source"], e["strength"])
            avail[e["use_case"]] += ROLE_W[e["definition_role"]]
    return sig, avail


def identity_links(rows):
    """{customer_id: {source: confidence}}: the best match_confidence of the customer's ids observed in each source."""
    out = defaultdict(dict)
    for r in rows:
        if not r["customer_id"] or not r["match_confidence"]:
            continue
        for src, system in LINK_IN.items():
            if system in r["observed_in"].split(";"):
                out[r["customer_id"]][src] = max(out[r["customer_id"]].get(src, 0.0), float(r["match_confidence"]))
    return out


def evidence_score(uc, fired_codes, sig, avail, links):
    """fired_codes: the evidence codes that fired for this customer and use case. links: {source: confidence}."""
    fired = [sig[c] for c in fired_codes if c in sig and sig[c][0] == uc]
    if not fired:
        return {"evidence_score": 0.0, "score_depth": 0.0, "score_breadth": 0.0, "score_quality": 0.0, "signals_fired": 0}
    # math.fsum: the same result on every Python (3.12 changed sum() of floats; Glue 5.0 runs 3.11)
    depth = min(1.0, math.fsum(ROLE_W[r] for _, r, _, _ in fired) / avail[uc]) if avail[uc] else 0.0
    breadth = min(len({s for _, _, s, _ in fired}), CFG["breadth"]["cap"]) / CFG["breadth"]["cap"]
    quality = math.fsum(KIND.get(s, 0.7) * links.get(s, 1.0) * RULE.get(st, 1.0) for _, _, s, st in fired) / len(fired)
    d, b, q = W["depth"] * depth, W["breadth"] * breadth, W["quality"] * quality
    # +1e-9: a half rounds up the same way here and in pandas (float sums differ in the last bits)
    return {"evidence_score": round(d + b + q + 1e-9, 1), "score_depth": round(d, 1), "score_breadth": round(b, 1),
            "score_quality": round(q, 1), "signals_fired": len(fired)}


def _pick(bands, score):
    return next(lvl for floor, lvl in bands if score >= floor)


def fit_level(level, groups_met, score):
    """level: the definition level after separators (member / candidate / weak / excluded / none)."""
    L = CFG["levels"]
    if level == "excluded":
        return "X"
    if level == "member":
        return str(_pick(L["member"], score))
    if level == "candidate":
        return str(_pick(L["candidate"], score))
    if len(groups_met) >= 2:
        return str(L["partial_two_groups"])
    if len(groups_met) == 1:
        return str(_pick(L["partial_one_group"], score))
    return str(L["none"])


def grade(uc, d, fired_codes, also, sig, avail, links):
    """The graded verdict of one customer for one use case, shared by build_golden.py and build_use_case_fit.py.
    d: use_case_definition.evaluate() result; fired_codes: evidence codes that support; also: neighbour use cases the
    customer is supported for (a neighbour explains a candidate pattern: candidate -> weak, strength 0).
    Returns (d after separation, evidence score dict, fit level, separated)."""
    separated = d["level"] == "candidate" and bool(also)
    if separated:
        d = {**d, "level": "weak", "strength": 0.0}
    sc = evidence_score(uc, fired_codes, sig, avail, links)
    return d, sc, fit_level(d["level"], d["groups_met"], sc["evidence_score"]), separated


def level_reason(lvl, n_groups, groups_met, signals, avail_signals, sources):
    band = {"X": "excluded by a disqualifier", "10": "no must-have group met"}.get(lvl)
    if not band:
        k = int(lvl)
        band = ("qualifies" if k <= 4 else "candidate (core must-haves met)" if k <= 6
                else f"partial ({len(groups_met)} of {n_groups} must-have groups)")
    return f"level {lvl}: {band}; {signals} of {avail_signals} hidden signals from {sources} source{'s' if sources != 1 else ''}"


def load_links(root=ROOT):
    with (root / "data/curated/customer/customer_identity_map.csv").open(encoding="utf-8") as f:
        return identity_links(csv.DictReader(f))
