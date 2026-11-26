"""HS08 profiles (P06 Restarter, P07 Drifting Away, P08 Seasonal Pauser) - raw layer acceptance tests (gate 2), from raw files."""
import csv
import json
from collections import defaultdict
from datetime import date

import pytest

from datagen.build import build
from datagen.realism import sales_orders


@pytest.fixture(scope="module")
def raw():
    cfg, _, _, written, problems = build(["P06", "P07", "P08"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    months = [m0 for ph in ("baseline", "window") for m0, _ in cfg.months(ph)]
    month_ix = lambda s: next((i for i, m in enumerate(months) if (m.year, m.month) == (int(s[:4]), int(s[5:7]))), None)
    orders = defaultdict(list)
    for o in read("salesforce_order"):                 # placed orders: the designed rhythm (a cancelled re-entry still came back)
        if o["IsReductionOrder"] == "true":
            continue
        orders[o["BillToContactId"]].append((month_ix(o["OrderedDate"]), float(o["TotalAmount"]), bool(o["Promotion_Code__c"])))
    login = {u["Id"]: u["contactid"] for u in json.loads(written["salesforce_user"][0].read_text()) if u.get("contactid")}
    levels = defaultdict(lambda: defaultdict(int))
    for line in written["clickstream_events"][0].read_text().splitlines():
        e = json.loads(line)
        pp = {x["key"]: x["value"] for x in e["pageProperties"]}
        uid = next((x["value"] for x in e["userProperties"] if x["key"] == "userid"), None)
        if e["eventName"] == "page_view" and "content_level" in pp:
            levels[(login.get(uid), cfg.phase_of(date.fromisoformat(e["event_ts"][:10])))][pp["content_level"]] += 1
    return {c["Id"] for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}, orders, levels, problems


def by_month(orders):
    seq = [0] * 6
    for ix, _, _ in orders:
        if ix is not None:
            seq[ix] += 1
    return seq


ids = lambda contacts, p: sorted(c for c in contacts if c.startswith(f"00380000P{p[1:]}U"))


def test_contracts(raw):
    assert {k: v for k, v in raw[3].items() if v} == {}


def test_restarters_lapse_and_come_back_through_the_basics(raw):
    contacts, orders, levels, _ = raw
    for c in ids(contacts, "P06"):
        assert by_month(orders[c])[:4] == [1, 1, 0, 0] and all(by_month(orders[c])[4:]), c    # active, 2-month gap, return
        base = [v for ix, v, _ in orders[c] if ix is not None and ix < 3]
        back = [v for ix, v, _ in orders[c] if ix is not None and ix >= 3]
        assert sum(back) / len(back) < sum(base) / len(base), c                              # simpler, cheaper re-entry
        assert not any(p for ix, _, p in orders[c] if ix is not None and ix >= 3), c         # no discount on the return
        assert levels[(c, "baseline")]["beginner"] == 0 and levels[(c, "window")]["beginner"] >= 2, c
        assert set(levels[(c, "window")]) == {"beginner"}, c


def test_drifters_do_not_come_back(raw):
    contacts, orders, levels, _ = raw
    for c in ids(contacts, "P07"):
        seq = by_month(orders[c])
        assert sum(seq[:3]) >= 2 and sum(seq[3:]) == 0, c                                    # nothing in the window
        assert not levels[(c, "window")], c


def test_seasonal_pausers_repeat_the_same_bottle(raw):
    contacts, orders, levels, _ = raw
    for c in ids(contacts, "P08"):
        assert by_month(orders[c]) == [1, 0, 0, 1, 0, 0], c
        assert len({v for _, v, _ in orders[c]}) == 1, c                                     # same basket value
        assert not levels[(c, "window")], c
