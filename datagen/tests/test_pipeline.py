"""End-to-end acceptance: raw -> harmonized -> curated -> signals -> golden, judged against each spec's `expect` block.

Builds the raw sample from all specs, runs the real pipeline scripts, then checks per profile and user:
  harmonized / curated: nothing quarantined; every seeded Contact resolves to one known customer, every seeded browser to an anonymous one
  signals:  every must_trigger evidence code supports; no must_not code supports
  golden:   customer_360 columns equal expect.golden (except `audience`); membership of expect.golden.audience
New profiles are covered by adding a spec; no new test code.
"""
import csv
import subprocess
import sys

import pytest

from datagen.build import build
from datagen.catalog import REPO
from datagen.model import load_profiles

PROFILES = load_profiles()
STAGES = ["scripts/harmonize.py", "scripts/check_plausibility.py", "scripts/build_identity.py", "scripts/build_curated_domain.py", "scripts/build_curated_market.py",
          "scripts/build_curated_signals.py", "scripts/build_curated_recent_signals.py", "scripts/build_curated_benefit.py",
          "scripts/build_golden_schema.py", "scripts/build_golden.py"]
rd = lambda p: list(csv.DictReader((REPO / p).open(encoding="utf-8")))


@pytest.fixture(scope="module")
def pipeline():
    build(None, quiet=True)
    logs = {}
    for stage in STAGES:
        run = subprocess.run([sys.executable, stage], cwd=REPO, capture_output=True, text=True)
        assert run.returncode == 0, f"{stage} failed:\n{run.stderr[-2000:]}"
        logs[stage] = run.stdout
    imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
    customers = {}
    for r in rd("data/seed/seed_manifest.csv"):
        ns = {"Contact": "salesforce.contact_id", "Browser": "web.ga_client_id"}.get(r["source_object"])
        if ns:
            customers[(r["profile_id"], int(r["profile_user"]))] = imap.get((ns, r["source_id"]))
    evidence = {}
    for e in rd("data/curated/signals/hs_customer_evidence.csv"):
        evidence[(e["customer_id"], e["evidence_code"])] = e["supports"] == "true"
    return {"logs": logs, "customers": customers, "evidence": evidence,
            "c360": {r["customer_id"]: r for r in rd("data/golden/customer_360.csv")},
            "need": {r["customer_id"]: r for r in rd("data/golden/customer_need_state.csv")},
            "audience": {(r["audience_id"], r["customer_id"]) for r in rd("data/golden/customer_audience.csv")}}


def test_no_stage_quarantines_rows(pipeline):
    """Nothing is quarantined, except the duplicate Pega requests the contract declares (an export defect of the source)."""
    for stage, out in pipeline["logs"].items():
        bad = [line for line in out.splitlines() if "quarantined=" in line and "quarantined=  0" not in line and "quarantined=0" not in line
               and not line.startswith("pega_service_request")]
        assert not bad, f"{stage}: {bad}"
    q = REPO / "data/harmonized/_quarantine/pega_service_request.csv"
    if q.exists():
        assert all(r["_reason"] == "duplicate primary key ['service_request_id']" for r in rd(q.relative_to(REPO).as_posix()))


def users(prof):
    return [pytest.param(prof, no, id=f"{prof.profile_id}-u{no}") for no in range(1, prof.users.count + 1)]


@pytest.mark.parametrize("prof,no", [p for prof in PROFILES for p in users(prof)])
def test_user_resolves_to_one_customer_of_the_right_type(pipeline, prof, no):
    cust = pipeline["customers"].get((prof.profile_id, no))
    assert cust, "seeded Contact (or anonymous browser) did not resolve to a customer"
    want = "known" if prof.identity.known else "anonymous"
    assert pipeline["c360"][cust]["customer_type"] == want


@pytest.mark.parametrize("prof,no", [p for prof in PROFILES for p in users(prof)])
def test_expected_evidence(pipeline, prof, no):
    cust = pipeline["customers"][(prof.profile_id, no)]
    missing = [c for c in prof.expect.must_trigger if c not in prof.expect.identity_tolerance and not pipeline["evidence"].get((cust, c))]
    unwanted = [c for c in prof.expect.must_not if c not in prof.expect.chance_tolerance and pipeline["evidence"].get((cust, c))]
    assert not missing and not unwanted, f"missing={missing} unwanted={unwanted}"


@pytest.mark.parametrize("prof", [p for p in PROFILES if p.expect.chance_tolerance], ids=lambda p: p.profile_id)
def test_chance_firing_within_tolerance(pipeline, prof):
    """Noisy order items may fire for a few users by chance; the share of users must stay within the spec's tolerance."""
    custs = [pipeline["customers"][(prof.profile_id, no)] for no in range(1, prof.users.count + 1)]
    for code, limit in prof.expect.chance_tolerance.items():
        rate = sum(bool(pipeline["evidence"].get((c, code))) for c in custs) / len(custs)
        assert rate <= limit, f"{code} fired for {rate:.0%} of users (tolerance {limit:.0%})"


