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
STAGES = ["scripts/harmonize.py", "scripts/check_plausibility.py", "scripts/build_curated_domain.py", "scripts/build_curated_synthetic.py",
          "scripts/build_curated_signals.py",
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
    for stage, out in pipeline["logs"].items():
        bad = [line for line in out.splitlines() if "quarantined=" in line and "quarantined=  0" not in line and "quarantined=0" not in line]
        assert not bad, f"{stage}: {bad}"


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
    missing = [c for c in prof.expect.must_trigger if not pipeline["evidence"].get((cust, c))]
    unwanted = [c for c in prof.expect.must_not if c not in prof.expect.chance_tolerance and pipeline["evidence"].get((cust, c))]
    assert not missing and not unwanted, f"missing={missing} unwanted={unwanted}"


@pytest.mark.parametrize("prof", [p for p in PROFILES if p.expect.chance_tolerance], ids=lambda p: p.profile_id)
def test_chance_firing_within_tolerance(pipeline, prof):
    """Noisy order items may fire for a few users by chance; the share of users must stay within the spec's tolerance."""
    custs = [pipeline["customers"][(prof.profile_id, no)] for no in range(1, prof.users.count + 1)]
    for code, limit in prof.expect.chance_tolerance.items():
        rate = sum(bool(pipeline["evidence"].get((c, code))) for c in custs) / len(custs)
        assert rate <= limit, f"{code} fired for {rate:.0%} of users (tolerance {limit:.0%})"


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
