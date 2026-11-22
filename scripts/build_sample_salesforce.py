"""Generate the Salesforce Contact / User raw samples and the HS01 seed manifest (client cpg_demo).

Inputs (stable, versioned):
  data/seed/cpg_demo_people.csv          who the 100 people are (ids, names, emails, phones, addresses)
  raw source contracts                   column order + delivery encoding
Outputs:
  data/sample/.../contact_261119_1.csv        Salesforce Contact extract (CSV)
  data/sample/.../salesforce_user_261119_1.json Salesforce User extract (JSON array)
  data/seed/seed_manifest.csv                 persona + HS01 role per Contact (ground truth, never a model input)

Seeded with a fixed random seed: same inputs -> byte-identical outputs.

Design
  * 9 personas across the 100 Contacts (the 10th, unknown_or_anonymous_visitor, has no Contact by definition).
  * HS01 roles: positive (declared balance + treats, preferences changed recently, US), negative_control
    (restriction-only, treats-only, or balance + treats changed long ago), ambiguous with HS04
    (balance + values / sustainability language, changed recently). Salesforce alone never decides a role:
    declared preferences are one weak signal; behaviour comes from web / orders / Pega.
  * Every HS01-seeded Contact has a consumer login so its web behaviour can be linked.
  * Cross-source links kept: consumer User.Id = the person's login_user_id (already referenced by clickstream),
    Contact.Id and emails unchanged (orders, Pega).
  * A few deliberate source defects are kept as test cases (listed in DEFECTS and printed), only on
    background (role none) records so data-quality tests never mask HS01 signal tests.

Usage: python scripts/build_sample_salesforce.py
"""
import csv, json, random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RNG = random.Random(20261119)
EXTRACT = datetime(2026, 11, 19, 2, 0, 0)
CLIENT = "cpg_demo"
DIR = "consumer/user_management/salesforce/user_directory"
CONTRACT = ROOT / "data_model" / "data_schema" / "raw" / DIR
SAMPLE = ROOT / "data" / "sample" / DIR
PEOPLE = ROOT / "data" / "seed" / "cpg_demo_people.csv"
MANIFEST = ROOT / "data" / "seed" / "seed_manifest.csv"

INTEGRATION_USER, SERVICE_AGENT, ADMIN_USER, SERVICE_AGENT_2 = (
    "00580000001A001", "00580000001A003", "00580000001A900", "00580000001A901")
BUCKET_ACCOUNT = "00180000001BKT1"
CONSUMER_PROFILE, INTERNAL_PROFILE = "00e80000001P010", "00e80000001P001"

PERSONAS = {  # persona: count
    "loyal_premium_buyer": 12, "promotion_driven_family_shopper": 14, "digital_first_new_customer": 12,
    "health_and_wellness_seeker": 14, "indulgence_seeker": 12, "lapsed_customer": 10,
    "socially_influenced_prospect": 8, "brand_advocate": 8, "at_risk_customer": 10,
}
HS01 = {  # (persona, role): count
    ("health_and_wellness_seeker", "positive"): 6, ("indulgence_seeker", "positive"): 5, ("loyal_premium_buyer", "positive"): 4,
    ("health_and_wellness_seeker", "negative_control"): 4, ("indulgence_seeker", "negative_control"): 3,
    ("promotion_driven_family_shopper", "negative_control"): 3,
    ("health_and_wellness_seeker", "ambiguous"): 2, ("loyal_premium_buyer", "ambiguous"): 2, ("brand_advocate", "ambiguous"): 2,
}
DEFECTS = {"column_shift_rows": 5, "missing_country_code_rows": 4, "malformed_account_rows": 2,
           "legacy_lead_source_rows": 8, "user_address_shift_rows": 3, "user_postal_zero_lost_rows": 3,
           "user_name_mismatch_rows": 2}

