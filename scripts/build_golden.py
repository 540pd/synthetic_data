"""Build the GOLDEN tables (customer_360, customer_audience, customer_features, customer_need_state,
customer_hidden_signal) from curated tables.

Reads only curated domain and curated signal tables plus the golden model (fields, audiences); consumes customer_id
from curated identity resolution (customer_identity_map) and never re-resolves identity. Output is validated against
data_model/data_schema/golden/*.schema.json (run scripts/build_golden_schema.py first); invalid rows go to quarantine.

Usage: python scripts/build_golden.py      (run after scripts/build_curated_signals.py)
"""
import csv, json
from collections import defaultdict
from datetime import date
from pathlib import Path

from harmonize import write_valid_and_quarantine
import use_case_definition as ucd
import use_case_levels as lv

ROOT = Path(__file__).resolve().parent.parent
CUR = ROOT / "data" / "curated"
GOLD = ROOT / "data" / "golden"
GM = ROOT / "data_model" / "golden_model"
SCHEMAS = ROOT / "data_model" / "data_schema" / "golden"
P = json.loads((ROOT / "data_model/signal_model/tables.json").read_text(encoding="utf-8"))["parameters"]
AS_OF = P["as_of_date"]
CLIENT = "cpg_demo"

rd = lambda p: list(csv.DictReader((CUR / p).open(encoding="utf-8")))
num = lambda v: float(v) if v not in ("", None) else None
flag = lambda v: v == "true"


def months_back(as_of, n0, n1):
    y, m = int(as_of[:4]), int(as_of[5:7])
    out = []
    for k in range(n1, n0 - 1, -1):
        yy, mm = y, m - k
        while mm < 1:
            yy, mm = yy - 1, mm + 12
        out.append(f"{yy:04d}-{mm:02d}")
    return out


WINDOW = months_back(AS_OF, 1, 3)        # same rule as the signal model

# ---------------------------------------------------------------- identity: curated rows carry customer_id (identity stage)
registry = {r["customer_id"]: r for r in rd("customer/customer_registry.csv")}


def by_customer(rows, key):
    out = defaultdict(list)
    for r in rows:
        c = key(r)
        if c:
            out[c].append(r)
    return out


# a Contact merged into another (Salesforce merge: deleted, MasterRecordId) belongs to the survivor's customer, but its own
# name, contact points and consents are history: the golden record is built from the surviving records only
merged_away = {i["individual_id"] for i in rd("customer/individual.csv") if i["is_deleted"] == "true"}
individuals = by_customer([i for i in rd("customer/individual.csv") if i["individual_id"] not in merged_away], lambda r: r["customer_id"])
points = by_customer([p for p in rd("customer/contact_point.csv") if p["individual_id"] not in merged_away], lambda r: r["customer_id"])
consents = by_customer([c for c in rd("customer/consent.csv") if c["individual_id"] not in merged_away], lambda r: r["customer_id"])
loyalty = by_customer(rd("customer/loyalty_membership.csv"), lambda r: r["customer_id"])
logins = by_customer(rd("customer/login.csv"), lambda r: r["customer_id"])
orders = by_customer([o for o in rd("commerce/sales_order.csv") if o["order_status"] != "cancelled" and o.get("order_type", "sale") == "sale"],
                     lambda r: r["customer_id"])
sessions = by_customer(rd("engagement/digital_session.csv"), lambda r: r["customer_id"])
buy = by_customer(rd("signals/customer_purchase_monthly.csv"), lambda r: r["customer_id"])
care = by_customer(rd("signals/customer_service_monthly.csv"), lambda r: r["customer_id"])
cases = by_customer(rd("engagement/service_case.csv"), lambda r: r["customer_id"])
mix = by_customer(rd("signals/customer_purchase_mix_monthly.csv"), lambda r: r["customer_id"])
web = by_customer(rd("signals/customer_web_activity_monthly.csv"), lambda r: r["customer_id"])
themes = by_customer(rd("signals/customer_content_theme_monthly.csv"), lambda r: r["customer_id"])
change = by_customer(rd("signals/customer_signal_change.csv"), lambda r: r["customer_id"])
evidence = by_customer(rd("signals/hs_customer_evidence.csv"), lambda r: r["customer_id"])
use_cases = sorted({r["column"][: -len("_status")] for r in csv.DictReader((GM / "fields.csv").open(encoding="utf-8"))
                    if r["table"] == "customer_360" and r["column"].endswith("_status") and r["column"].startswith("hs")})


