"""Consumer care (Pega): cases follow each customer's own behaviour and segment.

  * every credit raised by customer care has its case (same order, a matching reason), before the refund
  * P15 (HS05): a taste complaint about the favourite in the last baseline month, before it fades
  * P09 (HS02): a complaint that the family pack is too big, in the window
  * P13 (HS09): two or more comparison / ingredient questions in the window
  * P20 (control): two or more delivery failures in the window, each with its refund
  * consumers who are not in the CRM raise cases too; they cannot be tied to a customer
"""
import csv
from collections import Counter, defaultdict
from datetime import date, datetime

import pytest

from datagen.build import build

REASON = {"damaged_in_transit": "Damaged in Transit", "missing_item": "Item Missing", "wrong_item": "Wrong Item Received",
          "melted": "Melted on Arrival", "quality_issue": "Stale / Not Fresh"}


@pytest.fixture(scope="module")
def raw():
    cfg, _, users, written, problems = build(["P09", "P13", "P15", "P20"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    contacts = {c["Id"]: c for c in read("contact")}
    by_email = {c["Email"].lower(): c["Id"] for c in contacts.values()}
    cases = defaultdict(list)
    unknown = []
    for r in read("pega_service_request"):
        (cases[by_email[r["consumer_email"].lower()]] if r["consumer_email"].lower() in by_email else unknown).append(r)
    orders = read("salesforce_order")
    products = {p["StockKeepingUnit"]: p for p in read("salesforce_product")}
    return cfg, contacts, cases, unknown, orders, products, problems


def ids(contacts, prof):
    return [c for c in contacts if c[8:11] == prof]


def phase(cfg, s):
    return cfg.phase_of(date.fromisoformat(s[:10]))


def test_contracts(raw):
    assert {k: v for k, v in raw[6].items() if v} == {}


def test_every_customer_care_credit_has_its_case_first(raw):
    cfg, contacts, cases, _, orders, _, _ = raw
    number = {o["Id"]: o["OrderNumber"] for o in orders}
    credits = [o for o in orders if o["Type"] == "Credit Order" and o["Sales_Channel__c"] == "customer_care" and o["Return_Reason__c"] != "out_of_stock"]
    assert credits
    for o in credits:
        mine = [c for c in cases[o["BillToContactId"]] if c["order_reference"] == number[o["OriginalOrderId"]] and c["reason_code"] == REASON[o["Return_Reason__c"]]]
        assert mine, o["Id"]
        assert min(c["service_request_created_on"] for c in mine) <= o["OrderedDate"].replace("T", " ").rstrip("Z"), o["Id"]


def test_fading_favourites_complain_about_the_favourite_before_it_fades(raw):
    cfg, contacts, cases, _, _, products, _ = raw
    last_base = cfg.months("baseline")[-1]
    for c in ids(contacts, "P15"):
        taste = [x for x in cases[c] if x["reason_code"] == "Taste Changed"]
        assert taste, c
        assert all(last_base[0] <= date.fromisoformat(x["service_request_created_on"][:10]) <= last_base[1] for x in taste), c
        assert all(products[x["product_sku"]]["Family"] == "Chocolate" for x in taste), c        # the favourite


def test_ritual_adapters_say_the_family_pack_is_too_big(raw):
    cfg, contacts, cases, _, _, products, _ = raw
    for c in ids(contacts, "P09"):
        big = [x for x in cases[c] if x["reason_code"] == "Pack Size Too Large"]
        assert big and all(phase(cfg, x["service_request_created_on"]) == "window" for x in big), c
        assert all(products[x["product_sku"]]["Pack_Size__c"] == "family" for x in big), c


def test_comparers_ask_care_to_compare(raw):
    cfg, contacts, cases, _, _, _, _ = raw
    for c in ids(contacts, "P13"):
        qs = [x for x in cases[c] if x["reason_code_category"] == "Product Information" and phase(cfg, x["service_request_created_on"]) == "window"]
        assert len(qs) >= 2, c


def test_service_hit_shoppers_have_repeated_delivery_failures_with_refunds(raw):
    cfg, contacts, cases, _, orders, _, _ = raw
    number = {o["Id"]: o["OrderNumber"] for o in orders}
    for c in ids(contacts, "P20"):
        fails = [x for x in cases[c] if x["reason_code_category"] == "Delivery" and phase(cfg, x["service_request_created_on"]) == "window"]
        assert len(fails) >= 2, c
        refunded = {number[o["OriginalOrderId"]] for o in orders if o["BillToContactId"] == c and o["Type"] == "Credit Order"}
        assert all(x["order_reference"] in refunded for x in fails), c
        assert not [x for x in cases[c] if x["reason_code"] == "Taste Changed"], c                # no product disappointment


def test_consumers_not_in_the_crm_raise_cases_too(raw):
    cfg, _, _, unknown, _, _, _ = raw
    assert len(unknown) == cfg.care["unknown_cases"]
    assert all(not x["order_reference"] and x["shop_point_description"] in ("Supermarket", "Convenience Store", "Pharmacy") for x in unknown)