BIRTH = {"digital_first_new_customer": (1996, 2004), "socially_influenced_prospect": (1997, 2005),
         "promotion_driven_family_shopper": (1982, 1992), "loyal_premium_buyer": (1962, 1980),
         "health_and_wellness_seeker": (1978, 1996), "indulgence_seeker": (1975, 1998), "lapsed_customer": (1970, 1995),
         "brand_advocate": (1972, 1994), "at_risk_customer": (1968, 1992)}
CREATED = {"digital_first_new_customer": (date(2026, 1, 5), date(2026, 6, 20)),
           "socially_influenced_prospect": (date(2025, 9, 1), date(2026, 5, 30))}
CREATED_DEFAULT = (date(2023, 2, 1), date(2025, 6, 30))
LEAD = {"digital_first_new_customer": ["Website Signup", "Social"], "socially_influenced_prospect": ["Social"],
        "brand_advocate": ["Referral", "Website Signup"], "promotion_driven_family_shopper": ["Promotion", "Retail Partner"],
        "loyal_premium_buyer": ["Website Signup", "Retail Partner", "Referral"], "lapsed_customer": ["Promotion", "Website Signup"],
        "at_risk_customer": ["Website Signup", "Promotion", "Customer Care"],
        "health_and_wellness_seeker": ["Website Signup", "Sampling Event", "Social"],
        "indulgence_seeker": ["Website Signup", "Social", "Sampling Event"]}
LEGACY_LEAD = ["Web", "Partner Referral", "Trade Show", "External Referral"]
PREFS = {  # background (role none) declared preferences per persona
    "loyal_premium_buyer": [["premium"], ["premium", "treats"]], "promotion_driven_family_shopper": [["value"], ["value", "treats"]],
    "digital_first_new_customer": [["high_protein"], ["natural_ingredients"], []], "health_and_wellness_seeker": [["low_sugar"], ["high_protein", "natural_ingredients"]],
    "indulgence_seeker": [["treats"], ["treats", "premium"]], "lapsed_customer": [["value"], []], "socially_influenced_prospect": [[], ["treats"]],
    "brand_advocate": [["premium", "treats"], ["sustainability"]], "at_risk_customer": [["value"], ["low_sugar"]]}
CATS = {"health_and_wellness_seeker": [["cookies"], ["beauty"]], "indulgence_seeker": [["chocolate"], ["chocolate", "cookies"]],
        "loyal_premium_buyer": [["chocolate"], ["chocolate", "beauty"]], "brand_advocate": [["cookies", "chocolate"]],
        "promotion_driven_family_shopper": [["cookies"], ["cookies", "chocolate"]]}
HOUSEHOLD = {"promotion_driven_family_shopper": [("family_young_children", 4, "established_family"), ("family_teens", 5, "established_family"), ("family_young_children", 3, "new_parent")],
             "digital_first_new_customer": [("single", 1, "young_professional"), ("shared", 3, "student"), ("couple", 2, "young_professional")],
             "socially_influenced_prospect": [("single", 1, "student"), ("shared", 4, "young_professional")],
             "loyal_premium_buyer": [("couple", 2, "pre_retirement"), ("empty_nester", 2, "pre_retirement"), ("couple", 2, "established_family")]}
HOUSEHOLD_DEFAULT = [("couple", 2, "established_family"), ("single", 1, "young_professional"), ("family_teens", 4, "established_family"), ("empty_nester", 2, "pre_retirement")]
TZ = {"America/Los_Angeles": {"CA", "WA", "OR", "NV"}, "America/Phoenix": {"AZ"}, "America/Denver": {"CO", "UT", "NM"},
      "America/Chicago": {"TX", "IL", "MN", "MO", "WI", "LA", "NE", "TN"}, "America/Vancouver": {"BC"}, "America/Toronto": {"ON", "QC"}}


def rdate(a, b):
    return a + timedelta(days=RNG.randint(0, (b - a).days))


def rdt(a, b):
    d = rdate(a, b)
    return datetime(d.year, d.month, d.day, RNG.randint(7, 21), RNG.choice([0, 15, 30, 45]), RNG.randint(0, 59))


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else ""


def sfdt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S.000000 UTC") if dt else None