# ---------------------------------------------------------------- rules
def latest(rows, key):
    rows = [r for r in rows if r.get(key)]
    return max(rows, key=lambda r: r[key]) if rows else None


def consent_ok(rows, channel, purpose):
    """Channel-specific opt_out wins; then opt_in on the channel or on 'all'; 'unknown' is not consent."""
    own = latest([r for r in rows if r["channel"] == channel and r["purpose"] == purpose], "captured_at") or \
        next((r for r in rows if r["channel"] == channel and r["purpose"] == purpose), None)
    if own and own["status"] == "opt_out":
        return False
    if own and own["status"] == "opt_in":
        return True
    general = latest([r for r in rows if r["channel"] == "all" and r["purpose"] == purpose], "captured_at")
    return bool(general and general["status"] == "opt_in")


def web_consent(rows, purpose):
    r = latest([r for r in rows if r["channel"] == "web" and r["purpose"] == purpose], "captured_at")
    return bool(r and r["status"] == "opt_in")


def age_band(birth):
    if not birth:
        return None
    b, a = date.fromisoformat(birth), date.fromisoformat(AS_OF)
    age = a.year - b.year - ((a.month, a.day) < (b.month, b.day))
    for lo, hi, label in ((18, 24, "18-24"), (25, 34, "25-34"), (35, 44, "35-44"), (45, 54, "45-54"), (55, 64, "55-64")):
        if lo <= age <= hi:
            return label
    return "65+" if age >= 65 else None


REQUIRED = {r["use_case"].lower(): r["required_evidence"] for r in
            csv.DictReader((ROOT / "data_model/signal_model/use_case_catalog.csv").open(encoding="utf-8")) if r.get("required_evidence")}


def hs_status(rows, uc=None):
    """supported = core web AND core orders evidence, no counter; partial = any core evidence; none = supporting only / nothing.
    Supporting evidence (common behaviour such as buying any treat) adds confidence but never qualifies on its own.
    A use case with required evidence (a brief guardrail, e.g. HS10's life transition) reads none without it."""
    sup = [r for r in rows if r["supports"] == "true" and r["is_counter_evidence"] == "false"]
    if uc in REQUIRED and REQUIRED[uc] not in {r["evidence_code"] for r in sup}:
        return "none", sup                       # without the required evidence the use case does not apply, not even as counter
    if any(r["supports"] == "true" and r["is_counter_evidence"] == "true" for r in rows):
        return "counter", sup
    core = {r["evidence_source"] for r in sup if r["evidence_strength"] == "core"}
    if {"web", "orders"} <= core:
        return "supported", sup
    return ("partial" if core else "none"), sup


def top(rows, key, value, months):
    tot = defaultdict(float)
    for r in rows:
        if r["month"] in months and r[key] not in ("", "none"):
            tot[r[key]] += num(r[value]) or 0
    return max(sorted(tot), key=lambda k: tot[k]) if tot else None


