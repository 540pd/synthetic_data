"""Find and rank customers for every use case from the curated layer, in pandas.

An independent implementation of the use-case mapping: it reads only curated tables and the signal model, never the
golden layer or the pipeline's own fit, so it can run anywhere pandas can read the curated CSVs (locally or on S3
with s3fs), and it checks the pipeline's result.

Inputs (curated layer)
  signals/hs_customer_evidence.csv     one row per customer x evidence rule: did the rule fire (supports)?
  signals/customer_signal_change.csv   baseline vs window change per indicator (for the strength of a shift)
  customer/customer_registry.csv       every customer (known and anonymous)
  customer/individual.csv              names
Signal model (data_model/signal_model)
  hs_evidence_catalog.csv              every rule; definition_role / definition_group for defined use cases
  use_case_catalog.csv                 use-case names; required evidence (a brief guardrail, e.g. HS10)
  use_case_definition.json             groups, strength indicators and neighbours of defined use cases

Method, per customer x use case
  1. Status (supported / partial / counter / none)
     defined use case (HS01, HS02, ...): member -> supported, candidate -> partial, excluded -> counter, else none
       member     every must-have group met (a group is met when any of its rules fired), no disqualifier
       candidate  the use case's candidate groups met (e.g. HS04: M1 and M3), else the first must-have group
                  plus at least one other; no disqualifier
       excluded   a disqualifier fired; weak: some personal evidence; none: nothing
     other use cases: supported = core web AND core orders evidence, no counter evidence; partial = any core
  2. Primary reading per customer: the supported (then partial) use case with the highest evidence score
     (2 x core + supporting; ties: the use case whose required evidence fired, then more core, then name).
     Alternative: the next one with core web evidence. Confidence high / medium / low / none.
  3. Fit tier and score (0-100)
     defined:  score = 50 x groups met / groups + 25 x strength + 25 x personal sources (max 3) / 3
               strong = member with high confidence (3+ personal sources) and the primary reading; good = other
               members; possible = candidates; a candidate whose neighbour use case is supported is 'explained by'
               it and reads weak
     other:    score = 60 x evidence share + 20 x source share + focus (20 primary, 10 alternative) - 20 x counter
               strong = supported, primary, high confidence; good = supported; possible = partial; weak; not_a_fit
  3b. Fit level 1-10 / X (defined use cases; data_model/signal_model/use_case_levels.json)
     band from the definition (member 1-4, candidate 5-6, partial 7-9, none 10, excluded X); within the band the
     evidence score = 40 x hidden-signal depth + 30 x source breadth + 30 x signal quality (kind x identity link from
     customer/customer_identity_map.csv x rule strength); fit_score = the evidence score; fit_tier summarises the level
  4. Rank within the use case: level, then score, then customer_id

Writes data/use_case/use_case_customer_rank_pandas.csv (one row per use case x customer) and, when the pipeline's
data/use_case/use_case_customer_fit.csv exists, prints how far the two agree.

Usage:  .venv/bin/python scripts/rank_use_case_customers_pandas.py [--curated data/curated] [--top 5]
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "data_model" / "signal_model"
OUT = ROOT / "data" / "use_case" / "use_case_customer_rank_pandas.csv"
TIERS = ["strong", "good", "possible", "weak", "not_a_fit"]
LEVEL_STATUS = {"member": "supported", "candidate": "partial", "excluded": "counter"}


def read(path, **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, **kw)


def load(curated: str):
    cur = curated.rstrip("/")
    ev = read(f"{cur}/signals/hs_customer_evidence.csv",
              usecols=["customer_id", "use_case", "evidence_code", "evidence_source", "supports", "is_counter_evidence", "evidence_strength"])
    ch = pd.read_csv(f"{cur}/signals/customer_signal_change.csv", usecols=["customer_id", "indicator_code", "excess_change"])
    reg = read(f"{cur}/customer/customer_registry.csv", usecols=["customer_id", "customer_type"])
    names = read(f"{cur}/customer/individual.csv", usecols=["customer_id", "full_name"]).query("customer_id != ''")
    names = names.drop_duplicates("customer_id")
    cat = read(MODEL / "hs_evidence_catalog.csv")
    ucat = read(MODEL / "use_case_catalog.csv")
    params = json.loads((MODEL / "use_case_definition.json").read_text(encoding="utf-8"))
    idm = read(f"{cur}/customer/customer_identity_map.csv", usecols=["customer_id", "observed_in", "match_confidence"])
    return ev, ch, reg, names, cat, ucat, params, idm


LV = json.loads((MODEL / "use_case_levels.json").read_text(encoding="utf-8"))


def identity_links(idm):
    """Best match_confidence per customer and source, from the ids observed in that source's system."""
    x = idm[(idm["customer_id"] != "") & (idm["match_confidence"] != "")].copy()
    x["system"] = x["observed_in"].str.split(";")
    x = x.explode("system")
    out = {}
    for src, system in LV["quality"]["link_observed_in"].items():
        s = x[x["system"] == system].assign(c=lambda d: d["match_confidence"].astype(float)).groupby("customer_id")["c"].max()
        out[src] = s
    return pd.DataFrame(out)


