"""Generate the Salesforce Order / OrderItem / Product2 raw samples (client cpg_demo).

Inputs (stable, versioned):
  data/seed/cpg_demo_skus.csv        SKU catalogue (sub-brand x pack size; indulgence tier; claims)
  Salesforce contact + user samples   who buys, addresses, accounts
  data/seed/seed_manifest.csv         persona + HS01 role / negative-control variant
  clickstream sample                  web purchases: every web purchase event becomes one web Order with the same
                                      transaction id, time, items, quantities and discounts
  raw contracts                       column order
Outputs (data/sample/commercial/commerce/salesforce/...):
  order_management/salesforce_order_20261118_1.csv, order_management/salesforce_order_item_20261118_1.csv,
  product_catalog/salesforce_product_20261118_1.csv

Channels: web (from the clickstream), app (mobile app orders the web feed never sees), customer_care (phone orders
entered by agents, incl. people without a web login). Baskets come from scripts/cpg_demo_baskets.py, so app orders
follow the same HS01 pattern as web orders (positives: smaller packs + better-for-you from April; restriction-only
controls: exit to better-for-you; other controls: unchanged).
Deliberate defects (background records only): 3 orders whose BillToContactId arrives in 18-character form, 2 lines
whose TotalPrice disagrees with Quantity x UnitPrice. Seeded: same inputs -> byte-identical output.

Usage: python scripts/build_sample_orders.py      (run after build_sample_salesforce.py and build_sample_clickstream.py)
"""
import csv, json, random, sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cpg_demo_baskets as baskets  # noqa: E402

RNG = random.Random(20261120)
SF = ROOT / "data/sample/consumer/user_management/salesforce/user_directory"
CS = ROOT / "data/sample/consumer/digital_engagement/web_analytics/web_behavior/clickstream_events_20261118_1.ndjson"
OM = ROOT / "data/sample/commercial/commerce/salesforce/order_management"
PC = ROOT / "data/sample/commercial/commerce/salesforce/product_catalog"
RAW = ROOT / "data_model/data_schema/raw/commercial/commerce/salesforce"
BASE_START, WINDOW_START, END = date(2026, 1, 2), date(2026, 4, 1), date(2026, 6, 30)
INTEGRATION_USER, AGENTS = "00580000001A001", ["00580000001A003", "00580000001A901"]
GUEST_ACCOUNT, PRICEBOOK = "00180000001GST1", "01s800000000001"
iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
money = lambda x: f"{x:.2f}"


def rdt(d0, d1):
    d = d0 + timedelta(days=RNG.randint(0, max((d1 - d0).days, 0)))
    return datetime(d.year, d.month, d.day, RNG.randint(7, 21), RNG.randint(0, 59), RNG.randint(0, 59))


cols = lambda name: json.loads((RAW / name).read_text())["x-column-order"]
ORDER_COLS = cols("order_management/salesforce_order.schema.json")
ITEM_COLS = cols("order_management/salesforce_order_item.schema.json")
PRODUCT_COLS = cols("product_catalog/salesforce_product.schema.json")

skus = {s["sku"]: s for s in baskets.SKUS}
contacts = {}
with (SF / "contact_261119_1.csv").open(encoding="utf-8") as f:
    rows = list(csv.reader(f))
shift_at = rows[0].index("OtherPhone")
for r in rows[1:]:
    if len(r) == len(rows[0]) - 1:  # deliberately column-shifted rows (empty OtherPhone dropped): realign to read them
        r = r[:shift_at] + [""] + r[shift_at:]
    contacts[r[0]] = dict(zip(rows[0], r))
users = json.loads((SF / "salesforce_user_261119_1.json").read_text(encoding="utf-8"))
login_to_contact = {u["Id"]: u["contactid"] for u in users if u.get("contactid")}
seed = {r["source_id"]: r for r in csv.DictReader((ROOT / "data/seed/seed_manifest.csv").open(encoding="utf-8"))
        if r["source_system"] == "salesforce"}


def variant(cid):
    n = seed[cid]["notes"]
    return ("restriction_only" if "restriction-only" in n else "treats_only" if "treats only" in n
            else "balance_treats_old" if "2024-25" in n else None)