# ---------------------------------------------------------------- customer_360
c360 = []
for cust, reg in sorted(registry.items()):
    ind = latest(individuals.get(cust, []), "source_updated_at")
    pts = points.get(cust, [])
    mail = next((p for p in pts if p["channel"] == "postal_address" and p["usage"] == "mailing"), None)
    email = next((p for p in pts if p["channel"] == "email" and p["is_primary"] == "true" and p["is_bounced"] != "true"), None)
    phone = next((p for p in pts if p["channel"] == "phone" and p["usage"] == "mobile"), None) or \
        next((p for p in pts if p["channel"] == "phone" and p["usage"] == "primary"), None)
    cons = consents.get(cust, [])
    loy = latest(loyalty.get(cust, []), "valid_from")
    lg = latest(logins.get(cust, []), "last_login_at")
    os_ = orders.get(cust, [])
    ss = sessions.get(cust, [])
    b, w = buy.get(cust, []), web.get(cust, [])
    sig = {r["indicator_code"]: r for r in change.get(cust, [])}
    country = (mail or {}).get("country_code") or (max((s["geo_country_code"] for s in ss if s["geo_country_code"]), key=[s["geo_country_code"] for s in ss].count) if ss else None)
    seen = [o["ordered_at"] for o in os_] + [s["session_start_at"] for s in ss]
    row = {
        "customer_id": cust, "as_of_date": AS_OF, "customer_type": reg["customer_type"],
        "anchor_namespace": reg["anchor_namespace"], "anchor_value": reg["anchor_value"], "identifier_count": int(reg["identifier_count"]),
        "has_web_login": flag(reg["has_web_login"]), "browser_count": int(reg["browser_count"]), "first_seen_at": reg["first_seen_at"] or None,
        "last_seen_at": max(seen) if seen else None,
        "salutation": (ind or {}).get("salutation") or None, "first_name": (ind or {}).get("first_name") or None,
        "last_name": (ind or {}).get("last_name") or None, "full_name": (ind or {}).get("full_name") or None,
        "gender_identity": (ind or {}).get("gender_identity") or None,
        "birth_year": int(ind["birth_date"][:4]) if ind and ind["birth_date"] else None, "age_band": age_band((ind or {}).get("birth_date")),
        "preferred_language": (ind or {}).get("preferred_language") or (lg or {}).get("locale") or None,
        "acquisition_channel": (ind or {}).get("acquisition_channel") or None,
        "country_code": country, "state_code": (mail or {}).get("state_code") or None, "postal_code": (mail or {}).get("postal_code") or None,
        "primary_email": email["email_address"] if email else None, "primary_phone": phone["phone_number"] if phone else None,
        "email_is_bounced": any(p["is_bounced"] == "true" for p in pts if p["channel"] == "email"),
        "can_email": bool(email) and consent_ok(cons, "email", "marketing"),
        "can_sms": bool(phone) and consent_ok(cons, "phone", "marketing"),
        "can_personalize": web_consent(cons, "personalization"), "can_advertise": web_consent(cons, "advertising"),
        "consent_updated_at": max((c.get("last_seen_at") or c["captured_at"] for c in cons if c.get("last_seen_at") or c["captured_at"]), default=None),
        "is_loyalty_member": bool(loy and loy["member_status"] == "active"), "loyalty_tier": (loy or {}).get("tier") or None,
        "loyalty_tier_rank": int(loy["tier_rank"]) if loy and loy["tier_rank"] else None,
        "loyalty_status": (loy or {}).get("member_status") or None, "loyalty_enrolled_at": (loy or {}).get("enrolled_at") or None,
        "first_order_at": min((o["ordered_at"] for o in os_), default=None), "last_order_at": max((o["ordered_at"] for o in os_), default=None),
        "orders_lifetime": int(sum(num(r["orders"]) for r in b)), "spend_lifetime": round(sum(num(r["spend"]) for r in b), 2),
        "orders_window": int(sum(num(r["orders"]) for r in b if r["month"] in WINDOW)),
        "spend_window": round(sum(num(r["spend"]) for r in b if r["month"] in WINDOW), 2),
        "returns_window": int(sum(num(r["return_orders"]) for r in b if r["month"] in WINDOW)),
        "refund_amount_window": round(sum(num(r["refund_amount"]) for r in b if r["month"] in WINDOW), 2),
        "care_cases_window": int(sum(num(r["cases"]) for r in care.get(cust, []) if r["month"] in WINDOW)),
        "care_complaints_window": int(sum(num(r["complaints"]) for r in care.get(cust, []) if r["month"] in WINDOW)),
        "care_follow_ups_window": int(sum(num(r["follow_ups"]) for r in care.get(cust, []) if r["month"] in WINDOW)),
        "care_compliments_window": int(sum(num(r["compliments"]) for r in care.get(cust, []) if r["month"] in WINDOW)),
        "care_reopened_cases_window": int(sum(num(r["reopened_cases"]) for r in care.get(cust, []) if r["month"] in WINDOW)),
        "open_care_cases": sum(c["status"] in ("open", "pending") for c in cases.get(cust, [])),
        "has_open_complaint": any(c["status"] in ("open", "pending") and c["case_type"] == "complaint" for c in cases.get(cust, [])),
        "last_care_contact_at": max((c["opened_at"] for c in cases.get(cust, [])), default=None),
        "top_category": top(mix.get(cust, []), "category", "spend", WINDOW),
        "indulgent_small_pack_share": num(sig.get("indulgent_small_pack_share", {}).get("window_value")),
        "last_visit_at": max((s["session_start_at"] for s in ss), default=None),
        "visits_window": int(sum(num(r["sessions"]) for r in w if r["month"] in WINDOW)),
        "top_content_theme": top(themes.get(cust, []), "signal_theme", "content_views", WINDOW),
        "profile_source": f"{ind['source_system']}:{ind['source_object']}" if ind else None,
        "profile_source_record_id": ind["source_record_id"] if ind else None, "built_at": f"{AS_OF}T23:59:59Z",
    }
    for uc in use_cases:
        ev_uc = [e for e in evidence.get(cust, []) if e["use_case"].lower() == uc]
        if ucd.is_defined(uc):      # definition-driven: must-haves + disqualifiers; only personal evidence counts
            res = ucd.evaluate(uc, ev_uc)
            status = ucd.status(res)
            counted = set(res["must_have"]) | set(res["strengtheners"])
            sup = [e for e in ev_uc if e["evidence_code"] in counted]
            sup = [{**e, "evidence_strength": "core" if e["evidence_code"] in res["must_have"] else "supporting"} for e in sup]
        else:
            status, sup = hs_status(ev_uc, uc)
        row[f"{uc}_status"] = status
        row[f"{uc}_supporting_evidence_count"] = len(sup)
        row[f"{uc}_sources_converging"] = len({e["evidence_source"] for e in sup})
        row[f"{uc}_counter_evidence"] = status == "counter"
        row[f"_{uc}_codes"] = "; ".join(sorted(e["evidence_code"] for e in sup))
        row[f"_{uc}_core"] = sum(e["evidence_strength"] == "core" for e in sup)
        row[f"_{uc}_core_web"] = sum(e["evidence_strength"] == "core" and e["evidence_source"] == "web" for e in sup)
        row[f"_{uc}_score"] = 2 * row[f"_{uc}_core"] + sum(e["evidence_strength"] == "supporting" for e in sup)
    c360.append(row)