def evidence_scores(st, cat, links):
    """Evidence score per defined customer x use case (columns evidence_score, signals_fired)."""
    rw = LV["depth"]["role_weight"]
    sig = cat[cat["definition_role"].isin(list(rw))][["use_case", "evidence_code", "definition_role", "evidence_source", "strength"]]
    avail = sig.assign(w=sig["definition_role"].map(rw)).groupby("use_case")["w"].sum()
    x = st[["customer_id", "use_case", "evidence"]].explode("evidence").dropna(subset=["evidence"])
    x = x.merge(sig, left_on=["use_case", "evidence"], right_on=["use_case", "evidence_code"])
    link = links.stack().rename("link").reset_index().rename(columns={"level_1": "evidence_source"})
    x = x.merge(link, on=["customer_id", "evidence_source"], how="left").fillna({"link": 1.0})
    x["w"] = x["definition_role"].map(rw)
    x["q"] = x["evidence_source"].map(LV["quality"]["kind"]).fillna(0.7) * x["link"] * x["strength"].map(LV["quality"]["rule_strength"]).fillna(1.0)
    g = x.groupby(["customer_id", "use_case"])
    s = pd.DataFrame({"w": g["w"].sum(), "n_src": g["evidence_source"].nunique(), "q": g["q"].mean(), "n": g.size()}).reset_index()
    cap, W = LV["breadth"]["cap"], LV["weights"]
    depth = (s["w"] / s["use_case"].map(avail)).clip(upper=1.0)
    s["evidence_score"] = (W["depth"] * depth + W["breadth"] * s["n_src"].clip(upper=cap) / cap + W["quality"] * s["q"] + 1e-9).round(1)
    s["signals_fired"] = s["n"]
    return s[["customer_id", "use_case", "evidence_score", "signals_fired"]]


def level_of(level, groups_met, score):
    L = LV["levels"]
    pick = lambda bands: next(lvl for floor, lvl in bands if score >= floor)
    if level == "excluded":
        return "X"
    if level == "member":
        return str(pick(L["member"]))
    if level == "candidate":
        return str(pick(L["candidate"]))
    if len(groups_met) >= 2:
        return str(L["partial_two_groups"])
    if len(groups_met) == 1:
        return str(pick(L["partial_one_group"]))
    return str(L["none"])


def prepare(ev, cat):
    """Evidence rows with the rule's definition role, and flags for fired / counter."""
    roles = cat[["evidence_code", "definition_role", "definition_group"]]
    e = ev.merge(roles, on="evidence_code", how="left").fillna({"definition_role": "", "definition_group": ""})
    e["fired"] = e["supports"].str.lower().eq("true")
    e["counter"] = e["is_counter_evidence"].str.lower().eq("true")
    return e


