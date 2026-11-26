"""Consumer care (Pega): cases follow each customer's own behaviour and segment.

  * every credit raised by customer care has its case (same order, a matching reason), before the refund
  * P15 (HS05): a taste complaint about the favourite in the last baseline month, before it fades
  * P09 (HS02): a complaint that the family pack is too big, in the window
  * P13 (HS09): two or more comparison / ingredient questions in the window
  * P20 (control): two or more delivery failures in the window, each with its refund
  * consumers who are not in the CRM raise cases too; they cannot be tied to a customer
  * consumers present themselves as real callers do: no email on many calls, sometimes another email or capitals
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
    cfg, _, users, written, problems = build(["P04", "P09", "P13", "P14", "P15", "P16", "P20"], quiet=True)
    read = lambda ds: list(csv.DictReader(written[ds][0].open(encoding="utf-8")))
    contacts = {c["Id"]: c for c in [c for c in read("contact") if c["IsDeleted"] == "false"]}
    digits = lambda s: "".join(ch for ch in s or "" if ch.isdigit())[-10:]
    by_email = {c["Email"].strip().lower(): c["Id"] for c in contacts.values() if c["Email"]}
    by_phone = {digits(c[k]): c["Id"] for c in contacts.values() for k in ("Phone", "MobilePhone") if digits(c[k])}
    by_name = {(c["FirstName"], c["LastName"]): c["Id"] for c in contacts.values()}
    cases = defaultdict(list)
    unknown = []
    seen = set()
    for r in read("pega_service_request"):
        if r["service_request_id"] in seen:
            continue                                        # the export's duplicate copy (quarantined downstream)
        seen.add(r["service_request_id"])
        if r["service_request_id"].startswith("SR-99"):
            unknown.append(r)
            continue
        # as an agent would look the consumer up: email, then phone, then name
        cid = (by_email.get(r["consumer_email"].strip().lower()) or by_phone.get(digits(r["consumer_phone"]))
               or by_name.get((r["consumer_first_name"], r["consumer_last_name"])))
        assert cid, r["service_request_id"]
        cases[cid].append(r)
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


def test_consumers_present_themselves_like_real_callers(raw):
    cfg, contacts, cases, _, _, _, _ = raw
    crm = {c["Email"].lower() for c in contacts.values()}
    mine = [x for xs in cases.values() for x in xs]
    calls = [x for x in mine if x["contact_origin_l1_desc"] == "Phone"]
    assert calls and [x for x in calls if not x["consumer_email"]]                                  # calls without an email
    assert [x for x in mine if x["consumer_email"] and x["consumer_email"].lower() not in crm]       # another email
    assert [x for x in mine if x["consumer_email"] and x["consumer_email"] != x["consumer_email"].lower()]   # typed with capitals
    assert all(x["consumer_email"] or x["consumer_phone"] for x in mine)                            # always some way back


def _at(s):
    return datetime.fromisoformat(s) if s else None


def test_case_lifecycle_follows_pega_statuses(raw):
    cfg, _, cases, unknown, _, _, _ = raw
    L = cfg.care["lifecycle"]
    allr = [x for xs in cases.values() for x in xs] + unknown
    for x in allr:
        opened, closed, st = _at(x["service_request_created_on"]), _at(x["service_request_resolved_on"]), x["service_request_status"]
        assert st.startswith("Resolved") == bool(closed) == bool(x["resolution_type"]), x["service_request_id"]
        if x["reason_code"] in ("Taste Changed", "Colour Change / White Layer") and closed:     # investigated with the lot
            assert (closed - opened).days >= L["investigation_days"][0], x["service_request_id"]
        if st == "Resolved-Withdrawn":
            assert x["resolution_type"] == "No Action" and (closed - opened).days == L["withdrawn_after_days"], x["service_request_id"]
            assert x["reason_code_level_0"] == "Enquiry" or x["reason_code_category"] == "Packaging"
        if x["resolution_type"] == "Refund":
            assert st != "Resolved-Withdrawn"
    assert {x["service_request_status"] for x in allr} >= {"Resolved-Completed", "Resolved-Withdrawn", "Open"}
    assert "Replacement" in {x["resolution_type"] for x in allr}


def test_follow_ups_chase_an_open_complaint_of_the_same_consumer(raw):
    _, _, cases, _, _, _, _ = raw
    n = 0
    for cid, xs in cases.items():
        by = {x["service_request_id"]: x for x in xs}
        for x in xs:
            if not x["parent_service_request_id"]:
                continue
            n += 1
            parent = by[x["parent_service_request_id"]]                    # same customer
            assert x["reason_code"] == "Case Follow-up" and parent["reason_code_level_0"] == "Complaint"
            assert parent["service_request_created_on"] < x["service_request_created_on"]
            assert x["product_sku"] == parent["product_sku"] and x["order_reference"] == parent["order_reference"]
            assert not parent["service_request_resolved_on"] or x["service_request_created_on"] < parent["service_request_resolved_on"]
    assert n


def test_values_led_switchers_ask_about_sourcing(raw):
    cfg, contacts, cases, _, _, _, _ = raw
    for c in ids(contacts, "P04"):
        assert [x for x in cases[c] if x["reason_code_category"] == "Sustainability" and phase(cfg, x["service_request_created_on"]) == "window"], c


def test_life_stage_shifters_ask_whether_products_suit_a_child(raw):
    cfg, contacts, cases, _, _, _, _ = raw
    for c in ids(contacts, "P14"):
        assert [x for x in cases[c] if x["reason_code_category"] == "Suitability" and phase(cfg, x["service_request_created_on"]) == "window"], c


def test_settled_loyalists_praise_their_favourite(raw):
    cfg, contacts, cases, _, _, _, _ = raw
    for c in ids(contacts, "P16"):
        assert [x for x in cases[c] if x["reason_code_level_0"] == "Compliment" and phase(cfg, x["service_request_created_on"]) == "baseline"], c


def test_verbatims_read_like_consumers_wrote_them(raw):
    _, _, cases, unknown, _, _, _ = raw
    words = [x["verbatim"] for xs in cases.values() for x in xs] + [x["verbatim"] for x in unknown]
    assert not [w for w in words if "{" in w or "}" in w or ", The " in w]
    assert len(set(words)) >= 0.8 * len(words)                                 # little repetition


def test_reopened_cases_keep_their_first_resolve_and_last_reopen(raw):
    """Pega reopens the same case when a refund or replacement never arrives: the count and dates are on the case (one full load)."""
    cfg, contacts, cases, unknown, *_ = raw
    every = [r for rs in cases.values() for r in rs] + unknown
    reopened = [r for r in every if r["service_request_reopen_count"] != "0"]
    assert reopened and all(r["service_request_reopen_count"].isdigit() for r in every)
    for r in reopened:
        assert r["reason_code_level_0"] == "Complaint" and r["resolution_type"] in ("Refund", "Replacement", "")
        assert r["service_request_created_on"] <= r["service_request_first_resolved_on"] < r["service_request_last_reopened_on"]
        if r["service_request_resolved_on"]:                  # resolved again after the reopen
            assert r["service_request_status"] == "Resolved-Completed" and r["service_request_resolved_on"] > r["service_request_last_reopened_on"]
        else:                                                  # reopened and still open on the extract date
            assert r["service_request_status"] == "Open"
    for r in every:
        if r["service_request_reopen_count"] == "0":
            assert not r["service_request_first_resolved_on"] and not r["service_request_last_reopened_on"]


def test_service_hit_shoppers_see_a_refund_fail(raw):
    """P20: the refund for a missing item never arrives; the consumer comes back and the case is reopened in the window."""
    cfg, contacts, cases, *_ = raw
    for cid in ids(contacts, "P20"):
        back = [r for r in cases[cid] if r["reason_code"] == "Item Missing" and r["service_request_reopen_count"] != "0"]
        assert back and all(phase(cfg, r["service_request_created_on"]) == "window" for r in back), cid