# ---------------------------------------------------------------- customer_need_state (primary reading, confidence, alternative)
catalog = {r["use_case"].lower(): r for r in csv.DictReader((ROOT / "data_model/signal_model/use_case_catalog.csv").open(encoding="utf-8"))}
need_state, primary_of = [], {}
for r in c360:
    cands = sorted(((uc, r[f"{uc}_status"], r[f"_{uc}_score"], r[f"_{uc}_core"]) for uc in use_cases
                    if r[f"{uc}_status"] in ("supported", "partial")),
                   key=lambda c: (c[1] != "supported", -c[2], c[0] not in REQUIRED, -c[3], c[0]))   # equal score: the specific
    # explanation (a use case whose required guardrail evidence fired, e.g. HS10's life event) ranks first
    prim = cands[0] if cands else None
    # a credible alternative has core web evidence of its own: order changes are often shared between readings,
    # what the customer reads is what tells them apart
    alt = next((c for c in cands[1:] if r[f"_{c[0]}_core_web"] >= 1), None)
    if not prim:
        conf = "none"
    elif prim[1] == "supported" and alt and alt[1] == "supported":
        conf = "low"
    elif prim[1] == "supported":
        conf = "medium" if alt else "high"
    else:
        conf = "low"
    up = lambda uc: uc.upper() if uc else None
    primary_of[r["customer_id"]] = (up(prim[0]) if prim else None, conf)
    need_state.append({
        "customer_id": r["customer_id"], "as_of_date": AS_OF,
        "primary_use_case": up(prim[0]) if prim else None, "primary_status": prim[1] if prim else None,
        "primary_need": catalog[prim[0]]["understanding_need"] if prim else None,
        "primary_brand_act": catalog[prim[0]]["brand_act"] if prim else None, "primary_score": prim[2] if prim else None,
        "confidence": conf, "alternative_use_case": up(alt[0]) if alt else None, "alternative_status": alt[1] if alt else None,
        "alternative_score": alt[2] if alt else None, "is_ambiguous": bool(prim and alt and prim[1] == alt[1] == "supported"),
        "rationale": "; ".join(f"{up(c[0])} {c[1]} score {c[2]} (core {c[3]})" for c in cands) or "no supported or partial reading"})

