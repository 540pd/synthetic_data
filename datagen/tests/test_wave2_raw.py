"""Wave 2 profiles (P13 HS09, P14 HS10, P15 HS05) - raw layer acceptance tests (gate 2), from raw files."""
import csv
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen.build import build
from datagen.realism import sales_orders
from datagen.model import load_profiles

P13 = next(p for p in load_profiles() if p.profile_id == "P13")


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P13", "P14", "P15"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append((products[li["Substituted_For__c"] or li["Product2Id"]], int(li["Quantity"])))
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    baskets = defaultdict(list)                                      # (contact, phase) -> [(category, tier, pack, qty)]
    orders = defaultdict(int)
    for o in sales_orders(read("salesforce_order")):
        k = (o["BillToContactId"], phase(o["OrderedDate"]))
        orders[k] += 1
        baskets[k] += [(p["Family"], p["Indulgence_Tier__c"], p["Pack_Size__c"], q) for p, q in lines[o["Id"]]]
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    visits = defaultdict(list)
    for x in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(x)
        uid = next((v["value"] for v in e["userProperties"] if v["key"] == "userid"), None)
        ep = {v["key"]: v["value"] for v in e["eventProperties"]}
        pp = {v["key"]: v["value"] for v in e["pageProperties"]}
        visits[(login.get(uid), phase(e["event_ts"]))].append((e["visitId"], e["eventName"], ep, pp))
    return {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}, orders, baskets, visits, problems


ids = lambda contacts, p: sorted(c for c in contacts if c.startswith(f"00380000P{p[1:]}U"))


def mix(lines):
    tot = sum(q for *_, q in lines)
    d = defaultdict(float)
    for *k, q in lines:
        d[tuple(k)] += q / tot
    return d


def test_contracts(raw):
    assert {k: v for k, v in raw[4].items() if v} == {}


def test_undecided_comparers_cart_and_leave(raw):
    contacts, orders, _, visits, _ = raw
    for c in ids(contacts, "P13"):
        by_visit = defaultdict(list)
        for vid, name, ep, _ in visits[(c, "window")]:
            by_visit[vid].append((name, ep))
        abandoned = sum(n == "add_to_cart" for ev in by_visit.values() if not any(n == "purchase" for n, _ in ev) for n, _ in ev)
        compared = sum(len({ep.get("product_id") for n, ep in ev if n == "view_item"}) >= 2 for ev in by_visit.values())
        assert abandoned >= (3 if c.endswith(f"{P13.users.boundary_user:03d}") else 4), c
        assert compared >= 3, c
        assert orders[(c, "baseline")] >= 3 and orders[(c, "window")] <= 1, c


def test_life_stage_shifters_record_the_change_then_change_the_basket(raw):
    contacts, _, baskets, _, _ = raw
    for c in ids(contacts, "P14"):
        k = contacts[c]
        assert (k["Life_Stage__c"], k["Household_Type__c"], k["Household_Size__c"]) == ("new_parent", "family_young_children", "3"), c
        assert "2026-08-01" <= k["Life_Stage_Updated_Date__c"] <= "2026-08-31", c
        b, w = mix(baskets[(c, "baseline")]), mix(baskets[(c, "window")])
        assert sum(abs(b.get(x, 0) - w.get(x, 0)) for x in set(b) | set(w)) / 2 >= 0.7, c


def test_fading_favourites_buy_less_but_keep_reading(raw):
    contacts, orders, baskets, visits, _ = raw
    for c in ids(contacts, "P15"):
        base = baskets[(c, "baseline")]
        assert sum(q for cat, *_, q in base if cat == "Chocolate") >= 0.6 * sum(q for *_, q in base), c   # a clear favourite
        assert orders[(c, "baseline")] >= 8 and 2 <= orders[(c, "window")] <= 5, c
        treat = sum(n == "page_view" and pp.get("content_topic") in ("indulgence_treats", "gifting_ideas") for _, n, _, pp in visits[(c, "window")])
        assert treat >= 3, c
