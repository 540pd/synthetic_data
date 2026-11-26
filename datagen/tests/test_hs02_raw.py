"""HS02 profiles (P09 Ritual Adapter, P10 Promo Pack Switcher) - raw layer acceptance tests (gate 2), from raw files."""
import csv
import json
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from datagen import catalog
from datagen.build import build
from datagen.realism import sales_orders


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P09", "P10"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(products[li["Substituted_For__c"] or li["Product2Id"]])
    contacts = {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}
    tz = {p[1]: p[5] for p in catalog.PLACES["US"]}          # state -> time zone
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    buy = defaultdict(lambda: defaultdict(int))
    for o in sales_orders(read("salesforce_order")):
        k = (o["BillToContactId"], phase(o["OrderedDate"]))
        packs = {p["Pack_Size__c"] for p in lines[o["Id"]]}
        buy[k]["orders"] += 1
        buy[k]["family"] += "family" in packs
        buy[k]["small"] += bool(packs & {"mini", "single"})
        buy[k]["promo"] += bool(o["Promotion_Code__c"])
        local = datetime.fromisoformat(o["OrderedDate"].replace("Z", "+00:00")).astimezone(ZoneInfo(tz[contacts[o["BillToContactId"]]["MailingState"]]))
        buy[k][f"weekday_{local.weekday()}"] += 1
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    occ = defaultdict(int)
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if e["eventName"] == "page_view" and pp.get("content_topic") == "occasion_ideas":
            occ[(login.get(uid), phase(e["event_ts"]))] += 1
    return contacts, buy, occ, problems


ids = lambda contacts, p: sorted(c for c in contacts if c.startswith(f"00380000P{p[1:]}U"))


def test_contracts(raw):
    assert {k: v for k, v in raw[3].items() if v} == {}


def test_ritual_adapters_keep_the_ritual_in_a_new_format(raw):
    contacts, buy, occ, _ = raw
    for c in ids(contacts, "P09"):
        b, w = buy[(c, "baseline")], buy[(c, "window")]
        assert b["family"] >= 3 and w["family"] <= 1, c
        assert b["small"] == 0 and w["small"] >= 3, c
        assert w["orders"] >= b["orders"], c                                     # the category stays
        assert b["promo"] == w["promo"] == 0, c
        assert sum(v for k, v in b.items() if k.startswith("weekday_")) == b["weekday_3"] + b["weekday_4"], c   # Thu / Fri
        assert occ[(c, "window")] > occ[(c, "baseline")] and occ[(c, "window")] >= 2, c


def test_promo_switchers_follow_the_promotion_calendar(raw):
    contacts, buy, occ, _ = raw
    for c in ids(contacts, "P10"):
        b, w = buy[(c, "baseline")], buy[(c, "window")]
        assert b["family"] >= 2 and w["family"] == 0 and w["small"] >= 1, c
        assert w["promo"] == w["orders"] >= 3, c
        assert occ[(c, "window")] == 0, c