# ---------------------------------------------------------------- customer_audience (definitions are rows in audiences.csv)
previous = {}
prev_path = GOLD / "customer_audience.csv"
if prev_path.exists():
    for r in csv.DictReader(prev_path.open(encoding="utf-8")):
        if r["as_of_date"] < AS_OF:
            previous[(r["audience_id"], r["customer_id"])] = min(previous.get((r["audience_id"], r["customer_id"]), r["entered_at"]), r["entered_at"])
audience_rows = []
for a in csv.DictReader((GM / "audiences.csv").open(encoding="utf-8")):
    for r in c360:
        if str(r.get(a["status_column"])) != a["status_value"]:
            continue
        prim, conf = primary_of[r["customer_id"]]
        if prim != a["use_case"] or conf not in ("high", "medium"):     # ambiguous or weaker reading: wait
            continue
        channels = [c for c, ok in (("email", r["can_email"]), ("sms", r["can_sms"]), ("web", r["can_personalize"])) if ok]
        # activation guard: a member stays in the audience, but is not messaged while it has no channel or an open complaint
        why = ("anonymous" if r["customer_type"] != "known" else "no_consented_channel" if not channels
               else "open_care_complaint" if r["has_open_complaint"] else None)
        audience_rows.append({
            "audience_id": a["audience_id"], "customer_id": r["customer_id"], "as_of_date": AS_OF, "audience_name": a["audience_name"],
            "use_case": a["use_case"], "rule_version": a["rule_version"],
            "qualifying_evidence": r.get(f"_{a['use_case'].lower()}_codes") or None,
            "entered_at": previous.get((a["audience_id"], r["customer_id"]), AS_OF), "customer_type": r["customer_type"],
            "is_activatable": why is None, "suppression_reason": why, "eligible_channels": "; ".join(channels) or None})
for r in c360:
    for k in [k for k in r if k.startswith("_")]:
        del r[k]

# ---------------------------------------------------------------- customer_features (one column triple per indicator)
features = []
for cust in sorted(change):
    rows = {r["indicator_code"]: r for r in change[cust]}
    any_row = next(iter(rows.values()))
    f = {"customer_id": cust, "as_of_date": AS_OF, "baseline_period": any_row["baseline_period"], "window_period": any_row["window_period"]}
    for code, r in rows.items():
        f[f"{code}_baseline"], f[f"{code}_window"], f[f"{code}_direction"] = num(r["baseline_value"]), num(r["window_value"]), r["direction"]
    features.append(f)

# ---------------------------------------------------------------- customer_hidden_signal (customer x use case: verdict + reading)
# the fit level is graded as in data/use_case (use_case_levels.grade); the reading is laid out by facet: every must-have
# group of a card is shift, continuity or reason (use_case_definition.json facets)
FACETS = ("shift", "continuity", "reason")
SIG, AVAIL = lv.signal_catalog(ucd.CATALOG)
N_SIG = defaultdict(int)
for u, _, _, _ in SIG.values():
    N_SIG[u] += 1
LINKS = lv.identity_links(rd("customer/customer_identity_map.csv"))
MUSTS = defaultdict(list)                       # (use case, group) -> must-have codes in catalogue order
for e in ucd.CATALOG:
    if e.get("definition_role") == "must_have":
        MUSTS[(e["use_case"], e["definition_group"])].append(e["evidence_code"])
RULE_VERSION = {a["use_case"]: a["rule_version"] for a in csv.DictReader((GM / "audiences.csv").open(encoding="utf-8"))}
RANK = {lvl: i for i, lvl in enumerate(lv.ORDER)}   # 1 best ... 10, X worst
excess = {cust: {r["indicator_code"]: r["excess_change"] or None for r in rows} for cust, rows in change.items()}
need_of = {r["customer_id"]: r for r in need_state}
audience_of = {(r["customer_id"], r["use_case"]): r["audience_id"] for r in audience_rows}
earlier = {}                                    # the previous snapshot (an earlier as_of_date) carries persistence over
prev_hs_path = GOLD / "customer_hidden_signal.csv"
if prev_hs_path.exists():
    for r in csv.DictReader(prev_hs_path.open(encoding="utf-8")):
        if r["as_of_date"] < AS_OF:
            earlier[(r["customer_id"], r["use_case"])] = r