def tz_for(state):
    return next((tz for tz, states in TZ.items() if state in states), "America/New_York")


people = list(csv.DictReader(PEOPLE.open(encoding="utf-8")))
contact_cols = json.loads((CONTRACT / "contact.schema.json").read_text())["x-column-order"]
user_cols = json.loads((CONTRACT / "salesforce_user.schema.json").read_text())["x-column-order"]
taken = {p["login_user_id"] for p in people}
assert not taken & {INTEGRATION_USER, SERVICE_AGENT, ADMIN_USER, SERVICE_AGENT_2}, "internal user id collides with a consumer login id"

# ---------------------------------------------------------------- personas and HS01 roles
order = people[:]
RNG.shuffle(order)
assign = []
for persona, n in PERSONAS.items():
    assign += [persona] * n
for p, persona in zip(order, assign):
    p["persona"], p["role"] = persona, "none"
for (persona, role), n in HS01.items():
    pool = [p for p in order if p["persona"] == persona and p["role"] == "none"]
    for p in pool[:n]:
        p["role"] = role

# ---------------------------------------------------------------- contacts
none_people = [p for p in people if p["role"] == "none"]
pick = lambda k: set(p["contact_id"] for p in RNG.sample(none_people, DEFECTS[k]))  # defects only on background rows, never on HS01 seeds
legacy = set(p["contact_id"] for p in RNG.sample(none_people, DEFECTS["legacy_lead_source_rows"]))
shift_rows, no_cc_rows, bad_acct_rows = pick("column_shift_rows"), pick("missing_country_code_rows"), pick("malformed_account_rows")
deleted_row = RNG.choice(none_people)["contact_id"]
undisclosed = set(p["contact_id"] for p in RNG.sample(people, 2))

