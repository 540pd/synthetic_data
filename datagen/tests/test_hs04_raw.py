"""HS04 profiles (P04 Values-Led Switcher, P05 Claim-Curious Browser) - raw layer acceptance tests (gate 2), from raw files."""
import csv
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen.build import build
from datagen.realism import sales_orders
from datagen.model import load_profiles

P04 = next(p for p in load_profiles() if p.profile_id == "P04")
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}
VALUES_TOPICS = {"ingredient_sourcing", "sustainability"}


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P04", "P05"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    sourced = {c["product_id"] for c in read("product_claim") if c["claim_type"] == "sourcing"}   # claims: Product_Claim extract
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append((products[li["Substituted_For__c"] or li["Product2Id"]], int(li["Quantity"])))
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    buy = defaultdict(lambda: defaultdict(float))
    for o in sales_orders(read("salesforce_order")):
        k = (o["BillToContactId"], phase(o["OrderedDate"]))
        buy[k]["orders"] += 1
        buy[k]["spend"] += float(o["TotalAmount"])
        buy[k]["promo"] += bool(o["Promotion_Code__c"])
        buy[k]["claim_units"] += sum(q for p, q in lines[o["Id"]] if p["Id"] in sourced)
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    views = defaultdict(int)
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if e["eventName"] == "page_view" and pp.get("content_group") in CONTENT_GROUPS and pp.get("content_topic") in VALUES_TOPICS:
            views[(login.get(uid), phase(e["event_ts"]))] += 1
    return cfg, {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}, buy, views, problems


ids = lambda contacts, p: sorted(c for c in contacts if c.startswith(f"00380000P{p[1:]}U"))


def test_contracts(raw):
    assert {k: v for k, v in raw[4].items() if v} == {}


def test_values_led_switchers_change_what_they_buy_not_how_much(raw):
    cfg, contacts, buy, views, _ = raw
    w0, w1 = cfg.months("window")[0][0].isoformat(), cfg.months("window")[-1][1].isoformat()
    for c in ids(contacts, "P04"):
        b, w = buy[(c, "baseline")], buy[(c, "window")]
        assert b["claim_units"] == 0 and w["claim_units"] >= 4, c
        assert w["spend"] >= b["spend"], c
        assert w["promo"] == 0, c
        assert views[(c, "baseline")] == 0 and views[(c, "window")] >= 2, c
        assert set(contacts[c]["Declared_Preferences__c"].split(";")) == {"sustainability", "natural_ingredients"}, c
        assert w0 <= contacts[c]["Preferences_Updated_Date__c"][:10] <= w1, c
    assert views[(f"00380000P04U{P04.users.boundary_user:03d}", "window")] == 2


def test_claim_curious_browsers_read_but_do_not_switch(raw):
    _, contacts, buy, views, _ = raw
    for c in ids(contacts, "P05"):
        assert views[(c, "window")] >= 2, c
        assert buy[(c, "window")]["claim_units"] == 0, c
        assert buy[(c, "window")]["orders"] >= 2, c
        assert contacts[c]["Declared_Preferences__c"] == "", c


def test_juggler_shows_both_readings():
    """P03: treats move to small packs (HS01) while chocolate moves to responsibly sourced Classic (HS04)."""
    cfg, _, _, written, problems = build(["P03"], quiet=True)
    assert {k: v for k, v in problems.items() if v} == {}
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    sourced = {c["product_id"] for c in read("product_claim") if c["claim_type"] == "sourcing"}   # claims: Product_Claim extract
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append((products[li["Substituted_For__c"] or li["Product2Id"]], int(li["Quantity"])))
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    agg = defaultdict(lambda: defaultdict(int))
    for o in sales_orders(read("salesforce_order")):
        k = (o["BillToContactId"], phase(o["OrderedDate"]))
        for p, q in lines[o["Id"]]:
            if p["Indulgence_Tier__c"] == "indulgent":
                agg[k]["small" if p["Pack_Size__c"] in ("mini", "single") else "large"] += q
            agg[k]["claim"] += q if p["Id"] in sourced else 0
    for c in (r["Id"] for r in [c for c in read("contact") if c["IsDeleted"] == "false"]):
        b, w = agg[(c, "baseline")], agg[(c, "window")]
        assert b["small"] == 0 and w["small"] > w["large"], c
        assert b["claim"] == 0 and w["claim"] >= 3, c
