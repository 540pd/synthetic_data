"""P02 Cutting Back - raw layer acceptance tests (gate 2), from the raw files only."""
import csv
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen.build import build
from datagen.realism import sales_orders
from datagen.model import load_profiles

SPEC = next(p for p in load_profiles() if p.profile_id == "P02")
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P02"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(products[li["Substituted_For__c"] or li["Product2Id"]])
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    treats = defaultdict(int)
    for o in sales_orders(read("salesforce_order")):
        treats[(o["BillToContactId"], phase(o["OrderedDate"]))] += any(p["Indulgence_Tier__c"] == "indulgent" for p in lines[o["Id"]])
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    topics = defaultdict(lambda: defaultdict(int))
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if e["eventName"] == "page_view" and pp.get("content_group") in CONTENT_GROUPS:
            topics[(login.get(uid), phase(e["event_ts"]))][pp["content_topic"]] += 1
    return cfg, [c for c in read("contact") if c["IsDeleted"] == "false"], treats, topics, problems


def test_contracts(raw):
    assert {k: v for k, v in raw[4].items() if v} == {}


def test_treats_stop_in_the_window(raw):
    _, contacts, treats, _, _ = raw
    for c in (r["Id"] for r in contacts):
        assert treats[(c, "baseline")] >= 3, c
        assert treats[(c, "window")] == 0, c


def test_restriction_content_is_new_and_outweighs_balance(raw):
    _, contacts, _, topics, _ = raw
    for c in (r["Id"] for r in contacts):
        assert topics[(c, "baseline")]["sugar_reduction"] == 0, c
        assert topics[(c, "window")]["sugar_reduction"] >= 2, c
        assert topics[(c, "window")]["mindful_balance"] + topics[(c, "window")]["portion_guidance"] == 0, c


def test_low_sugar_declared_as_cutting_back_starts(raw):
    cfg, contacts, _, _, _ = raw
    w0, w1 = cfg.months("window")[0][0].isoformat(), cfg.months("window")[-1][1].isoformat()
    for c in contacts:
        assert c["Declared_Preferences__c"] == "low_sugar", c["Id"]
        assert w0 <= c["Preferences_Updated_Date__c"][:10] <= w1, c["Id"]


def test_boundary_user_on_the_threshold(raw):
    _, _, _, topics, _ = raw
    assert topics[(f"00380000P02U{SPEC.users.boundary_user:03d}", "window")]["sugar_reduction"] == 2
