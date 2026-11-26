"""HS03 profiles (P11 Routine Builder, P12 One-off Browser) - raw layer acceptance tests (gate 2), from raw files."""
import csv
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen import catalog
from datagen.build import build
from datagen.realism import sales_orders
from datagen.model import load_profiles

P11 = next(p for p in load_profiles() if p.profile_id == "P11")


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P11", "P12"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    contacts = {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}
    products = {p["Id"]: p for p in read("salesforce_product")}
    orders = defaultdict(list)
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(products[li["Substituted_For__c"] or li["Product2Id"]])
    phase = lambda s: cfg.phase_of(date.fromisoformat(s[:10]))
    for o in sales_orders(read("salesforce_order")):
        orders[(o["BillToContactId"], phase(o["OrderedDate"]))] += [(o["OrderedDate"], p) for p in lines[o["Id"]]]
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    browser_owner, visits = {}, defaultdict(list)                 # GA client id -> contact (from logged-in events)
    events = [json.loads(x) for x in written["clickstream_events"][0].read_text().splitlines()]
    for e in events:
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if uid:
            browser_owner[e["gaClientId"]] = login[uid]
    for e in events:
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        visits[e["gaClientId"]].append((e["event_ts"], phase(e["event_ts"]), bool(e["userId"]), pp.get("content_topic"),
                                        e["eventName"], next((x["value"] for x in e["eventProperties"] if x["key"] == "search_term"), None)))
    return cfg, contacts, orders, browser_owner, visits, problems


ids = lambda contacts, p: sorted(c for c in contacts if c.startswith(f"00380000P{p[1:]}U"))
CARE = {"skincare_routine", "sun_care"}


def test_contracts(raw):
    assert {k: v for k, v in raw[5].items() if v} == {}


def test_routine_builders_arrive_anonymously_then_learn_and_explore(raw):
    cfg, contacts, orders, owner, visits, _ = raw
    for c in ids(contacts, "P11"):
        browsers = [b for b, o in owner.items() if o == c]
        assert len(browsers) == 1, c
        ev = visits[browsers[0]]
        base = [v for v in ev if v[1] == "baseline"]
        assert base and not any(v[2] for v in base), c                                   # anonymous before registering
        assert max(v[0] for v in base) < contacts[c]["CreatedDate"] <= min(v[0] for v in ev if v[2]), c
        weeks = {date.fromisoformat(v[0][:10]).isocalendar()[:2] for v in ev if v[1] == "window" and v[3] in CARE and v[4] == "page_view"}
        want = 3 if c.endswith(f"{P11.users.boundary_user:03d}") else 4
        assert len(weeks) >= want, c
        assert any(v[5] for v in ev if v[1] == "window"), c                               # a question search
        skus = [p["StockKeepingUnit"] for _, p in sorted(orders[(c, "window")], key=lambda x: x[0])]
        assert len(set(skus)) == len(skus) and len({p["Sub_Brand__c"] for _, p in orders[(c, "window")]}) >= 2, c
        assert all(d > contacts[c]["CreatedDate"] for d, _ in orders[(c, "window")]), c


def test_one_off_browsers_read_once(raw):
    _, contacts, orders, owner, visits, _ = raw
    for c in ids(contacts, "P12"):
        ev = [v for b, o in owner.items() if o == c for v in visits[b]]
        weeks = {date.fromisoformat(v[0][:10]).isocalendar()[:2] for v in ev if v[3] in CARE and v[4] == "page_view"}
        assert len(weeks) == 1, c
        assert len(orders[(c, "window")]) <= 1, c