contacts, users = [], []
for i, p in enumerate(people, 1):
    persona, role = p["persona"], p["role"]
    c = {k: "" for k in contact_cols}
    by, ey = BIRTH[persona]
    created = rdt(*CREATED.get(persona, CREATED_DEFAULT))
    if p["contact_id"] in legacy:
        created = rdt(date(2023, 2, 1), date(2023, 12, 20))
    country_code = "US" if p["mailing_country"] == "USA" else "CA"
    updates = [created]

    # declared preferences by HS01 role (the only HS01 evidence Salesforce holds)
    if role == "positive":
        prefs = ["balanced_lifestyle", "treats"] + RNG.choice([[], ["premium"], ["natural_ingredients"]])
        pref_at = rdt(date(2026, 3, 10), date(2026, 6, 25))
        country_code, p["mailing_country"] = ("US", "USA") if country_code == "CA" else (country_code, p["mailing_country"])
    elif role == "negative_control":
        variant = RNG.choice(["restriction_only", "treats_only", "balance_treats_old"])
        p["variant"] = variant
        prefs = {"restriction_only": ["low_sugar", "high_protein"], "treats_only": ["treats"],
                 "balance_treats_old": ["balanced_lifestyle", "treats"]}[variant]
        pref_at = rdt(date(2024, 6, 1), date(2025, 6, 30))
    elif role == "ambiguous":
        prefs = ["balanced_lifestyle", "sustainability", "natural_ingredients"]
        pref_at = rdt(date(2026, 3, 10), date(2026, 6, 25))
    else:
        prefs = RNG.choice(PREFS[persona])
        pref_at = rdt(max(created.date(), date(2024, 1, 1)), date(2026, 9, 30)) if prefs else None
    if pref_at and pref_at < created:
        pref_at = created + timedelta(days=RNG.randint(1, 30))
    if pref_at:
        updates.append(pref_at)
    cats = RNG.choice(CATS.get(persona, [["cookies"], ["chocolate"], []]))
    if role in ("positive", "ambiguous") and not set(cats) & {"cookies", "chocolate"}:
        cats = ["cookies"] if RNG.random() < 0.5 else ["chocolate"]

    htype, hsize, stage = RNG.choice(HOUSEHOLD.get(persona, HOUSEHOLD_DEFAULT))
    stage_at = None
    if stage == "new_parent":
        stage_at = rdate(date(2025, 10, 1), date(2026, 8, 31))
        updates.append(datetime(stage_at.year, stage_at.month, stage_at.day, 12))

    # loyalty
    loy = {"member": "false", "tier": "", "status": "", "enrolled": None, "status_at": None}
    if persona in ("loyal_premium_buyer", "brand_advocate"):
        loy.update(member="true", tier=RNG.choice(["gold", "gold", "silver"]), status="active")
    elif persona == "at_risk_customer":
        loy.update(member="true", tier=RNG.choice(["bronze", "silver"]), status="active")
    elif persona == "lapsed_customer":
        loy.update(member="true", tier=RNG.choice(["bronze", "silver", "none"]), status=RNG.choice(["lapsed", "lapsed", "cancelled"]))
    elif persona == "promotion_driven_family_shopper" and RNG.random() < 0.5:
        loy.update(member="true", tier="bronze", status="active")
    if loy["member"] == "true":
        loy["enrolled"] = rdate(created.date(), min(created.date() + timedelta(days=200), date(2026, 6, 30)))
        loy["status_at"] = (rdt(date(2025, 3, 1), date(2025, 12, 31)) if loy["status"] in ("lapsed", "cancelled")
                            else rdt(loy["enrolled"], date(2026, 9, 30)))
        updates.append(loy["status_at"])

    # consent
    opt_in = "false" if persona == "lapsed_customer" and RNG.random() < 0.5 else ("true" if RNG.random() < 0.85 else "false")
    opt_in_at = rdt(created.date(), date(2026, 10, 31))
    updates.append(opt_in_at)
    opted_out_email = "true" if opt_in == "false" and RNG.random() < 0.6 else "false"
    channel = "app" if persona in ("digital_first_new_customer", "socially_influenced_prospect") else RNG.choice(["email", "email", "sms"])
    if opt_in == "false":
        channel = "none"

    last_mod = max(updates) + timedelta(minutes=RNG.randint(1, 600))
    if last_mod > EXTRACT:
        last_mod = EXTRACT - timedelta(hours=3)

    c.update({
        "Id": p["contact_id"], "AccountId": "00180000001AC130" if p["contact_id"] in bad_acct_rows else BUCKET_ACCOUNT,
        "OwnerId": INTEGRATION_USER, "IndividualId": f"0PK80000001I{i:03d}", "Name": p["full_name"],
        "Salutation": p["salutation"], "FirstName": p["first_name"], "MiddleName": p["middle_name"], "LastName": p["last_name"],
        "Suffix": p["suffix"], "Gender": "Undisclosed" if p["contact_id"] in undisclosed else p["gender"],
        "Birthdate": rdate(date(by, 1, 1), date(ey, 12, 28)).isoformat(),
        "LeadSource": RNG.choice(LEGACY_LEAD) if p["contact_id"] in legacy else RNG.choice(LEAD[persona]),
        "Email": p["email"], "Phone": p["phone"], "MobilePhone": p["mobile_phone"],
        "HomePhone": p["phone"].replace("-555-0", "-555-7") if RNG.random() < 0.1 else "",
        "HasOptedOutOfEmail": opted_out_email, "DoNotCall": "true" if RNG.random() < 0.08 else "false",
        "MailingStreet": p["mailing_street"], "MailingCity": p["mailing_city"], "MailingState": p["mailing_state"],
        "MailingPostalCode": p["mailing_postal_code"],
        "MailingCountry": ("United States" if RNG.random() < 0.1 else "USA") if country_code == "US" else "Canada",
        "MailingLatitude": p["mailing_latitude"], "MailingLongitude": p["mailing_longitude"], "MailingGeocodeAccuracy": "Address",
        "IsDeleted": "true" if p["contact_id"] == deleted_row else "false",
        "CreatedDate": iso(created), "CreatedById": INTEGRATION_USER, "LastModifiedDate": iso(last_mod),
        "LastModifiedById": INTEGRATION_USER, "SystemModstamp": iso(last_mod),
        "LastActivityDate": rdate(date(2026, 1, 1), date(2026, 11, 15)).isoformat() if RNG.random() < 0.3 else "",
        "MailingStateCode": p["mailing_state"], "MailingCountryCode": "" if p["contact_id"] in no_cc_rows else country_code,
        "Declared_Preferences__c": ";".join(prefs), "Preferences_Updated_Date__c": iso(pref_at),
        "Preferred_Category__c": ";".join(cats), "Household_Type__c": htype, "Household_Size__c": str(hsize),
        "Life_Stage__c": stage, "Life_Stage_Updated_Date__c": stage_at.isoformat() if stage_at else "",
        "Loyalty_Member__c": loy["member"], "Loyalty_Tier__c": loy["tier"], "Loyalty_Status__c": loy["status"],
        "Loyalty_Enrolled_Date__c": loy["enrolled"].isoformat() if loy["enrolled"] else "",
        "Loyalty_Status_Updated_Date__c": iso(loy["status_at"]),
        "Marketing_Opt_In__c": opt_in, "Marketing_Opt_In_Date__c": iso(opt_in_at), "Preferred_Channel__c": channel,
    })
    if RNG.random() < 0.03 and opted_out_email == "false":
        c["EmailBouncedReason"], c["EmailBouncedDate"] = "Mailbox full", iso(rdt(date(2026, 2, 1), date(2026, 10, 31)))
    p["created"], p["country_code"], p["contact"] = created, country_code, c
    contacts.append(c)

