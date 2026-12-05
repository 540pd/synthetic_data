"""P16 Settled Loyalist and P17 Promo-Driven Family Shopper - raw layer acceptance tests (gate 2), from the raw files only."""
import csv
import json
from collections import Counter, defaultdict
from datetime import date

import pytest

from datagen import catalog, us_calendar
from datagen.build import build
from datagen.realism import sales_orders
from datagen.realism import STATE_TZ, _utc

CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}
PROMO_EVENTS = ["memorial_day", "july_4", "labor_day", "halloween", "thanksgiving"]


@pytest.fixture(scope="module")
def raw():
    cfg, _, users, written, problems = build(["P16", "P17"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    contacts = {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}
    products = {p["Id"]: p for p in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(products[li["Substituted_For__c"] or li["Product2Id"]]["StockKeepingUnit"])
    orders = defaultdict(list)
    for o in sales_orders(read("salesforce_order")):
        orders[o["BillToContactId"]].append({**o, "skus": lines[o["Id"]]})
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    content = Counter()
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if e["eventName"] == "page_view" and pp.get("content_group") in CONTENT_GROUPS:
            content[login.get(uid)] += 1
    return cfg, contacts, orders, content, problems


def phase(cfg, o):
    return cfg.phase_of(date.fromisoformat(o["OrderedDate"][:10]))


def ids(contacts, profile):
    return sorted(c for c in contacts if c.startswith(f"00380000P{profile[1:]}U"))


def test_contracts(raw):
    assert {k: v for k, v in raw[4].items() if v} == {}


def test_settled_loyalists_keep_their_routine(raw):
    cfg, contacts, orders, content, _ = raw
    for c in ids(contacts, "P16"):
        by = {p: [o for o in orders[c] if phase(cfg, o) == p] for p in ("baseline", "window")}
        assert len(by["baseline"]) >= 5 and len(by["window"]) >= 5, c
        core = lambda os_: Counter(s for o in os_ for s in o["skus"] if s in ("CADB-RA-6PK-21OZ", "OREO-ORG-REG-13P29OZ", "CADB-FN-6PK-21OZ"))
        assert set(core(by["baseline"])) & set(core(by["window"])), f"{c}: no routine product bought in both periods"
        assert not any(o["Promotion_Code__c"] for o in orders[c]), c
        assert content[c] == 0, c


def test_promo_shoppers_buy_when_family20_runs(raw):
    cfg, contacts, orders, content, _ = raw
    channels = Counter()
    for c in ids(contacts, "P17"):
        tz = STATE_TZ[contacts[c]["MailingState"]]
        promo_days = set(us_calendar.event_days(PROMO_EVENTS, cfg.months("baseline")[0][0], cfg.data_through))
        os_ = orders[c]
        inside = [o for o in os_ if us_calendar.local_date(_utc(o["OrderedDate"]), tz) in promo_days]
        assert len(inside) / len(os_) >= 0.6, f"{c}: only {len(inside)}/{len(os_)} orders in promo windows"
        assert all(o["Promotion_Code__c"] == "FAMILY20" for o in inside), c
        assert all(not o["Promotion_Code__c"] for o in os_ if o not in inside), c
        assert any(any(catalog.SKUS[s]["pack_size"] == "family" for s in o["skus"]) for o in os_), c
        assert content[c] == 0, c
        channels.update(o["Sales_Channel__c"] for o in os_)
    assert channels["customer_care"] > 0, "no phone orders at all"