def fit_band(level):
    if level == "X":
        return "excluded"
    k = int(level)
    return "member" if k <= 4 else "candidate" if k <= 6 else "partial" if k == 7 else "one_group" if k <= 9 else "none"


def strength_indicator(uc, changes, strength):
    if not strength:
        return None
    scaled = {i: max(0.0, min(1.0, float(changes.get(i) or 0) / sc)) for i, sc in ucd.PARAMS[uc].get("strength_indicators", {}).items()}
    return max(sorted(scaled), key=lambda i: scaled[i]) if scaled else None


hidden_signal = []
for r in c360:
    cust = r["customer_id"]
    for uc_l in use_cases:
        uc = uc_l.upper()
        assert ucd.is_defined(uc), f"{uc} has no definition card"
        es = [e for e in evidence.get(cust, []) if e["use_case"] == uc]
        fired = [e["evidence_code"] for e in es if e["supports"] == "true"]
        observed = {e["evidence_code"]: e["observed_value"] for e in es}
        also = {nb: why for nb, why in ucd.neighbours(uc).items() if r.get(f"{nb.lower()}_status") == "supported"}
        d, sc, level, _ = lv.grade(uc, ucd.evaluate(uc, es, excess.get(cust, {})), fired, also, SIG, AVAIL, LINKS.get(cust, {}))
        groups, facet_of = ucd.GROUPS[uc], ucd.PARAMS[uc]["facets"]
        row = {"customer_id": cust, "use_case": uc, "as_of_date": AS_OF}
        cat_uc = catalog[uc_l]
        row.update({"use_case_name": cat_uc["name"], "signal_type": cat_uc["signal_type"],
                    "understanding_need": f"{cat_uc['understanding_need']} {cat_uc['understanding_need_name']}",
                    "brand_act": f"{cat_uc['brand_act']} {cat_uc['brand_act_name']}"})
        row.update({"fit_level": level, "fit_band": fit_band(level), "fit_tier": lv.TIER[level], "status": r[f"{uc_l}_status"],
                    "qualifies": d["qualifies"], "evidence_score": sc["evidence_score"], "score_depth": sc["score_depth"],
                    "score_breadth": sc["score_breadth"], "score_quality": sc["score_quality"], "strength": d["strength"],
                    "strength_indicator": strength_indicator(uc, excess.get(cust, {}), d["strength"]),
                    "confidence": (d["confidence"] or None) if d["level"] in ("member", "candidate") else None,
                    "groups_total": len(groups), "groups_met": "; ".join(d["groups_met"]) or None,
                    "groups_missing": "; ".join(d["groups_missing"]) or None,
                    "missing_group_names": " | ".join(f"{g} {ucd.PARAMS[uc]['groups'][g]}" for g in d["groups_missing"]) or None})
        for facet in FACETS:
            gs = [g for g in groups if facet_of[g] == facet]
            codes = [c for g in gs for c in MUSTS[(uc, g)]]
            row[f"{facet}_status"] = ("not_in_definition" if not gs else "met" if any(g in d["groups_met"] for g in gs) else "not_met")
            row[f"{facet}_evidence"] = "; ".join(c for c in codes if c in fired) or None
            row[f"{facet}_observed"] = " | ".join(f"{c}: {observed[c]}" for c in codes if c in observed) or None
        srcs = sorted({SIG[c][2] for c in fired if c in SIG and SIG[c][0] == uc})
        guard = (("contradicts" if row["shift_status"] == "met" else "not_applicable") if d["disqualifiers"] else None)
        row.update({"strengtheners_fired": "; ".join(d["strengtheners"]) or None,
                    "disqualifiers_fired": "; ".join(d["disqualifiers"]) or None, "guard_type": guard,
                    "sources_fired": "; ".join(srcs) or None, "source_count": len(srcs),
                    "signals_fired": f"{sc['signals_fired']}/{N_SIG[uc]}",
                    "context_evidence": "; ".join(d["context"]) or None, "has_market_tailwind": bool(d["context"]),
                    "is_primary_reading": need_of[cust]["primary_use_case"] == uc,
                    "is_alternative_reading": need_of[cust]["alternative_use_case"] == uc,
                    "neighbour_use_cases": "; ".join(also) or None,
                    "in_audience": (cust, uc) in audience_of, "audience_id": audience_of.get((cust, uc))})
        prev = earlier.get((cust, uc))
        detected = RANK[level] <= RANK["7"]
        carried = prev and int(prev["runs_detected"] or 0) > 0
        row.update({"first_detected_as_of": ((prev["first_detected_as_of"] if carried else AS_OF) if detected else None),
                    "runs_detected": (int(prev["runs_detected"]) + 1 if carried else 1) if detected else 0,
                    "previous_fit_level": prev["fit_level"] if prev else None,
                    "fit_level_change": ("new" if not prev else "same" if prev["fit_level"] == level
                                         else "improved" if RANK[level] < RANK[prev["fit_level"]] else "worsened")})
        why = [lv.level_reason(level, len(groups), d["groups_met"], sc["signals_fired"], N_SIG[uc], len(srcs)),
               ", ".join(f"{f} {row[f + '_status'].replace('_', ' ')}" for f in FACETS if row[f + "_status"] != "not_in_definition")]
        if d["groups_missing"]:
            why.append("missing " + "; ".join(f"{g} {ucd.PARAMS[uc]['groups'][g].split(':')[0]}" for g in d["groups_missing"]))
        if guard:
            why.append(f"{guard.replace('_', ' ')}: {row['disqualifiers_fired']}")
        if also:
            why.append("also fits " + ", ".join(also))
        if d["context"]:
            why.append("market tailwind")
        row.update({"level_reason": "; ".join(why), "rule_version": RULE_VERSION.get(uc, "1.0"), "built_at": f"{AS_OF}T23:59:59Z"})
        hidden_signal.append(row)