# ---------------------------------------------------------------- users
# people who already had a web login in the original clickstream keep one (frozen in the people seed;
# never read from the generated clickstream, which itself depends on this output)
clickstream_linked = {p["login_user_id"] for p in people if p.get("web_user_id")}
registered = [p for p in people if p["login_user_id"] in clickstream_linked or p["role"] != "none"
              or (p["persona"] != "socially_influenced_prospect" and RNG.random() < 0.45)]
reg_ids = {p["contact_id"] for p in registered}
addr_shift = set(p["contact_id"] for p in RNG.sample([p for p in registered if p["role"] == "none"], DEFECTS["user_address_shift_rows"]))
zip_rows = [p for p in registered if p["mailing_postal_code"].startswith("0") and p["role"] == "none"]
zip_lost = set(p["contact_id"] for p in zip_rows[:DEFECTS["user_postal_zero_lost_rows"]])
mismatch = [p["contact_id"] for p in RNG.sample([p for p in registered if p["role"] == "none"], DEFECTS["user_name_mismatch_rows"])]
by_cid = {p["contact_id"]: p for p in people}


def base_user():
    u = {k: None for k in user_cols}
    for k in user_cols:
        if k.startswith("UserPermissions") or k.startswith("EmailPreferences"):
            u[k] = "false"
    u["Address"] = {"street": None, "state": None, "postalCode": None, "city": None, "longitude": None,
                    "country": None, "latitude": None, "geocodeAccuracy": None}
    u["EmailEncodingKey"] = "UTF-8"
    u["ForecastEnabled"] = "false"
    u["ReceivesInfoEmails"] = u["ReceivesAdminInfoEmails"] = "false"
    u["IsProfilePhotoActive"] = u["IsExtIndicatorVisible"] = "false"
    u["DigestFrequency"], u["DefaultGroupNotificationFrequency"] = "N", "N"
    return u