def defined_status(e, cat, ch, params, personal):
    """Defined use cases: level, groups met, sources, strength, and the golden-style status and evidence score."""
    defined = sorted(cat.loc[cat["definition_role"] != "", "use_case"].unique())
    groups = {uc: list(dict.fromkeys(cat.loc[(cat["use_case"] == uc) & (cat["definition_role"] == "must_have"), "definition_group"]))
              for uc in defined}
    changes = ch.pivot_table(index="customer_id", columns="indicator_code", values="excess_change", aggfunc="first")

    f = e[e["use_case"].isin(defined) & e["fired"]]
    rows = []
    for (cust, uc), g in f.groupby(["customer_id", "use_case"]):
        must = g[g["definition_role"] == "must_have"]
        strong = g[g["definition_role"] == "strengthener"]
        disq = g.loc[g["definition_role"] == "disqualifier", "evidence_code"].tolist()
        met = set(must["definition_group"])
        sources = sorted(set(pd.concat([must, strong])["evidence_source"]) & set(personal))
        gl = groups[uc]
        if not disq and all(x in met for x in gl):
            level = "member"
        elif disq:
            level = "excluded"
        elif (all(x in met for x in params[uc]["candidate_groups"]) if params.get(uc, {}).get("candidate_groups")
              else gl and gl[0] in met and len(met) >= 2):
            level = "candidate"
        elif len(must) or len(strong):
            level = "weak"
        else:
            level = "none"
        strength = 0.0
        if level in ("member", "candidate") and cust in changes.index:
            scaled = [max(0.0, min(1.0, float(0 if pd.isna(changes.at[cust, i]) else changes.at[cust, i]) / s))
                      for i, s in params.get(uc, {}).get("strength_indicators", {}).items() if i in changes.columns]
            strength = round(max(scaled), 2) if scaled else 0.0
        rows.append({"customer_id": cust, "use_case": uc, "level": level, "strength": strength,
                     "confidence": "high" if len(sources) >= 3 else "medium" if len(sources) == 2 else "low" if sources else "",
                     "sources": sources, "groups_met": [x for x in gl if x in met], "groups_missing": [x for x in gl if x not in met],
                     "evidence": must["evidence_code"].tolist() + strong["evidence_code"].tolist(), "counter": disq,
                     "context": g.loc[g["definition_role"] == "context", "evidence_code"].tolist(),
                     "core": len(must), "core_web": int((must["evidence_source"] == "web").sum()),
                     "score": 2 * len(must) + len(strong)})
    d = pd.DataFrame(rows)
    d["status"] = d["level"].map(LEVEL_STATUS).fillna("none")
    return d, defined, groups


def generic_status(e, defined, ucat):
    """Other use cases: supported / partial / counter / none from core web and orders evidence."""
    required = dict(zip(ucat["use_case"], ucat["required_evidence"]))
    f = e[~e["use_case"].isin(defined) & e["fired"]]
    rows = []
    for (cust, uc), g in f.groupby(["customer_id", "use_case"]):
        sup = g[~g["counter"]]
        core = sup[sup["evidence_strength"] == "core"]
        if required.get(uc) and required[uc] not in set(sup["evidence_code"]):
            status = "none"
        elif g["counter"].any():
            status = "counter"
        elif {"web", "orders"} <= set(core["evidence_source"]):
            status = "supported"
        else:
            status = "partial" if len(core) else "none"
        rows.append({"customer_id": cust, "use_case": uc, "status": status, "core": len(core),
                     "core_web": int((core["evidence_source"] == "web").sum()),
                     "score": 2 * len(core) + int((sup["evidence_strength"] == "supporting").sum()),
                     "evidence": sup["evidence_code"].tolist(), "counter": g.loc[g["counter"], "evidence_code"].tolist(),
                     "sources": sorted(set(sup["evidence_source"]))})
    return pd.DataFrame(rows)


def need_state(st, ucat):
    """Primary reading, alternative and confidence per customer (the golden need-state rule)."""
    required = set(ucat.loc[ucat["required_evidence"] != "", "use_case"])
    c = st[st["status"].isin(["supported", "partial"])].copy()
    c["k1"] = c["status"] != "supported"
    c["k2"] = -c["score"]
    c["k3"] = ~c["use_case"].isin(required)
    c["k4"] = -c["core"]
    c = c.sort_values(["customer_id", "k1", "k2", "k3", "k4", "use_case"])
    out = []
    for cust, g in c.groupby("customer_id", sort=False):
        prim = g.iloc[0]
        rest = g.iloc[1:]
        alt = rest[rest["core_web"] >= 1].head(1)
        alt_uc, alt_st = (alt["use_case"].iat[0], alt["status"].iat[0]) if len(alt) else (None, None)
        if prim["status"] == "supported" and alt_st == "supported":
            conf = "low"
        elif prim["status"] == "supported":
            conf = "medium" if alt_uc else "high"
        else:
            conf = "low"
        out.append({"customer_id": cust, "primary": prim["use_case"], "alternative": alt_uc, "need_confidence": conf})
    return pd.DataFrame(out)