# ---------------------------------------------------------------- recent reading (OD23): each facet read again from the recent signals
# Beside the fit level, never changing it. Each card's "recent" block (use_case_definition.json) lists, per facet, the
# conditions on customer_recent_content (what was in the last three occurrences) and customer_recent_timing (when they
# happened); a facet is met when any of its conditions holds.
WITHIN_DAYS = ucd.PARAMS["recent_rules"]["within_days"]
recent_content = {(r["customer_id"], r["occurrence_type"], r["measure"]): r for r in rd("signals/customer_recent_content.csv")}
recent_timing = {(r["customer_id"], r["occurrence_type"], r["behaviour"]): r for r in rd("signals/customer_recent_timing.csv")}
has_occurrences = {(cust, occ) for cust, occ, _ in recent_content}      # every order / web-day customer has content rows
# favourite measures and behaviours exist only for a customer with a clear favourite (>= half of usual food units)
has_favourite = {cust for cust, occ, measure in recent_content if measure == "favourite_group_unit_share"}


def read_condition(cust, cond):
    """One condition for one customer -> ("met" | "not_met" | "unreadable", the recent row read, or None).

    higher / lower   content status emerging or holding in that direction
    not_lower        content read, and not emerging or holding lower
    slower           timing slower or overdue;  faster: timing faster;  kept_pace: timing steady or faster
    within           timing: the last time is at most WITHIN_DAYS before as_of_date (no history needed)
    """
    kind, occ = cond["condition"], cond["occurrence_type"]
    if "measure" in cond:
        row = recent_content.get((cust, occ, cond["measure"]))
        if row is None or row["status"] == "too_little_history":
            return "unreadable", row
        moved = row["status"] in ("holding", "emerging")
        if kind == "not_lower":
            ok = not (moved and row["direction"] == "lower")
        else:
            ok = moved and row["direction"] == kind
        return ("met" if ok else "not_met"), row
    row = recent_timing.get((cust, occ, cond["behaviour"]))
    if kind == "within":
        ok = row is not None and float(row["days_since_last_1"]) <= WITHIN_DAYS
        return ("met" if ok else "not_met"), row
    if row is None:                         # never happened: readable when the customer has this kind of occurrence at all
        readable = (cust, occ) in has_occurrences and (not cond["behaviour"].startswith("favourite") or cust in has_favourite)
        return ("not_met" if readable else "unreadable"), None
    status = row["timing_status"]
    if status == "too_little_history":
        return "unreadable", row
    ok = {"slower": status in ("slower", "overdue"), "faster": status == "faster", "kept_pace": status in ("steady", "faster")}[kind]
    return ("met" if ok else "not_met"), row


