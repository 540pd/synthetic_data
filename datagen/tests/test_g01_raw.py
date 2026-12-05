"""Gap G01 (out of stock and substitutions): P19 orders the family pack throughout; a six-week stock-out in the window
ships substitutes or refunds the line. The raw files must show the trap (shipped family packs fall) and keep what was
ordered (Substituted_For__c), so curated signals can measure the customer's choice."""
import csv
from collections import defaultdict
from datetime import date

import pytest

from datagen.build import build
from datagen.realism import sales_orders


@pytest.fixture(scope="module")
def raw():
    cfg, _, users, written, problems = build(["P19"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    products = {p["Id"]: p for p in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(li)
    all_orders = read("salesforce_order")
    return cfg, users, products, lines, all_orders, problems


def test_contracts(raw):
    assert {k: v for k, v in raw[5].items() if v} == {}


def test_shipped_family_packs_fall_but_ordered_do_not(raw):
    cfg, _, products, lines, orders, _ = raw
    fam = lambda pid: products[pid]["StockKeepingUnit"] == "OREO-ORG-FAM-18P12OZ"
    shipped, ordered = defaultdict(int), defaultdict(int)
    for o in sales_orders(orders):
        ph = cfg.phase_of(date.fromisoformat(o["OrderedDate"][:10]))
        shipped[ph] += any(fam(li["Product2Id"]) for li in lines[o["Id"]])
        ordered[ph] += any(fam(li["Substituted_For__c"] or li["Product2Id"]) for li in lines[o["Id"]])
    assert ordered["window"] == sum(1 for o in sales_orders(orders) if cfg.phase_of(date.fromisoformat(o["OrderedDate"][:10])) == "window")
    assert shipped["window"] <= 0.75 * ordered["window"], (shipped, ordered)      # the trap: shipped products alone show a decline
    assert shipped["baseline"] == ordered["baseline"]                             # no stock-out in the baseline


def test_substitutes_are_charged_as_ordered_and_link_back(raw):
    cfg, _, products, lines, orders, _ = raw
    subs = [li for o in orders for li in lines[o["Id"]] if li["Substituted_For__c"]]
    assert subs
    for li in subs:
        assert products[li["Substituted_For__c"]]["StockKeepingUnit"] == "OREO-ORG-FAM-18P12OZ"
        assert products[li["Product2Id"]]["StockKeepingUnit"] == "OREO-ORG-REG-13P29OZ"
        assert float(li["Quantity"]) % 2 == 0                                    # two sharing packs for each family pack
        assert date(2026, 8, 10) <= date.fromisoformat(li["CreatedDate"][:10]) <= date(2026, 9, 21)


def test_unsubstituted_lines_are_refunded_as_out_of_stock(raw):
    _, _, _, _, orders, _ = raw
    oos = [o for o in orders if o["Return_Reason__c"] == "out_of_stock"]
    assert oos and all(o["Type"] == "Credit Order" and float(o["TotalAmount"]) < 0 for o in oos)