@pytest.mark.parametrize("prof", [p for p in PROFILES if p.expect.identity_tolerance], ids=lambda p: p.profile_id)
def test_care_evidence_lost_to_identity_within_tolerance(pipeline, prof):
    """A care code is only missed when the user's case could not be tied to them, and for few users."""
    custs = [pipeline["customers"][(prof.profile_id, no)] for no in range(1, prof.users.count + 1)]
    for code, limit in prof.expect.identity_tolerance.items():
        missed = [c for c in custs if not pipeline["evidence"].get((c, code))]
        assert len(missed) / len(custs) <= limit, f"{code} missed for {len(missed)} of {len(custs)} users (tolerance {limit:.0%})"
        # every miss is explained by one of the profile's care cases that identity could not resolve
        lost = [c for c in rd("data/curated/engagement/service_case.csv")
                if not c["customer_id"] and c["source_record_id"].startswith(f"SR-{prof.profile_id[1:]}")]
        assert len(missed) <= len(lost), f"{code} missed for {len(missed)} users, only {len(lost)} unresolved cases"


@pytest.mark.parametrize("prof,no", [p for prof in PROFILES for p in users(prof)])
def test_golden_output(pipeline, prof, no):
    cust = pipeline["customers"][(prof.profile_id, no)]
    row = pipeline["c360"][cust]
    for col, want in prof.expect.golden.items():
        if col == "audience":                                   # "a, !b": member of a, not of b
            for item in (x.strip() for x in want.split(",")):
                negate, value = item.startswith("!"), item.lstrip("!")
                member = (value, cust) in pipeline["audience"]
                assert member != negate, f"{'in' if member else 'not in'} audience {value}"
            continue
        negate, options = want.startswith("!"), want.lstrip("!").split("|")   # "a|b" = one of; "!a" = anything but a
        got = pipeline["need"][cust][col[len("need_state."):]] if col.startswith("need_state.") else row[col]
        assert (got in options) != negate, f"{col}={got!r}, want {want!r}"


# ---------------------------------------------------------------- identity stage: customer_id on curated tables
CUSTOMER_LEVEL = {"customer": ["individual", "contact_point", "consent", "profile_attribute", "login", "loyalty_membership"],
                  "commerce": ["sales_order", "sales_order_line"], "engagement": ["digital_session", "digital_event"]}


def test_identity_runs_before_the_curated_domain(pipeline):
    assert STAGES.index("scripts/build_identity.py") < STAGES.index("scripts/build_curated_domain.py")


def test_every_customer_level_row_carries_its_customer_id(pipeline):
    imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
    customers = {r["customer_id"] for r in rd("data/curated/customer/customer_registry.csv")}
    for dom, ents in CUSTOMER_LEVEL.items():
        for ent in ents:
            rows = rd(f"data/curated/{dom}/{ent}.csv")
            missing = [r for r in rows if not r["customer_id"]]
            if ent == "login":           # internal staff logins have no customer
                assert all(r["account_type"] == "internal" for r in missing) and len(missing) == 4, ent
            else:
                assert not missing, (ent, len(missing))
            assert {r["customer_id"] for r in rows if r["customer_id"]} <= customers, ent
            assert all(r["identity_match_rule"] for r in rows if r["customer_id"]), ent
    # the stamp agrees with the identity map, and children carry their parent's customer
    orders = {o["order_id"]: o for o in rd("data/curated/commerce/sales_order.csv")}
    for o in orders.values():
        if o["buyer_ref"]:
            assert o["customer_id"] == imap[tuple(o["buyer_ref"].split(":", 1))], o["order_id"]
    assert all(l["customer_id"] == orders[l["order_id"]]["customer_id"] for l in rd("data/curated/commerce/sales_order_line.csv"))
    sessions = {s["session_id"]: s for s in rd("data/curated/engagement/digital_session.csv")}
    for s in sessions.values():
        assert s["customer_id"] == imap[tuple(s["browser_ref"].split(":", 1))], s["session_id"]
    assert all(e["customer_id"] == sessions[e["session_id"]]["customer_id"] for e in rd("data/curated/engagement/digital_event.csv"))


def test_care_cases_reach_their_customer_except_consumers_not_in_the_crm(pipeline):
    crm = {r["email_address"] for r in rd("data/curated/customer/contact_point.csv") if r["email_address"]}
    cases = rd("data/curated/engagement/service_case.csv")
    phones = {r["phone_number"] for r in rd("data/curated/customer/contact_point.csv") if r["phone_number"]}
    known = lambda c: (c["contact_email_ref"] or ":").split(":", 1)[1] in crm or (c["contact_phone_ref"] or ":").split(":", 1)[1] in phones
    unresolved = [c for c in cases if not c["customer_id"]]
    assert unresolved and not [c for c in unresolved if known(c)]          # only consumers with no CRM email or phone stay unknown
    assert all(known(c) for c in cases if c["customer_id"])
    rules = {c["identity_match_rule"] for c in cases if c["customer_id"] and not ((c["contact_email_ref"] or ":").split(":", 1)[1] in crm)}
    assert rules <= {"exact_phone", "via_linked_record"}                     # a different email is reached through the phone