def describe(cond, row):
    """Readable evidence: 'order small_pack_treat_share holding higher (usual 0.31 | 1.0 > 1.0 > 1.0)'."""
    occ = cond["occurrence_type"]
    if "measure" in cond:
        return f"{occ} {cond['measure']} {row['status']} {row['direction']} ({row['pattern']})"
    if cond["condition"] == "within":
        return f"{occ} {cond['behaviour']} on {row['last_1_on']}"
    return f"{occ} {cond['behaviour']} {row['timing_status']} ({row['pattern']})"


def read_facet(cust, conds):
    """-> facet status, the (condition, row) pairs met, every (condition, state, row) read."""
    if not conds:
        return "not_in_definition", [], []
    read = [(c, *read_condition(cust, c)) for c in conds]
    met = [(c, row) for c, state, row in read if state == "met"]
    if met:
        return "met", met, read
    if all(state == "unreadable" for _, state, _ in read):
        return "too_little_history", [], read
    return "not_met", [], read


def stage_of(shift_status, shift_met, shift_read):
    """holding / emerging when the shift is met; new / fading when a shift measure moved the wanted way only lately / earlier."""
    if shift_status == "met":
        rows = [(c, row) for c, row in shift_met if row is not None]
        if any(row.get("status") == "holding" or row.get("timing_status") in ("slower", "faster") for _, row in rows):
            return "holding"
        return "emerging"
    for stage in ("new", "fading"):
        if any("measure" in c and row is not None and row["status"] == stage and row["direction"] == c["condition"]
               for c, _, row in shift_read):
            return stage
    return None


for row in hidden_signal:
    cust, card = row["customer_id"], ucd.PARAMS[row["use_case"]]["recent"]
    facet_status, facet_met, facet_read = {}, {}, {}
    for facet in FACETS:
        facet_status[facet], facet_met[facet], facet_read[facet] = read_facet(cust, card.get(facet, []))
        row[f"recent_{facet}_status"] = facet_status[facet]
        row[f"recent_{facet}_evidence"] = "; ".join(describe(c, r) for c, r in facet_met[facet]) or None
    if facet_status["shift"] == "too_little_history":
        reading = "too_little_history"
    elif facet_status["shift"] == "not_met":
        reading = "not_seen"
    elif facet_status["continuity"] in ("met", "not_in_definition"):
        reading = "seen"
    else:
        reading = "shift_only"
    stage = stage_of(facet_status["shift"], facet_met["shift"], facet_read["shift"])
    fit = row["fit_band"] in ("member", "candidate")
    if reading == "too_little_history":
        vs_fit = "too_little_history"
    elif reading == "seen":
        vs_fit = "confirmed" if fit else "recent_only"
    else:
        vs_fit = "not_recent" if fit else "neither"
    parts = [f"{facet} " + (row[f"recent_{facet}_evidence"] or facet_status[facet].replace("_", " "))
             for facet in FACETS if facet_status[facet] != "not_in_definition"]
    row.update({"recent_reading": reading, "recent_stage": stage, "recent_vs_fit": vs_fit,
                "recent_why": reading.replace("_", " ") + (f", {stage}" if stage else "") + ": " + "; ".join(parts)})

# ---------------------------------------------------------------- write + validate
produced = {"customer_360": c360, "customer_audience": audience_rows, "customer_features": features,
            "customer_need_state": need_state, "customer_hidden_signal": hidden_signal}
schemas = {t: json.loads((SCHEMAS / f"{t}.schema.json").read_text(encoding="utf-8")) for t in produced}
summary = write_valid_and_quarantine(produced, schemas, lambda t: GOLD / f"{t}.csv", GOLD / "_quarantine")
for t, s in summary.items():
    print(f"{t:20} rows={s['rows']:5} quarantined={s['quarantined']:3}")