def created(cid):
    return datetime.strptime(contacts[cid]["CreatedDate"], "%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- web orders (from clickstream purchases)
events, seen = [], set()
for line in CS.read_text(encoding="utf-8").splitlines():
    e = json.loads(line)
    if e["eventId"] not in seen:
        seen.add(e["eventId"])
        events.append(e)
kv = lambda e, k: next((x["value"] for x in e.get("eventProperties", []) if x["key"] == k), None)
uid = lambda e: next((x["value"] for x in e.get("userProperties", []) if x["key"] == "userid"), None)
carts = {}
for e in events:
    if e["eventName"] == "add_to_cart":
        carts.setdefault(e["visitId"], []).append((skus[kv(e, "sku")], int(kv(e, "quantity")), float(kv(e, "discount") or 0)))
orders = []  # dicts: channel, at, cid (None = guest), items, ref
for e in events:
    if e["eventName"] == "purchase":
        cid = login_to_contact.get(uid(e))
        orders.append({"channel": "web", "at": datetime.strptime(e["event_ts"], "%Y-%m-%dT%H:%M:%SZ"),
                       "cid": cid if cid in contacts else None, "items": carts[e["visitId"]], "ref": kv(e, "transaction_id"),
                       "currency": kv(e, "currency")})

# ---------------------------------------------------------------- app + customer care orders
registered = {c for c in login_to_contact.values() if c in contacts}
APP = {  # persona / role -> (baseline count range, window count range)
    "positive": ((0, 1), (1, 2)), "negative_control": ((0, 1), (0, 1)), "ambiguous": ((0, 0), (0, 1)),
    "digital_first_new_customer": ((0, 1), (1, 3)), "promotion_driven_family_shopper": ((1, 3), (1, 3)),
    "loyal_premium_buyer": ((1, 2), (1, 2)), "brand_advocate": ((1, 2), (1, 2)), "health_and_wellness_seeker": ((1, 2), (1, 2)),
    "indulgence_seeker": ((1, 2), (1, 2)), "lapsed_customer": ((1, 2), (0, 0)), "at_risk_customer": ((1, 2), (0, 0)),
    "socially_influenced_prospect": ((0, 0), (0, 1)),
}
for cid in sorted(registered):
    s = seed[cid]
    role, persona = s["seed_role"], s["seed_persona"]
    (b0, b1), (w0, w1) = APP[role if role != "none" else persona]
    beauty = "beauty" in contacts[cid]["Preferred_Category__c"]
    start = max(BASE_START, created(cid).date() + timedelta(days=1))
    for window, n in ((False, RNG.randint(b0, b1)), (True, RNG.randint(w0, w1))):
        lo, hi = (max(start, WINDOW_START), END) if window else (start, min(WINDOW_START - timedelta(days=1), END))
        if persona == "lapsed_customer":
            hi = min(hi, date(2026, 2, 28))
        for _ in range(n if lo <= hi else 0):
            orders.append({"channel": "app", "at": rdt(lo, hi), "cid": cid, "ref": None, "currency": None,
                           "items": baskets.basket(RNG, role, variant(cid), persona, window, beauty)})
care_pool = sorted(c for c in contacts if seed[c]["seed_role"] == "none" and seed[c]["seed_persona"] in
                   ("loyal_premium_buyer", "at_risk_customer", "promotion_driven_family_shopper", "brand_advocate"))
for cid in RNG.sample(care_pool, 20):
    s = seed[cid]
    at = rdt(max(BASE_START, created(cid).date() + timedelta(days=1)), END)
    orders.append({"channel": "customer_care", "at": at, "cid": cid, "ref": None, "currency": None,
                   "items": baskets.basket(RNG, "none", None, s["seed_persona"], at.date() >= WINDOW_START)})

# ---------------------------------------------------------------- write Product2
PC.mkdir(parents=True, exist_ok=True)
prod_created = datetime(2025, 9, 1, 9, 0)
with (PC / "salesforce_product_20261118_1.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(PRODUCT_COLS)
    for i, s in enumerate(baskets.SKUS):
        row = {"Id": s["product2_id"], "Name": s["product_name"], "ProductCode": s["sku"], "StockKeepingUnit": s["sku"],
               "Family": s["category"], "IsActive": "true", "QuantityUnitOfMeasure": "Pack",
               "DisplayUrl": f"https://www.cpg-demo.example/products/{s['sub_brand'].lower()}", "IsDeleted": "false",
               "CreatedDate": iso(prod_created + timedelta(days=i)), "CreatedById": INTEGRATION_USER,
               "LastModifiedDate": iso(prod_created + timedelta(days=60 + i)), "LastModifiedById": INTEGRATION_USER,
               "SystemModstamp": iso(prod_created + timedelta(days=60 + i)), "Product_Key__c": s["product_key"],
               "Brand__c": s["brand"], "Sub_Brand__c": s["sub_brand"], "Category__c": s["category"], "Product_Line__c": s["product_line"],
               "Indulgence_Tier__c": s["indulgence_tier"], "Pack_Size__c": s["pack_size"], "Pack_Count__c": s["pack_count"],
               "Net_Quantity__c": s["net_quantity"], "Net_Unit__c": s["net_unit"], "List_Price__c": s["list_price_usd"],
               "Nutrition_Claims__c": s["nutrition_claims"], "Sourcing_Claims__c": s["sourcing_claims"]}
        w.writerow([row.get(c, "") for c in PRODUCT_COLS])

# ---------------------------------------------------------------- write Order + OrderItem
orders.sort(key=lambda o: (o["at"], o["ref"] or "", o["cid"] or ""))
bg_orders = [i for i, o in enumerate(orders) if o["cid"] and seed[o["cid"]]["seed_role"] == "none"]
long_id_orders = set(RNG.sample(bg_orders, 3))
cancelled = set(RNG.sample(bg_orders, 4))
pbe = {s["sku"]: f"01u80000000{i + 1:04d}" for i, s in enumerate(baskets.SKUS)}
bg_lines, k = [], 0
for i, o in enumerate(orders):
    for _ in o["items"]:
        k += 1
        if i in bg_orders:
            bg_lines.append(k)
mismatch_lines = set(RNG.sample(bg_lines, 2))
order_rows, item_rows, line_no = [], [], 0
for n, o in enumerate(orders, 1):
    c = contacts.get(o["cid"]) if o["cid"] else None
    oid = f"8018000000{n:05d}"
    by = RNG.choice(AGENTS) if o["channel"] == "customer_care" else INTEGRATION_USER
    country = (c["MailingCountryCode"] or ("CA" if c["MailingCountry"] == "Canada" else "US")) if c else "US"
    currency = o["currency"] or ("CAD" if country == "CA" else "USD")
    status = "Cancelled" if n - 1 in cancelled else "Fulfilled"
    total = 0.0
    for sku, qty, disc in o["items"]:
        line_no += 1
        price = float(sku["list_price_usd"])
        line_total = round(price * qty - disc, 2)
        total += line_total
        shown = line_total + 1.0 if line_no in mismatch_lines else line_total
        item_rows.append({"Id": f"8028000000{line_no:05d}", "OrderItemNumber": f"{line_no:010d}", "OrderId": oid,
                          "Product2Id": sku["product2_id"], "PricebookEntryId": pbe[sku["sku"]], "Quantity": str(qty),
                          "UnitPrice": money(price), "ListPrice": money(price), "TotalPrice": money(shown), "IsDeleted": "false",
                          "CreatedDate": iso(o["at"]), "CreatedById": by, "LastModifiedDate": iso(o["at"]), "LastModifiedById": by,
                          "SystemModstamp": iso(o["at"]), "Discount_Amount__c": money(disc) if disc else ""})
    bill = o["cid"] + "AAQ" if o["cid"] and n - 1 in long_id_orders else (o["cid"] or "")
    modified = o["at"] + timedelta(days=RNG.randint(1, 4), hours=RNG.randint(0, 8))
    addr = lambda p: {f"{p}Street": c["MailingStreet"], f"{p}City": c["MailingCity"], f"{p}State": c["MailingState"],
                      f"{p}PostalCode": c["MailingPostalCode"], f"{p}Country": c["MailingCountry"], f"{p}CountryCode": country} if c else {}
    order_rows.append({
        "Id": oid, "OrderNumber": f"{n:08d}", "AccountId": c["AccountId"] if c else GUEST_ACCOUNT, "BillToContactId": bill,
        "ShipToContactId": o["cid"] or "", "OwnerId": INTEGRATION_USER, "Pricebook2Id": PRICEBOOK,
        "OrderReferenceNumber": o["ref"] or (f"APPORD-{n:06d}" if o["channel"] == "app" else ""),
        "Type": {"web": "Web Order", "app": "App Order", "customer_care": "Customer Care Order"}[o["channel"]],
        "Status": status, "StatusCode": "Cancelled" if status == "Cancelled" else "Activated",
        "EffectiveDate": o["at"].date().isoformat(), "OrderedDate": iso(o["at"]), "ActivatedDate": iso(o["at"] + timedelta(minutes=2)),
        "TotalAmount": money(total), "CurrencyIsoCode": currency, **addr("Billing"), **addr("Shipping"),
        "IsDeleted": "false", "CreatedDate": iso(o["at"]), "CreatedById": by, "LastModifiedDate": iso(modified),
        "LastModifiedById": INTEGRATION_USER, "SystemModstamp": iso(modified), "Sales_Channel__c": o["channel"],
        "Promotion_Code__c": baskets.promo_code(o["items"]) or ""})

OM.mkdir(parents=True, exist_ok=True)
for name, colnames, data in (("salesforce_order_20261118_1.csv", ORDER_COLS, order_rows),
                             ("salesforce_order_item_20261118_1.csv", ITEM_COLS, item_rows)):
    with (OM / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(colnames)
        w.writerows([[r.get(c, "") for c in colnames] for r in data])

by_channel = {}
for o in orders:
    by_channel[o["channel"]] = by_channel.get(o["channel"], 0) + 1
print(f"products={len(baskets.SKUS)} orders={len(order_rows)} lines={len(item_rows)} by channel={by_channel} "
      f"guest={sum(1 for o in orders if not o['cid'])}")
print(f"deliberate defects: 18-char BillToContactId={len(long_id_orders)}, "
      f"TotalPrice mismatch lines={sum(1 for r in item_rows if r['TotalPrice'] != money(round(float(r['UnitPrice']) * float(r['Quantity']) - float(r['Discount_Amount__c'] or 0), 2)))}, "
      f"cancelled={len(cancelled)}")
