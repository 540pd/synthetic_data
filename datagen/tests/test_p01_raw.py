"""P01 Mindful Treater - raw layer acceptance tests.

The HS01 measures are recomputed here from the raw files only (Contact CSV, User JSON, Order / OrderItem / Product2 CSV,
clickstream NDJSON), independently of the generator's own checks, using the curated signal definitions.
"""
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen import catalog, emit
from datagen.build import build
from datagen.realism import sales_orders
from datagen.model import load_profiles

PROFILE = "P01"
SPEC = next(p for p in load_profiles() if p.profile_id == PROFILE)
QUESTION_WORDS = {"is", "how", "can", "what", "why", "should", "does", "which"}
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}


@pytest.fixture(scope="module")
def built():
    cfg, profiles, users, written, problems = build([PROFILE], quiet=True)
    return cfg, users, written, problems


@pytest.fixture(scope="module")
def raw(built):
    cfg, _, written, _ = built
    read_csv = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    return {
        "cfg": cfg,
        "contacts": read_csv("contact"),
        "users": json.loads(written["salesforce_user"][0].read_text(encoding="utf-8")),
        "orders": sales_orders(read_csv("salesforce_order")),
        "placed": [o for o in read_csv("salesforce_order") if o.get("IsReductionOrder") != "true"],   # cancelled included
        "items": read_csv("salesforce_order_item"),
        "products": {p["Id"]: p for p in read_csv("salesforce_product")},
        "events": [json.loads(x) for x in written["clickstream_events"][0].read_text(encoding="utf-8").splitlines()],
    }


def phase(cfg, d: str):
    return cfg.phase_of(date.fromisoformat(d[:10]))


def per_contact_measures(raw):
    cfg = raw["cfg"]
    login_to_contact = {u["Id"]: u["contactid"] for u in raw["users"] if u.get("contactid")}
    m = defaultdict(lambda: defaultdict(float))
    lines = defaultdict(list)
    for li in raw["items"]:
        lines[li["OrderId"]].append(li)
    for o in raw["orders"]:
        k = (o["BillToContactId"], phase(cfg, o["OrderedDate"]))
        ls = [(li, raw["products"][li["Substituted_For__c"] or li["Product2Id"]]) for li in lines[o["Id"]]]
        tiers = {p["Indulgence_Tier__c"] for _, p in ls}
        m[k]["orders"] += 1
        m[k]["indulgent_orders"] += "indulgent" in tiers
        m[k]["bfy_with_indulgent"] += {"indulgent", "better_for_you"} <= tiers
        m[k]["promotion_orders"] += bool(o["Promotion_Code__c"])
        for li, p in ls:
            if p["Indulgence_Tier__c"] == "indulgent":
                m[k]["small" if p["Pack_Size__c"] in ("mini", "single") else "large"] += float(li["Quantity"])
    visits = defaultdict(list)
    for e in raw["events"]:
        visits[e["visitId"]].append(e)
    for evs in visits.values():
        first = min(evs, key=lambda e: e["event_ts"])
        uid = next((x["value"] for x in first["userProperties"] if x["key"] == "userid"), None)
        k = (login_to_contact.get(uid), phase(cfg, first["session"]["startTime"]))
        m[k]["sessions"] += 1
        m[k]["returning_sessions"] += first["session"]["sessionNumber"] > 1
        m[k]["purchase_sessions"] += any(e["eventName"] == "purchase" for e in evs)
        for e in evs:
            pp = {x["key"]: x["value"] for x in e["pageProperties"]}
            ep = {x["key"]: x["value"] for x in e["eventProperties"]}
            if e["eventName"] == "page_view" and pp.get("content_group") in CONTENT_GROUPS:
                m[k][f"theme.{catalog.TOPIC_THEME.get(pp.get('content_topic')) or 'none'}"] += 1
            if e["eventName"] == "search":
                w = ep["search_term"].lower().split()
                m[k]["question_searches"] += len(w) >= 4 or (bool(w) and w[0] in QUESTION_WORDS)
    return m


def share(a, b):
    return a / (a + b) if a + b else None


# ---------------------------------------------------------------- contract and shape
def test_every_file_meets_its_raw_contract(built):
    _, _, _, problems = built
    assert {ds: p for ds, p in problems.items() if p} == {}


