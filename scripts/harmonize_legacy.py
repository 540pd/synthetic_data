"""LEGACY - superseded by scripts/harmonize.py (contract + mapping driven) for Salesforce contact / user / order and
clickstream. Kept only as the record of how the Pega, Sprinklr and Google Trends harmonized files were produced.
DO NOT RUN: the Salesforce sample now follows the consumer contracts, so this script would mis-link Pega cases
(its email crosswalk uses Contact.OwnerId) and overwrite retired files. Run with --i-know-this-is-legacy to override.
"""
import sys as _sys
if "--i-know-this-is-legacy" not in _sys.argv:
    _sys.exit("harmonize_legacy.py is retired; use scripts/harmonize.py (see its docstring).")
_sys.argv = [a for a in _sys.argv if a != "--i-know-this-is-legacy"]

"""Harmonize sample data into flat, analysis-ready CSV tables.

Reads data/sample/** (domain sub-folders), writes one flat CSV per source file to data/harmonized/<same sub-folder as sample>/
(same file stem as the sample file, always .csv).

Harmonization rules
-------------------
* Nested JSON / key-value arrays are flattened into plain columns (snake_case).
* Single cross-table key: ``customer_id`` = Salesforce User Id (005...).
    - salesforce_user : Id
    - contact         : OwnerId (1:1 with contact Id)
    - clickstream     : userProperties.userid
    - salesforce_order: customerauthorizedbyid -> contact Id -> customer_id
    - pega            : consumer_email -> contact/user email -> customer_id
  Unmatched rows keep an empty customer_id (lookups only see sample data).
* Each table keeps its own record key (order_number, service_request_id,
  event_id/visit_id, social_post_id) for counting / de-duplication.
* Other Salesforce system / lookup ids and tool-specific ids are dropped.
* Shared product attributes: product_key (Brand-SubBrand), brand, sub_brand.
* Dates -> YYYY-MM-DD, timestamps -> YYYY-MM-DD HH:MM:SS (UTC), booleans -> true/false.
* Known source defects are repaired (see fix_* functions).

Usage:
    python scripts/harmonize.py                 # project root = parent of scripts
    python scripts/harmonize.py <project_root>
"""
import csv, json, re, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample"
OUT = ROOT / "data" / "harmonized"
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- helpers
def find(prefix, ext):
    files = sorted(SAMPLE.rglob(f"{prefix}*{ext}"))
    if not files:
        raise FileNotFoundError(f"No sample file for {prefix}*{ext}")
    return files[-1]


def read_csv(path):
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as f:
        r = csv.reader(f)
        header = next(r)
        return header, list(r)


def write_csv(path, cols, rows):
    out = OUT / path.parent.relative_to(SAMPLE) / f"{path.stem}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in cols})
    print(f"{path.name:45} -> {out.relative_to(OUT.parent).as_posix()}  rows={len(rows):4} cols={len(cols)}")


def snake(name):
    s = re.sub(r"[.\s\-]+", "_", name)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    return re.sub(r"_+", "_", s).strip("_").lower()


def blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def clean(v):
    return None if blank(v) else (v.strip() if isinstance(v, str) else v)


def to_bool(v):
    if blank(v):
        return None
    s = str(v).strip().lower()
    return "true" if s == "true" else "false" if s == "false" else s


TS_FORMATS = ["%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M"]


def to_ts(v):
    if blank(v):
        return None
    s = str(v).strip()
    s = re.sub(r"( UTC|\+00(:?00)?)$", "", s)
    for fmt in TS_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return to_date(s) or s


