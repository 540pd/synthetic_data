"""CRM realism on the Contact: bounced emails, extra phones, second addresses and merged duplicates reach the model.

Reads the reference build (data/), as test_column_roles does.
  * a bounced email is a contact point marked bounced, and golden does not count it as a usable channel
  * home and work phones become contact points and identifiers of the same customer
  * a second address is a second postal contact point
  * a merged duplicate (IsDeleted, MasterRecordId) resolves to its survivor's customer; golden uses the survivor's records only
"""
import csv

from datagen.catalog import REPO

rd = lambda p: list(csv.DictReader((REPO / p).open(encoding="utf-8")))
H = "data/harmonized/consumer/user_management/salesforce/user_directory/contact.csv"     # the full build (raw tests rebuild subsets in data/sample)


def test_some_contacts_carry_bounces_extra_phones_and_second_addresses():
    c = rd(H)
    live = [x for x in c if x["is_deleted"] == "false"]
    share = lambda col: sum(bool(x[col]) for x in live) / len(live)
    assert 0.01 <= share("email_bounced_reason") <= 0.08
    assert 0.05 <= share("home_phone") <= 0.20 and 0.01 <= share("other_phone") <= 0.12 and 0.01 <= share("other_street") <= 0.12
    assert all(bool(x["email_bounced_reason"]) == bool(x["email_bounced_date"]) for x in c)


def test_bounced_email_is_not_a_usable_channel():
    bounced = {x["email"] for x in rd(H) if x["email_bounced_reason"]}
    points = [p for p in rd("data/curated/customer/contact_point.csv") if p["channel"] == "email" and p["email_address"] in bounced]
    assert points and all(p["is_bounced"] == "true" and p["bounced_at"] and p["bounce_reason"] for p in points)
    c360 = {r["customer_id"]: r for r in rd("data/golden/customer_360.csv")}
    for p in points:
        assert c360[p["customer_id"]]["can_email"] == "false" and c360[p["customer_id"]]["email_is_bounced"] == "true"
    for a in rd("data/golden/customer_audience.csv"):
        if a["customer_id"] in {p["customer_id"] for p in points}:
            assert "email" not in a["eligible_channels"].split("; ")


def test_extra_phones_identify_the_same_customer():
    imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
    extra = [(x["contact_id"], x[k]) for x in rd(H) for k in ("home_phone", "other_phone") if x[k]]       # E.164 in harmonized
    assert extra
    for cid, ph in extra:
        assert imap[("phone", ph)] == imap[("salesforce.contact_id", cid)], (cid, ph)


def test_merged_duplicates_resolve_to_their_survivor():
    imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
    merged = [x for x in rd(H) if x["master_record_id"]]
    assert merged and all(x["is_deleted"] == "true" for x in merged)
    c360 = {r["customer_id"]: r for r in rd("data/golden/customer_360.csv")}
    survivors = {x["contact_id"]: x for x in rd(H)}
    for x in merged:
        cust = imap[("salesforce.contact_id", x["contact_id"])]
        assert cust == imap[("salesforce.contact_id", x["master_record_id"])]
        assert imap[("email", x["email"])] == cust                             # the old email still finds the customer
        assert c360[cust]["primary_email"] in ("", survivors[x["master_record_id"]]["email"])   # never the merged-away email
    anchors = {r["anchor_value"] for r in rd("data/curated/customer/customer_registry.csv")}
    assert not anchors & {x["contact_id"] for x in merged}                     # a merged duplicate never anchors a customer of its own