for p in registered:
    c, persona = p["contact"], p["persona"]
    u = base_user()
    created = p["created"] + timedelta(days=0 if persona == "digital_first_new_customer" else RNG.randint(0, 120), minutes=RNG.randint(5, 300))
    if persona == "lapsed_customer":
        last_login = rdt(date(2025, 2, 1), date(2025, 11, 30))
    elif persona == "at_risk_customer":
        last_login = rdt(date(2026, 4, 1), date(2026, 7, 31))
    else:
        last_login = rdt(date(2026, 9, 15), date(2026, 11, 18))
    last_login = max(last_login, created + timedelta(hours=1))
    lm = max(created, last_login - timedelta(days=RNG.randint(0, 60))) + timedelta(minutes=7)
    cid = p["contact_id"]
    src = by_cid[RNG.choice([x for x in mismatch if x != cid])] if cid in mismatch else p
    alias = (p["first_name"][0] + p["last_name"]).lower().replace("-", "").replace(" ", "")[:8]
    u.update({
        "Id": p["login_user_id"], "Username": p["email"].lower() + ".cpgdemo", "Alias": alias,
        "CommunityNickname": f"{p['first_name'].lower()}{int(p['login_user_id'][-3:]):03d}",
        "UserType": "PowerCustomerSuccess" if c["Loyalty_Tier__c"] == "gold" else "CspLitePortal",
        "ProfileId": CONSUMER_PROFILE, "AccountId": c["AccountId"],
        "IsActive": "false" if persona == "lapsed_customer" and RNG.random() < 0.6 else "true",
        "LastLoginDate": sfdt(last_login), "LastPasswordChangeDate": sfdt(created + timedelta(minutes=2)),
        "NumberOfFailedLogins": str(RNG.choice([0, 0, 0, 0, 1, 2])),
        "TimeZoneSidKey": tz_for(p["mailing_state"]),
        "LocaleSidKey": "en_US" if p["country_code"] == "US" else ("fr_CA" if p["mailing_state"] == "QC" else "en_CA"),
        "LanguageLocaleKey": "fr" if p["mailing_state"] == "QC" else "en_US",
        "CreatedDate": sfdt(created), "CreatedById": INTEGRATION_USER, "LastModifiedDate": sfdt(lm),
        "LastModifiedById": INTEGRATION_USER, "SystemModstamp": sfdt(lm),
        "LastName": p["last_name"], "Street": p["mailing_street"],
        "PostalCode": p["mailing_postal_code"].lstrip("0") if cid in zip_lost else p["mailing_postal_code"],
        "GeocodeAccuracy": "Address",
        "attributes": {"type": "User", "url": f"/services/data/v60.0/sobjects/User/{p['login_user_id']}"},
        "email": src["email"].lower(), "phone": src["phone"], "mobilephone": src["mobile_phone"],
        "firstname": src["first_name"], "lastname_1": src["last_name"], "name": src["full_name"],
        "city": src["mailing_city"], "state": src["mailing_state"],
        "country": "United States" if p["country_code"] == "US" else "Canada",
        "latitude": src["mailing_latitude"], "longitude": src["mailing_longitude"], "contactid": cid,
    })
    if cid in addr_shift:  # lower-case address block shifted one place (source defect kept as a test case)
        u.update({"state": p["mailing_postal_code"], "city": p["mailing_state"], "country": p["mailing_latitude"],
                  "latitude": p["mailing_longitude"], "longitude": "Address"})
    users.append(u)

for uid, first, last, title, dept in [(INTEGRATION_USER, "Integration", "User", "System Integration", "IT"),
                                       (SERVICE_AGENT, "Priya", "Raman", "Consumer Care Agent", "Consumer Care"),
                                       (SERVICE_AGENT_2, "Tom", "Okafor", "Consumer Care Agent", "Consumer Care"),
                                       (ADMIN_USER, "Sam", "Lee", "CRM Administrator", "IT")]:
    u = base_user()
    created = datetime(2022, 11, 2, 9, 0) + timedelta(days=RNG.randint(0, 200))
    email = f"{first.lower()}.{last.lower()}@cpgdemo.example.com"
    u.update({
        "Id": uid, "Username": email + ".crm", "Alias": (first[0] + last).lower()[:8], "CommunityNickname": f"{first.lower()}.{last.lower()}",
        "UserType": "Standard", "ProfileId": INTERNAL_PROFILE, "UserRoleId": "00E80000001R001", "IsActive": "true",
        "EmployeeNumber": f"EMP{int(uid[-3:]):04d}", "Title": title, "Department": dept, "CompanyName": "CPG Demo Co",
        "CallCenterId": "04v80000001C001" if dept == "Consumer Care" else None,
        "LastLoginDate": sfdt(rdt(date(2026, 11, 10), date(2026, 11, 18))), "LastPasswordChangeDate": sfdt(created),
        "NumberOfFailedLogins": "0", "TimeZoneSidKey": "America/New_York", "LocaleSidKey": "en_US", "LanguageLocaleKey": "en_US",
        "CreatedDate": sfdt(created), "CreatedById": ADMIN_USER, "LastModifiedDate": sfdt(created + timedelta(days=30)),
        "LastModifiedById": ADMIN_USER, "SystemModstamp": sfdt(created + timedelta(days=30)), "LastName": last,
        "attributes": {"type": "User", "url": f"/services/data/v60.0/sobjects/User/{uid}"},
        "email": email, "firstname": first, "lastname_1": last, "name": f"{first} {last}", "country": "United States",
    })
    users.append(u)

