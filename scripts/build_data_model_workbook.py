"""Build the detailed CDF data model workbook from the repo's own metadata.

Everything in the workbook is read from the model files, so it never drifts from them:
  data_model/data_schema/**            seed, raw, harmonized, curated (domain + signals) schemas
  data_model/data_schema/schema_dictionary.csv
  data_model/mappings/cpg_demo/**      harmonize specs, raw->harmonized and harmonized->curated mappings, value maps
  data_model/domain_model/*/entities.json, data_model/signal_model/*.csv
  data_model/golden_model/*, data_model/quality/plausibility_rules.csv, datagen/realism.yaml, datagen/specs/*.yaml
Volumetrics are counted from the built data under data/. Version 2.0 adds the conceptual and business views (subject areas,
glossary, use cases, audiences, evidence lineage, data quality, standards, test coverage).

Scope: Salesforce Contact, User, Product2, Order, OrderItem and web clickstream. Pega, Sprinklr and Google Trends are
listed as parked and not detailed.

Usage: python scripts/build_data_model_workbook.py      -> data_model/CDF_Data_Model_Detailed.xlsx
"""
import csv, json, re, subprocess
from collections import defaultdict
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule

ROOT = Path(__file__).resolve().parent.parent
DM = ROOT / "data_model"
SCH = DM / "data_schema"
MAP = DM / "mappings" / "cpg_demo"
OUT = DM / "CDF_Data_Model_Detailed.xlsx"
VERSION = "2.0"
AS_OF = date.today().isoformat()
DOC_URL = "https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak"
CLIENT = "cpg_demo"

rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig")))
js = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
rel = lambda p: Path(p).relative_to(ROOT).as_posix()

