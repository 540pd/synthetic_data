"""Write generated users as raw source extracts, exactly as each source delivers them (column order and encodings come
from the raw contracts), plus the seed files (people, manifest). One full extract per source, dated config.extract_date."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from faker import Faker

from . import catalog, social, trends, us_calendar
from .model import Config
from .simulate import User

REPO = catalog.REPO
RAW = REPO / "data_model/data_schema/raw"
SAMPLE = REPO / "data/raw"
SEED = REPO / "data/seed"
SOURCES = {  # dataset -> (raw folder, file name builder)
    "contact": ("consumer/user_management/salesforce/user_directory", lambda d: f"contact_{d:%y%m%d}_1.csv"),
    "salesforce_user": ("consumer/user_management/salesforce/user_directory", lambda d: f"salesforce_user_{d:%y%m%d}_1.json"),
    "salesforce_product": ("commercial/commerce/product/product_catalog", lambda d: f"salesforce_product_{d:%Y%m%d}_1.csv"),
    "product_claim": ("commercial/commerce/product/product_claim", lambda d: f"product_claim_{d:%Y%m%d}_1.csv"),
    "salesforce_order": ("commercial/commerce/salesforce/order_management", lambda d: f"salesforce_order_{d:%Y%m%d}_1.csv"),
    "salesforce_order_item": ("commercial/commerce/salesforce/order_management", lambda d: f"salesforce_order_item_{d:%Y%m%d}_1.csv"),
    "clickstream_events": ("consumer/digital_engagement/web_analytics/web_behavior", lambda d: f"clickstream_events_{d:%Y%m%d}_1.ndjson"),
    "pega_service_request": ("consumer/consumer_care/pega/service_operations", lambda d: f"pega_data_{d:%y%m%d}_1.csv"),
    "google_trends": ("intelligence/market_intelligence/google_trends/search_trends", lambda d: f"google_trends_{d:%Y%m%d}_1.csv"),
    "social_interactions": ("intelligence/social_intelligence/sprinklr/social_listening", lambda d: f"social_interactions_{d:%Y%m%d}_1.csv"),
}
iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else ""
sfdt = lambda dt: dt.strftime("%Y-%m-%d %H:%M:%S.000000 UTC") if dt else None
money = lambda x: f"{x:.2f}"


# raw contract folder where it differs from the raw data folder (product files land in product/, contracts stay put)
CONTRACT_FOLDER = {"salesforce_product": "commercial/commerce/salesforce/product_catalog",
                   "product_claim": "commercial/commerce/salesforce/product_catalog"}


def contract_path(dataset: str) -> Path:
    folder = CONTRACT_FOLDER.get(dataset) or SOURCES[dataset][0]
    return RAW / folder / f"{dataset}.schema.json"


def columns(dataset: str) -> list[str]:
    return json.loads(contract_path(dataset).read_text(encoding="utf-8"))["x-column-order"]


def out_path(cfg: Config, dataset: str) -> Path:
    folder, name = SOURCES[dataset]
    return SAMPLE / folder / name(cfg.extract_date)


def _csv(path: Path, cols: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows([[r.get(c, "") for c in cols] for r in rows])


def _rel_month_day(cfg: Config, rel: str, rng) -> datetime:
    d0, d1 = cfg.month(rel)
    d = d0 + timedelta(days=int(rng.integers(0, (d1 - d0).days + 1)))
    return datetime(d.year, d.month, d.day, int(rng.integers(8, 21)), int(rng.integers(0, 60)), 0)


# ---------------------------------------------------------------- web orders get their transaction ids and times from the session
def finalize_orders(cfg: Config, users: list[User]):
    """Number orders per profile and align web orders with their purchase events."""
    for prof_no in sorted({u.profile.number for u in users}):
        n = 0
        for o in sorted((o for u in users if u.profile.number == prof_no for o in u.orders), key=lambda o: o.at):
            n += 1
            o.seq = n
            o.ref = f"WEBORD-{prof_no:02d}{n:05d}" if o.channel == "web" else (f"APPORD-{prof_no:02d}{n:05d}" if o.channel == "app" else "")
        for k, r in enumerate(sorted((r for u in users if u.profile.number == prof_no for r in u.returns), key=lambda r: r.at), 1):
            r.seq = 900000 + k                              # reduction orders: own number range per profile


# ---------------------------------------------------------------- Salesforce Contact
def contacts(cfg: Config, users: list[User]) -> list[dict]:
    rows = []
    for u in (u for u in users if u.profile.identity.known):
        p, prof = u.person, u.profile
        rng = np.random.default_rng([prof.number, u.no, 7])
        dp = prof.profile_attributes.declared_preferences
        pref_at = _rel_month_day(cfg, dp.updated, rng) if dp else None
        if pref_at is None and prof.profile_attributes.preferred_category:      # categories set at sign-up: the date is still delivered
            pref_at = p["created"] + timedelta(days=int(np.random.default_rng([prof.number, u.no, 9]).integers(1, 21)))
        ls = prof.profile_attributes.life_stage_change         # the Contact is a snapshot: it shows the values after a transition
        hh_type, hh_size, stage = ls.household if ls else (p["household_type"], p["household_size"], p["life_stage"])
        stage_at = _rel_month_day(cfg, ls.updated, rng) if ls else p["created"]
        opt_at = p["created"] + timedelta(days=int(rng.integers(0, 30)))
        loy = prof.identity.loyalty
        loy_at = datetime.combine(p["loyalty_enrolled"], datetime.min.time()) + timedelta(hours=10) if loy else None
        last_order = max((o.at for o in u.orders), default=None)
        last_mod = max(x for x in (p["created"], pref_at, opt_at, loy_at, stage_at) if x) + timedelta(minutes=int(rng.integers(5, 600)))
        rng_x = np.random.default_rng([prof.number, u.no, 8])                 # own stream: new fields do not shift existing values
        signup = p["created"] + timedelta(minutes=int(np.random.default_rng([prof.number, u.no, 10]).integers(1, 5)))
        household_at = stage_at if ls else signup                            # captured at sign-up, re-captured at a life transition
        if prof.profile_attributes.household_updated and not ls:             # re-captured without a transition (own stream)
            household_at = _rel_month_day(cfg, prof.profile_attributes.household_updated, np.random.default_rng([prof.number, u.no, 11]))
            last_mod = max(last_mod, household_at + timedelta(minutes=30))
        points = _loyalty_points(rng_x, p["loyalty_tier"], loy.status if loy else None) if loy else ""
        lang = _preferred_language(rng_x, p["country_code"])
        rows.append({
            "Id": p["contact_id"], "AccountId": cfg.bucket_account, "OwnerId": cfg.internal_users["integration"],
            "IndividualId": p["individual_id"], "Name": p["full_name"], "Salutation": p["salutation"], "FirstName": p["first_name"],
            "MiddleName": p["middle_name"], "LastName": p["last_name"], "Suffix": p["suffix"], "Gender": p["gender"],
            "Birthdate": p["birth_date"].isoformat(), "LeadSource": p["lead_source"], "Email": p["email"], "Phone": p["phone"],
            "MobilePhone": p["mobile_phone"], "HasOptedOutOfEmail": "false" if prof.identity.marketing_opt_in else "true",
            "DoNotCall": "false", "MailingStreet": p["street"], "MailingCity": p["city"], "MailingState": p["state"],
            "MailingPostalCode": p["postal_code"], "MailingCountry": p["country"], "MailingLatitude": p["latitude"],
            "MailingLongitude": p["longitude"], "MailingGeocodeAccuracy": "Address", "IsDeleted": "false",
            "CreatedDate": iso(p["created"]), "CreatedById": cfg.internal_users["integration"], "LastModifiedDate": iso(last_mod),
            "LastModifiedById": cfg.internal_users["integration"], "SystemModstamp": iso(last_mod),
            "LastActivityDate": last_order.date().isoformat() if last_order else "",
            "MailingStateCode": p["state"], "MailingCountryCode": p["country_code"],
            "Declared_Preferences__c": ";".join(dp.values) if dp else "", "Preferences_Updated_Date__c": iso(pref_at),
            "Preferred_Category__c": ";".join(prof.profile_attributes.preferred_category),
            "Household_Type__c": hh_type, "Household_Size__c": str(hh_size), "Household_Updated_Date__c": iso(household_at), "Life_Stage__c": stage,
            "Life_Stage_Updated_Date__c": stage_at.date().isoformat(),
            "Loyalty_Member__c": "true" if loy else "false", "Loyalty_Tier__c": p["loyalty_tier"], "Loyalty_Status__c": loy.status if loy else "",
            "Loyalty_Enrolled_Date__c": p["loyalty_enrolled"].isoformat() if loy else "", "Loyalty_Status_Updated_Date__c": iso(loy_at),
            "Loyalty_Program__c": cfg.loyalty_program if loy else "", "Loyalty_Points_Balance__c": points,
            "Marketing_Opt_In__c": "true" if prof.identity.marketing_opt_in else "false", "Marketing_Opt_In_Date__c": iso(opt_at),
            "Preferred_Channel__c": prof.identity.preferred_channel, "Preferred_Channel_Updated_Date__c": iso(signup), "Preferred_Language__c": lang,
        })
        rows[-1].update(_crm_realism(cfg, u, last_mod))
    return rows + _merged_duplicates(cfg, users, rows)


def _crm_realism(cfg: Config, u, last_mod) -> dict:
    """Bounces, extra phones and a second address on some Contacts (own stream per Contact: no other value moves)."""
    C, p = cfg.crm, u.person
    r = np.random.default_rng([u.profile.number, u.no, 73])
    out = {}
    area = p["phone"].split("-")[0]
    if r.random() < C["email_bounced"]:
        at = last_mod - timedelta(days=int(r.integers(5, 300)))
        out.update({"EmailBouncedReason": C["bounce_reasons"][int(r.integers(len(C["bounce_reasons"])))], "EmailBouncedDate": iso(at)})
    if r.random() < C["home_phone"]:
        out["HomePhone"] = f"{area}-555-{int(r.integers(2000, 2999))}"
    if r.random() < C["other_phone"]:
        out["OtherPhone"] = f"{area}-555-{int(r.integers(3000, 3999))}"
    if r.random() < C["other_address"]:
        out.update({"OtherStreet": f"{int(r.integers(100, 9999))} {C['other_streets'][int(r.integers(len(C['other_streets'])))]}",
                    "OtherCity": p["city"], "OtherState": p["state"], "OtherPostalCode": p["postal_code"], "OtherCountry": p["country"],
                    "OtherLatitude": f"{float(p['latitude']) + r.uniform(-0.05, 0.05):.4f}",
                    "OtherLongitude": f"{float(p['longitude']) + r.uniform(-0.05, 0.05):.4f}", "OtherGeocodeAccuracy": "Address"})
    return out


def _merged_duplicates(cfg: Config, users: list[User], rows: list[dict]) -> list[dict]:
    """Older duplicate Contacts merged into a customer (Salesforce merge): the loser is deleted and names its survivor.
    Same person, an older email from a retail sign-up (no phone); no profile, loyalty or consent fields of its own."""
    n = cfg.crm.get("merged_duplicates", 0)
    if not n or not rows:
        return []
    pick = np.random.default_rng([99, 73])
    out = []
    for k, i in enumerate(sorted(pick.choice(len(rows), min(n, len(rows)), replace=False)), 1):
        s = rows[int(i)]
        created = datetime.strptime(s["CreatedDate"], "%Y-%m-%dT%H:%M:%SZ")
        merged = created + timedelta(days=int(pick.integers(1, 60)))
        out.append({c: "" for c in s} | {
            "Id": f"00380000MRG{k:04d}", "AccountId": s["AccountId"], "OwnerId": s["OwnerId"], "IndividualId": f"0PK80000MRG{k:04d}",
            "MasterRecordId": s["Id"], "Name": s["Name"], "Salutation": s["Salutation"], "FirstName": s["FirstName"], "LastName": s["LastName"],
            "Gender": s["Gender"], "Birthdate": s["Birthdate"], "LeadSource": "Retail Partner",
            "Email": f"{s['FirstName']}.{s['LastName']}{int(pick.integers(10, 99))}@example.net".lower(),
            "HasOptedOutOfEmail": "true", "DoNotCall": "false", "MailingCity": s["MailingCity"], "MailingState": s["MailingState"],
            "MailingPostalCode": s["MailingPostalCode"], "MailingCountry": s["MailingCountry"], "MailingStateCode": s["MailingStateCode"],
            "MailingCountryCode": s["MailingCountryCode"], "IsDeleted": "true",
            "CreatedDate": iso(created - timedelta(days=int(pick.integers(200, 600)))), "CreatedById": s["CreatedById"],
            "LastModifiedDate": iso(merged), "LastModifiedById": s["LastModifiedById"], "SystemModstamp": iso(merged)})
    return out


POINTS_BY_TIER = {"none": (0, 200), "bronze": (200, 1500), "silver": (1500, 5000), "gold": (5000, 15000)}


def _loyalty_points(rng, tier: str, status: str | None) -> str:
    """Points balance that fits the tier; a lapsed member keeps a small, expiring balance."""
    lo, hi = POINTS_BY_TIER.get(tier or "none", (0, 200))
    pts = int(rng.integers(lo, hi))
    return str(pts // 10 if status == "lapsed" else pts)


def _preferred_language(rng, country: str) -> str:
    """US: mostly English, some Spanish; CA: mostly English, some French."""
    if country == "CA":
        return "fr_CA" if rng.random() < 0.2 else "en_CA"
    return "es_US" if rng.random() < 0.12 else "en_US"


# ---------------------------------------------------------------- Salesforce User
def _base_user(cols):
    u = {k: None for k in cols}
    for k in cols:
        if k.startswith("UserPermissions") or k.startswith("EmailPreferences"):
            u[k] = "false"
    u.update({"Address": {"street": None, "state": None, "postalCode": None, "city": None, "longitude": None, "country": None,
                          "latitude": None, "geocodeAccuracy": None},
              "EmailEncodingKey": "UTF-8", "ReceivesInfoEmails": "false", "ReceivesAdminInfoEmails": "false",
              "IsProfilePhotoActive": "false", "IsExtIndicatorVisible": "false", "DigestFrequency": "N",
              "DefaultGroupNotificationFrequency": "N", "ForecastEnabled": "false"})
    return u


def users_json(cfg: Config, users: list[User]) -> list[dict]:
    cols = columns("salesforce_user")
    out = []
    for u in users:
        if not u.profile.identity.web_login:
            continue
        p = u.person
        rng = np.random.default_rng([u.profile.number, u.no, 8])
        created = p["created"] + timedelta(days=int(rng.integers(0, 60)), minutes=int(rng.integers(5, 300)))
        last_login = max((s.start for s in u.sessions if s.logged_in), default=created + timedelta(hours=1))
        r = _base_user(cols)
        r.update({
            "Id": p["user_id"], "Username": p["email"] + ".cpgdemo", "Alias": (p["first_name"][0] + p["last_name"]).lower().replace(" ", "")[:8],
            "CommunityNickname": f"{p['first_name'].lower()}{u.profile.number:02d}{u.no:02d}",
            "UserType": "PowerCustomerSuccess" if p["loyalty_tier"] == "gold" else "CspLitePortal", "ProfileId": cfg.consumer_profile,
            "AccountId": cfg.bucket_account, "IsActive": "true", "LastLoginDate": sfdt(last_login),
            "LastPasswordChangeDate": sfdt(created + timedelta(minutes=2)), "NumberOfFailedLogins": "0",
            "TimeZoneSidKey": p["time_zone"], "LocaleSidKey": "en_US" if p["country_code"] == "US" else "en_CA",
            "LanguageLocaleKey": "en_US", "CreatedDate": sfdt(created), "CreatedById": cfg.internal_users["integration"],
            "LastModifiedDate": sfdt(last_login), "LastModifiedById": cfg.internal_users["integration"], "SystemModstamp": sfdt(last_login),
            "LastName": p["last_name"], "Street": p["street"], "PostalCode": p["postal_code"], "GeocodeAccuracy": "Address",
            "attributes": {"type": "User", "url": f"/services/data/v60.0/sobjects/User/{p['user_id']}"},
            "email": p["email"], "phone": p["phone"], "mobilephone": p["mobile_phone"], "firstname": p["first_name"],
            "lastname_1": p["last_name"], "name": p["full_name"], "city": p["city"], "state": p["state"],
            "country": "United States" if p["country_code"] == "US" else "Canada", "latitude": p["latitude"],
            "longitude": p["longitude"], "contactid": p["contact_id"],
        })
        out.append(r)
    for uid, first, last, title, dept in [(cfg.internal_users["integration"], "Integration", "User", "System Integration", "IT"),
                                           (cfg.internal_users["agents"][0], "Priya", "Raman", "Consumer Care Agent", "Consumer Care"),
                                           (cfg.internal_users["agents"][1], "Tom", "Okafor", "Consumer Care Agent", "Consumer Care"),
                                           (cfg.internal_users["admin"], "Sam", "Lee", "CRM Administrator", "IT")]:
        created = datetime(2022, 11, 2, 9, 0) + timedelta(days=int(uid[-3:]))
        email = f"{first.lower()}.{last.lower()}@cpgdemo.example.com"
        r = _base_user(cols)
        r.update({"Id": uid, "Username": email + ".crm", "Alias": (first[0] + last).lower()[:8], "CommunityNickname": f"{first.lower()}.{last.lower()}",
                  "UserType": "Standard", "ProfileId": cfg.internal_profile, "IsActive": "true",
                  "LastLoginDate": sfdt(datetime.combine(cfg.data_through, datetime.min.time()) + timedelta(hours=9)),
                  "LastPasswordChangeDate": sfdt(created), "NumberOfFailedLogins": "0", "TimeZoneSidKey": "America/New_York",
                  "LocaleSidKey": "en_US", "LanguageLocaleKey": "en_US", "CreatedDate": sfdt(created), "CreatedById": cfg.internal_users["admin"],
                  "LastModifiedDate": sfdt(created + timedelta(days=30)), "LastModifiedById": cfg.internal_users["admin"],
                  "SystemModstamp": sfdt(created + timedelta(days=30)), "LastName": last,
                  "attributes": {"type": "User", "url": f"/services/data/v60.0/sobjects/User/{uid}"},
                  "email": email, "firstname": first, "lastname_1": last, "name": f"{first} {last}", "country": "United States"})
        out.append(r)
    return [{k: r.get(k) for k in cols} for r in out]


# ---------------------------------------------------------------- Product2, Order, OrderItem
def products(cfg: Config) -> list[dict]:
    created = datetime(2025, 9, 1, 9, 0)
    rows = []
    for i, s in enumerate(catalog.SKUS.values()):
        rows.append({"Id": s["product2_id"], "Name": s["product_name"], "ProductCode": s["sku"], "StockKeepingUnit": s["sku"],
                     "Family": s["category"], "IsActive": "true", "QuantityUnitOfMeasure": "Pack",
                     "DisplayUrl": f"https://{cfg.host}{catalog.PRODUCTS[s['sub_brand']]['page_path']}", "IsDeleted": "false",
                     "CreatedDate": iso(created + timedelta(days=i)), "CreatedById": cfg.internal_users["integration"],
                     "LastModifiedDate": iso(created + timedelta(days=60 + i)), "LastModifiedById": cfg.internal_users["integration"],
                     "SystemModstamp": iso(created + timedelta(days=60 + i)), "Product_Key__c": s["product_key"], "Brand__c": s["brand"],
                     "Sub_Brand__c": s["sub_brand"], "Category__c": s["category"], "Product_Line__c": s["product_line"],
                     "Indulgence_Tier__c": s["indulgence_tier"], "Pack_Size__c": s["pack_size"], "Pack_Count__c": s["pack_count"],
                     "Net_Quantity__c": s["net_quantity"], "Net_Unit__c": s["net_unit"], "List_Price__c": s["list_price_usd"],
                     "CurrencyIsoCode": "USD"})                               # list prices are US dollars
    return rows                       # claims arrive in their own extract (product_claims), not on Product2


def product_claims(cfg: Config) -> list[dict]:
    """The client's Product_Claim extract: one row per product x claim, as listed in data/client_input/product_claim.csv."""
    with (REPO / "data" / "client_input" / "product_claim.csv").open(newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def orders(cfg: Config, users: list[User]) -> tuple[list[dict], list[dict]]:
    order_rows, item_rows = [], []
    integ = cfg.internal_users["integration"]
    for u in users:
        p, pp = u.person, u.profile.number
        for o in u.orders:
            oid = f"80180P{pp:02d}{o.seq:07d}"
            by = cfg.internal_users["agents"][o.seq % 2] if o.channel == "customer_care" else integ   # phone orders keyed by an agent
            currency = "CAD" if p["country_code"] == "CA" else "USD"
            total = 0.0
            for li, (sku, qty, disc) in enumerate(o.items, 1):
                ordered = sku
                sub = o.subs.get(li)                       # out of stock at fulfilment: the warehouse shipped a substitute
                if sub:
                    sku, qty, disc = sub
                price = float(sku["list_price_usd"])
                line_total = round(price * qty - disc, 2)
                total += line_total
                line_no = o.seq * 10 + li
                changed = o.at + timedelta(days=1, hours=2) if sub else o.at
                item_rows.append({"Id": f"80280P{pp:02d}{line_no:07d}", "OrderItemNumber": f"{pp:02d}{line_no:08d}", "OrderId": oid,
                                  "Product2Id": sku["product2_id"], "PricebookEntryId": f"01u80000000{list(catalog.SKUS).index(sku['sku']) + 1:04d}",
                                  "Quantity": str(qty), "UnitPrice": money(price), "ListPrice": money(price), "TotalPrice": money(line_total),
                                  "IsDeleted": "false", "CreatedDate": iso(o.at), "CreatedById": by, "LastModifiedDate": iso(changed),
                                  "LastModifiedById": integ if sub else by, "SystemModstamp": iso(changed),
                                  "Discount_Amount__c": money(disc) if disc else "",
                                  "Substituted_For__c": ordered["product2_id"] if sub else ""})
            modified = o.at + timedelta(days=1, hours=3)
            addr = lambda pre: {f"{pre}Street": p["street"], f"{pre}City": p["city"], f"{pre}State": p["state"],
                                f"{pre}PostalCode": p["postal_code"], f"{pre}Country": p["country"], f"{pre}CountryCode": p["country_code"]}
            order_rows.append({
                "Id": oid, "OrderNumber": f"{pp:02d}{o.seq:06d}", "AccountId": cfg.bucket_account, "BillToContactId": p["contact_id"],
                "ShipToContactId": p["contact_id"], "OwnerId": integ, "Pricebook2Id": cfg.pricebook, "OrderReferenceNumber": o.ref,
                "Type": {"web": "Web Order", "app": "App Order", "customer_care": "Customer Care Order"}[o.channel],
                "Status": "Cancelled" if o.status == "cancelled" else "Fulfilled",
                "StatusCode": "Cancelled" if o.status == "cancelled" else "Activated", "IsReductionOrder": "false", "EffectiveDate": o.at.date().isoformat(), "OrderedDate": iso(o.at),
                "ActivatedDate": iso(o.at + timedelta(minutes=2)), "TotalAmount": money(total), "CurrencyIsoCode": currency,
                **addr("Billing"), **addr("Shipping"), "IsDeleted": "false", "CreatedDate": iso(o.at), "CreatedById": by,
                "LastModifiedDate": iso(modified), "LastModifiedById": integ, "SystemModstamp": iso(modified),
                "Sales_Channel__c": o.channel, "Promotion_Code__c": cfg.promotion_code if any(d > 0 for _, _, d in o.items) else ""})
        for r in u.returns:                                 # reduction orders: Salesforce returns and credits
            o, rid = r.original, f"80180P{pp:02d}{r.seq:07d}"
            by = cfg.internal_users["agents"][r.seq % 2] if r.channel == "customer_care" else integ
            for li, sku, qty, amount in r.lines:
                line_no = r.seq * 10 + li
                item_rows.append({"Id": f"80280P{pp:02d}{line_no:07d}", "OrderItemNumber": f"{pp:02d}{line_no:08d}", "OrderId": rid,
                                  "Product2Id": sku["product2_id"], "PricebookEntryId": f"01u80000000{list(catalog.SKUS).index(sku['sku']) + 1:04d}",
                                  "OriginalOrderItemId": f"80280P{pp:02d}{o.seq * 10 + li:07d}", "Quantity": str(-qty),
                                  "UnitPrice": money(amount / qty), "ListPrice": sku["list_price_usd"], "TotalPrice": money(-amount),
                                  "IsDeleted": "false", "CreatedDate": iso(r.at), "CreatedById": by, "LastModifiedDate": iso(r.at),
                                  "LastModifiedById": by, "SystemModstamp": iso(r.at), "Discount_Amount__c": "", "Substituted_For__c": ""})
            addr = lambda pre: {f"{pre}Street": p["street"], f"{pre}City": p["city"], f"{pre}State": p["state"],
                                f"{pre}PostalCode": p["postal_code"], f"{pre}Country": p["country"], f"{pre}CountryCode": p["country_code"]}
            order_rows.append({
                "Id": rid, "OrderNumber": f"{pp:02d}{r.seq:06d}", "AccountId": cfg.bucket_account, "BillToContactId": p["contact_id"],
                "ShipToContactId": p["contact_id"], "OwnerId": integ, "Pricebook2Id": cfg.pricebook,
                "OriginalOrderId": f"80180P{pp:02d}{o.seq:07d}", "IsReductionOrder": "true", "OrderReferenceNumber": "",
                "Type": "Return Order" if r.kind == "return" else "Credit Order", "Status": "Activated", "StatusCode": "Activated",
                "EffectiveDate": r.at.date().isoformat(), "OrderedDate": iso(r.at), "ActivatedDate": iso(r.at + timedelta(minutes=5)),
                "TotalAmount": money(-r.amount), "CurrencyIsoCode": "CAD" if p["country_code"] == "CA" else "USD",
                **addr("Billing"), **addr("Shipping"), "IsDeleted": "false", "CreatedDate": iso(r.at), "CreatedById": by,
                "LastModifiedDate": iso(r.at + timedelta(minutes=5)), "LastModifiedById": integ, "SystemModstamp": iso(r.at + timedelta(minutes=5)),
                "Sales_Channel__c": r.channel, "Promotion_Code__c": "", "Return_Reason__c": r.reason})
    order_rows.sort(key=lambda r: (r["OrderedDate"], r["Id"]))
    return order_rows, item_rows


# ---------------------------------------------------------------- clickstream
def _kv(pairs):
    return [{"key": k, "value": str(v)} for k, v in pairs if v is not None]


def _page(cfg: Config, path: str, prod: dict | None, referrer: str | None, market: str, rng):
    if path in catalog.CONTENT:
        title, group, topic, occasion, cat = catalog.CONTENT[path]
        ctype, ptype, name, sub = "content", catalog.PAGE_TYPE[group], title, None
        line = ("Serum" if topic == "skincare_routine" else "Sunscreen") if cat == "Beauty" else None
        brands = {s["brand"] for s in catalog.SKUS.values() if s["category"] == cat and (line is None or s["product_line"] == line)}
        brand = brands.pop() if cat != "Brand" and len(brands) == 1 else "CPG Demo"
    elif path.startswith("/products/"):
        title, group, topic, occasion, cat = prod["product_name"], "product", "product_range", None, prod["category"]
        ctype, ptype, name, sub, brand = "product", "product_detail", prod["product_name"], prod["sub_brand"], prod["brand"]
    else:
        label = {"/shop": "Shop", "/search": "Search results", "/checkout": "Checkout", "/account/orders": "Your orders"}[path]
        title, group, topic, occasion, cat = label, ("account" if path.startswith("/account") else "shop"), "product_range", None, "Brand"
        ctype = {"/shop": "listing", "/search": "search", "/checkout": "checkout", "/account/orders": "account"}[path]
        ptype = {"/shop": "product_listing", "/search": "search_results", "/checkout": "checkout", "/account/orders": "account"}[path]
        name, sub, brand = label, None, "CPG Demo"
    page = {"pageUrl": f"https://{cfg.host}{path}", "pageTitle": f"{title} | CPG Demo", "pageReferrer": referrer, "pagePath": path,
            "pageHostname": cfg.host, "pageLanguage": "en-CA" if market == "CA" else "en-US",
            "pageLoadTime": round(float(rng.uniform(0.6, 3.2)), 2), "pageContentType": ctype, "pageName": name, "environment": "production"}
    props = _kv([("brand", brand), ("market", market), ("category", cat), ("sub_brand", sub), ("content_group", group),
                 ("content_topic", topic), ("occasion", occasion), ("content_level", catalog.CONTENT_LEVEL.get(path))])
    return page, props, ptype


SOURCE = {"organic": ("google", None, "https://www.google.com/"), "cpc": ("google", "cookies_search_brand", "https://www.google.com/"),
          "email": ("newsletter", "monthly_newsletter", None), "none": ("(direct)", None, None), "social": ("instagram", "social_amplify", "https://instagram.com/")}
CATEGORY = {"page_view": "navigation", "scroll": "engagement", "search": "discovery", "view_item": "discovery",
            "add_to_cart": "commerce", "remove_from_cart": "commerce", "purchase": "commerce", "refund": "commerce"}


SOCIAL_SOURCE = {"Instagram": ("instagram", "https://www.instagram.com/"), "Facebook": ("facebook", "https://www.facebook.com/"),
                 "X": ("t.co", "https://t.co/"), "YouTube": ("youtube", "https://www.youtube.com/"), "TikTok": ("tiktok", "https://www.tiktok.com/")}


def clickstream(cfg: Config, users: list[User], posts: list | None = None) -> list[dict]:
    events = []
    for u in users:
        pp, p = u.profile.number, u.person
        rng = np.random.default_rng([pp, u.no, 9])
        market = p["country_code"]
        adv = rng.random() < u.profile.identity.web_advertising_consent
        for vi, s in enumerate(u.sessions, 1):
            source, campaign, referrer = SOURCE[s.medium]
            post = None
            if s.medium == "social" and posts:                 # the brand or influencer post the visit came from (Sprinklr)
                theme = next((catalog.TOPIC_THEME.get(catalog.CONTENT[st.path][2]) for st in s.steps if st.path in catalog.CONTENT), None)
                if theme is None:                              # a shop landing came from a product post: self-care for beauty, else treats
                    beauty = any((st.extra.get("product") or {}).get("category") == "Beauty" for st in s.steps)
                    theme = "self_care" if beauty else "treat_occasion"
                if theme is None:                              # a shop landing came from a product post: self-care for beauty, else treats
                    beauty = any((st.extra.get("product") or {}).get("category") == "Beauty" for st in s.steps)
                    theme = "self_care" if beauty else "treat_occasion"
                post = social.link(cfg, posts, s.start, theme, [pp, u.no, vi])
                if post:
                    source, referrer = SOCIAL_SOURCE[post.platform]
                    campaign = "social_amplify" if post.perspective == "Brand" else "influencer_collab"
            session = {"startTime": s.start.strftime("%Y-%m-%d %H:%M:%S+00:00"), "sessionNumber": s.session_number, "source": source,
                       "medium": s.medium, "campaign": campaign, "content": f"EMAIL_{campaign.upper()}" if s.medium == "email" else None,
                       "firstPage": s.steps[0].path, "firstTimeUser": s.session_number == 1}
            ts = s.start
            for si, st in enumerate(s.steps):
                prod = st.extra.get("product")
                page, pprops, ptype = _page(cfg, st.path, prod, referrer if si == 0 else f"https://{cfg.host}{s.steps[si - 1].path}", market, rng)
                deep = s.kind == "explore" and st.path in catalog.CONTENT
                dwell = int(rng.integers(45000, 210000)) if deep else int(rng.integers(4000, 40000))
                ep = [("page_type", ptype)]
                if post:                                       # session-scoped, like the source: on every event of the visit
                    ep += [("social_post_id", post.post_id), ("social_message_id", post.row["sn_msg_id"]), ("social_platform", post.platform)]
                if st.event == "search":
                    ep += [("search_term", st.extra["term"]), ("results_count", int(rng.integers(1, 14)))]
                if st.event == "scroll":
                    ep += [("percent_scrolled", st.extra["scroll"])]
                if st.event in ("page_view", "scroll") and st.path in catalog.CONTENT:
                    ep += [("content_id", st.path.split("/")[-1])]
                if prod:
                    ep += [("product_id", prod["sub_brand"]), ("product_name", prod["product_name"]), ("category", prod["category"]),
                           ("product_family", prod["brand"]), ("order_product_key", prod["product_key"])]
                    if st.event != "add_to_cart":
                        ep += [("price", prod["price_usd"]), ("currency", "CAD" if market == "CA" else "USD")]
                if st.event in ("add_to_cart", "remove_from_cart"):
                    sku = st.extra["sku"]
                    ep += [("sku", sku["sku"]), ("item_variant", sku["pack_size"]), ("price", sku["list_price_usd"]),
                           ("currency", "CAD" if market == "CA" else "USD"), ("quantity", st.extra["qty"])]
                    if st.extra["discount"]:
                        ep += [("coupon", cfg.promotion_code), ("discount", f"{st.extra['discount']:.2f}")]
                if st.event == "refund":                       # GA4 refund: the order's transaction id and the refunded value
                    r = st.extra["return"]
                    ep += [("transaction_id", r.original.ref), ("value", f"{r.amount:.2f}"), ("currency", "CAD" if market == "CA" else "USD")]
                if st.event == "purchase":
                    o = st.extra["order"]
                    o.at = ts                           # the order is placed when the purchase event fires
                    total = sum(float(sk["list_price_usd"]) * q - d for sk, q, d in o.items)
                    ep += [("transaction_id", o.ref), ("value", f"{total:.2f}"), ("currency", "CAD" if market == "CA" else "USD")]
                    if any(d > 0 for _, _, d in o.items):
                        ep += [("coupon", cfg.promotion_code)]
                ep += [("engagement_time_msec", dwell)]
                purposes = [("analytics", True), ("personalization", True), ("advertising", bool(adv))]
                logged = s.logged_in
                events.append({
                    "event_ts": iso(ts), "userId": p["web_user_id"] if logged else None, "customerId": p["web_user_id"] if logged else None,
                    "gaClientId": s.device.ga_client_id, "visitId": f"VIS-{pp:02d}{u.no:02d}{vi:04d}",
                    "eventId": f"EVT-{pp:02d}{u.no:02d}{vi:04d}{si + 1:03d}", "rdUserId": s.device.rd_user_id, "eventName": st.event,
                    "eventCategory": CATEGORY[st.event], "eventHitCount": 1, "ingestion_ts": iso(ts + timedelta(seconds=int(rng.integers(20, 90)))),
                    "session": session, "page": page,
                    "device": {"browser": "Safari" if s.device.os == "iOS" else "Chrome", "browserversion": "18.1" if s.device.os == "iOS" else "130.0",
                               "deviceType": s.device.kind, "os": s.device.os, "osVersion": s.device.os_version,
                               "screenHeight": s.device.height, "screenWidth": s.device.width},
                    "geo": {"country": "United States" if market == "US" else "Canada", "region": p["state"], "city": p["city"]},
                    "userProperties": _kv([("userid", p["user_id"] if logged else None)]),
                    "eventProperties": _kv(ep),
                    "consents": {"status": "granted" if adv else "partial",
                                 "vendors": [{"name": "Analytics Platform", "isConsented": True, "id": "vendor-analytics"}],
                                 "purposes": [{"name": n, "isConsented": c, "id": f"purpose-{n}"} for n, c in purposes]},
                    "pageProperties": pprops,
                })
                ts += timedelta(milliseconds=dwell + int(rng.integers(1000, 8000)))
    events.sort(key=lambda e: (e["event_ts"], e["eventId"]))
    return events


# ---------------------------------------------------------------- seed files
PEOPLE_COLS = ["contact_id", "login_user_id", "salutation", "first_name", "middle_name", "last_name", "suffix", "full_name", "gender",
               "email", "phone", "mobile_phone", "mailing_street", "mailing_city", "mailing_state", "mailing_postal_code",
               "mailing_country", "mailing_latitude", "mailing_longitude", "web_user_id"]
MANIFEST_COLS = ["source_system", "source_object", "source_id", "use_case", "seed_role", "alternative_use_case",
                 "seed_persona", "expected_understanding_need", "expected_brand_act", "profile_id", "profile_user", "notes"]


def seed_people(users: list[User]) -> list[dict]:
    return [{"contact_id": u.person["contact_id"], "login_user_id": u.person["user_id"], "salutation": u.person["salutation"],
             "first_name": u.person["first_name"], "middle_name": "", "last_name": u.person["last_name"], "suffix": "",
             "full_name": u.person["full_name"], "gender": u.person["gender"], "email": u.person["email"], "phone": u.person["phone"],
             "mobile_phone": u.person["mobile_phone"], "mailing_street": u.person["street"], "mailing_city": u.person["city"],
             "mailing_state": u.person["state"], "mailing_postal_code": u.person["postal_code"], "mailing_country": u.person["country"],
             "mailing_latitude": u.person["latitude"], "mailing_longitude": u.person["longitude"],
             "web_user_id": u.person["web_user_id"] if u.profile.identity.web_login else ""} for u in users if u.profile.identity.known]


def seed_manifest(cfg: Config, users: list[User]) -> list[dict]:
    role = {"control": "none"}
    rows = []
    for u in users:
        prof = u.profile
        src = ("salesforce", "Contact", u.person["contact_id"]) if prof.identity.known else \
              ("web_analytics", "Browser", u.devices[0].ga_client_id)      # an anonymous browser is seeded by its GA client id
        rows.append({"source_system": src[0], "source_object": src[1], "source_id": src[2],
                     "use_case": prof.use_case if prof.role != "control" else "none", "seed_role": role.get(prof.role, prof.role),
                     "alternative_use_case": prof.alternative_use_case or "", "seed_persona": u.persona,
                     "expected_understanding_need": prof.understanding_need or "", "expected_brand_act": prof.brand_act or "",
                     "profile_id": prof.profile_id, "profile_user": str(u.no),
                     "notes": f"{prof.name}{' (boundary user)' if u.is_boundary else ''}"})
    return rows


# ---------------------------------------------------------------- Pega service requests (consumer care)
SECTOR = {"Chocolate": "Confectionery", "Cookies": "Biscuits", "Beauty": "Personal Care"}
pega_dt = lambda dt: dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def _status(cfg: Config, case) -> str:
    """Pega standard status on the extract date."""
    if case.resolved_at:
        return "Resolved-Withdrawn" if case.withdrawn else "Resolved-Completed"
    last = datetime.combine(cfg.data_through, datetime.max.time())
    return case.pending if case.pending and (last - case.at) >= timedelta(days=1) else "Open"     # triaged after a day


def _verbatim(cfg: Config, case, spec: dict, product: str, order_no: str) -> str:
    """The consumer's words: the reason's own sentence, sometimes with a greeting before and a sign-off after."""
    from .care import life_rng
    st, r = cfg.care["verbatim_style"], life_rng(case.at, "words:" + case.reason)
    core = spec["verbatim"][case.verbatim_no].format(product=product, order=order_no or "my order")
    openers = [o for o in st["openers"] if spec["level0"] == "Complaint" or o != "I am writing because "]
    openers = [o for o in openers if spec["level0"] == "Enquiry" or o != "Quick question: "]
    closers = [c for c in st["closers"] if spec["level0"] == "Complaint" or c not in (" Very disappointed.", " Can you help?")]
    o, c = openers[int(r.integers(len(openers)))], closers[int(r.integers(len(closers)))]
    if o.endswith(("because ", ": ", ", ")):
        core = core[0].lower() + core[1:]
    else:
        core = core[0].upper() + core[1:]
    return o + core + c


def _pega_row(cfg: Config, case, sr_id: str, person: dict, order_no: str, shop: str, parent_id: str = "") -> dict:
    spec = cfg.care["reasons"][case.reason]
    s = case.sku
    product = s["product_name"] if s else "product"
    return {"service_request_id": sr_id, "parent_service_request_id": parent_id, "service_request_created_on": pega_dt(case.at),
            "service_request_status": _status(cfg, case),
            "service_request_resolved_on": pega_dt(case.resolved_at), "service_request_reopen_count": str(case.reopen_count),
            "service_request_first_resolved_on": pega_dt(case.first_resolved_at), "service_request_last_reopened_on": pega_dt(case.reopened_at),
            "contact_origin_l1_desc": case.channel,
            "contact_origin_l2_desc": case.channel_detail, "reason_code_level_0": spec["level0"], "reason_code_category": spec["category"],
            "reason_code": spec["code"], "resolution_type": ("No Action" if case.withdrawn else spec["resolution"]) if case.resolved_at else "",
            "verbatim": _verbatim(cfg, case, spec, product, order_no),
            "product_brand": s["brand"] if s else "", "product_sub_brand": s["sub_brand"] if s else "",
            "product_description": f"{s['brand']}-{s['sub_brand']}" if s else "", "product_sku": s["sku"] if s else "",
            "product_kic_num": f"KIC-{800101 + list(catalog.SKUS).index(s['sku'])}" if s else "",
            "sector": SECTOR.get(s["category"], "") if s else "", "plant_location": case.plant, "lot_number": case.lot,
            "shop_point_description": shop, "order_reference": order_no,
            "consumer_first_name": person["first_name"], "consumer_last_name": person["last_name"], "consumer_email": person["email"],
            "consumer_phone": person["phone"], "consumer_address": f"{person['city']} {person['state']}", "consumer_country": person["country_code"]}


def _as_given(cfg: Config, rng, person: dict, channel: str) -> dict:
    """The consumer's details as captured by the agent: sometimes no email, another email, messy typing or no phone."""
    I = cfg.care["identity"]
    p = dict(person)
    if channel == "Phone" and rng.random() < I["call_without_email"]:
        p["email"] = ""
    elif rng.random() < I["other_email"]:
        p["email"] = f"{person['first_name']}.{person['last_name']}{int(rng.integers(10, 99))}@example.net".lower()
    elif rng.random() < I["messy_email"]:
        p["email"] = person["email"].title() if rng.random() < 0.5 else person["email"].upper()     # typed with capitals
    if channel != "Phone" and p["email"] and rng.random() < I["digital_without_phone"]:
        p["phone"] = ""
    return p


def service_requests(cfg: Config, users: list[User]) -> list[dict]:
    """One row per care case; known customers in profile order, then consumers who are not in the CRM."""
    rows = []
    for prof_no in sorted({u.profile.number for u in users}):
        k = 0
        for u in sorted((u for u in users if u.profile.number == prof_no and u.profile.identity.known), key=lambda u: u.no):
            ids = {}
            for c in u.cases:                                    # sorted by time: a parent always comes before its follow-up
                k += 1
                ids[id(c)] = f"SR-{prof_no:02d}{k:04d}"
                order_no = f"{prof_no:02d}{c.order.seq:06d}" if c.order is not None else ""
                given = _as_given(cfg, np.random.default_rng([prof_no, k, 47]), u.person, c.channel)
                rows.append(_pega_row(cfg, c, ids[id(c)], given, order_no, f"Online Store ({cfg.host})",
                                      ids[id(c.parent)] if c.parent is not None else ""))
    rng = np.random.default_rng([99, 43])                      # consumers not in the CRM (bought in retail)
    fake = Faker("en_US")
    fake.seed_instance(4399)
    from .care import _case
    last = datetime.combine(cfg.data_through, datetime.max.time())
    # retail consumers: every reason that fits a shop purchase, in turn (no delivery, return or follow-up)
    complaints = [r for r, s in cfg.care["reasons"].items() if s["category"] not in ("Delivery", "Returns", "Case Status")]
    m0, m1 = cfg.months("baseline")[0][0], cfg.data_through
    for k in range(1, cfg.care["unknown_cases"] + 1):
        place = catalog.PLACES["US"][int(rng.integers(len(catalog.PLACES["US"])))]
        first, last_name = fake.first_name(), fake.last_name()
        person = {"first_name": first, "last_name": last_name, "email": f"{first}.{last_name}{int(rng.integers(10, 99))}@example.org".lower(),
                  "phone": f"{int(rng.integers(201, 990))}-555-{int(rng.integers(1000, 9999))}",
                  "city": place[0], "state": place[1], "country_code": "US"}
        sku = list(catalog.SKUS.values())[int(rng.integers(len(catalog.SKUS)))]
        at = us_calendar.pick_datetime(rng, "session", m0, m1, place[5])
        c = _case(cfg, rng, min(at, last), complaints[(k - 1) % len(complaints)], "unknown", sku, None, last)
        rows.append(_pega_row(cfg, c, f"SR-99{k:04d}", person, "", ["Supermarket", "Convenience Store", "Pharmacy"][int(rng.integers(3))]))
    # export join defect (as in the client's sample): a request repeated with another consumer's details
    known = [r for r in rows if r["service_request_id"][3:5] != "99"]
    pick = np.random.default_rng([99, 47])
    for _ in range(cfg.care["identity"]["duplicate_export_rows"] if len(known) > 1 else 0):
        a, b = (known[int(i)] for i in pick.choice(len(known), 2, replace=False))
        rows.append({**a, **{k: b[k] for k in ("consumer_first_name", "consumer_last_name", "consumer_email", "consumer_phone", "consumer_address", "consumer_country")}})
    return sorted(rows, key=lambda r: (r["service_request_created_on"], r["service_request_id"]))


def write_all(cfg: Config, users: list[User]) -> dict:
    finalize_orders(cfg, users)
    posts = social.posts(cfg)                          # Sprinklr posts first: social web visits name the post they came from
    events = clickstream(cfg, users, posts)            # sets web order times from their purchase events
    order_rows, item_rows = orders(cfg, users)
    written = {}
    for dataset, rows in (("contact", contacts(cfg, users)), ("salesforce_product", products(cfg)),
                          ("product_claim", product_claims(cfg)),
                          ("salesforce_order", order_rows), ("salesforce_order_item", item_rows),
                          ("pega_service_request", service_requests(cfg, users)), ("google_trends", trends.rows(cfg)),
                          ("social_interactions", social.rows(posts))):
        path = out_path(cfg, dataset)
        _csv(path, columns(dataset), rows)
        written[dataset] = (path, len(rows))
    path = out_path(cfg, "salesforce_user")
    data = users_json(cfg, users)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    written["salesforce_user"] = (path, len(data))
    path = out_path(cfg, "clickstream_events")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    written["clickstream_events"] = (path, len(events))
    _csv(SEED / "cpg_demo_people.csv", PEOPLE_COLS, seed_people(users))
    _csv(SEED / "seed_manifest.csv", MANIFEST_COLS, seed_manifest(cfg, users))
    # one full extract per source: drop older extracts of the generated sources
    for dataset, (path, _) in written.items():
        stem = path.name.split("_1.")[0].rsplit("_", 1)[0] + "_"
        for old in path.parent.glob(stem + "[0-9]*"):
            if old != path:
                old.unlink()
    return written