# ---------------------------------------------------------------- write
SAMPLE.mkdir(parents=True, exist_ok=True)
with (SAMPLE / "contact_261119_1.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(contact_cols)
    ai = contact_cols.index("OtherPhone")
    for c in contacts:
        row = [c[k] for k in contact_cols]
        if c["Id"] in shift_rows:  # empty OtherPhone dropped -> later fields shift left (source defect)
            row = row[:ai] + row[ai + 1:]
        w.writerow(row)
users = [{k: u.get(k) for k in user_cols} for u in users]  # only columns this client's extract delivers
(SAMPLE / "salesforce_user_261119_1.json").write_text(json.dumps(users, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

UN, AU = "UN06", "AU02"
cols = ["client_id", "source_system", "source_object", "source_id", "use_case", "seed_role", "alternative_use_case",
        "seed_persona", "expected_understanding_need", "expected_brand_act", "notes"]
NOTE = {"positive": "Declared balance + treats, preferences changed Mar-Jun 2026, US. Seed convergent web / order / Pega behaviour.",
        "ambiguous": "Declared balance + sustainability / natural ingredients, changed Mar-Jun 2026: values alignment could be HS01 or HS04.",
        "restriction_only": "Negative control: restriction-only preferences (low sugar, high protein); no indulgence renegotiation.",
        "treats_only": "Negative control: treats only; no wellness tension.",
        "balance_treats_old": "Negative control: balance + treats declared but changed in 2024-25; no recent convergent behaviour to seed."}
other_sources = [r for r in csv.DictReader(MANIFEST.open(encoding="utf-8")) if r["source_system"] != "salesforce"] if MANIFEST.exists() else []
with MANIFEST.open("w", newline="", encoding="utf-8") as f:  # replaces only this generator's (salesforce) rows
    w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(other_sources)
    for p in sorted(people, key=lambda x: x["contact_id"]):
        role = p["role"]
        w.writerow({"client_id": CLIENT, "source_system": "salesforce", "source_object": "Contact", "source_id": p["contact_id"],
                    "use_case": "HS01" if role != "none" else "none", "seed_role": role,
                    "alternative_use_case": "HS04" if role == "ambiguous" else "", "seed_persona": p["persona"],
                    "expected_understanding_need": UN if role in ("positive", "ambiguous") else "",
                    "expected_brand_act": AU if role in ("positive", "ambiguous") else "",
                    "notes": NOTE.get(p.get("variant", role), "")})

roles = {}
for p in people:
    roles[p["role"]] = roles.get(p["role"], 0) + 1
print(f"contacts={len(contacts)} users={len(users)} (consumer={len(registered)}, internal=4) roles={roles}")
print(f"clickstream user ids kept: {len(clickstream_linked & {p['login_user_id'] for p in registered})}/{len(clickstream_linked - {None})}")
print("deliberate defects:", {**DEFECTS, "user_postal_zero_lost_rows": len(zip_lost), "deleted_contacts": 1})