def test_every_spec_user_is_a_customer_with_a_login(raw):
    p01 = [c for c in raw["contacts"] if c["Id"].startswith("00380000P01U")]
    assert len(p01) == SPEC.users.count
    users = {u["contactid"] for u in raw["users"] if u.get("contactid")}
    assert {c["Id"] for c in p01} <= users
    assert len([u for u in raw["users"] if not u.get("contactid")]) == 4      # internal users always delivered


def test_nothing_after_data_through(raw):
    end = raw["cfg"].data_through.isoformat()
    assert max(o["OrderedDate"][:10] for o in raw["orders"]) <= end
    assert max(e["event_ts"][:10] for e in raw["events"]) <= end
    assert min(o["OrderedDate"][:10] for o in raw["orders"]) >= raw["cfg"].months("baseline")[0][0].isoformat()


def test_web_orders_match_purchase_events(raw):
    purchases = {next(x["value"] for x in e["eventProperties"] if x["key"] == "transaction_id"): e["event_ts"]
                 for e in raw["events"] if e["eventName"] == "purchase"}
    # every web order placed has its purchase event, also one cancelled afterwards
    web = {o["OrderReferenceNumber"]: o["OrderedDate"] for o in raw["placed"] if o["Sales_Channel__c"] == "web"}
    assert web == purchases


# ---------------------------------------------------------------- spec fidelity (HS01 evidence ingredients, from raw)
@pytest.fixture(scope="module")
def measures(raw):
    return per_contact_measures(raw)


@pytest.fixture(scope="module")
def contacts(raw):
    return sorted(c["Id"] for c in raw["contacts"] if c["Id"].startswith("00380000P01U"))


def test_treats_continue_in_smaller_packs(measures, contacts):
    for c in contacts:
        b, w = measures[(c, "baseline")], measures[(c, "window")]
        assert w["indulgent_orders"] >= 1, c
        assert share(b["small"], b["large"]) <= 0.3, c          # a small pack now and then already (spec constraint)
        assert share(w["small"], w["large"]) - share(b["small"], b["large"]) >= 0.25, c


def test_better_for_you_joins_the_treat_basket(measures, contacts):
    for c in contacts:
        b, w = measures[(c, "baseline")], measures[(c, "window")]
        assert w["bfy_with_indulgent"] / w["indulgent_orders"] - b["bfy_with_indulgent"] / b["indulgent_orders"] >= 0.25, c


def test_unsettled_return_visits_with_theme_mix(measures, contacts):
    for c in contacts:
        w = measures[(c, "window")]
        assert w["returning_sessions"] >= 3, c
        assert w["purchase_sessions"] / w["sessions"] <= 0.5, c
        assert w["theme.treat_occasion"] >= 1 and w["theme.balance"] + w["theme.wellness"] >= 1, c
        assert w["question_searches"] >= 1, c


def test_must_not_show(measures, contacts):
    for c in contacts:
        w = measures[(c, "window")]
        assert w["promotion_orders"] == 0, c
        assert w["theme.restriction"] == 0, c


def test_declared_balance_in_the_window(raw, contacts):
    win0, win1 = raw["cfg"].months("window")[0][0].isoformat(), raw["cfg"].months("window")[-1][1].isoformat()
    for c in (r for r in raw["contacts"] if r["Id"] in contacts):
        assert {"balanced_lifestyle", "treats"} <= set(c["Declared_Preferences__c"].split(";")), c["Id"]
        assert win0 <= c["Preferences_Updated_Date__c"][:10] <= win1, c["Id"]


def test_boundary_user_sits_on_the_thresholds(measures):
    w = measures[(f"00380000P01U{SPEC.users.boundary_user:03d}", "window")]
    assert w["returning_sessions"] == 3
    assert w["question_searches"] == 1


# ---------------------------------------------------------------- reproducibility
def test_rebuild_is_byte_identical(built):
    _, _, written, _ = built
    digest = lambda: {ds: hashlib.sha256(p.read_bytes()).hexdigest() for ds, (p, _) in written.items()}
    before = digest()
    build([PROFILE], quiet=True)
    assert digest() == before