try:
    COMMIT = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    BRANCH = subprocess.run(["git", "-C", str(ROOT), "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
except OSError:
    COMMIT, BRANCH = "", ""

# ============================================================================ scope and source inventory
RAW_IN_SCOPE = {  # raw/harmonized table -> (source system label, source object, short description)
    "contact": ("Salesforce", "Contact", "Consumer contacts: name, contact points, mailing address, consent flags, loyalty and self-declared profile fields."),
    "salesforce_user": ("Salesforce", "User", "Logins of the web shop / community, plus internal users. A login, not a person: links to Contact through ContactId."),
    "salesforce_product": ("Salesforce", "Product2", "Product catalogue at SKU level: brand, sub-brand, category, indulgence tier, pack size, claims."),
    "salesforce_order": ("Salesforce", "Order", "Consumer orders: buyer (BillToContactId), channel, status, amounts, promotion, web transaction reference."),
    "salesforce_order_item": ("Salesforce", "OrderItem", "Order lines: product, quantity, unit and list price, discount."),
    "clickstream_events": ("Web analytics", "event", "Web events with nested session, page, device, geo and consent blocks and key-value property lists."),
}
RAW_PARKED = {
    "pega_data": ("Pega", "service request", "Customer care service requests and complaints."),
    "google_trends": ("Google Trends", "search trend", "Search interest by keyword and market."),
    "social_interactions": ("Sprinklr", "social message", "Social listening posts and interactions."),
}
LINEAGE_COLS = ["client_id", "source_system", "source_object", "source_record_id", "as_of_date"]


def schema_files(layer):
    return sorted((SCH / layer).rglob("*.schema.json"))


def area_of(path, layer):
    parts = Path(path).relative_to(SCH / layer).parts
    return " / ".join(parts[:2]) if layer in ("raw", "harmonized") else parts[0]


schemas = {}  # (layer, table) -> (path, schema)
for layer in ("seed", "raw", "harmonized", "curated"):
    for p in schema_files(layer):
        s = js(p)
        schemas[(layer, s["title"])] = (p, s)

dictionary = rd(SCH / "schema_dictionary.csv")
dict_by = defaultdict(list)
for r in dictionary:
    dict_by[(r["layer"], r["dataset"])].append(r)

# ============================================================================ golden layer (proposed)
W = "window = last 3 complete months to as_of_date (signal model parameters)"
GOLDEN_TABLES = {
    "customer_360": ("One trusted row per customer: survived profile, reachability and consent flags, loyalty state, commerce and web summaries, Hidden Signal status.",
                     "one row per customer_id per as_of_date", "customer_id, as_of_date"),
    "customer_audience": ("Activation lists (e.g. HS01 positive) with the consent gate applied; what downstream tools pull.",
                          "one row per audience x customer_id x as_of_date", "audience_id, customer_id, as_of_date"),
    "customer_features": ("Wide feature set for models and analysis: every indicator's baseline, window and direction per customer.",
                          "one row per customer_id per as_of_date", "customer_id, as_of_date"),
}
# (table, column, type, pk, pii, group, source, rule) - read from the golden model (data_model/golden_model/fields.csv)
GOLDEN = [(r["table"], r["column"], r["type"], r["primary_key"] == "true", r["pii"], r["group"], r["source"], r["derivation"])
          for r in rd(DM / "golden_model" / "fields.csv")]
_gm = json.loads((DM / "golden_model" / "tables.json").read_text(encoding="utf-8"))["tables"]
GOLDEN_TABLES = {t: (v["description"], v["grain"], ", ".join(v["primary_key"])) for t, v in _gm.items()}
GOLDEN_BUILT = {t: (ROOT / "data" / "golden" / f"{t}.csv").exists() for t in GOLDEN_TABLES}

# ============================================================================ transformation rule catalogue
T_RULES = [  # id, scope, rule, definition
    ("T01", "Field", "trim", "Remove leading and trailing whitespace; empty string becomes null."),
    ("T02", "Field", "lower", "Lower-case the value."),
    ("T03", "Field", "upper", "Upper-case the value (codes such as currency)."),
    ("T04", "Field", "strip", "Remove a given character, e.g. '.' from salutations."),
    ("T05", "Field", "left", "Keep the first n characters, e.g. 15-character Salesforce ids from 18-character ids."),
    ("T06", "Field", "prefix", "Prepend a namespace, e.g. 'salesforce.contact_id:' for identity references."),
    ("T07", "Field", "keep_if", "Keep the value only when it matches a pattern; otherwise null."),
    ("T08", "Field", "map", "Translate source values to canonical values with a client value map (sheet Value Maps)."),
    ("T09", "Field", "to_bool", "Cast 'true'/'false' strings (any case) to boolean."),
    ("T10", "Field", "to_date", "Parse to an ISO date YYYY-MM-DD."),
    ("T11", "Field", "to_datetime_utc", "Parse any supported timestamp format and write ISO 8601 UTC 'YYYY-MM-DDThh:mm:ssZ'."),
    ("T12", "Field", "to_number", "Cast to decimal; thousands separators removed."),
    ("T13", "Field", "to_int", "Cast to integer."),
    ("T14", "Field", "to_string", "Cast a JSON number or boolean to text (e.g. numeric GA client ids)."),
    ("T15", "Field", "e164", "Normalize phone numbers to E.164; 10-digit numbers take the client default country (US)."),
    ("T16", "Field", "is_not_null", "true when the source value is present (e.g. bounced flag from a bounce date)."),
    ("D01", "Dataset", "rename", "Source field names become snake_case target names; explicit renames in the harmonize spec win."),
    ("D02", "Dataset", "exclude / exclude_groups", "Drop named fields or whole field groups (User preference, permission, profile, email-settings flags)."),
    ("D03", "Dataset", "flatten", "Nested objects become <block>_<field> columns; key-value lists become <list>_<key> columns."),
    ("D04", "Dataset", "distinct_on", "Collapse exact duplicate deliveries of the same record id (clickstream eventId)."),
    ("D05", "Dataset", "repair: realign_short_rows", "Contact rows with one field fewer than the header get an empty OtherPhone inserted so later fields return to their columns."),
    ("D06", "Dataset", "defaults", "Client defaults used by field rules, e.g. e164_country = US."),
    ("D07", "Dataset", "load metadata", "Every harmonized row carries client_id and as_of_date (extract date of the raw file)."),
    ("D08", "Dataset", "standardized copy", "Where a canonical value differs from the source value, harmonized keeps the source column and adds a standardized one (e.g. page_content_group and content_group)."),
    ("C01", "Curated", "template id", "Deterministic entity ids '<source_system>:<source_object>:<record id>[:suffix]'."),
    ("C02", "Curated", "constant", "A fixed value for the emitted rows, e.g. channel = email."),
    ("C03", "Curated", "coalesce", "First non-null of several source columns."),
    ("C04", "Curated", "condition (when)", "Emit a row only when the condition holds, e.g. email is not null."),
    ("C05", "Curated", "explode", "One row per value of a ';'-separated multi-value field."),
    ("C06", "Curated", "distinct_on", "One row per distinct key, optionally preferring rows where another column is not null."),
    ("C07", "Curated", "lineage", "Engine adds client_id, source_system, source_object, source_record_id, as_of_date to every row."),
    ("C08", "Curated", "identity resolution", "identity_link rows are merged per identifier into customer_identity_map and resolved to a customer_id; customer_registry keeps one row per customer."),
    ("C09", "Curated", "signal derivation", "Signal tables aggregate curated domain tables per customer and month; indicators and evidence rules come from catalogues (sheet Signal Catalog)."),
    ("G01", "Golden", "survivorship", "Per attribute: source priority (Contact > User lowercase block > web), then most recent, then most complete; the winning source is recorded."),
    ("G02", "Golden", "consent gate", "Reachability is usable for activation only when the matching consent flag is true; 'unknown' is not consent."),
]
T_ID = {r[2]: r[0] for r in T_RULES}
APPLIES = {
    "D01": "all harmonized tables", "D02": "salesforce_user (flag groups, lastname_1); clickstream_events (customerId)",
    "D03": "clickstream_events", "D04": "clickstream_events (eventId)", "D05": "contact (missing OtherPhone)",
    "D06": "contact, salesforce_user (e164_country = US)", "D07": "all harmonized tables", "D08": "contact, salesforce_user, salesforce_order, clickstream_events",
    "C07": "all curated domain tables", "C08": "customer_identity_map, customer_registry", "C09": "all curated signal tables",
    "G01": "customer_360", "G02": "customer_360, customer_audience",
}


def tname(t):
    return t if isinstance(t, str) else next(iter(t))


def tstr(t):
    if isinstance(t, str):
        return t
    k, v = next(iter(t.items()))
    return f"{k}({v})"


def render(expr):
    """Readable text, source fields and rule ids of a mapping expression."""
    if expr is None:
        return "", [], []
    if "const" in expr:
        return f"constant {json.dumps(expr['const'])}", [], ["C02"]
    if "coalesce" in expr:
        parts = [render(e) for e in expr["coalesce"]]
        return "first non-null of: " + " | ".join(p[0] for p in parts), sum((p[1] for p in parts), []), ["C03"] + sum((p[2] for p in parts), [])
    if "template" in expr:
        fields = re.findall(r"\{([^}]+)\}", expr["template"])
        return f"template '{expr['template']}'", [f for f in fields if not f.startswith("$")], ["C01"]
    src = expr.get("from", "")
    ts = expr.get("transform", []) or []
    txt = src + ("" if not ts else " -> " + " -> ".join(tstr(t) for t in ts))
    return txt, [src] if src else [], [T_ID[tname(t)] for t in ts if tname(t) in T_ID]


def render_when(c):
    if not c:
        return ""
    if "not_null" in c:
        return f"{c['not_null']} is not null"
    if "any_not_null" in c:
        return "any of " + ", ".join(c["any_not_null"]) + " is not null"
    if "equals" in c:
        return f"{c['equals']['field']} = '{c['equals']['value']}'"
    if "any" in c:
        return " OR ".join(render_when(x) for x in c["any"])
    if "all" in c:
        return " AND ".join(render_when(x) for x in c["all"])
    return json.dumps(c)


def snake(name):
    n = re.sub(r"__c$", "", name)
    n = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", n)
    n = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", n)
    return re.sub(r"[^a-z0-9]+", "_", n.lower()).strip("_")


# ============================================================================ build rows
# ---- raw -> harmonized
pii_raw = {(r["dataset"], r["column_name"]): r["pii"] for r in dictionary if r["layer"] == "raw"}
raw_cols = {t: [r for r in dict_by[("raw", t)]] for t in RAW_IN_SCOPE}
harm_spec = {js(p)["dataset"]: js(p) for p in MAP.glob("harmonized/*/*.harmonize.json")}
r2h, used_raw, harm_types = [], defaultdict(set), {}
for t in RAW_IN_SCOPE:
    p, s = schemas[("harmonized", t)]
    for col in s["x-column-order"]:
        pr = s["properties"][col]
        htype = pr.get("x-harmonized-type", "")
        harm_types[(t, col)] = htype
        raw_f = pr.get("x-raw-field")
        std = pr.get("x-standardization")
        text, srcs, rules = render(std) if std else ("", [], [])
        for sf in srcs:
            used_raw[t].add(sf)
        if raw_f:
            used_raw[t].add(raw_f)
        kinds = []
        source = raw_f or (srcs[0] if srcs else "")
        if not source:
            kinds, text, rules = ["Load metadata"], "added by the harmonize engine", ["D07"]
        else:
            if "." in source or "{" in source or "[" in source:
                kinds.append("Flattened"); rules = ["D03"] + rules
            if not raw_f:
                kinds.append("Standardized copy"); rules = ["D08"] + rules
            elif snake(source) != col and "." not in source and "{" not in source:
                kinds.append("Renamed"); rules = ["D01"] + rules
            names = [tname(x) for x in (std or {}).get("transform", [])]
            if "map" in names:
                kinds.append("Value mapped")
            if any(n in names for n in ("to_bool", "to_date", "to_datetime_utc", "to_number", "to_int", "to_string")):
                kinds.append("Type cast")
            if any(n in names for n in ("e164", "lower", "upper", "strip", "left", "keep_if")):
                kinds.append("Standardized")
            if not kinds:
                kinds.append("Direct")
        generic = re.sub(r"\[name=[^\]]+\]", "[]", source)  # consents.purposes[name=x].isConsented -> consents.purposes[].isConsented
        raw_row = next((r for r in raw_cols[t] if r["column_name"] in (source, generic)), None)
        if source and generic != source:
            used_raw[t].add(generic)
            kinds.insert(0, "Pivoted")
        r2h.append([t, source, (raw_row["sf_type"] or raw_row["json_type"]) if raw_row else "", t, col, htype,
                    ", ".join(kinds), text, ", ".join(dict.fromkeys(rules)), (raw_row["pii"] or "none") if raw_row else "none",
                    pr.get("description", "")])
NOT_CARRIED_WHY = {
    "Address": "Not carried: compound field; its parts (street, city, state, postal code, country, latitude, longitude) are carried",
    "attributes": "Not carried: Salesforce REST envelope, not a business field",
    "consents.purposes[].id": "Not carried: the purpose list is pivoted into consent_<purpose> booleans",
    "consents.purposes[].name": "Not carried: the purpose list is pivoted into consent_<purpose> booleans",
    "consents.vendors[].id": "Not carried: vendor-level consent not used",
    "consents.vendors[].isConsented": "Not carried: vendor-level consent not used",
    "consents.vendors[].name": "Not carried: vendor-level consent not used",
    "eventCategory": "Not carried: harmonized event_category is taken from eventProperties{category} (review)",
}
for t in RAW_IN_SCOPE:
    spec = harm_spec.get(t, {})
    ex, exg = set(spec.get("exclude", [])), set(spec.get("exclude_groups", []))
    for r in raw_cols[t]:
        if r["column_name"] in used_raw[t]:
            continue
        if r["column_name"] in NOT_CARRIED_WHY:
            why = NOT_CARRIED_WHY[r["column_name"]]
        elif r["column_name"] in ex:
            why = "Excluded by harmonize spec"
        elif r["group"] in exg:
            why = f"Excluded: '{r['group']}' field group"
        else:
            why = "Not carried"
        r2h.append([t, r["column_name"], r["sf_type"] or r["json_type"], "", "", "", "Not carried", why, "D02" if why.startswith("Excluded") else "",
                    r["pii"], r["description"]])

# ---- harmonized -> curated
cur_type = {(r["dataset"], r["column_name"]): r["sf_type"] or r["json_type"] for r in dictionary if r["layer"] == "curated"}
DOMAIN_OF = {}
for p in schema_files("curated"):
    DOMAIN_OF[js(p)["title"]] = Path(p).relative_to(SCH / "curated").parts[0]
h2c, mapped_cols, cur_up = [], defaultdict(set), defaultdict(set)
for f in sorted(MAP.glob("curated/*/*.mapping.json")):
    m = js(f)
    src_table = m["dataset"]
    for tgt in m["targets"]:
        ent = tgt["entity"]
        cur_up[ent].add(("Harmonized", src_table))
        for e in tgt["emit"]:
            cond = " | ".join(x for x in [e.get("label", ""), ("when " + render_when(e["when"])) if e.get("when") else "",
                                           (f"one row per value of {e['explode']['from']} split by '{e['explode']['separator']}'") if e.get("explode") else "",
                                           (f"distinct on {e['distinct_on'] if isinstance(e['distinct_on'], str) else e['distinct_on']['key']}") if e.get("distinct_on") else ""] if x)
            for col, expr in e["columns"].items():
                text, srcs, rules = render(expr)
                if e.get("when"): rules.append("C04")
                if e.get("explode"): rules.append("C05")
                if e.get("distinct_on"): rules.append("C06")
                kind = "Constant" if "const" in expr else "Generated id" if "template" in expr else "Derived" if ("coalesce" in expr or expr.get("transform")) else "Direct"
                mapped_cols[ent].add(col)
                h2c.append([src_table, ", ".join(dict.fromkeys(s for s in srcs if s)), DOMAIN_OF.get(ent, ""), ent, col, cur_type.get((ent, col), ""),
                            kind, text, cond, ", ".join(dict.fromkeys(rules))])
for ent in sorted(mapped_cols):
    for r in dict_by[("curated", ent)]:
        if r["column_name"] not in mapped_cols[ent] and r["column_name"] in LINEAGE_COLS:
            h2c.append(["(every source)", "", DOMAIN_OF.get(ent, ""), ent, r["column_name"], r["sf_type"] or r["json_type"], "Lineage",
                        "added by the curated engine", "", "C07"])
for ent in ("customer_identity_map", "customer_registry"):
    up = "identity_link" if ent == "customer_identity_map" else "customer_identity_map"
    cur_up[ent].add(("Curated", up))
    for r in dict_by[("curated", ent)]:
        h2c.append([f"curated.{up}", "", "customer", ent, r["column_name"], r["sf_type"] or r["json_type"], "Identity resolution",
                    r["description"], "", "C08"])

# ---- curated signals upstream
for (layer, t), (p, s) in schemas.items():
    if layer == "curated" and s.get("x-schema-kind") == "signal":
        for src in s.get("x-source-tables", []):
            if src.startswith("curated."):
                parts = src.split(".")
                if parts[1] == "intelligence":
                    continue
                cur_up[t].add(("Curated", parts[-1]))

# ============================================================================ table catalog
catalog = []  # layer, area, table, status, source system, source object, description, grain, pk, format, cadence, upstream, schema, built by
SEED_FEEDS = {"cpg_demo_people": ["contact", "salesforce_user", "clickstream_events"], "cpg_demo_products": ["clickstream_events"],
              "cpg_demo_skus": ["salesforce_product", "salesforce_order", "salesforce_order_item"], "seed_manifest": []}
SEED_BUILT_BY = {"cpg_demo_people": "datagen (emit.py)", "cpg_demo_products": "hand-maintained catalogue; read by datagen",
                 "cpg_demo_skus": "hand-maintained catalogue; read by datagen", "seed_manifest": "datagen (emit.py); read by the tests and validate_hs_evidence.py"}
up = defaultdict(list)
for t, (p, s) in sorted((k[1], v) for k, v in schemas.items() if k[0] == "seed"):
    catalog.append(["Seed", "seed", t, "Built", "synthetic", "", s["description"], s.get("x-grain", ""), ", ".join(s.get("x-primary-key", [])),
                    "CSV", "on demand", "", rel(p), SEED_BUILT_BY.get(t, "")])
for t, (sysl, obj, desc) in RAW_IN_SCOPE.items():
    p, s = schemas[("raw", t)]
    dl = s.get("x-delivery", {})
    up[("Raw", t)] = [f"Seed: {k}" for k, v in SEED_FEEDS.items() if t in v]
    catalog.append(["Raw", area_of(p, "raw"), t, "Built", sysl, obj, desc, f"one row per {obj} record as delivered",
                    ", ".join(s.get("x-primary-key", [])), f"{dl.get('format', '')} ({s.get('x-file-pattern', '')})", dl.get("cadence", ""),
                    "; ".join(up[("Raw", t)]), rel(p), "build_raw_contract.py (contract); datagen (synthetic extract)"])
for t, (sysl, obj, desc) in RAW_PARKED.items():
    p, s = schemas[("raw", t)]
    catalog.append(["Raw", area_of(p, "raw"), t, "Parked", sysl, obj, desc, "", "", s.get("x-file-format", ""), "", "", rel(p), "build_schema.py (inferred)"])
for t, (sysl, obj, desc) in RAW_IN_SCOPE.items():
    p, s = schemas[("harmonized", t)]
    catalog.append(["Harmonized", area_of(p, "harmonized"), t, "Built", sysl, obj, s.get("description", desc), s.get("x-grain", ""),
                    ", ".join(s.get("x-primary-key", [])), "CSV", "per raw extract", f"Raw: {t}", rel(p), "harmonize.py"])
ents = {}
for d in ("customer", "commerce", "engagement"):
    for name, e in js(DM / "domain_model" / d / "entities.json").get("entities", {}).items():
        ents[name] = e
for (layer, t), (p, s) in sorted(schemas.items(), key=lambda kv: (str(kv[1][0]))):
    if layer != "curated" or "intelligence" in str(p):
        continue
    kind = s.get("x-schema-kind")
    dom = DOMAIN_OF.get(t, "")
    desc = ents.get(t, {}).get("description") or s.get("description", "")
    grain = ents.get(t, {}).get("grain") or s.get("x-grain", "")
    upstream = "; ".join(f"{l}: {x}" for l, x in sorted(cur_up.get(t, [])))
    catalog.append(["Curated", dom, t, "Built", "", "", desc, grain, ", ".join(s.get("x-primary-key", [])), "CSV", "per build", upstream, rel(p),
                    "build_curated_signals.py" if kind == "signal" else "build_curated_domain.py"])
GOLDEN_UP = {"customer_360": "Curated: customer_registry; individual; contact_point; consent; loyalty_membership; login; sales_order; digital_session; digital_event; customer_purchase_monthly; customer_purchase_mix_monthly; customer_web_activity_monthly; customer_content_theme_monthly; customer_signal_change; hs_customer_evidence",
             "customer_audience": "Golden: customer_360; customer_need_state; Curated: hs_customer_evidence", "customer_features": "Curated: customer_signal_change; indicator catalogue",
             "customer_need_state": "Golden: customer_360; Curated: hs_customer_evidence; use case catalogue"}
for t, (desc, grain, pk) in GOLDEN_TABLES.items():
    built = GOLDEN_BUILT[t]
    catalog.append(["Golden", "customer", t, "Built" if built else "Proposed", "", "", desc, grain, pk, "CSV", "per build", GOLDEN_UP[t],
                    f"data_model/data_schema/golden/{t}.schema.json", "build_golden.py" if built else ""])
# downstream = inverse of upstream
down = defaultdict(list)
for row in catalog:
    cur_layer = None
    for chunk in row[11].split(";"):  # "Curated: a; b; Golden: c" - a layer label carries over to the names after it
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" in chunk:
            cur_layer, chunk = [x.strip() for x in chunk.split(":", 1)]
        if cur_layer:
            down[(cur_layer, chunk)].append(f"{row[0]}: {row[2]}")
for row in catalog:
    row.insert(12, "; ".join(sorted(set(down.get((row[0], row[2]), [])))))

# ============================================================================ column dictionary
coldict = []  # layer, area, table, #, column, type, source type, required, pk, references, pii, group, allowed, pattern, description, derivation, status
area_by_table = {(r[0], r[2]): r[1] for r in catalog}
in_scope_tables = {(r[0], r[2]) for r in catalog if r[3] != "Parked"}
LAYER_NAME = {"seed": "Seed", "raw": "Raw", "harmonized": "Harmonized", "curated": "Curated", "golden": "Golden"}
for r in dictionary:
    L = LAYER_NAME.get(r["layer"])
    if (L, r["dataset"]) not in in_scope_tables:
        continue
    if L == "Harmonized":
        typ, stype = harm_types.get((r["dataset"], r["column_name"]), r["json_type"]), ""
    elif L == "Raw":
        typ, stype = r["json_type"].replace("|null", ""), r["sf_type"]
    else:
        typ, stype = (r["sf_type"] or r["json_type"].replace("|null", "")), ""
    pii = r["pii"]
    if L == "Harmonized":
        src = next((x for x in r2h if x[3] == r["dataset"] and x[4] == r["column_name"]), None)
        pii = src[9] if src else ""
    coldict.append([L, area_by_table.get((L, r["dataset"]), ""), r["dataset"], int(r["column_position"]), r["column_name"], typ, stype,
                    "Y" if r["required"] == "True" else "N", "Y" if r["primary_key"] == "True" else "N", r["references"], pii, r["group"],
                    r["allowed_values"], r["pattern"], r["description"], r["derivation"], "Built"])


# ============================================================================ relationships
RELS = [  # layer, from table, from column(s), to table, to column(s), cardinality, join type, notes
    ("Raw", "salesforce_order", "BillToContactId", "contact", "Id", "many : 0..1", "Physical key", "18-character ids: compare the first 15 characters. Null = guest checkout."),
    ("Raw", "salesforce_order", "ShipToContactId", "contact", "Id", "many : 0..1", "Physical key", "As BillToContactId."),
    ("Raw", "salesforce_order", "OrderReferenceNumber", "clickstream_events", "eventProperties{transaction_id}", "1 : 0..1", "Business key", "Web orders only (Sales_Channel__c = web); links guest orders to the buying browser."),
    ("Raw", "salesforce_order_item", "OrderId", "salesforce_order", "Id", "many : 1", "Physical key", ""),
    ("Raw", "salesforce_order_item", "Product2Id", "salesforce_product", "Id", "many : 1", "Physical key", ""),
    ("Raw", "salesforce_user", "ContactId / contactid", "contact", "Id", "0..1 : 0..1", "Physical key", "External users only; the lowercase block's person does not always match the row."),
    ("Raw", "clickstream_events", "userProperties{userid}", "salesforce_user", "Id", "many : 0..1", "Physical key", "Present only when logged in."),
    ("Raw", "clickstream_events", "eventProperties{order_product_key}", "salesforce_product", "Product_Key__c", "many : many", "Conformed attribute", "Product key is sub-brand level; several SKUs share it."),
    ("Harmonized", "salesforce_order", "bill_to_contact_id", "contact", "contact_id", "many : 0..1", "Physical key", "First 15 characters (curated applies left(15))."),
    ("Harmonized", "salesforce_order", "order_reference_number", "clickstream_events", "event_transaction_id", "1 : 0..1", "Business key", "Web orders."),
    ("Harmonized", "salesforce_order_item", "order_id", "salesforce_order", "order_id", "many : 1", "Physical key", ""),
    ("Harmonized", "salesforce_order_item", "product_id", "salesforce_product", "product_id", "many : 1", "Physical key", ""),
    ("Harmonized", "salesforce_user", "contact_id", "contact", "contact_id", "0..1 : 0..1", "Physical key", ""),
    ("Harmonized", "clickstream_events", "login_user_id", "salesforce_user", "user_id", "many : 0..1", "Physical key", ""),
    ("Harmonized", "clickstream_events", "event_order_product_key", "salesforce_product", "product_key", "many : many", "Conformed attribute", ""),
    ("Curated", "sales_order_line", "order_id", "sales_order", "order_id", "many : 1", "Physical key", ""),
    ("Curated", "sales_order_line", "product_id", "product", "product_id", "many : 1", "Physical key", ""),
    ("Curated", "product_claim", "product_id", "product", "product_id", "many : 1", "Physical key", ""),
    ("Curated", "contact_point", "individual_id", "individual", "individual_id", "many : 1", "Physical key", ""),
    ("Curated", "consent", "individual_id", "individual", "individual_id", "many : 0..1", "Physical key", "Web consent has a browser subject_ref instead."),
    ("Curated", "profile_attribute", "individual_id", "individual", "individual_id", "many : 1", "Physical key", ""),
    ("Curated", "loyalty_membership", "individual_id", "individual", "individual_id", "many : 1", "Physical key", ""),
    ("Curated", "digital_event", "session_id", "digital_session", "session_id", "many : 1", "Physical key", ""),
    ("Curated", "sales_order", "buyer_ref", "customer_identity_map", "id_namespace : id_value", "many : 0..1", "Identity reference", "'salesforce.contact_id:<id>'."),
    ("Curated", "sales_order", "channel_order_ref", "digital_event", "transaction_ref", "1 : 0..1", "Business key", "Guest orders reach the browser that bought."),
    ("Curated", "digital_session", "browser_ref / login_ref / device_ref", "customer_identity_map", "id_namespace : id_value", "many : 0..1", "Identity reference", "customer_id is never stored on behaviour; anonymous history attaches once the browser is identified."),
    ("Curated", "digital_event", "browser_ref / login_ref", "customer_identity_map", "id_namespace : id_value", "many : 0..1", "Identity reference", ""),
    ("Curated", "identity_link", "id_namespace, id_value", "customer_identity_map", "id_namespace, id_value", "many : 1", "Physical key", "One link per observing source; the map merges them."),
    ("Curated", "customer_identity_map", "customer_id", "customer_registry", "customer_id", "many : 1", "Physical key", ""),
    ("Curated", "customer_* signal tables", "customer_id", "customer_registry", "customer_id", "many : 1", "Physical key", "All six signal tables."),
    ("Golden", "customer_360", "customer_id", "customer_registry", "customer_id", "1 : 1", "Physical key", "Per as_of_date."),
    ("Golden", "customer_audience", "customer_id, as_of_date", "customer_360", "customer_id, as_of_date", "many : 1", "Physical key", ""),
    ("Golden", "customer_features", "customer_id, as_of_date", "customer_360", "customer_id, as_of_date", "1 : 1", "Physical key", ""),
    ("Golden", "customer_need_state", "customer_id, as_of_date", "customer_360", "customer_id, as_of_date", "1 : 1", "Physical key", "Primary reading, confidence and alternative per customer."),
    ("Golden", "customer_need_state", "primary_use_case / alternative_use_case", "use_case_catalog", "use_case", "many : 0..1", "Reference", "Catalogue gives the Understanding Need and Brand Act."),
    ("Golden", "customer_audience", "audience_id", "audiences catalogue", "audience_id", "many : 1", "Reference", "data_model/golden_model/audiences.csv"),
    ("Curated", "customer_signal_change", "indicator_code", "indicator_catalog", "indicator_code", "many : 1", "Reference", "data_model/signal_model/indicator_catalog.csv"),
    ("Curated", "hs_customer_evidence", "evidence_code", "hs_evidence_catalog", "evidence_code", "many : 1", "Reference", "data_model/signal_model/hs_evidence_catalog.csv"),
    ("Curated", "digital_event", "content_topic", "content_topic_catalog", "content_topic", "many : 0..1", "Reference", "Gives the signal theme used by customer_content_theme_monthly."),
]

# ============================================================================ identity namespaces (from the curated identity_link mapping)
ns = {}
for f in sorted(MAP.glob("curated/*/*.mapping.json")):
    m = js(f)
    for tgt in m["targets"]:
        if tgt["entity"] != "identity_link":
            continue
        for e in tgt["emit"]:
            c = e["columns"]
            n = c.get("id_namespace", {}).get("const")
            if not n:
                continue
            d = ns.setdefault(n, {"type": c.get("id_type", {}).get("const", ""), "sources": set(), "from": set(), "label": e.get("label", "")})
            d["sources"].add(f"{m['source_system']} {m['source_object']}")
            d["from"].add(render(c.get("id_value", {}))[0])
ANCHORS = {"salesforce.contact_id": "Anchor for known customers (one customer per Contact)", "web.ga_client_id": "Anchor for anonymous visitors (one customer per browser until identified)"}
MATCH = {"email": "exact_email", "phone": "exact_phone", "salesforce.contact_id": "anchor"}
identity_rows = [[n, d["type"], ", ".join(sorted(d["sources"])), "; ".join(sorted(d["from"])), "Y" if n in ANCHORS else "N",
                  MATCH.get(n, "via_linked_record"), ANCHORS.get(n, d["label"])] for n, d in sorted(ns.items())]
RESOLUTION_STEPS = [
    ("1", "Collect", "Every mapping emits identity_link rows: one per identifier value per namespace per observing source object.", "identity_link"),
    ("2", "Normalize", "Identifier values are normalized (trim, lower-case email, E.164 phone, 15-character Salesforce ids); the raw value is kept in id_value_raw.", "identity_link"),
    ("3", "Anchor", "Each Contact Id anchors one known customer; a GA client id with no link to a Contact anchors one anonymous customer.", "customer_identity_map"),
    ("4", "Link", "Other identifiers resolve to an anchor through the record they were observed on (linked_via) or by exact email / phone match.", "customer_identity_map"),
    ("5", "Mint", "customer_id = 'cus_' + UUIDv5(namespace, client_id | anchor namespace | anchor value); same input gives the same id on every run.", "customer_identity_map"),
    ("6", "Survive ids", "First minted id wins and is never reused; on a merge the absorbed identifiers re-point to the surviving customer_id.", "customer_identity_map"),
    ("7", "Register", "One row per customer_id with its anchor, type (known / anonymous) and identifier counts.", "customer_registry"),
    ("8", "Consume", "Golden reads customer_id; it picks the trusted value per attribute (survivorship) but never re-resolves identity.", "customer_360"),
]

# ============================================================================ signal catalogue, value maps
indicators = rd(DM / "signal_model" / "indicator_catalog.csv")
evidence = rd(DM / "signal_model" / "hs_evidence_catalog.csv")
sig_params = js(DM / "signal_model" / "tables.json").get("parameters", {})
vmaps = js(MAP / "value_maps.json")["maps"]
map_users = defaultdict(set)
for row in r2h:
    for mname in re.findall(r"map\(([a-z0-9_]+)\)", row[7]):
        map_users[mname].add(f"{row[3]}.{row[4]}")
for row in h2c:
    for mname in re.findall(r"map\(([a-z0-9_]+)\)", row[7]):
        map_users[mname].add(f"{row[3]}.{row[4]}")
value_rows = []
for mname, mp in sorted(vmaps.items()):
    used = ", ".join(sorted(map_users.get(mname, []))) or "(not referenced by an in-scope mapping)"
    for k, v in mp.items():
        value_rows.append([mname, "(any other value)" if k == "_default" else k, "" if v is None else str(v), used])

# ============================================================================ decisions
DECISION_LOG = [
    ("Raw layer", "Raw = source contract as delivered: standard dictionary + client extension; defects documented, not baked in."),
    ("B2B fields", "Dropped from the cpg_demo extract (Contact 7 fields incl. fax consent, User 12); kept in the standard dictionary."),
    ("Seed ground truth", "Persona / scenario live in the seed manifest, outside raw; validation only."),
    ("Canonical basis", "Own lean model; each entity notes its Salesforce Data Cloud equivalent."),
    ("Grain", "One curated row per source record; identity resolution happens in the curated customer domain (identity_link -> customer_identity_map -> customer_registry); golden only consumes customer_id and picks the trusted value per attribute."),
    ("customer_id", "'cus_' + UUIDv5(client_id | anchor namespace | anchor value); first minted id wins, never reused."),
    ("Anchors", "cpg_demo: Contact.Id, then GA client id for anonymous visitors; social ids recorded but never resolved."),
    ("Loyalty", "Own entity loyalty_membership with status / tier history and tier_rank."),
    ("Household", "Deferred; self-declared household attributes suffice; Contact.AccountId reserved."),
    ("Consent", "Opt-out flag false = unknown, not opt-in; only Marketing_Opt_In__c yields opt_in."),
    ("User", "A login, not a person: feeds login + identity_link only."),
    ("Legacy values", "Old B2B lead sources mapped to canonical channels; unmatched = unknown; gender value Undisclosed kept."),
    ("Sample defects", "Kept only on background records so they never mask HS01 signal tests."),
    ("Scope", "Work continues on User, Contact, Product, Order and clickstream only; Pega, Sprinklr and Google Trends are parked."),
    ("Sequence", "Model first: contracts, signal and golden catalogues change before specs and data."),
    ("Golden scope", "Golden holds customer_360, customer_audience, customer_features and customer_need_state."),
    ("Identity location", "Option A: resolution stays in curated; golden consumes it."),
    ("Test data volume", "10 users per profile, 18 profiles: 170 known customers + 10 anonymous browsers, generated from one YAML spec per profile (datagen/)."),
    ("Seasonal baseline", "Seasonally adjusted indicators are judged on the change beyond the population median change for the same months; shares need at least 3 orders / units / sessions per period."),
    ("Evidence strength", "Each evidence code is core or supporting; 'supported' needs core web AND core orders evidence and no counter; supporting evidence never qualifies alone."),
    ("Need state", "customer_need_state: primary Hidden Signal (with Understanding Need and Brand Act), confidence high / medium / low / none, credible alternative; score = 2 x core + supporting; two supported readings = ambiguous, low."),
    ("Credible alternative", "An alternative reading counts only with core web evidence of its own; order changes are often shared between use cases, content tells them apart."),
    ("Audience gate", "An audience takes a customer only when its status column matches and the use case is primary with high or medium confidence."),
    ("Required evidence", "use_case_catalog.required_evidence is a brief guardrail: HS10 reads none (not even counter) without a recorded life-stage change."),
    ("Anonymous browsers", "Specs can declare identity.known = false (no Contact, User or orders); such browsers resolve to anonymous customers and are never activatable."),
    ("Parked sources", "Pega, Sprinklr and Google Trends harmonized files are frozen inputs; curated Trends tables are rebuilt by build_curated_synthetic.py. Trends data ends June 2026."),
    ("Reproducibility", "Every generated layer rebuilds from the specs alone and reproduces byte for byte; raw tests restore the full sample when they finish."),
]
OPEN_DECISIONS = [
    ("OD01", "Composable CDP - history", "Does harmonized append every daily extract, or keep a version history per record? as_of_date exists; the accumulation rule does not.", "Open"),
    ("OD02", "Composable CDP - load metadata", "Add source file, load id, ingested-at and record hash to every harmonized table?", "Open"),
    ("OD03", "Composable CDP - naming", "Organize raw and harmonized by client -> source system -> object with consistent names (e.g. salesforce__contact)?", "Open"),
    ("OD04", "Composable CDP - harmonized column rule", "Keep the standardized column of each pair, keys, audit timestamps and the deleted flag; drop raw duplicates and admin-only columns.", "Open"),
    ("OD05", "Composable CDP - sources", "After the schema is final: add marketing engagement, a separate consent source, or retail / loyalty receipts?", "Open"),
    ("OD06", "Folders", "Add a client level (data/raw/<client>/...) now or later (overlaps OD03).", "Open"),
    ("OD07", "User extract", "Also drop the 100 unused admin flag columns (165 -> 65 columns).", "Open"),
    ("OD08", "Markets", "Add GB customers to match the Google Trends control market, or keep GB market-level only.", "Open"),
    ("OD09", "Real client", "Confirm what the lowercase User field block is with the source owner.", "Open"),
    ("OD10", "Golden - scope", "Keep golden to customer_360 only, or add customer_audience and customer_features?", "Decided"),
    ("OD11", "Golden - identity wording", "Resolution in curated (A) or golden (B)?", "Decided"),
    ("OD12", "Test data volume", "Keep 50 customers or scale each profile? Decided: 10 users per profile (170 known + 10 anonymous).", "Decided"),
    ("OD13", "Golden - lifecycle", "Add a lifecycle column (new / active / lapsing / lapsed) to customer_360? P07 Drifting Away expects 'lapsed'.", "Open"),
    ("OD14", "Market evidence", "Bring Google Trends back in scope (series ends June 2026, so HS01 market evidence reads 'no market data')?", "Open"),
    ("OD15", "Validation volume", "Scale positive profiles toward the brief's 15-25 per scenario when use cases enter validation?", "Open"),
]

# ============================================================================ v2: conceptual and business views
import sys
sys.path.insert(0, str(ROOT))
import yaml
from datagen.model import load_profiles

SUBJECT_AREAS = [  # subject area, definition, entities (curated / golden), main sources, steward questions answered
    ("Customer & identity", "Who the customer is: people, how to reach them, what they allowed, what they told us, and how every identifier resolves to one customer.",
     "individual, contact_point, consent, profile_attribute, loyalty_membership, login, identity_link, customer_identity_map, customer_registry",
     "Salesforce Contact, User; clickstream (browser, login, consent)", "Who is this? Can we contact them? Which records are the same person?"),
    ("Commerce", "What is sold and bought: SKU catalogue with claims, orders and order lines across web, app and customer care.",
     "product, product_claim, sales_order, sales_order_line", "Salesforce Product2, Order, OrderItem", "What did they buy, when, through which channel, at what price?"),
    ("Engagement", "What the customer does online: visits and events, content read, searches, carts.",
     "digital_session, digital_event", "Web analytics clickstream", "What did they look at, search for, put in the cart?"),
    ("Customer signals", "Per-customer monthly facts, baseline-vs-window indicator changes and Hidden Signal evidence.",
     "customer_web_activity_monthly, customer_content_theme_monthly, customer_purchase_monthly, customer_purchase_mix_monthly, customer_signal_change, hs_customer_evidence",
     "Curated domain tables + signal catalogues", "What changed for this customer, beyond the season, and what does it point to?"),
    ("Customer intelligence (golden)", "Consumption layer: the trusted customer view, need state, activation audiences and model features.",
     "customer_360, customer_need_state, customer_audience, customer_features", "Curated customer domain + curated signals + catalogues",
     "Which need state is this customer in, how sure are we, and who can be activated?"),
    ("Reference & catalogues", "Governed lists that drive the rules: content topics, value maps, indicators, evidence rules, use cases, audiences.",
     "content_topic_catalog, value_maps, indicator_catalog, hs_evidence_catalog, use_case_catalog, audiences", "data_model/ (version controlled)",
     "What does a value mean, and which rule uses it?"),
    ("Market intelligence (parked)", "Search interest by theme and market (Google Trends); not in the current scope.",
     "search_interest_monthly, search_interest_theme_monthly", "Google Trends (frozen harmonized input)", "Is the theme rising in the market?"),
]

GLOSSARY = [  # term, definition, where it lives
    ("Customer", "A person (known) or a browser not yet linked to a person (anonymous), identified by customer_id.", "curated.customer_registry"),
    ("Known customer", "A customer anchored on a Salesforce Contact.", "customer_registry.customer_type = known"),
    ("Anonymous customer", "A customer anchored on a GA client id that no Contact is linked to. Behaviour attaches to the person once the browser logs in.", "customer_registry.customer_type = anonymous"),
    ("Anchor", "The identifier a customer_id is minted from: Contact.Id for known customers, GA client id for anonymous ones.", "customer_identity_map"),
    ("Identity link", "One observation of an identifier (email, phone, login, browser, transaction) on one source record.", "curated.identity_link"),
    ("customer_id", "'cus_' + UUIDv5(client_id | anchor namespace | anchor value); stable across runs, never reused.", "all customer-level tables"),
    ("as_of_date", "The extract date a row describes; every curated and golden row carries it.", "lineage column"),
    ("Lineage columns", "client_id, source_system, source_object, source_record_id, as_of_date on every curated domain row.", "curated domain"),
    ("Baseline / window / current", "Months M-6..M-4, M-3..M-1 and M0 relative to as_of_date; indicators compare window with baseline.", "signal_model/tables.json"),
    ("Indicator", "A measure computed for baseline and window with a direction: new, rising, stable, declining, stopped, no_activity, insufficient_data.", "indicator_catalog, customer_signal_change"),
    ("Seasonal baseline", "The median change of comparable customers over the same months; seasonally adjusted indicators are judged on the excess change.", "customer_signal_change.expected_change / excess_change"),
    ("Hidden Signal (use case)", "A need-state change from the CPG Golden Signal Brief (HS01-HS10), read from converging evidence.", "use_case_catalog"),
    ("Evidence", "A rule over indicators or profile attributes that supports a Hidden Signal, or argues against it (counter evidence).", "hs_evidence_catalog, hs_customer_evidence"),
    ("Core / supporting evidence", "Core evidence is specific to the need; supporting evidence is common behaviour that adds confidence but never qualifies alone.", "hs_evidence_catalog.strength"),
    ("Counter evidence", "Evidence that the behaviour has another explanation (category exit, promotion, restriction); it makes the status 'counter'.", "hs_evidence_catalog.is_counter_evidence"),
    ("Status", "supported (core web + core orders, no counter), partial (some core), counter, none - per customer per use case.", "customer_360.hsNN_status"),
    ("Required evidence", "A brief guardrail: without it the use case reads none (HS10 requires a recorded life-stage change).", "use_case_catalog.required_evidence"),
    ("Need state", "The customer's primary Hidden Signal with its Understanding Need and Brand Act, confidence and credible alternative.", "golden.customer_need_state"),
    ("Confidence", "high (supported, no credible alternative), medium (alternative partial), low (two supported readings, or primary only partial), none.", "customer_need_state.confidence"),
    ("Credible alternative", "The next candidate reading that has core web evidence of its own.", "customer_need_state.alternative_use_case"),
    ("Understanding Need (UN)", "The consumer need behind a Hidden Signal in the brief (e.g. UN06 Values Alignment).", "use_case_catalog"),
    ("Brand Act (AU)", "How the brand should respond to the need (e.g. AU02 Permission Granting).", "use_case_catalog"),
    ("Audience", "An activation list for one use case; members pass the status and need-state gate.", "golden.customer_audience, audiences.csv"),
    ("Activatable", "A known customer with at least one usable channel (consent-gated).", "customer_audience.is_activatable"),
    ("Consent gate", "Reachability is usable only when the matching consent flag is true; unknown is not consent.", "rule G02"),
    ("Survivorship", "Choosing the trusted value per attribute across sources: priority, then recency, then completeness.", "rule G01"),
    ("Mix shift", "Total variation distance between the baseline and window mix of a basket or of content themes (0 = same, 1 = nothing in common).", "indicators basket_mix_shift, content_mix_shift"),
    ("Clear favourite", "The baseline category holding at least 60% of a customer's baseline units.", "customer_purchase_monthly.favourite_category_orders"),
    ("Signal theme", "The theme a content topic counts toward (treat_occasion, balance, wellness, restriction, values, self_care).", "content_topic_catalog"),
    ("Profile (seed profile)", "A designed customer type (P01-P18) with a spec that generates its synthetic customers and states the expected reading.", "datagen/specs/"),
    ("Quarantine", "Rows that fail their schema are written to _quarantine with the reason instead of the table.", "every build stage"),
]

use_cases = rd(DM / "signal_model" / "use_case_catalog.csv")
audiences = rd(DM / "golden_model" / "audiences.csv")
PROFILES = load_profiles()
seeded = defaultdict(list)
for pr in PROFILES:
    for uc in {pr.use_case, pr.alternative_use_case} - {None, "none"}:
        seeded[uc].append(f"{pr.profile_id} ({pr.role.replace('_', ' ')})")

# built data: volumetrics and golden results per profile
def count_rows(path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as fh:
            return sum(1 for _ in csv.DictReader(fh))
    if path.suffix == ".ndjson":
        return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    if path.suffix == ".json":
        d = json.loads(path.read_text(encoding="utf-8"))
        return len(d.get("records", d) if isinstance(d, dict) else d)
    return None


def data_file(layer, table_):
    base = {"Seed": ROOT / "data/seed", "Raw": ROOT / "data/sample", "Harmonized": ROOT / "data/harmonized",
            "Curated": ROOT / "data/curated", "Golden": ROOT / "data/golden"}[layer]
    pats = [f"{table_}_*"] if layer == "Raw" else [f"{table_}.csv"]
    hits = [f for pat in pats for f in base.rglob(pat) if "_quarantine" not in f.parts and f.suffix in (".csv", ".json", ".ndjson")]
    return sorted(hits)[0] if hits else None


volumetrics = []
for row in catalog:
    layer_, table_, status_ = row[0], row[2], row[3]
    f = data_file(layer_, table_) if status_ != "Parked" else None
    volumetrics.append([layer_, table_, status_, count_rows(f) if f else None, rel(f) if f else ""])

manifest = rd(ROOT / "data/seed/seed_manifest.csv") if (ROOT / "data/seed/seed_manifest.csv").exists() else []
idmap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd(ROOT / "data/curated/customer/customer_identity_map.csv")}
c360 = {r["customer_id"]: r for r in rd(ROOT / "data/golden/customer_360.csv")}
need = {r["customer_id"]: r for r in rd(ROOT / "data/golden/customer_need_state.csv")}
aud_members = defaultdict(set)
for r in rd(ROOT / "data/golden/customer_audience.csv"):
    aud_members[r["audience_id"]].add(r["customer_id"])
cust_of_profile = defaultdict(list)
for r in manifest:
    ns_ = "salesforce.contact_id" if r["source_object"] == "Contact" else "web.ga_client_id"
    c = idmap.get((ns_, r["source_id"]))
    if c:
        cust_of_profile[r["profile_id"]].append(c)


def summarise(values):
    from collections import Counter
    return ", ".join(f"{k} {v}" for k, v in sorted(Counter(values).items(), key=lambda kv: (-kv[1], kv[0])))


coverage = []
for pr in PROFILES:
    custs = cust_of_profile.get(pr.profile_id, [])
    uc = pr.use_case.lower() if pr.use_case not in ("none", None) else None
    status = summarise(c360[c][f"{uc}_status"] for c in custs if c in c360) if uc and custs and f"{uc}_status" in next(iter(c360.values())) \
        else "n/a (control: no use case)"
    reading = summarise(f"{need[c]['primary_use_case'] or '-'} {need[c]['confidence']}" for c in custs if c in need)
    in_aud = summarise(a for c in custs for a, m in aud_members.items() if c in m) or "none"
    exp_g = pr.expect.golden
    coverage.append([pr.profile_id, pr.name, pr.use_case, pr.alternative_use_case or "", pr.role.replace("_", " "), pr.users.count,
                     ", ".join(pr.expect.must_trigger), ", ".join(pr.expect.must_not),
                     "; ".join(f"{k} = {v}" for k, v in exp_g.items() if not str(v).startswith("!")),
                     status, reading, in_aud])

uc_rows = []
for u in use_cases:
    code = u["use_case"]
    aud = [a for a in audiences if a["use_case"] == code]
    uc_rows.append([code, u["name"], u["signal_type"], f"{u['understanding_need']} {u['understanding_need_name']}", f"{u['brand_act']} {u['brand_act_name']}",
                    None, None, None, u.get("required_evidence", ""), ", ".join(a["audience_id"] for a in aud), "; ".join(seeded.get(code, [])),
                    f"=COUNTIF('Golden Tables'!$A:$A,\"{code}\")" if False else None])

aud_rows = [[a["audience_id"], a["audience_name"], a["use_case"], a["profile_id"], f"{a['status_column']} = {a['status_value']}",
             "primary_use_case = use case AND confidence in (high, medium)", "known customer with a consent-gated channel", a["rule_version"],
             len(aud_members.get(a["audience_id"], ())), a["description"]] for a in audiences]

# evidence lineage: evidence -> indicator -> formula -> signal table.column -> derivation from the curated domain
sig_fields = {(r["table"], r["column"]): r for r in rd(DM / "signal_model" / "fields.csv")}
ind_by = {i["indicator_code"]: i for i in indicators}


def formula_columns(formula):
    m = re.fullmatch(r"(?:gap_return|mix_shift)\(([\w;]+), (\w+)\)", formula)
    if m:
        return [m.group(1).split(";")[0]] if formula.startswith("gap_return") else m.group(1).split(";") + [m.group(2)]
    cols = []
    for inner in re.findall(r"sum\(([^)]*)\)", formula):
        inner = inner.split(" where ")[0]
        cols += [x.strip() for x in inner.split("+")]
    return list(dict.fromkeys(cols))


lineage = []
for e in evidence:
    if e["evidence_source"] == "profile":
        attr = re.search(r"profile_attribute (\w+) has", e["rule"])
        lineage.append([e["use_case"], e["evidence_code"], e["strength"], "counter" if e["is_counter_evidence"] == "true" else "support",
                        e["evidence_source"], "(profile attribute)", e["rule"], "curated.customer.profile_attribute", attr.group(1) if attr else "",
                        "attribute_value with valid_from in the window", "Salesforce Contact"])
        continue
    if e["evidence_source"] == "market":
        lineage.append([e["use_case"], e["evidence_code"], e["strength"], "support", "market", "(market theme)", e["rule"],
                        "curated.intelligence.search_interest_theme_monthly", "theme_direction", "parked source", "Google Trends (parked)"])
        continue
    for code in [x for x in e["indicators"].split(";") if x]:
        ind = ind_by[code]
        for col in formula_columns(ind["formula"]):
            f_ = sig_fields.get((ind["source_table"], col), {})
            dom = "web analytics clickstream" if "web" in ind["source_table"] or "content" in ind["source_table"] else "Salesforce Order / OrderItem / Product2"
            lineage.append([e["use_case"], e["evidence_code"], e["strength"], "counter" if e["is_counter_evidence"] == "true" else "support",
                            e["evidence_source"], code, ind["formula"], f"curated.signals.{ind['source_table']}", col, f_.get("derivation", ""), dom])

plaus = rd(DM / "quality" / "plausibility_rules.csv")
realism = yaml.safe_load((ROOT / "datagen" / "realism.yaml").read_text(encoding="utf-8"))["benchmarks"]
dq_rows = [["Gate 1", "Raw", "Contract check", "all raw extracts", "error", "Every file matches its raw contract: columns, types, picklists, patterns, keys.", "build_raw_contract.py --check; datagen/raw_check.py"],
           ["Gate 2", "Raw", "Spec fidelity", "synthetic raw", "error", "Each generated user does what its spec says, recomputed from the raw files.", "datagen/tests/test_*_raw.py"]]
dq_rows += [[f"Gate 3 - {b['id']}", "Raw", "Realism benchmark", b["metric"], "error (99% interval outside range)",
             f"{b.get('why', '').rstrip('.')}. Expected {b['expect'][0]}-{b['expect'][1]}; at least {b.get('min_n', '')} observations.", "datagen/realism.yaml"] for b in realism]
dq_rows += [[f"Gate 4 - {r['rule_id']}", r["layer"].capitalize(), "Plausibility rule", r["tables"].replace(";", ", "), r["severity"], f"{r['rule']}. {r['why']}.",
             "data_model/quality/plausibility_rules.csv"] for r in plaus]
dq_rows += [["Schema", "Harmonized / Curated / Golden", "Schema validation + quarantine", "every table", "error",
             "Rows that fail type, required, enum, pattern or primary-key uniqueness go to _quarantine with the reason; the pipeline test requires zero.", "write_valid_and_quarantine (harmonize.py)"],
            ["Mapping", "Harmonized -> Curated", "Static mapping check", "every mapping", "error", "Every mapped source column exists in the harmonized schema and every target in the curated schema.", "check_mapping.py"],
            ["Gate 5", "All", "End-to-end expectations", "every profile user", "error", "Evidence that must / must not fire, golden status, need state and audience match each spec's expect block.", "datagen/tests/test_pipeline.py"],
            ["Rebuild", "All", "Reproducibility", "all generated data", "error", "Two full rebuilds from the specs are byte-identical.", "final regression"]]

STANDARDS = [  # area, standard, example
    ("Naming", "Tables and columns in snake_case; harmonized keeps source meaning with snake_case names; curated names are source-agnostic business names.", "Contact.MailingPostalCode -> mailing_postal_code -> contact_point.postal_code"),
    ("Naming", "Signal tables are customer_<subject>_<grain>; golden tables are customer_<purpose>.", "customer_purchase_monthly, customer_need_state"),
    ("Naming", "Use-case columns are hsNN_<measure>; evidence codes are HSNN_<SOURCE>_<MEANING>; counters are HSNN_COUNTER_<MEANING>.", "hs04_status, HS04_ORD_CLAIM_SHIFT"),
    ("Keys", "Curated entity ids are deterministic templates '<source_system>:<source_object>:<record id>[:suffix]'.", "salesforce:Contact:00380000P01U001"),
    ("Keys", "customer_id is minted only by identity resolution; behaviour rows hold identity references, never customer_id.", "digital_session.browser_ref = 'web.ga_client_id:<id>'"),
    ("Keys", "Every table declares a primary key; golden and signal keys include as_of_date or month.", "customer_360 (customer_id, as_of_date)"),
    ("Time", "All timestamps are ISO 8601 UTC with Z; dates are YYYY-MM-DD; months are YYYY-MM; local time is used only by the generator.", "2026-10-14T23:05:00Z"),
    ("Types", "Logical types: string, integer, number, boolean, date, datetime; booleans are true/false; money is a number in the order currency.", "total_amount 12.47"),
    ("Values", "Canonical values come from value maps or catalogues; unknown source values map to 'unknown' or 'other', never silently dropped.", "web_content_topic map"),
    ("Lineage", "Every curated domain row carries client_id, source_system, source_object, source_record_id, as_of_date.", "rule C07"),
    ("PII", "Columns are classed direct, quasi, sensitive or none; direct identifiers sit in clearly named columns so a masked view can hide them.", "email (direct), postal_code (quasi)"),
    ("Consent", "Absence of an opt-out is unknown, not consent; activation needs a true consent flag for the channel.", "can_email"),
    ("Layering", "Each layer reads only the layer below it; golden reads curated only; parked sources stay frozen.", "Layers sheet"),
    ("Change", "Model files are the source of truth; schemas, this workbook and the schema dictionary are generated, never edited by hand.", "scripts/build_*_schema.py, build_data_model_workbook.py"),
    ("Quality", "No stage may quarantine rows in the reference build; plausibility error rules stop the pipeline; warnings are reported.", "Data Quality sheet"),
]

# ============================================================================ workbook styling
F = "Arial"
NAVY, GREY, LINE = "1F3864", "595959", "D9D9D9"
LAYER_FILL = {"Seed": "EDEDED", "Raw": "FCE4D6", "Harmonized": "DDEBF7", "Curated": "E2EFDA", "Golden": "E4DFEC"}
STATUS_STYLE = {"Built": ("C6EFCE", "006100"), "Proposed": ("FFEB9C", "9C5700"), "Parked": ("EDEDED", "595959"),
                "Open": ("FFEB9C", "9C5700"), "Decided": ("C6EFCE", "006100")}
thin = Side(style="thin", color=LINE)
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
fill = lambda c: PatternFill("solid", start_color=c, end_color=c)
wb = Workbook()
wb.remove(wb.active)


def sheet(name, title, subtitle, tab=None):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws["A1"] = title
    ws["A1"].font = Font(name=F, size=16, bold=True, color=NAVY)
    ws["A2"] = subtitle
    ws["A2"].font = Font(name=F, size=10, italic=True, color=GREY)
    ws["A2"].alignment = Alignment(wrap_text=False)
    link = ws.cell(row=1, column=8, value="< README")
    if name != "README":
        link.hyperlink = "#'README'!A1"
        link.font = Font(name=F, size=9, color="0563C1", underline="single")
    else:
        link.value = None
    if tab:
        ws.sheet_properties.tabColor = tab
    return ws


def table(ws, headers, rows, widths, start=4, layer_col=None, status_col=None, wrap=(), freeze_cols=1, notes=None):
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=start, column=j, value=h)
        c.font = Font(name=F, size=10, bold=True, color="FFFFFF")
        c.fill = fill(NAVY)
        c.alignment = Alignment(vertical="center", wrap_text=True)
        c.border = BORDER
        if notes and h in notes:
            c.comment = Comment(notes[h], "CDF data model")
    ws.row_dimensions[start].height = 30
    for i, row in enumerate(rows, start + 1):
        for j, v in enumerate(row, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = Font(name=F, size=10)
            c.border = BORDER
            c.alignment = Alignment(vertical="top", wrap_text=(j - 1) in wrap)
        if layer_col is not None:
            lv = row[layer_col]
            if lv in LAYER_FILL:
                ws.cell(row=i, column=layer_col + 1).fill = fill(LAYER_FILL[lv])
        if status_col is not None:
            sv = row[status_col]
            if sv in STATUS_STYLE:
                bg, fg = STATUS_STYLE[sv]
                cc = ws.cell(row=i, column=status_col + 1)
                cc.fill, cc.font = fill(bg), Font(name=F, size=10, bold=True, color=fg)
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    last = start + max(len(rows), 1)
    ws.auto_filter.ref = f"A{start}:{get_column_letter(len(headers))}{last}"
    ws.freeze_panes = ws.cell(row=start + 1, column=freeze_cols + 1)
    ws.print_title_rows = f"{start}:{start}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return last


# ---------------------------------------------------------------- README (filled last, but created first so it is the first tab)
readme = sheet("README", "CDF Data Model", f"Composable data foundation for client {CLIENT}: seed -> raw -> harmonized -> curated -> golden. Generated from the repo model files.", NAVY)

# ---------------------------------------------------------------- Layers
ws = sheet("Layers", "Layers and rules", "What each layer is for, what it may and may not do, and where it lives.", "7F7F7F")
LAYERS = [
    ["Seed", "Generator input and ground truth for synthetic data. Not part of the pipeline.", "Stable people, products, SKUs; persona / HS role per record.",
     "Being read by harmonize, curated or golden; any HS answer in raw.", "one row per person / product / SKU / seeded record", "Seed keys (contact_id, product_key, product2_id)",
     "data/seed/", "data_model/data_schema/seed/", "catalogues hand-maintained; people and seed_manifest written by datagen"],
    ["Raw", "Each source extract exactly as delivered: the source contract.", "Source names, formats, nesting and documented defects.",
     "Renaming, fixing or enriching values.", "one row per source record per extract", "Source primary key (e.g. Id, eventId)",
     "data/sample/<area>/<system>/<object>/", "data_model/data_schema/raw/", "build_raw_contract.py; datagen (spec-driven generator)"],
    ["Harmonized", "One clean table per source object.", "Rename to snake_case, type casting, identifier normalization, value mapping, flattening, declarative repairs, dedup of exact duplicates, load metadata.",
     "Derived measures, joins across sources, business rules, merging people.", "one row per source record (latest extract)", "Source key renamed (e.g. contact_id) + client_id, as_of_date",
     "data/harmonized/<area>/<system>/<object>/", "data_model/data_schema/harmonized/", "harmonize.py (contract-driven engine)"],
    ["Curated - domain", "Source-agnostic business entities in three domains: customer, commerce, engagement; identity resolution in the customer domain.",
     "Entity ids, lineage columns, canonical values, identity references, identity resolution.", "Aggregations and scores; storing customer_id on behaviour rows.",
     "one row per source record (no merging)", "<system>:<object>:<record id> + lineage columns", "data/curated/<domain>/", "data_model/data_schema/curated/<domain>/",
     "build_curated_domain.py"],
    ["Curated - signals", "Per-customer monthly facts, 3-vs-3-month indicator changes and Hidden Signals evidence.", "Aggregations per customer and month; catalogue-driven indicators and evidence rules.",
     "Reading raw or harmonized.", "per customer x month (x theme / mix) or per indicator / evidence", "customer_id + month / indicator / evidence code",
     "data/curated/signals/", "data_model/data_schema/curated/signals/", "build_curated_signals.py"],
    ["Golden", "Consumption layer: one trusted row per customer, activation audiences and model features.", "Survivorship per attribute, consent gating, summaries, audience membership, wide features.",
     "Identity resolution (it consumes curated's), reading raw or harmonized.", "one row per customer per as_of_date", "customer_id, as_of_date",
     "data/golden/", "data_model/data_schema/golden/ (from data_model/golden_model/)", "build_golden_schema.py; build_golden.py"],
]
table(ws, ["Layer", "Purpose", "Allowed", "Not allowed", "Grain", "Keys and lineage", "Data path", "Schema path", "Built by"], LAYERS,
      [18, 40, 44, 36, 28, 30, 30, 30, 30], wrap=range(9))
for i, row in enumerate(LAYERS, 5):
    key = row[0].split(" -")[0]
    ws.cell(row=i, column=1).fill = fill(LAYER_FILL[key])
    ws.cell(row=i, column=1).font = Font(name=F, size=10, bold=True)

# ---------------------------------------------------------------- Table Catalog
ws = sheet("Table Catalog", "Table catalog", "Every table across the layers. Column counts are formulas over the Column Dictionary sheet.", "2F5597")
hdr = ["Layer", "Area / domain", "Table", "Status", "Source system", "Source object", "Description", "Grain", "Primary key", "Format", "Cadence",
       "Upstream", "Downstream", "Columns", "Schema file", "Built by"]
rows = [r[:13] + [None] + r[13:] for r in catalog]
last = table(ws, hdr, rows, [12, 26, 30, 11, 15, 13, 60, 40, 30, 22, 18, 44, 44, 10, 60, 34], layer_col=0, status_col=3, wrap={6, 7, 11, 12}, freeze_cols=3,
             notes={"Columns": "COUNTIFS over Column Dictionary (Layer and Table). Parked tables are not detailed."})
for i in range(5, last + 1):
    if ws.cell(row=i, column=4).value == "Parked":
        ws.cell(row=i, column=14, value="n/a")
    else:
        ws.cell(row=i, column=14, value=f"=COUNTIFS('Column Dictionary'!$A:$A,$A{i},'Column Dictionary'!$C:$C,$C{i})")
    ws.cell(row=i, column=14).alignment = Alignment(horizontal="right", vertical="top")
    ws.cell(row=i, column=14).font = Font(name=F, size=10)
    ws.cell(row=i, column=14).border = BORDER
catalog_last = last

# ---------------------------------------------------------------- Column Dictionary
ws = sheet("Column Dictionary", "Column dictionary", "Every column of every in-scope table, all layers.", "2F5597")
cd_hdr = ["Layer", "Area / domain", "Table", "#", "Column", "Data type", "Source type", "Required", "PK", "References", "PII", "Field group",
          "Allowed values", "Pattern", "Description", "Derivation / source", "Status"]
coldict.sort(key=lambda r: (["Seed", "Raw", "Harmonized", "Curated", "Golden"].index(r[0]), r[1], r[2], r[3]))
last = table(ws, cd_hdr, coldict, [12, 24, 30, 5, 34, 11, 14, 9, 6, 26, 10, 16, 36, 24, 60, 50, 10], layer_col=0, status_col=16, wrap={12, 14, 15}, freeze_cols=5,
             notes={"PII": "direct = identifies a person; quasi = identifies in combination; sensitive = special category; none.",
                    "Source type": "Raw only: the source platform's field type (e.g. Salesforce picklist, reference)."})
for i in range(5, last + 1):
    if ws.cell(row=i, column=11).value in ("direct", "sensitive"):
        ws.cell(row=i, column=11).font = Font(name=F, size=10, bold=True, color="C00000")

# ---------------------------------------------------------------- Raw to Harmonized
ws = sheet("Raw to Harmonized", "Raw to harmonized mapping", "Column-level lineage from the harmonized schemas (x-raw-field, x-standardization) and harmonize specs. Rule ids refer to the Transformation Rules sheet.", "C55A11")
r2h.sort(key=lambda r: (list(RAW_IN_SCOPE).index(r[0]), r[3] == "", r[4] or r[1]))
table(ws, ["Raw table", "Raw column / path", "Raw type", "Harmonized table", "Harmonized column", "Harmonized type", "Mapping type", "Transformation",
           "Rule ids", "PII", "Description"], r2h, [22, 36, 12, 22, 30, 12, 24, 52, 14, 9, 56], wrap={7, 10}, freeze_cols=2)

# ---------------------------------------------------------------- Harmonized to Curated
ws = sheet("Harmonized to Curated", "Harmonized to curated mapping", "Column-level lineage from the curated mapping files; identity tables from the curated build. One harmonized record can emit several curated rows (see Row condition).", "548235")
h2c.sort(key=lambda r: (r[2], r[3], r[0], r[4]))
table(ws, ["Source table", "Source column(s)", "Curated domain", "Curated table", "Curated column", "Curated type", "Mapping type", "Rule",
           "Row condition", "Rule ids"], h2c, [24, 32, 14, 24, 28, 11, 18, 56, 48, 14], wrap={7, 8}, freeze_cols=0)

# ---------------------------------------------------------------- Curated to Golden
ws = sheet("Curated to Golden", "Curated to golden mapping", "Golden tables, their columns, the curated sources and the rule for each (data_model/golden_model/fields.csv).", "7030A0")
table(ws, ["Golden table", "Column", "Data type", "PK", "PII", "Group", "Curated source", "Rule", "Status"],
      [[t, c, ty, "Y" if pk else "N", pii, g, s, r, "Built" if GOLDEN_BUILT[t] else "Proposed"] for t, c, ty, pk, pii, g, s, r in GOLDEN],
      [20, 34, 11, 6, 10, 14, 52, 70, 11], status_col=8, wrap={6, 7}, freeze_cols=2)

# ---------------------------------------------------------------- Relationships
ws = sheet("Relationships", "Relationships", "Joins within each layer: physical keys, business keys, identity references and conformed attributes.", "BF8F00")
table(ws, ["Layer", "From table", "From column(s)", "To table", "To column(s)", "Cardinality", "Join type", "Notes"], [list(r) for r in RELS],
      [12, 26, 34, 24, 30, 13, 20, 64], layer_col=0, wrap={2, 4, 7}, freeze_cols=2)

# ---------------------------------------------------------------- Identity Model
ws = sheet("Identity Model", "Identity model", "Identifier namespaces collected into identity_link, and how they resolve to customer_id in the curated customer domain.", "BF8F00")
last = table(ws, ["Namespace", "Id type", "Observed in", "Taken from", "Anchor", "Match rule", "Notes"], identity_rows, [24, 16, 34, 40, 9, 18, 60], wrap={2, 3, 6})
r0 = last + 3
ws.cell(row=r0 - 1, column=1, value="Resolution steps").font = Font(name=F, size=12, bold=True, color=NAVY)
for j, h in enumerate(["Step", "Name", "What happens", "Table"], 1):
    c = ws.cell(row=r0, column=j, value=h)
    c.font, c.fill, c.border = Font(name=F, size=10, bold=True, color="FFFFFF"), fill(NAVY), BORDER
for i, row in enumerate(RESOLUTION_STEPS, r0 + 1):
    for j, v in enumerate([row[0], row[1], row[2], row[3]], 1):
        c = ws.cell(row=i, column=j, value=v)
        c.font, c.border, c.alignment = Font(name=F, size=10), BORDER, Alignment(vertical="top", wrap_text=(j == 3))
ws.auto_filter.ref = None

# ---------------------------------------------------------------- Signal Catalog
ws = sheet("Signal Catalog", "Signal catalog", f"Indicators (3-vs-3-month change) and Hidden Signals evidence rules. as_of_date {sig_params.get('as_of_date', '')}; window {sig_params.get('window', '')}; baseline {sig_params.get('baseline', '')}.", "548235")
ind_rows = [["Indicator", i["indicator_code"], i["source_domain"], i["source_table"], i["value_type"], i["formula"], i["threshold"], i["description"], i["used_by"], "",
             "seasonally adjusted" if i.get("seasonal_adjust") == "true" else ""] for i in indicators]
ev_rows = [["Evidence", e["evidence_code"], e["evidence_source"], e["evidence_level"],
            ("counter" if e["is_counter_evidence"] == "true" else "support") + f" / {e.get('strength', '')}",
            e["rule"], "", e["brief_requirement"], e["use_case"], e["indicators"],
            "Parked source (Google Trends)" if e["evidence_source"] == "market" else ""] for e in evidence]
table(ws, ["Kind", "Code", "Source domain", "Source table / level", "Value type / role / strength", "Formula / rule", "Threshold", "Description", "Used by",
           "Indicators", "Note"], ind_rows + ev_rows, [11, 32, 13, 30, 14, 70, 10, 50, 14, 34, 26], wrap={5, 7, 9}, freeze_cols=2)

# ---------------------------------------------------------------- Transformation Rules
ws = sheet("Transformation Rules", "Transformation rules", "Rule catalogue referenced by the mapping sheets. Usage counts are formulas over the mapping sheets.", "C55A11")
last = table(ws, ["Rule id", "Scope", "Rule", "Definition", "Applies to", "Uses in Raw to Harmonized", "Uses in Harmonized to Curated"],
             [list(r) + [APPLIES.get(r[0], "column level (see counts)"), None, None] for r in T_RULES], [9, 11, 26, 80, 34, 16, 16], wrap={3, 4}, freeze_cols=1,
             notes={"Uses in Raw to Harmonized": "Columns whose Rule ids include this rule. Dataset-level rules apply to whole tables (see Applies to)."})
for i in range(5, last + 1):
    ws.cell(row=i, column=6, value=f"=COUNTIF('Raw to Harmonized'!$I:$I,\"*\"&$A{i}&\"*\")")
    ws.cell(row=i, column=7, value=f"=COUNTIF('Harmonized to Curated'!$J:$J,\"*\"&$A{i}&\"*\")")
    for j in (6, 7):
        ws.cell(row=i, column=j).font, ws.cell(row=i, column=j).border = Font(name=F, size=10), BORDER
for i in range(5, last + 1):
    sc = ws.cell(row=i, column=2).value
    ws.cell(row=i, column=2).fill = fill({"Field": "DDEBF7", "Dataset": "DDEBF7", "Curated": "E2EFDA", "Golden": "E4DFEC"}[sc])

# ---------------------------------------------------------------- Value Maps
ws = sheet("Value Maps", "Value maps", f"Client value maps ({CLIENT}): source value -> canonical value, and the columns that use each map.", "7F7F7F")
table(ws, ["Map", "Source value", "Canonical value", "Used by"], value_rows, [26, 34, 26, 80], wrap={3}, freeze_cols=1)

# ---------------------------------------------------------------- Decisions
ws = sheet("Decisions", "Decisions", "Decision log and open decisions, mirrored from the status doc.", "C00000")
last = table(ws, ["Topic", "Decision"], [list(r) for r in DECISION_LOG], [30, 110], wrap={1})
r0 = last + 3
ws.cell(row=r0 - 1, column=1, value="Open decisions").font = Font(name=F, size=12, bold=True, color=NAVY)
for j, h in enumerate(["Id", "Topic", "Question", "Status"], 1):
    c = ws.cell(row=r0, column=j, value=h)
    c.font, c.fill, c.border = Font(name=F, size=10, bold=True, color="FFFFFF"), fill(NAVY), BORDER
ws.column_dimensions["C"].width = 90
ws.column_dimensions["D"].width = 12
for i, row in enumerate(OPEN_DECISIONS, r0 + 1):
    for j, v in enumerate(row, 1):
        c = ws.cell(row=i, column=j, value=v)
        c.font, c.border, c.alignment = Font(name=F, size=10), BORDER, Alignment(vertical="top", wrap_text=(j == 3))
    bg, fg = STATUS_STYLE[row[3]]
    ws.cell(row=i, column=4).fill, ws.cell(row=i, column=4).font = fill(bg), Font(name=F, size=10, bold=True, color=fg)
dv = DataValidation(type="list", formula1='"Open,Decided"', allow_blank=False)
ws.add_data_validation(dv)
dv.add(f"D{r0 + 1}:D{r0 + len(OPEN_DECISIONS)}")
ws.conditional_formatting.add(f"D{r0 + 1}:D{r0 + len(OPEN_DECISIONS)}",
                              FormulaRule(formula=[f'D{r0 + 1}="Decided"'], fill=fill("C6EFCE"), font=Font(name=F, bold=True, color="006100")))
ws.conditional_formatting.add(f"D{r0 + 1}:D{r0 + len(OPEN_DECISIONS)}",
                              FormulaRule(formula=[f'D{r0 + 1}="Open"'], fill=fill("FFEB9C"), font=Font(name=F, bold=True, color="9C5700")))
ws.auto_filter.ref = None

# ---------------------------------------------------------------- v2 sheets
ws = sheet("Subject Areas", "Subject areas (conceptual model)", "Business subject areas, what each covers, its entities and sources, and the question it answers.", "1F3864")
table(ws, ["Subject area", "Definition", "Entities", "Main sources", "Business question"], [list(r) for r in SUBJECT_AREAS],
      [28, 60, 70, 40, 50], wrap={1, 2, 3, 4})

ws = sheet("Use Cases", "Use case catalog", "Hidden Signals HS01-HS10 from the CPG Golden Signal Brief: need, brand act, evidence (counts are formulas over Signal Catalog), audience and seeded profiles.", "7030A0")
last = table(ws, ["Use case", "Name", "Signal type", "Understanding Need", "Brand Act", "Core evidence", "Supporting evidence", "Counter evidence",
                  "Required evidence", "Audience", "Seeded profiles"], [r[:11] for r in uc_rows], [10, 40, 28, 30, 30, 11, 12, 11, 30, 26, 44],
             wrap={1, 3, 4, 10}, freeze_cols=2,
             notes={"Core evidence": "COUNTIFS over Signal Catalog: Kind = Evidence, Used by = use case, role 'support / core'."})
for i in range(5, last + 1):
    for j, crit in ((6, "support / core"), (7, "support / supporting"), (8, "counter*")):
        ws.cell(row=i, column=j, value=f"=COUNTIFS('Signal Catalog'!$A:$A,\"Evidence\",'Signal Catalog'!$I:$I,$A{i},'Signal Catalog'!$E:$E,\"{crit}\")")
        ws.cell(row=i, column=j).font, ws.cell(row=i, column=j).border = Font(name=F, size=10), BORDER

ws = sheet("Audiences", "Audiences", "Activation audiences in golden: membership rule, gates and current members (counted from data/golden/customer_audience.csv).", "7030A0")
table(ws, ["Audience", "Name", "Use case", "Positive profile", "Status rule", "Need-state gate", "Activation gate", "Rule version", "Members", "Description"],
      aud_rows, [26, 26, 10, 12, 26, 34, 30, 10, 10, 70], wrap={5, 6, 9}, freeze_cols=1)

ws = sheet("Evidence Lineage", "Evidence lineage", "End to end: Hidden Signal evidence -> indicator -> signal table column -> how that column is derived from the curated domain -> original source.", "548235")
table(ws, ["Use case", "Evidence", "Strength", "Role", "Evidence source", "Indicator", "Formula / rule", "Signal table", "Signal column", "Column derivation",
           "Original source"], lineage, [10, 32, 11, 9, 12, 28, 46, 38, 30, 60, 30], wrap={6, 9}, freeze_cols=2)

ws = sheet("Data Quality", "Data quality", "Every quality control in the pipeline: contract, spec, realism, plausibility, schema, mapping, end-to-end and reproducibility checks.", "C00000")
table(ws, ["Control", "Layer", "Kind", "Applies to", "Severity", "Rule", "Defined in"], dq_rows, [16, 18, 26, 40, 22, 80, 40], wrap={3, 5}, freeze_cols=1)

ws = sheet("Volumetrics", "Volumetrics", "Rows in the reference build (counted from data/) and columns and PII columns (formulas over the Column Dictionary).", "2F5597")
last = table(ws, ["Layer", "Table", "Status", "Rows", "Columns", "Direct / sensitive PII columns", "Data file"],
             [[r[0], r[1], r[2], r[3], None, None, r[4]] for r in volumetrics], [12, 32, 11, 10, 10, 14, 80], layer_col=0, status_col=2, freeze_cols=2)
for i in range(5, last + 1):
    ws.cell(row=i, column=5, value=f"=COUNTIFS('Column Dictionary'!$A:$A,$A{i},'Column Dictionary'!$C:$C,$B{i})")
    ws.cell(row=i, column=6, value=f"=COUNTIFS('Column Dictionary'!$A:$A,$A{i},'Column Dictionary'!$C:$C,$B{i},'Column Dictionary'!$K:$K,\"direct\")"
                                    f"+COUNTIFS('Column Dictionary'!$A:$A,$A{i},'Column Dictionary'!$C:$C,$B{i},'Column Dictionary'!$K:$K,\"sensitive\")")
    ws.cell(row=i, column=4).number_format = "#,##0"
    for j in (5, 6):
        ws.cell(row=i, column=j).font, ws.cell(row=i, column=j).border = Font(name=F, size=10), BORDER

ws = sheet("Test Coverage", "Test coverage", "Each seed profile: what it must show and what the reference build produced (status, need state and audience, counted per customer).", "548235")
table(ws, ["Profile", "Name", "Use case", "Alternative", "Role", "Users", "Must trigger", "Must not trigger", "Expected golden", "Status in build",
           "Need state in build", "Audience in build"], coverage, [8, 26, 9, 11, 16, 7, 46, 46, 56, 24, 30, 30], wrap={6, 7, 8, 9, 10, 11}, freeze_cols=2)

ws = sheet("Standards", "Modelling standards", "Conventions every table, column and rule in the model follows.", "7F7F7F")
table(ws, ["Area", "Standard", "Example"], [list(r) for r in STANDARDS], [14, 100, 60], wrap={1, 2})

ws = sheet("Glossary", "Business glossary", "Terms used across the model and the brief, with where each lives in the data.", "7F7F7F")
table(ws, ["Term", "Definition", "Where in the model"], [list(r) for r in GLOSSARY], [28, 100, 46], wrap={1, 2})

# ---------------------------------------------------------------- Change Log
ws = sheet("Change Log", "Change log", "Versions of this workbook.", "7F7F7F")
table(ws, ["Version", "Date", "Change", "Repo commit"],
      [["1.0", "2026-11-24", "First detailed data model: seed, raw, harmonized, curated (domain + signals), golden (proposed); column dictionary, three mapping sheets, relationships, identity, signals, rules, value maps, decisions.", "schema/customer-model @ 119469d"],
       [VERSION, AS_OF, "Golden built (customer_360, customer_need_state, customer_audience, customer_features) for HS01-HS05 and HS08-HS10. New sheets: Subject Areas, Use Cases, Audiences, Evidence Lineage, Data Quality, Volumetrics, Test Coverage, Standards, Glossary. Signal Catalog shows evidence strength and seasonal adjustment; decisions and relationships brought up to date.", f"{BRANCH} @ {COMMIT}"]],
      [10, 12, 110, 30], wrap={2})

# ---------------------------------------------------------------- README content
ws = readme
for col, w in zip("ABCDEFGH", [26, 16, 16, 16, 60, 4, 4, 12]):
    ws.column_dimensions[col].width = w
meta = [("Client", CLIENT), ("Version", VERSION), ("As of", AS_OF), ("Repository", f"{BRANCH} @ {COMMIT}"),
        ("Generated by", "scripts/build_data_model_workbook.py (do not edit by hand; edit the model files and regenerate)"),
        ("Status doc", DOC_URL),
        ("In scope", "Salesforce Contact, User, Product2, Order, OrderItem; web clickstream"),
        ("Parked", "Pega (pega_data), Google Trends (google_trends), Sprinklr (social_interactions)")]
r = 4
for k, v in meta:
    ws.cell(row=r, column=1, value=k).font = Font(name=F, size=10, bold=True)
    c = ws.cell(row=r, column=2, value=v)
    c.font = Font(name=F, size=10, color="0563C1", underline="single") if k == "Status doc" else Font(name=F, size=10)
    if k == "Status doc":
        c.hyperlink = v
    r += 1
r += 1
ws.cell(row=r, column=1, value="Summary by layer").font = Font(name=F, size=12, bold=True, color=NAVY)
r += 1
for j, h in enumerate(["Layer", "Tables", "Built", "Proposed / parked", "Columns detailed"], 1):
    c = ws.cell(row=r, column=j, value=h)
    c.font, c.fill, c.border = Font(name=F, size=10, bold=True, color="FFFFFF"), fill(NAVY), BORDER
first_sum = r + 1
for L in ["Seed", "Raw", "Harmonized", "Curated", "Golden"]:
    r += 1
    ws.cell(row=r, column=1, value=L).fill = fill(LAYER_FILL[L])
    ws.cell(row=r, column=2, value=f"=COUNTIF('Table Catalog'!$A:$A,$A{r})")
    ws.cell(row=r, column=3, value=f"=COUNTIFS('Table Catalog'!$A:$A,$A{r},'Table Catalog'!$D:$D,\"Built\")")
    ws.cell(row=r, column=4, value=f"=B{r}-C{r}")
    ws.cell(row=r, column=5, value=f"=COUNTIF('Column Dictionary'!$A:$A,$A{r})")
    for j in range(1, 6):
        ws.cell(row=r, column=j).font = Font(name=F, size=10, bold=(j == 1))
        ws.cell(row=r, column=j).border = BORDER
        if j > 1:
            ws.cell(row=r, column=j).alignment = Alignment(horizontal="left")
r += 1
ws.cell(row=r, column=1, value="Total").font = Font(name=F, size=10, bold=True)
for j, col in enumerate("BCDE", 2):
    c = ws.cell(row=r, column=j, value=f"=SUM({col}{first_sum}:{col}{r - 1})")
    c.font, c.alignment = Font(name=F, size=10, bold=True), Alignment(horizontal="left")
for j in range(1, 6):
    ws.cell(row=r, column=j).border = Border(top=Side(style="medium", color=NAVY), bottom=thin, left=thin, right=thin)
r += 2
ws.cell(row=r, column=1, value="Sheets").font = Font(name=F, size=12, bold=True, color=NAVY)
r += 1
GUIDE = [("Subject Areas", "Conceptual model: business subject areas, their entities, sources and the question each answers."),
         ("Layers", "Purpose, allowed and not-allowed work, grain, keys and paths for each layer."),
         ("Table Catalog", "Every table: layer, status, description, grain, key, upstream and downstream, schema file."),
         ("Column Dictionary", "Every column of every in-scope table: type, required, key, references, PII, allowed values, derivation."),
         ("Raw to Harmonized", "Column-level lineage raw -> harmonized, including raw fields that are not carried."),
         ("Harmonized to Curated", "Column-level lineage harmonized -> curated domain tables, with row conditions."),
         ("Curated to Golden", "Golden columns and the curated source and rule for each."),
         ("Relationships", "Keys and joins within each layer."),
         ("Identity Model", "Identifier namespaces and the resolution steps to customer_id."),
         ("Signal Catalog", "Indicators and Hidden Signals evidence rules."),
         ("Transformation Rules", "Rule catalogue (T = field, D = dataset, C = curated, G = golden) with usage counts."),
         ("Value Maps", "Source value -> canonical value for every client value map."),
         ("Use Cases", "Hidden Signals HS01-HS10: need, brand act, evidence counts, required evidence, audience, seeded profiles."),
         ("Audiences", "Activation audiences: membership rule, gates and current members."),
         ("Evidence Lineage", "Evidence -> indicator -> signal column -> curated derivation -> original source."),
         ("Data Quality", "Every quality control: contract, spec, realism, plausibility, schema, mapping, end-to-end, reproducibility."),
         ("Volumetrics", "Rows, columns and PII columns per table in the reference build."),
         ("Test Coverage", "Each seed profile's expectations and what the reference build produced."),
         ("Standards", "Naming, key, time, type, value, lineage, PII, consent, layering and change conventions."),
         ("Glossary", "Business terms and where they live in the model."),
         ("Decisions", "Decision log and open decisions."),
         ("Change Log", "Workbook versions.")]
for j, h in enumerate(["Sheet", "What it holds"], 1):
    c = ws.cell(row=r, column=j if j == 1 else 2, value=h)
    c.font, c.fill, c.border = Font(name=F, size=10, bold=True, color="FFFFFF"), fill(NAVY), BORDER
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
for name, what in GUIDE:
    r += 1
    c = ws.cell(row=r, column=1, value=name)
    c.hyperlink = f"#'{name}'!A1"
    c.font, c.border = Font(name=F, size=10, color="0563C1", underline="single"), BORDER
    ws.cell(row=r, column=2, value=what).font = Font(name=F, size=10)
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    for j in range(2, 6):
        ws.cell(row=r, column=j).border = BORDER
r += 2
ws.cell(row=r, column=1, value="Legend").font = Font(name=F, size=12, bold=True, color=NAVY)
for L, col in LAYER_FILL.items():
    r += 1
    ws.cell(row=r, column=1, value=L).fill = fill(col)
    ws.cell(row=r, column=1).font = Font(name=F, size=10)
    ws.cell(row=r, column=2, value={"Seed": "generator input, not in the pipeline", "Raw": "as delivered", "Harmonized": "one clean table per source",
                                    "Curated": "domain tables and signals", "Golden": "consumption layer"}[L]).font = Font(name=F, size=10)
for s_, (bg, fg) in [("Built", STATUS_STYLE["Built"]), ("Proposed", STATUS_STYLE["Proposed"]), ("Parked", STATUS_STYLE["Parked"])]:
    r += 1
    c = ws.cell(row=r, column=1, value=s_)
    c.fill, c.font = fill(bg), Font(name=F, size=10, bold=True, color=fg)
    ws.cell(row=r, column=2, value={"Built": "schema and data exist", "Proposed": "designed, not built", "Parked": "out of current scope"}[s_]).font = Font(name=F, size=10)
r += 1
ws.cell(row=r, column=1, value="PII in red").font = Font(name=F, size=10, bold=True, color="C00000")
ws.cell(row=r, column=2, value="direct identifiers and sensitive attributes (Column Dictionary)").font = Font(name=F, size=10)

ORDER = ["README", "Subject Areas", "Layers", "Table Catalog", "Column Dictionary", "Raw to Harmonized", "Harmonized to Curated", "Curated to Golden",
         "Relationships", "Identity Model", "Use Cases", "Signal Catalog", "Evidence Lineage", "Audiences", "Data Quality", "Volumetrics", "Test Coverage",
         "Transformation Rules", "Value Maps", "Standards", "Glossary", "Decisions", "Change Log"]
assert sorted(ORDER) == sorted(wb.sheetnames), set(ORDER) ^ set(wb.sheetnames)
wb._sheets = [wb[n] for n in ORDER]
wb.calculation.fullCalcOnLoad = True
wb.properties.title = "CDF Data Model"
wb.properties.creator = "CDF data model generator"
wb.save(OUT)


# ---------------------------------------------------------------- cache formula results
# openpyxl writes formulas without values; viewers that do not recalculate (previews, Drive) would show 0. The workbook only
# uses COUNTIF / COUNTIFS over whole columns, A-B and SUM(range); evaluate those here and store the result as the cached <v>.
def col_values(sheet_name, col):
    s = wb[sheet_name]
    return [s[f"{col}{i}"].value for i in range(1, s.max_row + 1)]


def crit_match(val, crit):
    v, c = ("" if val is None else str(val)).lower(), crit.lower()
    if c.startswith("*") and c.endswith("*") and len(c) > 1:
        return c[1:-1] in v
    if c.endswith("*"):
        return v.startswith(c[:-1])
    if c.startswith("*"):
        return v.endswith(c[1:])
    return v == c


def evaluate(ws_, formula, cache):
    f = formula.lstrip("=")
    terms = re.split(r"\)\+(?=COUNTIFS?\()", f)               # COUNTIFS(...)+COUNTIFS(...): evaluate each term and add
    if len(terms) > 1:
        return sum(evaluate(ws_, "=" + x + ("" if i == len(terms) - 1 else ")"), cache) for i, x in enumerate(terms))
    cell = lambda ref: cache.get(ref.replace("$", ""), ws_[ref.replace("$", "")].value)
    m = re.fullmatch(r"COUNTIFS?\((.*)\)", f)
    if m:
        args = re.findall(r"'[^']+'!\$?[A-Z]+:\$?[A-Z]+|\"[^\"]*\"&\$?[A-Z]+\d+&\"[^\"]*\"|\"[^\"]*\"|\$?[A-Z]+\$?\d+", m.group(1))
        pairs = []
        for rng, crit in zip(args[0::2], args[1::2]):
            sh, col = re.fullmatch(r"'([^']+)'!\$?([A-Z]+):\$?[A-Z]+", rng).groups()
            if crit.startswith('"') and "&" in crit:
                pre, ref, post = re.fullmatch(r"\"([^\"]*)\"&(\$?[A-Z]+\d+)&\"([^\"]*)\"", crit).groups()
                crit = f"{pre}{cell(ref)}{post}"
            elif crit.startswith('"'):
                crit = crit.strip('"')
            else:
                crit = str(cell(crit))
            pairs.append((col_values(sh, col), crit))
        return sum(all(crit_match(vals[i], c) for vals, c in pairs) for i in range(len(pairs[0][0])))
    m = re.fullmatch(r"([A-Z]+\d+)-([A-Z]+\d+)", f)
    if m:
        return cell(m.group(1)) - cell(m.group(2))
    m = re.fullmatch(r"SUM\(([A-Z]+)(\d+):[A-Z]+(\d+)\)", f)
    if m:
        return sum(cell(f"{m.group(1)}{i}") or 0 for i in range(int(m.group(2)), int(m.group(3)) + 1))
    raise ValueError(f"no evaluator for {formula}")


import zipfile, shutil
cached = {}  # sheet index -> {ref: value}
for idx, ws_ in enumerate(wb.worksheets, 1):
    cache = {}
    for row in ws_.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                cache[c.coordinate] = evaluate(ws_, c.value, cache)
    if cache:
        cached[idx] = cache
tmp = OUT.with_suffix(".tmp.xlsx")
with zipfile.ZipFile(OUT) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", item.filename)
        if m and int(m.group(1)) in cached:
            xml = data.decode("utf-8")
            for ref, val in cached[int(m.group(1))].items():
                xml, n = re.subn(rf'(<c r="{ref}"[^>]*><f>[^<]*</f>)<v ?/>', rf"\g<1><v>{val}</v>", xml)
                assert n == 1, (item.filename, ref)
            data = xml.encode("utf-8")
        zout.writestr(item, data)
shutil.move(tmp, OUT)
print(f"  cached {sum(len(v) for v in cached.values())} formula results")

# ---------------------------------------------------------------- same content as CSV files (one per sheet)
CSV_DIR = DM / "data_model_csv"
CSV_DIR.mkdir(exist_ok=True)
tc_rows = [r[:13] + [("n/a" if r[3] == "Parked" else sum(1 for c in coldict if c[0] == r[0] and c[2] == r[2]))] + r[13:] for r in catalog]
rule_rows = [list(t) + [APPLIES.get(t[0], "column level (see counts)"), sum(t[0] in x[8].split(", ") for x in r2h), sum(t[0] in x[9].split(", ") for x in h2c)] for t in T_RULES]
CSVS = {
    "01_layers.csv": (["Layer", "Purpose", "Allowed", "Not allowed", "Grain", "Keys and lineage", "Data path", "Schema path", "Built by"], LAYERS),
    "02_table_catalog.csv": (hdr, tc_rows),
    "03_column_dictionary.csv": (cd_hdr, coldict),
    "04_raw_to_harmonized.csv": (["Raw table", "Raw column / path", "Raw type", "Harmonized table", "Harmonized column", "Harmonized type", "Mapping type",
                                  "Transformation", "Rule ids", "PII", "Description"], r2h),
    "05_harmonized_to_curated.csv": (["Source table", "Source column(s)", "Curated domain", "Curated table", "Curated column", "Curated type", "Mapping type",
                                      "Rule", "Row condition", "Rule ids"], h2c),
    "06_curated_to_golden.csv": (["Golden table", "Column", "Data type", "PK", "PII", "Group", "Curated source", "Rule", "Status"],
                                 [[t, c, ty, "Y" if pk else "N", pii, g, s, r_, "Built" if GOLDEN_BUILT[t] else "Proposed"] for t, c, ty, pk, pii, g, s, r_ in GOLDEN]),
    "07_relationships.csv": (["Layer", "From table", "From column(s)", "To table", "To column(s)", "Cardinality", "Join type", "Notes"], RELS),
    "08_identity_namespaces.csv": (["Namespace", "Id type", "Observed in", "Taken from", "Anchor", "Match rule", "Notes"], identity_rows),
    "09_identity_resolution_steps.csv": (["Step", "Name", "What happens", "Table"], RESOLUTION_STEPS),
    "10_signal_catalog.csv": (["Kind", "Code", "Source domain", "Source table / level", "Value type / role", "Formula / rule", "Threshold", "Description",
                               "Used by", "Indicators", "Note"], ind_rows + ev_rows),
    "11_transformation_rules.csv": (["Rule id", "Scope", "Rule", "Definition", "Applies to", "Uses in Raw to Harmonized", "Uses in Harmonized to Curated"], rule_rows),
    "12_value_maps.csv": (["Map", "Source value", "Canonical value", "Used by"], value_rows),
    "13_decision_log.csv": (["Topic", "Decision"], DECISION_LOG),
    "14_open_decisions.csv": (["Id", "Topic", "Question", "Status"], OPEN_DECISIONS),
    "15_subject_areas.csv": (["Subject area", "Definition", "Entities", "Main sources", "Business question"], SUBJECT_AREAS),
    "16_use_cases.csv": (["Use case", "Name", "Signal type", "Understanding Need", "Brand Act", "Core evidence", "Supporting evidence", "Counter evidence",
                          "Required evidence", "Audience", "Seeded profiles"],
                         [r[:5] + [sum(e["use_case"] == r[0] and e["is_counter_evidence"] == "false" and e["strength"] == s for e in evidence) for s in ("core", "supporting")]
                          + [sum(e["use_case"] == r[0] and e["is_counter_evidence"] == "true" for e in evidence)] + r[8:11] for r in uc_rows]),
    "17_audiences.csv": (["Audience", "Name", "Use case", "Positive profile", "Status rule", "Need-state gate", "Activation gate", "Rule version", "Members", "Description"], aud_rows),
    "18_evidence_lineage.csv": (["Use case", "Evidence", "Strength", "Role", "Evidence source", "Indicator", "Formula / rule", "Signal table", "Signal column",
                                 "Column derivation", "Original source"], lineage),
    "19_data_quality.csv": (["Control", "Layer", "Kind", "Applies to", "Severity", "Rule", "Defined in"], dq_rows),
    "20_volumetrics.csv": (["Layer", "Table", "Status", "Rows", "Data file"], volumetrics),
    "21_test_coverage.csv": (["Profile", "Name", "Use case", "Alternative", "Role", "Users", "Must trigger", "Must not trigger", "Expected golden",
                              "Status in build", "Need state in build", "Audience in build"], coverage),
    "22_standards.csv": (["Area", "Standard", "Example"], STANDARDS),
    "23_glossary.csv": (["Term", "Definition", "Where in the model"], GLOSSARY),
}
for name, (h, rows_) in CSVS.items():
    with (CSV_DIR / name).open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(h)
        w.writerows(rows_)

# ---------------------------------------------------------------- expected values of the formulas (for checking)
exp = defaultdict(lambda: [0, 0, 0])
for row in catalog:
    exp[row[0]][0] += 1
    exp[row[0]][1] += row[3] == "Built"
for row in coldict:
    exp[row[0]][2] += 1
print(f"wrote {rel(OUT)}")
for L in ["Seed", "Raw", "Harmonized", "Curated", "Golden"]:
    print(f"  {L:11s} tables={exp[L][0]:3d} built={exp[L][1]:3d} columns={exp[L][2]:5d}")
print(f"  raw->harmonized rows={len(r2h)}  harmonized->curated rows={len(h2c)}  golden columns={len(GOLDEN)}  value map rows={len(value_rows)}")