def to_date(v):
    if blank(v):
        return None
    s = str(v).strip()[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return None


def to_num(v):
    if blank(v):
        return None
    s = str(v).strip().replace(",", "")
    try:
        f = float(s)
    except ValueError:
        return None
    return str(int(f)) if f.is_integer() and "." not in s else s


def split_product_key(key):
    """'Brand_Chocolate-Chocolate_SB_Indulge' -> (brand, sub_brand)."""
    if blank(key) or "-" not in key:
        return None, None
    brand, sub = key.split("-", 1)
    return brand, sub


def brand_from_sub(sub):
    """'Chocolate_SB_Indulge' -> 'Brand_Chocolate'."""
    return f"Brand_{sub.split('_SB_')[0]}" if sub and "_SB_" in sub else None


def norm_email(e):
    return e.strip().lower() if isinstance(e, str) and e.strip() else None


# ---------------------------------------------------------------- source repairs
def fix_contact_rows(header, rows):
    """Most contact rows have 55 fields vs a 56-column header: an empty field in the
    phone/assistant block is missing. Re-insert it at AssistantPhone."""
    i = header.index("AssistantPhone")
    return [r[:i] + [""] + r[i:] if len(r) == len(header) - 1 else r for r in rows]


def fix_user_address(u):
    """Most salesforce_user rows have the lowercase address fields shifted by one:
    city<-state code, state<-postal code, country<-latitude, latitude<-longitude,
    longitude<-geocode accuracy (true city/country lost). A shifted row is detected
    by a numeric 'country'; correctly aligned rows are passed through."""
    if to_num(u.get("country")) is None:
        return {
            "city": clean(u.get("city")), "state": clean(u.get("state")), "country": clean(u.get("country")),
            "postal_code": None, "latitude": to_num(u.get("latitude")), "longitude": to_num(u.get("longitude")),
        }
    return {
        "city": None, "country": None,
        "state": clean(u.get("city")),
        "postal_code": clean(u.get("state")),
        "latitude": to_num(u.get("country")),
        "longitude": to_num(u.get("latitude")),
    }


# ---------------------------------------------------------------- load sources
p_contact = find("contact_", ".csv")
p_user = find("salesforce_user_", ".json")
p_order = find("salesforce_order_", ".csv")
p_pega = find("pega_data_", ".csv")
p_social = find("social_interactions_", ".csv")
p_trends = find("google_trends_", ".csv")
p_click = find("clickstream_events_", ".ndjson")

ch, cr = read_csv(p_contact)
contacts = [dict(zip(ch, r)) for r in fix_contact_rows(ch, cr)]
users = json.loads(p_user.read_text(encoding="utf-8"))

# customer crosswalks (contact id / email -> customer_id)
contact_to_cust, email_to_cust = {}, {}
for c in contacts:
    if c.get("OwnerId"):
        contact_to_cust[c["Id"]] = c["OwnerId"]
        if norm_email(c.get("Email")):
            email_to_cust[norm_email(c["Email"])] = c["OwnerId"]
for u in users:
    if u.get("contactid"):
        contact_to_cust.setdefault(u["contactid"], u["Id"])
    if norm_email(u.get("email")):
        email_to_cust.setdefault(norm_email(u["email"]), u["Id"])


def norm_contact_id(v):
    """Order uses '00380000001CN35' for contact '00380000001C035'."""
    m = re.match(r"^(0038\d+C)N?(\d+)$", v or "")
    return m.group(1) + m.group(2).zfill(3) if m else v


# ---------------------------------------------------------------- contact
cols = ["customer_id", "salutation", "first_name", "middle_name", "last_name", "suffix", "full_name",
        "gender", "title", "department", "birthdate", "lead_source", "description",
        "email", "phone", "mobile_phone", "home_phone", "other_phone",
        "has_opted_out_of_email", "do_not_call", "has_opted_out_of_fax",
        "email_bounced_reason", "email_bounced_date",
        "mailing_street", "mailing_city", "mailing_state", "mailing_postal_code", "mailing_country",
        "mailing_latitude", "mailing_longitude",
        "other_street", "other_city", "other_state", "other_postal_code", "other_country",
        "is_deleted", "created_date", "last_modified_date", "last_activity_date", "last_viewed_date"]
rows = []
for c in contacts:
    rows.append({
        "customer_id": clean(c["OwnerId"]), "salutation": clean(c["Salutation"]),
        "first_name": clean(c["FirstName"]), "middle_name": clean(c["MiddleName"]),
        "last_name": clean(c["LastName"]), "suffix": clean(c["Suffix"]), "full_name": clean(c["Name"]),
        "gender": clean(c["Gender"]), "title": clean(c["Title"]), "department": clean(c["Department"]),
        "birthdate": to_date(c["Birthdate"]), "lead_source": clean(c["LeadSource"]),
        "description": clean(c["Description"]), "email": clean(c["Email"]), "phone": clean(c["Phone"]),
        "mobile_phone": clean(c["MobilePhone"]), "home_phone": clean(c["HomePhone"]),
        "other_phone": clean(c["OtherPhone"]),
        "has_opted_out_of_email": to_bool(c["HasOptedOutOfEmail"]), "do_not_call": to_bool(c["DoNotCall"]),
        "has_opted_out_of_fax": to_bool(c["HasOptedOutOfFax"]),
        "email_bounced_reason": clean(c["EmailBouncedReason"]), "email_bounced_date": to_ts(c["EmailBouncedDate"]),
        "mailing_street": clean(c["MailingStreet"]), "mailing_city": clean(c["MailingCity"]),
        "mailing_state": clean(c["MailingState"]), "mailing_postal_code": clean(c["MailingPostalCode"]),
        "mailing_country": clean(c["MailingCountry"]), "mailing_latitude": to_num(c["MailingLatitude"]),
        "mailing_longitude": to_num(c["MailingLongitude"]),
        "other_street": clean(c["OtherStreet"]), "other_city": clean(c["OtherCity"]),
        "other_state": clean(c["OtherState"]), "other_postal_code": clean(c["OtherPostalCode"]),
        "other_country": clean(c["OtherCountry"]),
        "is_deleted": to_bool(c["IsDeleted"]), "created_date": to_ts(c["CreatedDate"]),
        "last_modified_date": to_ts(c["LastModifiedDate"]), "last_activity_date": to_date(c["LastActivityDate"]),
        "last_viewed_date": to_ts(c["LastViewedDate"]),
    })
write_csv(p_contact, cols, rows)

# ---------------------------------------------------------------- salesforce_user
# Street / PostalCode (title case) are dropped: they hold one Boston address for
# every user (leading zero lost) and contradict the lowercase address block.
cols = ["customer_id", "full_name", "first_name", "last_name", "email", "phone", "mobile_phone",
        "city", "state", "postal_code", "country", "latitude", "longitude",
        "user_type", "is_active", "has_call_center", "created_date", "last_login_date"]
rows = []
for u in users:
    r = {
        "customer_id": clean(u["Id"]), "full_name": clean(u.get("name")),
        "first_name": clean(u.get("firstname")), "last_name": clean(u.get("lastname_1")),
        "email": clean(u.get("email")), "phone": clean(u.get("phone")), "mobile_phone": clean(u.get("mobilephone")),
        "user_type": clean(u.get("UserType")), "is_active": to_bool(u.get("IsActive")),
        "has_call_center": "false" if blank(u.get("CallCenterId")) else "true",
        "created_date": to_ts(u.get("CreatedDate")), "last_login_date": to_ts(u.get("LastLoginDate")),
    }
    r.update(fix_user_address(u))
    rows.append(r)
write_csv(p_user, cols, rows)

# ---------------------------------------------------------------- salesforce_order
oh, orr = read_csv(p_order)
cols = ["order_number", "customer_id", "product_key", "brand", "sub_brand", "order_type", "status",
        "total_amount", "created_date", "effective_date", "end_date", "activated_date", "last_modified_date",
        "last_viewed_date", "is_deleted", "is_reduction_order", "has_original_order",
        "billing_street", "billing_city", "billing_state", "billing_postal_code", "billing_country",
        "billing_latitude", "billing_longitude",
        "shipping_street", "shipping_city", "shipping_state", "shipping_postal_code", "shipping_country",
        "shipping_latitude", "shipping_longitude"]
rows = []
for r in (dict(zip(oh, x)) for x in orr):
    brand, sub = split_product_key(r["description"])
    rows.append({
        "order_number": clean(r["ordernumber"]),
        "customer_id": contact_to_cust.get(norm_contact_id(r["customerauthorizedbyid"])),
        "product_key": clean(r["description"]), "brand": brand, "sub_brand": sub,
        "order_type": clean(r["type"]), "status": clean(r["status"]), "total_amount": to_num(r["totalamount"]),
        "created_date": to_date(r["createddate"]), "effective_date": to_date(r["effectivedate"]),
        "end_date": to_date(r["enddate"]), "activated_date": to_ts(r["activateddate"]),
        "last_modified_date": to_ts(r["lastmodifieddate"]), "last_viewed_date": to_ts(r["lastvieweddate"]),
        "is_deleted": to_bool(r["isdeleted"]), "is_reduction_order": to_bool(r["isreductionorder"]),
        "has_original_order": "false" if blank(r["originalorderid"]) else "true",
        **{f"{t}_{f}": (to_num(r[f"{t}{f.replace('_', '')}"]) if f in ("latitude", "longitude")
                        else clean(r[f"{t}{f.replace('_', '')}"]))
           for t in ("billing", "shipping")
           for f in ("street", "city", "state", "postal_code", "country", "latitude", "longitude")},
    })
write_csv(p_order, cols, rows)

# ---------------------------------------------------------------- pega
ph, pr = read_csv(p_pega)
cols = ["service_request_id", "customer_id", "created_date", "contact_channel", "contact_channel_detail",
        "product_key", "brand", "sub_brand", "sector", "product_kic_num", "plant_location", "lot_number",
        "shop_point", "reason_type", "reason_category", "reason_code", "verbatim",
        "consumer_first_name", "consumer_last_name", "consumer_email", "consumer_phone",
        "consumer_city", "consumer_state"]
rows, seen = [], set()
for r in (dict(zip(ph, x)) for x in pr):
    key = tuple(r.values())
    if key in seen:          # drop exact duplicate rows only
        continue
    seen.add(key)
    addr = clean(r["consumer_address"]) or ""
    m = re.match(r"^(.*)\s+([A-Z]{2})$", addr)
    rows.append({
        "service_request_id": clean(r["service_request_id"]),
        "customer_id": email_to_cust.get(norm_email(r["consumer_email"])),
        "created_date": to_date(r["service_request_created_on"]),
        "contact_channel": clean(r["contact_origin_l1_desc"]), "contact_channel_detail": clean(r["contact_origin_l2_desc"]),
        "product_key": clean(r["product_description"]), "brand": clean(r["product_brand"]),
        "sub_brand": clean(r["product_sub_brand"]), "sector": clean(r["sector"]),
        "product_kic_num": clean(r["product_kic_num"]), "plant_location": clean(r["plant_location"]),
        "lot_number": clean(r["lot_number"]), "shop_point": clean(r["shop_point_description"]),
        "reason_type": clean(r["reason_code_level_0"]), "reason_category": clean(r["reason_code_category"]),
        "reason_code": clean(r["reason_code"]), "verbatim": clean(r["verbatim"]),
        "consumer_first_name": clean(r["consumer_first_name"]), "consumer_last_name": clean(r["consumer_last_name"]),
        "consumer_email": clean(r["consumer_email"]), "consumer_phone": clean(r["consumer_phone"]),
        "consumer_city": m.group(1) if m else (addr or None), "consumer_state": m.group(2) if m else None,
    })
write_csv(p_pega, cols, rows)

# ---------------------------------------------------------------- social
sh, sr = read_csv(p_social)
metrics = ["author_followers", "mentions", "earned_engagement", "likes", "comments", "shares", "replies",
           "retweets", "saves", "total_reactions", "views", "reach", "overall_reach", "potential_reach",
           "distinct_users", "followers"]
cols = ["social_post_id", "brand", "sub_brand", "platform", "post_type", "source_subtype", "perspective",
        "sentiment_label", "sentiment_score", "country", "city", "state", "gender", "hashtags", "hashtag_count",
        "author_name", "author_verified", "title", "message", "created_at", "ingested_at"] + metrics
rows = []
for r in (dict(zip(sh, x)) for x in sr):
    m = re.search(r"/synthetic/([^/]+)/", r["permalink"] or "")
    sub = m.group(1) if m else None
    city, _, state = (r["city"] or "").partition(",")
    tags = [t for t in (r["hashtags"] or "").split(",") if t.strip()]
    row = {
        "social_post_id": clean(r["post_id"]), "brand": brand_from_sub(sub), "sub_brand": sub,
        "platform": clean(r["platform"]), "post_type": clean(r["post_type"]),
        "source_subtype": clean(r["source_subtype"]), "perspective": clean(r["perspective"]),
        "sentiment_label": clean(r["sentiment_label"]), "sentiment_score": to_num(r["snt_score"]),
        "country": clean(r["country"]), "city": clean(city), "state": clean(state), "gender": clean(r["gender"]),
        "hashtags": "|".join(t.strip() for t in tags) or None, "hashtag_count": str(len(tags)),
        "author_name": clean(r["author_name"]), "author_verified": to_bool(r["author_verified"]),
        "title": clean(r["title"]), "message": clean(r["message"]),
        "created_at": to_ts(r["created_at"]), "ingested_at": to_ts(r["ingested_at"]),
    }
    row.update({k: to_num(r[k]) for k in metrics})
    rows.append(row)
write_csv(p_social, cols, rows)

# ---------------------------------------------------------------- google trends
th, tr = read_csv(p_trends)
cols = ["keyword", "market_code", "category", "month", "trend_score", "search_volume_index", "magnitude"]
rows = []
for r in (dict(zip(th, x)) for x in tr):
    try:
        month = datetime.strptime(r["date"].strip(), "%b %Y").strftime("%Y-%m-01")
    except ValueError:
        month = clean(r["date"])
    rows.append({"keyword": clean(r["keyword"]), "market_code": clean(r["market_code"]),
                 "category": clean(r["category"]), "month": month, "trend_score": to_num(r["trend_score"]),
                 "search_volume_index": to_num(r["search_volume_index"]), "magnitude": to_num(r["magnitude"])})
write_csv(p_trends, cols, rows)

# ---------------------------------------------------------------- clickstream (flatten)
# Fixed column order; key/value arrays are pivoted generically so new keys are kept.
KV_PREFIX = {"userProperties": "user", "eventProperties": "event", "pageProperties": "page_prop"}
DROP = {"user_id", "customer_id_raw", "ga_client_id", "rd_user_id", "user_userid", "session_content",
        "event_social_message_id", "page_page_hostname", "page_environment", "page_page_url",
        "consents_vendors", "consents_purposes"}
RENAME = {
    "event_ts": "event_ts", "ingestion_ts": "ingestion_ts",
    "session_start_time": "session_start_ts", "session_source": "traffic_source", "session_medium": "traffic_medium",
    "session_campaign": "campaign", "session_first_page": "landing_page", "session_first_time_user": "is_first_time_user",
    "page_page_title": "page_title", "page_page_referrer": "page_referrer", "page_page_path": "page_path",
    "page_page_language": "page_language", "page_page_load_time": "page_load_time_sec",
    "page_page_content_type": "page_content_type", "page_page_name": "page_name",
    "device_browserversion": "device_browser_version",
    "event_product_id": "product_sub_brand", "event_product_name": "product_name",
    "device_device_type": "device_type", "event_product_family": "product_brand",
    "event_order_product_key": "product_key", "event_category": "product_category",
    "page_prop_brand": "brand", "page_prop_sub_brand": "sub_brand", "page_prop_category": "page_category",
    "page_prop_market": "market", "consents_status": "consent_status",
}
recs = []
for line in p_click.read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    e = json.loads(line)
    flat = {}
    for k, v in e.items():
        if k in KV_PREFIX:
            for kv in v or []:
                flat[f"{KV_PREFIX[k]}_{snake(kv['key'])}"] = kv.get("value")
        elif isinstance(v, dict):
            for k2, v2 in v.items():
                flat[f"{snake(k)}_{snake(k2)}"] = v2
        else:
            name = {"customerId": "customer_id_raw", "eventCategory": "event_type_category"}.get(k, snake(k))
            flat[name] = v
    flat["customer_id"] = flat.get("user_userid")
    consents = e.get("consents") or {}
    flat["analytics_consented"] = any(p.get("isConsented") for p in consents.get("purposes", [])
                                      if p.get("id") == "purpose-analytics")
    out = {}
    for k, v in flat.items():
        if k in DROP:
            continue
        k = RENAME.get(k, k)
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, float) and v.is_integer() and k.startswith("device_screen"):
            v = int(v)
        if isinstance(v, float) and k == "page_load_time_sec":
            v = round(v, 3)
        if k.endswith("_ts"):
            v = to_ts(v)
        out[k] = v
    recs.append(out)