def fit(st, ns, cat, defined, groups, params, personal, customers, ucs, scores):
    """Fit level, tier, score and reason for every customer x use case."""
    grid = pd.MultiIndex.from_product([customers, ucs], names=["customer_id", "use_case"]).to_frame(index=False)
    x = grid.merge(st, on=["customer_id", "use_case"], how="left").merge(ns, on="customer_id", how="left")
    x = x.merge(scores, on=["customer_id", "use_case"], how="left").fillna({"evidence_score": 0.0, "signals_fired": 0})
    x["status"] = x["status"].fillna("none")
    for col in ("evidence", "counter", "sources", "context", "groups_met", "groups_missing"):
        x[col] = x[col].apply(lambda v: v if isinstance(v, list) else [])
    x["role"] = "other"
    x.loc[x["primary"] == x["use_case"], "role"] = "primary"
    x.loc[x["alternative"] == x["use_case"], "role"] = "alternative"
    status_of = x.set_index(["customer_id", "use_case"])["status"]
    pos = cat[cat["is_counter_evidence"] == "false"]
    strength_of = dict(zip(cat["evidence_code"], cat["strength"]))

    def one(r):
        uc = r["use_case"]
        if uc in defined:
            level = r["level"] if isinstance(r["level"], str) else "none"
            strength = r["strength"] if level in ("member", "candidate") else 0.0
            also = [nb for nb in params[uc].get("neighbours", {}) if status_of.get((r["customer_id"], nb)) == "supported"]
            if level == "candidate" and also:
                level, strength = "weak", 0.0
            fit_level = level_of(level, r["groups_met"], float(r["evidence_score"]))
            score = 0.0 if fit_level == "X" else float(r["evidence_score"])
            conf = r["confidence"] if isinstance(r["confidence"], str) else ""
            tier = LV["tier"][fit_level]
            reason = (f"excluded: {', '.join(r['counter'])}" if level == "excluded" else
                      f"{level}; met {', '.join(r['groups_met']) or 'none'}" + (f"; missing {', '.join(r['groups_missing'])}" if r["groups_missing"] else "")
                      + f"; {conf or 'no'} confidence from {', '.join(r['sources']) or 'no personal source'}"
                      + (f"; {'explained by' if level == 'weak' and r['level'] == 'candidate' else 'also fits'} {', '.join(also)}" if also else ""))
            return pd.Series({"level": level, "qualifies": level == "member", "strength": strength, "confidence": conf if level in ("member", "candidate") else "",
                              "fit_level": fit_level, "fit_tier": tier, "fit_score": score, "reason": reason})
        # other use cases: the generic evidence score
        p = pos[pos["use_case"] == uc]
        core_all, supp_all = (p["strength"] == "core").sum(), (p["strength"] == "supporting").sum()
        core = sum(strength_of.get(c) == "core" for c in r["evidence"])
        supp = len(r["evidence"]) - core
        evidence = 60 * (2 * core + supp) / (2 * core_all + supp_all)
        convergence = 20 * len(r["sources"]) / p["evidence_source"].nunique()
        focus = {"primary": 20, "alternative": 10}.get(r["role"], 0) if r["status"] in ("supported", "partial") else 0
        score = max(0.0, evidence + convergence + focus - 20 * len(r["counter"]))
        if r["status"] == "none":
            score = min(score, 30.0)
        conf = r["need_confidence"] if r["role"] == "primary" and isinstance(r["need_confidence"], str) else ""
        if r["status"] == "counter" or not r["evidence"]:
            tier = "not_a_fit"
        elif r["status"] == "supported":
            tier = "strong" if r["role"] == "primary" and conf == "high" else "good"
        else:
            tier = {"partial": "possible"}.get(r["status"], "weak")
        level = {"strong": "member", "good": "member", "possible": "candidate"}.get(tier, "weak" if tier == "weak" else "none")
        reason = f"{r['status']}; {core}/{core_all} core, {supp}/{supp_all} supporting from {', '.join(r['sources']) or 'none'}; {r['role']} reading"
        fit_level = {"strong": "1", "good": "3", "possible": "5", "weak": "8"}.get(tier, "X" if r["counter"] else "10")
        return pd.Series({"level": level, "qualifies": tier in ("strong", "good"), "strength": None, "confidence": conf,
                          "fit_level": fit_level, "fit_tier": tier, "fit_score": round(score, 1), "reason": reason})

    x = pd.concat([x, x.apply(one, axis=1).add_prefix("_")], axis=1)
    for c in ("level", "strength", "confidence"):
        x[c] = x[f"_{c}"]
    x = x.rename(columns={"_qualifies": "qualifies", "_fit_tier": "fit_tier", "_fit_score": "fit_score", "_reason": "reason",
                          "_fit_level": "fit_level"})
    x["level_order"] = x["fit_level"].map(LV["level_order"].index)
    x = x.sort_values(["use_case", "level_order", "fit_score", "customer_id"], ascending=[True, True, False, True])
    x["rank"] = x.groupby("use_case").cumcount() + 1
    return x


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--curated", default=str(ROOT / "data" / "curated"), help="curated root (a folder or an s3:// prefix)")
    ap.add_argument("--top", type=int, default=5, help="customers to print per use case")
    a = ap.parse_args()

    ev, ch, reg, names, cat, ucat, params, idm = load(a.curated)
    personal = params.get("personal_sources", ["orders", "web", "care", "profile"])
    e = prepare(ev, cat)
    d, defined, groups = defined_status(e, cat, ch, params, personal)
    st = pd.concat([d, generic_status(e, defined, ucat)], ignore_index=True)
    ns = need_state(st, ucat)
    ucs = sorted(ucat["use_case"])
    x = fit(st, ns, cat, defined, groups, params, personal, sorted(reg["customer_id"]), ucs,
            evidence_scores(d, cat, identity_links(idm)))

    x = x.merge(reg, on="customer_id", how="left").merge(names, on="customer_id", how="left")
    x = x.merge(ucat[["use_case", "name"]].rename(columns={"name": "use_case_name"}), on="use_case", how="left")
    x["membership"] = x["fit_tier"].map({"strong": "member", "good": "member", "possible": "candidate"}).fillna("")
    join = lambda s: s.apply(lambda v: "; ".join(v) if isinstance(v, list) else "")
    out = pd.DataFrame({
        "use_case": x["use_case"], "use_case_name": x["use_case_name"], "rank": x["rank"], "customer_id": x["customer_id"],
        "full_name": x["full_name"].fillna(""), "customer_type": x["customer_type"], "fit_level": x["fit_level"], "fit_tier": x["fit_tier"],
        "fit_score": x["fit_score"], "membership": x["membership"], "level": x["level"], "qualifies": x["qualifies"],
        "strength": x["strength"], "confidence": x["confidence"], "role": x["role"],
        "must_haves_met": join(x["groups_met"]), "must_haves_missing": join(x["groups_missing"]),
        "evidence": join(x["evidence"]), "counter_evidence": join(x["counter"]), "context_evidence": join(x["context"]),
        "reason": x["reason"]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out)} rows, {out['customer_id'].nunique()} customers x {len(ucs)} use cases\n")

    summary = out.pivot_table(index="use_case", columns="fit_tier", values="customer_id", aggfunc="count", fill_value=0)
    print(summary.reindex(columns=[t for t in TIERS if t in summary.columns]).to_string(), "\n")
    for uc, g in out[out["membership"] != ""].groupby("use_case"):
        print(f"{uc} {g['use_case_name'].iat[0]}: top {a.top}")
        print(g.head(a.top)[["rank", "customer_id", "full_name", "fit_tier", "fit_score", "reason"]].to_string(index=False), "\n")

    pipe = ROOT / "data" / "use_case" / "use_case_customer_fit.csv"
    if pipe.exists() and a.curated == str(ROOT / "data" / "curated"):
        p = read(pipe, usecols=["use_case", "customer_id", "fit_level", "fit_tier", "fit_score", "rank"])
        m = out.merge(p, on=["use_case", "customer_id"], suffixes=("", "_pipeline"))
        same_level = (m["fit_level"] == m["fit_level_pipeline"]).mean()
        same_tier = (m["fit_tier"] == m["fit_tier_pipeline"]).mean()
        same_score = (m["fit_score"].round(1) == m["fit_score_pipeline"].astype(float).round(1)).mean()
        same_rank = (m["rank"].astype(str) == m["rank_pipeline"]).mean()
        print(f"agreement with the pipeline ({len(m)} rows): level {same_level:.1%}, tier {same_tier:.1%}, score {same_score:.1%}, rank {same_rank:.1%}")
        diff = m[(m["fit_level"] != m["fit_level_pipeline"]) | (m["fit_score"].round(1) != m["fit_score_pipeline"].astype(float).round(1))]
        if len(diff):
            print(diff[["use_case", "customer_id", "fit_level", "fit_level_pipeline", "fit_score", "fit_score_pipeline"]].head(15).to_string(index=False))


if __name__ == "__main__":
    main()