front = ["event_id", "visit_id", "customer_id", "event_ts", "ingestion_ts", "event_name", "event_type_category",
         "event_hit_count", "session_start_ts", "is_first_time_user", "traffic_source", "traffic_medium", "campaign",
         "landing_page", "brand", "sub_brand", "page_category", "market",
         "product_key", "product_brand", "product_sub_brand", "product_name", "product_category",
         "event_price", "event_quantity", "event_search_term", "event_results_count",
         "event_social_post_id", "event_social_platform", "event_page_type", "event_page_section",
         "page_name", "page_title", "page_path", "page_referrer", "page_content_type", "page_language",
         "page_load_time_sec"]
seen_cols = list(dict.fromkeys(k for r in recs for k in r))
cols = [c for c in front if c in seen_cols] + [c for c in seen_cols if c not in front]
# make column names a bit friendlier
pretty = {"event_price": "price", "event_quantity": "quantity", "event_search_term": "search_term",
          "event_results_count": "search_results_count", "event_social_post_id": "social_post_id",
          "event_social_platform": "social_platform", "event_page_type": "page_type",
          "event_page_section": "page_section", "event_type_category": "event_category",
          "event_hit_count": "event_hit_count"}
recs = [{pretty.get(k, k): v for k, v in r.items()} for r in recs]
cols = [pretty.get(c, c) for c in cols]
write_csv(p_click, cols, recs)
