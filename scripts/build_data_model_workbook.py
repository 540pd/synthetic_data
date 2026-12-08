"""Build the detailed CDF data model workbook from the repo's own metadata.

Everything in the workbook is read from the model files, so it never drifts from them:
  data_model/data_schema/**            seed, raw, harmonized, curated (domain + signals) schemas
  data_model/data_schema/schema_dictionary.csv
  data_model/mappings/cpg_demo/**      harmonize specs, raw->harmonized and harmonized->curated mappings, value maps
  data_model/domain_model/*/entities.json, data_model/signal_model/*.csv
  data_model/golden_model/*, data_model/quality/plausibility_rules.csv, datagen/realism.yaml, datagen/specs/*.yaml
Volumetrics are counted from the built data under data/. Version 2.0 adds the conceptual and business views (subject areas,
glossary, use cases, audiences, evidence lineage, data quality, standards, test coverage).

Scope: Salesforce Contact, User, Product2, Order, OrderItem, web clickstream, Pega service requests, Google Trends and Sprinklr.
Nothing is parked.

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
VERSION = "3.8"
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
    "pega_service_request": ("Pega", "service_request", "Consumer-care service requests: channel, reason tree, resolution, product, order reference and the consumer's contact details."),
    "google_trends": ("Google Trends", "search_trends", "Search interest by keyword, market and month (Google Trends export): market context, no person in it."),
    "social_interactions": ("Sprinklr", "social_interactions", "Social listening posts (brand, influencer, consumer): market context; a social web visit names the post it came from."),
}
RAW_PARKED = {}
LINEAGE_COLS = ["source_system", "source_object", "source_record_id", "as_of_date"]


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
GOLDEN_SRC_COLS = {(r["table"], r["column"]): r.get("source_columns", "") for r in rd(DM / "golden_model" / "fields.csv")}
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
    ("D07", "Dataset", "load metadata", "Every harmonized row carries as_of_date (extract date of the raw file). One client per environment: the client is the S3 folder, not a column."),
    ("D08", "Dataset", "standardized copy", "Where a canonical value differs from the source value, harmonized keeps the source column and adds a standardized one (e.g. page_content_group and content_group)."),
    ("C01", "Curated", "template id", "Deterministic entity ids '<source_system>:<source_object>:<record id>[:suffix]'."),
    ("C02", "Curated", "constant", "A fixed value for the emitted rows, e.g. channel = email."),
    ("C03", "Curated", "coalesce", "First non-null of several source columns."),
    ("C04", "Curated", "condition (when)", "Emit a row only when the condition holds, e.g. email is not null."),
    ("C05", "Curated", "explode", "One row per value of a ';'-separated multi-value field."),
    ("C06", "Curated", "distinct_on", "One row per distinct key, optionally preferring rows where another column is not null."),
    ("C07", "Curated", "lineage", "Engine adds source_system, source_object, source_record_id, as_of_date to every row."),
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
for f in sorted(MAP.glob("identity/*/*.mapping.json")) + sorted(MAP.glob("curated/*/*.mapping.json")):   # identity stage, then curated domain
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
                if e.get("explode") and not srcs and not ("const" in expr or "template" in expr):   # the exploded value itself
                    srcs = [e["explode"]["from"]]
                    text = f"each '{e['explode']['separator']}'-separated value of {e['explode']['from']}" + (text if text.startswith(" ->") else "")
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
                    "build_curated_signals.py" if kind == "signal" else "build_identity.py" if t in ("identity_link", "customer_identity_map", "customer_registry") else "build_curated_domain.py"])
GOLDEN_UP = {"customer_360": "Curated: customer_registry; individual; contact_point; consent; loyalty_membership; login; sales_order; digital_session; digital_event; customer_purchase_monthly; customer_purchase_mix_monthly; customer_web_activity_monthly; customer_content_theme_monthly; customer_signal_change; hs_customer_evidence",
             "customer_audience": "Golden: customer_360; customer_need_state; Curated: hs_customer_evidence", "customer_features": "Curated: customer_signal_change; indicator catalogue",
             "customer_need_state": "Golden: customer_360; Curated: hs_customer_evidence; use case catalogue",
             "customer_hidden_signal": "Golden: customer_360; customer_need_state; customer_audience; Curated: hs_customer_evidence; customer_signal_change; customer_identity_map; use case catalogue"}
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
    ("Curated", "login", "linked_record_ref", "customer_identity_map", "id_namespace : id_value", "many : 0..1", "Identity reference", "The Contact the login belongs to ('salesforce.contact_id:<id>'); internal users have none."),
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

# ============================================================================ identity namespaces (from the identity-stage identity_link mappings)
ns = {}
for f in sorted(MAP.glob("identity/*/*.mapping.json")):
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
    ("5", "Mint", "customer_id = 'cus_' + UUIDv5(namespace, client | anchor namespace | anchor value), client a constant of the environment; same input gives the same id on every run.", "customer_identity_map"),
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
    ("customer_id", "'cus_' + UUIDv5(client | anchor namespace | anchor value); first minted id wins, never reused."),
    ("Anchors", "cpg_demo: Contact.Id, then GA client id for anonymous visitors; social ids recorded but never resolved."),
    ("Loyalty", "Own entity loyalty_membership with status / tier history and tier_rank."),
    ("Household", "Deferred; self-declared household attributes suffice; Contact.AccountId reserved."),
    ("Consent", "Opt-out flag false = unknown, not opt-in; only Marketing_Opt_In__c yields opt_in."),
    ("User", "A login, not a person: feeds login + identity_link only."),
    ("Legacy values", "Old B2B lead sources mapped to canonical channels; unmatched = unknown; gender value Undisclosed kept."),
    ("Sample defects", "Kept only on background records so they never mask HS01 signal tests."),
    ("Scope", "Sources in scope: Salesforce User, Contact, Product2, Order and OrderItem, web clickstream, Pega service requests (consumer care, since 2026-11-26) Google Trends and Sprinklr (market context, since 2026-11-26); nothing is parked."),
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
    ("Parked sources", "None since 2026-11-26: Pega, Google Trends and Sprinklr are built from raw."),
    ("Reproducibility", "Every generated layer rebuilds from the specs alone and reproduces byte for byte; raw tests restore the full sample when they finish."),
    ("Clickstream event_category", "Raw eventCategory (navigation / discovery / engagement / commerce) is harmonized event_category; the product category in eventProperties{category} is event_product_category. They had collided and the product category overwrote the event category; the harmonized model builder now refuses such collisions."),
    ("Diagrams", "ERDs per layer and a table-level lineage diagram are generated (scripts/build_diagrams.py -> data_model/erd/) from the workbook's relationship, catalogue and usage data, and validated with the Mermaid renderer."),
    ("Old workbook", "data_model/CDF_Data_Model.xlsx (the first reference workbook) is archived under data_model/archive/; CDF_Data_Model_Detailed.xlsx is the data model."),
    ("Recent signals (OD23)", "Signals are generic and built for every customer: each customer is read against their own history by occurrence, not by calendar window - the last, second-last and third-last time vs usual (all earlier occurrences, at least 3). Two reading types: content (what was in the last three orders / web days) and timing (when a behaviour last happened, its pace vs the usual gap, overdue). Use cases only read them. Design: docs/reference/signals/recent_signals_design.md."),
]
OPEN_DECISIONS = [
    ("OD01", "Composable CDP - history", "Does harmonized append every daily extract, or keep a version history per record? as_of_date exists; the accumulation rule does not.", "Open"),
    ("OD02", "Composable CDP - load metadata", "Add source file, load id, ingested-at and record hash to every harmonized table?", "Open"),
    ("OD03", "Composable CDP - naming", "Organize raw and harmonized by client -> source system -> object with consistent names (e.g. salesforce__contact)?", "Open"),
    ("OD04", "Composable CDP - harmonized column rule", "Keep the standardized column of each pair, keys, audit timestamps and the deleted flag; drop raw duplicates and admin-only columns.", "Open"),
    ("OD05", "Composable CDP - sources", "After the schema is final: add marketing engagement, a separate consent source, or retail / loyalty receipts?", "Open"),
    ("OD06", "Folders", "Add a client level (data/raw/<client>/...) now or later (overlaps OD03).", "Open"),
    ("OD07", "User extract", "Also drop the 100 unused admin flag columns (165 -> 65 columns)? Decided 2026-11-25: raw stays as delivered (the source contract); harmonized already excludes the flag groups.", "Decided"),
    ("OD08", "Markets", "Add GB customers to match the Google Trends control market, or keep GB market-level only.", "Open"),
    ("OD09", "Real client", "Confirm what the lowercase User field block is with the source owner.", "Open"),
    ("OD10", "Golden - scope", "Keep golden to customer_360 only, or add customer_audience and customer_features?", "Decided"),
    ("OD11", "Golden - identity wording", "Resolution in curated (A) or golden (B)?", "Decided"),
    ("OD12", "Test data volume", "Keep 50 customers or scale each profile? Decided: 10 users per profile (170 known + 10 anonymous).", "Decided"),
    ("OD13", "Golden - lifecycle", "Add a lifecycle column (new / active / lapsing / lapsed) to customer_360? P07 Drifting Away expects 'lapsed'.", "Open"),
    ("OD14", "Market evidence", "Decided 2026-11-26: Google Trends is back in scope with a raw extract that covers the window (see OD20).", "Decided"),
    ("OD15", "Validation volume", "Scale positive profiles toward the brief's 15-25 per scenario when use cases enter validation?", "Open"),
    ("OD16", "Columns not carried to curated", "Decided 2026-11-26: Salesforce housekeeping columns (created / modified by, system modstamp, owner, account, pricebook ids, last viewed / referenced, geocode accuracy, display URL, unit of measure, status code, User UI settings, page environment / hostname / load time) and the User's joined person block (email, name, phone, address: it can belong to another person) are excluded at harmonize (55 columns). Every remaining column no stage reads is labelled 'Kept for tracing' (lineage, ids, references, raw copies) or 'Analysis only' (sheets Column Usage and Column Dictionary).", "Decided"),
    ("OD17", "Identity before curated; customer_id on curated tables", "Decided 2026-11-26: identity resolution runs as its own stage right after harmonize (build_identity.py, identity mappings on harmonized tables); every curated customer-level table carries customer_id and identity_match_rule. Replaces 'behaviour rows hold identity references, never customer_id'. Ids are recomputed every run; restate affected rows once loads are incremental (G16).", "Decided"),
    ("OD18", "Pega consumer care in scope", "Decided 2026-11-26: Pega service requests are a source (contract pega_service_request). Cases are generated from each customer's behaviour (customer-care credits and returns have their case) and segment (P15 taste complaint about the favourite, P09 family pack too big, P13 comparison questions, control P20 delivery failures). Identity through email and phone; consumers not in the CRM stay unresolved. Curated engagement.service_case, signal customer_service_monthly, evidence HS05_CARE_FAVOURITE_QUALITY, HS02_CARE_LARGE_PACK_FIT, HS09_CARE_COMPARISON_QUESTIONS and counter HS05_COUNTER_SERVICE_FAILURE (service failures on the favourite).", "Decided"),
    ("OD19", "Harmonized columns curated does not read", "Decided 2026-11-26: harmonized stays the full, clean copy of each source; columns are not dropped because curated does not read them today or because they are empty in synthetic data. Each kept column says why (harmonize spec column_roles -> schema x-role): identity (names, addresses, ids and merge links identity may need), audit (the raw value next to a value-mapped column, derived) or reserved (record dates for incremental loads G16, recency, bounces). Harmonize reports a fill-rate profile and lists columns under 5% filled; a column is dropped (exclude) only when the client's real extract confirms the source never delivers it, or it has no use: Contact Description (free text that may hold personal data) and OtherLatitude / OtherLongitude (geocodes of the second address) are excluded at harmonize and stay in raw. Sheet Column Usage: Role, Why kept, Filled.", "Decided"),
    ("OD20", "Google Trends in scope as market context", "Decided 2026-11-26: Google Trends is a source (contract google_trends, monthly full extract, 24 months of history, the current month partial). Harmonized keeps every tracked keyword; curated search_interest_monthly and search_interest_theme_monthly are built from it and the keyword theme map, now a catalogue (data_model/signal_model/keyword_theme_map.csv, kept by the insights team with valid_from). Market evidence is read per product category the customer bought; it is supporting only, so it never qualifies a use case or moves an audience. US carries the HS01 pattern, GB is the negative control (no GB customers). Phase 1 covers HS01; HS04 / HS03 / HS02 / HS09 / HS10 market rules come later.", "Decided"),
    ("OD21", "Sprinklr in scope: conversation as market context, the web visit as the personal link", "Decided 2026-11-26: Sprinklr is a source (contract social_interactions, monthly export of 12 months of posts). Post themes come from hashtags through the social topic map catalogue (data_model/signal_model/social_topic_map.csv), not from reading the text. Authors are never resolved to customers. Curated social_post and social_theme_monthly are market context; HS01_SOCIAL_BALANCE_TALK is read per category the customer bought. The personal link: a social web visit names the brand or influencer post it came from (eventProperties{social_post_id} -> digital_session.social_post_ref), giving supporting evidence HS04_WEB_FROM_VALUES_POST and HS03_WEB_FROM_SELF_CARE_POST. All of it is supporting, so no use case qualifies on social alone.", "Decided"),
    ("OD22", "HS06 and HS07 in the data", "Decided 2026-11-27: HS06 (a niche behaviour becoming normal) is shown by P22 Mainstream Adopter - after brand and influencer posts on healthier snacking, the Wellness cookies are bought again and again in their own orders while treats stay; P23 One-time Trier (bought once) is its control and P02 the restriction look-alike. HS07 (tradition adapting) is shown by P21 Tradition Keeper - the classic chocolate box gives way to cookies baked and shared, with new recipe and gifting content, the occasion and the chocolate kept. New measures: tradition_content_views, social_wellness_post_sessions, better_for_you_orders, classic_units, cookie_units; audiences hs06_niche_adopters and hs07_tradition_keepers. 23 profiles, 230 customers.", "Decided"),
    ("OD23", "Recent signals: last 3 vs usual", "Decided 2026-12-07: generic signals for every customer, read by occurrence (last / second-last / third-last time) against the customer's own usual (all earlier occurrences, at least 3). Two reading types: content (what was in the last three orders or web days: shares, mix, content views) and timing (when a behaviour last happened: gaps, pace vs usual gap, overdue). Care and profile changes give last-occurrence recency only. A favourite counts only when it was at least 50% of usual food units. Planned tables: customer_recent_content, customer_recent_timing (curated signals). Prototype scripts/prototype_recent_vs_usual.py: HS01 17/18 strong, HS05 15/24 strong. Open: keep or replace the monthly window trend; guards; pipeline. Design: docs/reference/signals/recent_signals_design.md.", "Decided"),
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
    ("Market intelligence", "Search interest by keyword, theme, category and market (Google Trends): market context read per customer category, never a person-level claim.",
     "search_interest_monthly, search_interest_theme_monthly", "Harmonized google_trends + keyword_theme_map catalogue (build_curated_market.py)", "Is the theme rising in the market, in the categories this customer buys?"),
    ("Social intelligence", "Social posts and the consumer conversation by theme (Sprinklr): market context; the one personal link is a web visit that names the post it came from.",
     "social_post, social_theme_monthly", "Harmonized social_interactions + social_topic_map catalogue (build_curated_market.py)", "Is the conversation moving towards balance? Which post brought this visitor?"),
]

GLOSSARY = [  # term, definition, where it lives
    ("Customer", "A person (known) or a browser not yet linked to a person (anonymous), identified by customer_id.", "curated.customer_registry"),
    ("Known customer", "A customer anchored on a Salesforce Contact.", "customer_registry.customer_type = known"),
    ("Anonymous customer", "A customer anchored on a GA client id that no Contact is linked to. Behaviour attaches to the person once the browser logs in.", "customer_registry.customer_type = anonymous"),
    ("Anchor", "The identifier a customer_id is minted from: Contact.Id for known customers, GA client id for anonymous ones.", "customer_identity_map"),
    ("Identity link", "One observation of an identifier (email, phone, login, browser, transaction) on one source record.", "curated.identity_link"),
    ("customer_id", "'cus_' + UUIDv5(client | anchor namespace | anchor value); stable across runs, never reused.", "all customer-level tables"),
    ("as_of_date", "The extract date a row describes; every curated and golden row carries it.", "lineage column"),
    ("Lineage columns", "source_system, source_object, source_record_id, as_of_date on every curated domain row.", "curated domain"),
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
    base = {"Seed": ROOT / "data/seed", "Raw": ROOT / "data/raw", "Harmonized": ROOT / "data/harmonized",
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
    rb = re.fullmatch(r"ritual_brand\((\w+), (\w+) = \w+, (\w+)\)", formula)
    if rb:
        return list(rb.groups())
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
        soc = "_SOCIAL_" in e["evidence_code"]
        lineage.append([e["use_case"], e["evidence_code"], e["strength"], "support", "market", "(social theme)" if soc else "(market theme)", e["rule"],
                        "curated.intelligence.social_theme_monthly" if soc else "curated.intelligence.search_interest_theme_monthly", "theme_direction",
                        "harmonized.social_interactions.hashtags" if soc else "harmonized.google_trends.search_volume_index",
                        "Sprinklr export" if soc else "Google Trends export"])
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
    ("Keys", "customer_id is minted only by identity resolution (identity stage); every curated customer-level row carries it, next to its identity references.", "digital_session.browser_ref = 'web.ga_client_id:<id>'"),
    ("Keys", "Every table declares a primary key; golden and signal keys include as_of_date or month.", "customer_360 (customer_id, as_of_date)"),
    ("Time", "All timestamps are ISO 8601 UTC with Z; dates are YYYY-MM-DD; months are YYYY-MM; local time is used only by the generator.", "2026-10-14T23:05:00Z"),
    ("Types", "Logical types: string, integer, number, boolean, date, datetime; booleans are true/false; money is a number in the order currency.", "total_amount 12.47"),
    ("Values", "Canonical values come from value maps or catalogues; unknown source values map to 'unknown' or 'other', never silently dropped.", "web_content_topic map"),
    ("Lineage", "Every curated domain row carries source_system, source_object, source_record_id, as_of_date.", "rule C07"),
    ("PII", "Columns are classed direct, quasi, sensitive or none; direct identifiers sit in clearly named columns so a masked view can hide them.", "email (direct), postal_code (quasi)"),
    ("Consent", "Absence of an opt-out is unknown, not consent; activation needs a true consent flag for the channel.", "can_email"),
    ("Layering", "Each layer reads only the layer below it; golden reads curated only; parked sources stay frozen.", "Layers sheet"),
    ("Change", "Model files are the source of truth; schemas, this workbook and the schema dictionary are generated, never edited by hand.", "scripts/build_*_schema.py, build_data_model_workbook.py"),
    ("Quality", "No stage may quarantine rows in the reference build; plausibility error rules stop the pipeline; warnings are reported.", "Data Quality sheet"),
]

# ============================================================================ v2.1: column changes, usage and end-to-end lineage
# Every hop is classified per column. Raw -> harmonized and harmonized -> curated come from the declared mappings;
# curated -> signals / golden come from (a) the golden model's source column and (b) a static read of the build
# scripts (tables read through rd("<domain>/<table>.csv"), columns referenced as row["<column>"]).
def code_refs(script, table_dirs):
    """Tables a build script reads and the column names it references."""
    src = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    tabs = set(re.findall(r'rd\("(?:[a-z_]+/)*([a-z_]+)\.csv"\)', src))
    cols = set(re.findall(r'\["([a-z][a-z0-9_]*)"\]', src)) | set(re.findall(r'\.get\("([a-z][a-z0-9_]*)"', src))
    return tabs, cols


cols_of = defaultdict(list)            # (layer, table) -> [columns]
for r_ in coldict:
    cols_of[(r_[0], r_[2])].append(r_[4])

sig_tabs, sig_cols = code_refs("build_curated_signals.py", None)

# ---- hop 1: raw -> harmonized (from r2h)
def classify_raw(row):
    raw_t, raw_c, _, ht, hc, _, kinds, text = row[:8]
    if kinds == "Not carried":
        return "Dropped", text
    if kinds.startswith("Load metadata"):
        return "Added (load metadata)", text
    if "Standardized copy" in kinds:
        return "Added (standardized copy)", text
    if "Pivoted" in kinds:
        return "Pivoted", text
    if "Flattened" in kinds:
        return "Flattened", text
    if "Renamed" in kinds:
        return "Renamed", text
    if raw_c != hc and snake(raw_c) == hc:
        return "Name standardized (snake_case)", text
    return "Kept", text


changes = []      # hop, source layer/table/column, change, target table/column, detail
hop1 = defaultdict(lambda: defaultdict(int))
for row in r2h:
    ch, detail = classify_raw(row)
    values = ", ".join(k for k in ("Type cast", "Value mapped", "Standardized") if k in row[6]) if ch != "Dropped" else ""
    hop1[row[0]][ch] += 1
    if values:
        hop1[row[0]]["Values transformed"] += 1
    if ch != "Kept" or values:
        changes.append(["Raw -> Harmonized", "Raw", row[0], row[1], ch + (f" + {values.lower()}" if values and ch != "Dropped" else ""),
                        row[3], row[4], detail])

# ---- hop 2: harmonized -> curated (from h2c; a harmonized column counts as used if a curated column reads it or a
#      row condition tests it)
used_h = defaultdict(set)                         # (harm table, col) -> {curated table.col}
h_kind = defaultdict(set)                         # (harm table, col) -> {(curated table.col, mapping kind)}
for row in h2c:
    st, srcs, cond = row[0], row[1], row[8]
    for s_ in [x.strip() for x in srcs.split(",") if x.strip()]:
        used_h[(st, s_)].add(f"{row[3]}.{row[4]}")
        h_kind[(st, s_)].add((f"{row[3]}.{row[4]}", row[6]))
    for tok in re.findall(r"([a-z][a-z0-9_]*) is not null|([a-z][a-z0-9_]*) = '", cond):
        for tk in tok:
            if tk:
                used_h[(st, tk)].add(f"{row[3]} (row condition)")
# market context: build_curated_market.py reads harmonized google_trends (the curated market schemas name the columns)
for dir_, mt in (("market_intelligence", "search_interest_monthly"), ("market_intelligence", "search_interest_theme_monthly"),
                 ("social_intelligence", "social_post"), ("social_intelligence", "social_theme_monthly")):
    ms_ = js(SCH / "curated/intelligence" / dir_ / f"{mt}.schema.json")
    for mc, mp in ms_["properties"].items():
        for src_ in mp.get("x-source-columns", []):
            for ht_ in ("google_trends", "social_interactions"):
                if src_.startswith(f"harmonized.{ht_}."):
                    hc_ = src_.split(".")[-1]
                    used_h[(ht_, hc_)].add(f"{mt}.{mc}")
                    h_kind[(ht_, hc_)].add((f"{mt}.{mc}", "Direct" if mp.get("x-derivation", "").startswith("pass-through") else "Derived"))
plaus_tabs, plaus_cols = code_refs("check_plausibility.py", None)
raw_of = {(x[3], x[4]): x[1] for x in r2h if x[4]}                       # harmonized column -> raw field
std_copy = {}                                                             # raw field -> standardized harmonized column
for x in r2h:
    if "Standardized copy" in x[6]:
        std_copy[(x[0], x[1])] = x[4]
ADMIN = {"owner_id", "created_by_id", "last_modified_by_id", "system_modstamp", "last_viewed_date", "last_referenced_date", "master_record_id",
         "account_id", "profile_id", "federation_identifier", "alias", "community_nickname", "email_encoding_key", "language_locale_key",
         "last_password_change_date", "individual_id", "description", "last_activity_date", "mailing_geocode_accuracy", "other_geocode_accuracy",
         "geocode_accuracy", "user_role_id", "manager_id", "delegated_approver_id", "call_center_id", "is_active", "is_profile_photo_active"}


def drop_reason(t_, c_):
    sib = std_copy.get((t_, raw_of.get((t_, c_))))
    if sib and sib != c_ and used_h.get((t_, sib)):
        return f"Superseded: curated uses the standardized column {sib}; the source value stays in harmonized for audit"
    for suffix in ("_code", "_iso_code"):
        if used_h.get((t_, c_ + suffix)):
            return f"Superseded: curated uses {c_ + suffix}"
    if c_ == "as_of_date":
        return "Load metadata: curated adds its own lineage columns (source_*, as_of_date)"
    if c_ in ADMIN:
        return "Salesforce admin / audit field; not needed downstream (OD04 harmonized column rule, OD07 User admin columns)"
    if t_ == "salesforce_user":
        return "User person / settings field: a User is a login, not a person; the Contact is the person record"
    if c_.endswith("_raw"):
        return "Source value kept in harmonized beside its standardized column"
    return "Not mapped to any curated entity (available in harmonized and Athena if needed)"

hop2 = defaultdict(lambda: defaultdict(int))
for t_ in RAW_IN_SCOPE:
    for c_ in cols_of[("Harmonized", t_)]:
        tgts = sorted(used_h.get((t_, c_), ()))
        if not tgts:
            why = drop_reason(t_, c_)
            pr_ = (schemas.get(("harmonized", t_), (None, {}))[1].get("properties") or {}).get(c_, {})
            if pr_.get("x-role"):                              # kept on purpose: the harmonize spec says why
                why = f"Kept in harmonized ({pr_['x-role']}): {pr_['x-role-reason']}"
            if c_ in plaus_cols:
                why += " (read by the plausibility check)"
            hop2[t_]["Dropped"] += 1
            changes.append(["Harmonized -> Curated", "Harmonized", t_, c_, "Dropped", "", "", why])
            continue
        hop2[t_]["Used"] += 1
        direct = sorted(tg for tg, k in h_kind.get((t_, c_), ()) if k == "Direct")
        derived = sorted(tg for tg, k in h_kind.get((t_, c_), ()) if k != "Direct")
        renamed = [tg for tg in direct if tg.split(".", 1)[1] != c_]
        if renamed:
            hop2[t_]["Renamed"] += 1
        for tg in renamed:
            ct, cc = tg.split(".", 1)
            changes.append(["Harmonized -> Curated", "Harmonized", t_, c_, "Renamed", ct, cc, "Copied as is under the source-agnostic business name"])
        if derived and not direct:
            hop2[t_]["Derived only"] += 1
            changes.append(["Harmonized -> Curated", "Harmonized", t_, c_, "Used to derive", "; ".join(sorted({x.split('.')[0] for x in derived})),
                            "; ".join(x.split(".", 1)[1] for x in derived[:6]), "Feeds generated ids, value-mapped or combined curated columns (see Harmonized to Curated)"])

# ---- hop 3: curated -> signals / golden / identity
gold_tabs, gold_cols = code_refs("build_golden.py", None)
dom_tabs, dom_cols = code_refs("build_curated_domain.py", None)
golden_src = defaultdict(set)                     # (table, col) -> {golden table.col}
for gt, gc, *_ in GOLDEN:                             # explicit lineage: golden_model/fields.csv source_columns
    for a_, b_ in re.findall(r"\b([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)", GOLDEN_SRC_COLS.get((gt, gc), "")):
        golden_src[(a_, b_)].add(f"{gt}.{gc}")
# domain column -> signal columns: the signal model's derivation text names the domain columns each signal column uses
sig_from = defaultdict(set)
_dom_cols = {(t_, c_) for (L_, t_), cs in cols_of.items() if L_ == "Curated" for c_ in cs}
for f_ in rd(DM / "signal_model" / "fields.csv"):
    words = set(re.findall(r"[a-z][a-z0-9_]*", f_["derivation"]))
    for (t_, c_) in _dom_cols:
        if t_ in sig_tabs and c_ in words and ("_" in c_ or c_ in sig_cols) and c_ not in LINEAGE_COLS and c_ != "customer_id":
            sig_from[(t_, c_)].add(f"{f_['table']}.{f_['column']}")
ind_cols = defaultdict(set)                       # (signal table, col) -> {indicator}
for ind in indicators:
    for c_ in formula_columns(ind["formula"]):
        ind_cols[(ind["source_table"], c_)].add(ind["indicator_code"])
ind_golden = defaultdict(set)                     # indicator -> golden feature columns
for (gt, gc), sc in GOLDEN_SRC_COLS.items():
    for code in re.findall(r"\[indicator_code=([a-z0-9_]+)\]", sc):
        ind_golden[code].add(f"{gt}.{gc}")
uc_golden = defaultdict(set)                      # use case -> golden columns built from its evidence
for (gt, gc), sc in GOLDEN_SRC_COLS.items():
    m = re.fullmatch(r"hs(\d\d)_.*", gc)
    if m and "hs_customer_evidence" in sc:
        uc_golden[f"HS{m.group(1)}"].add(f"{gt}.{gc}")
uc_golden_all = {f"customer_need_state.{c}" for (gt, c), sc in GOLDEN_SRC_COLS.items() if gt == "customer_need_state" and "hs_customer_evidence" in sc}
ev_uc = {e["evidence_code"]: e["use_case"] for e in evidence}
ev_by_ind = defaultdict(set)
for e in evidence:
    for i_ in [x for x in e["indicators"].split(";") if x]:
        ev_by_ind[i_].add(e["evidence_code"])
CURATED_DOMAIN = {r_[2] for r_ in catalog if r_[0] == "Curated" and r_[1] in ("customer", "commerce", "engagement")}
CURATED_SIGNAL = {r_[2] for r_ in catalog if r_[0] == "Curated" and r_[1] == "signals"}
usage = {}                                        # (layer, table, col) -> (readers, downstream columns, rules)
for (L, t_), cols in cols_of.items():
    for c_ in cols:
        readers, down, rules = [], set(), set()
        if L == "Raw":
            hits = [x for x in r2h if x[0] == t_ and x[1] == c_ and x[6] != "Not carried"]
            if hits:
                readers.append("harmonize.py")
                down |= {f"{x[3]}.{x[4]}" for x in hits}
        elif L == "Harmonized":
            if used_h.get((t_, c_)):
                readers.append("build_curated_market.py" if t_ in ("google_trends", "social_interactions") else "build_curated_domain.py")
                down |= {x for x in used_h[(t_, c_)] if "(row condition)" not in x}
                if any("(row condition)" in x for x in used_h[(t_, c_)]):
                    rules.add("curated row condition")
            if c_ in plaus_cols:
                readers.append("check_plausibility.py")
                rules.add("plausibility rules")
        elif L == "Curated":
            if t_ in sig_tabs and c_ in sig_cols:
                readers.append("build_curated_signals.py")
            if t_ in gold_tabs and c_ in gold_cols:
                readers.append("build_golden.py")
            if t_ == "identity_link" or (t_ in ("customer_identity_map", "customer_registry") and c_ in dom_cols):
                readers.append("identity resolution (build_identity.py)")
            down |= golden_src.get((t_, c_), set())
            down |= sig_from.get((t_, c_), set())
            if t_ == "profile_attribute" and c_ in ("attribute_name", "attribute_value", "valid_from", "individual_id"):
                rules |= {f"evidence {e['evidence_code']}" for e in evidence if e["evidence_source"] == "profile"}
            for i_ in ind_cols.get((t_, c_), ()):
                rules.add(f"indicator {i_}")
                rules |= {f"evidence {x}" for x in ev_by_ind.get(i_, ())}
        elif L == "Golden":
            readers.append("Athena (cdf_golden.v_" + t_ + ")")
            if t_ == "customer_audience":
                rules.add("activation export")
        usage[(L, t_, c_)] = (sorted(set(readers)), sorted(down), sorted(rules))
hop3 = defaultdict(lambda: defaultdict(int))
for t_ in sorted(CURATED_DOMAIN | CURATED_SIGNAL):
    for c_ in cols_of[("Curated", t_)]:
        rd_, dn, ru = usage[("Curated", t_, c_)]
        used_ = bool(rd_ or dn or ru)
        hop3[t_]["Used" if used_ else "Not used"] += 1
        if not used_:
            why = "Lineage column: kept for traceability and audit" if c_ in LINEAGE_COLS else "Kept for analysis and Athena; not read by signals or golden"
            changes.append(["Curated -> Signals / Golden", "Curated", t_, c_, "Not used downstream", "", "", why])

layer_changes = []    # hop, table, source columns, kept, name standardized, renamed, flattened / pivoted, values transformed, added, dropped / not used, carried %
for t_ in RAW_IN_SCOPE:
    h = hop1[t_]
    total = sum(v for k, v in h.items() if not k.startswith("Added") and k != "Values transformed")
    layer_changes.append(["Raw -> Harmonized", t_, total, h["Kept"], h["Name standardized (snake_case)"], h["Renamed"], h["Flattened"] + h["Pivoted"],
                          h["Values transformed"], h["Added (load metadata)"] + h["Added (standardized copy)"], h["Dropped"],
                          round(1 - h["Dropped"] / total, 3) if total else None])
for t_ in RAW_IN_SCOPE:
    h, total = hop2[t_], len(cols_of[("Harmonized", t_)])
    layer_changes.append(["Harmonized -> Curated", t_, total, h["Used"], None, h["Renamed"], None, h["Derived only"], None, h["Dropped"],
                          round(h["Used"] / total, 3) if total else None])
for t_ in sorted(hop3):
    h, total = hop3[t_], len(cols_of[("Curated", t_)])
    layer_changes.append(["Curated -> Signals / Golden", t_, total, h["Used"], None, None, None, None, None, h["Not used"],
                          round(h["Used"] / total, 3) if total else None])

# ---- table usage
WRITER = {"Raw": "source extract (datagen in test)", "Harmonized": "harmonize.py", "Golden": "build_golden.py"}
GLUE = {"harmonize.py": "cdf-harmonize", "build_identity.py": "cdf-identity", "build_curated_domain.py": "cdf-curated_domain", "build_curated_signals.py": "cdf-curated_signals",
        "build_golden.py": "cdf-golden", "check_plausibility.py": "cdf-plausibility", "build_curated_market.py": "cdf-curated_market"}
ATHENA_DB = {"Harmonized": "cdf_harmonized", "Curated": "cdf_curated", "Golden": "cdf_golden"}
table_usage = []
for row in catalog:
    L, area, t_, status = row[0], row[1], row[2], row[3]
    if status == "Parked" or L == "Seed":
        continue
    writer = WRITER.get(L) or ("build_curated_signals.py" if area == "signals" else "build_identity.py" if t_ in ("identity_link", "customer_identity_map", "customer_registry") else "build_curated_domain.py")
    readers = sorted({r_ for c_ in cols_of[(L, t_)] for r_ in usage.get((L, t_, c_), ([], [], []))[0]})
    n_cols = len(cols_of[(L, t_)])
    n_used = sum(1 for c_ in cols_of[(L, t_)] if any(usage.get((L, t_, c_), ([], [], []))))
    table_usage.append([L, area, t_, writer, GLUE.get(writer, "(source)"), "; ".join(readers) or "(none: terminal or reference)",
                        "; ".join(sorted({GLUE[x] for x in readers if x in GLUE})), row[11], row[12], n_cols, n_used,
                        round(n_used / n_cols, 3) if n_cols else None, f"{ATHENA_DB[L]}.v_{t_}" if L in ATHENA_DB else ""])

TRACE_COLS = {"source_system", "source_object", "source_record_id", "as_of_date", "customer_id", "identity_match_rule", "master_record_id"}


def unused_status(c_):
    """A column no stage reads: kept for tracing (lineage, ids, references, raw copies) or for analysis only."""
    tracing = (c_ in TRACE_COLS or c_.endswith(("_id", "_ref", "_raw")) or c_.startswith("original_")
               or c_ in ("gender", "category_raw", "session_medium", "geo_country", "page_content_group", "page_occasion", "event_page_type", "event_product_category"))
    return "Kept for tracing" if tracing else "Analysis only"


ROLE_STATUS = {"identity": "Kept for identity", "audit": "Kept for audit (raw value)", "reserved": "Kept for later"}
fill_of = {}          # (layer, table) -> {column: share of rows with a value}, from the built data files
for (lay, t_), (_, s_) in schemas.items():
    f_ = ROOT / s_.get("x-file", "") if s_.get("x-file") else None
    if lay in ("harmonized", "curated") and f_ and f_.is_file():
        with f_.open(encoding="utf-8") as fh:
            rows_ = list(csv.DictReader(fh))
        if rows_:
            fill_of[(lay.capitalize(), t_)] = {c: sum(bool(r[c]) for r in rows_) / len(rows_) for c in rows_[0]}


def role_of(L, t_, c_):
    s_ = schemas.get((L.lower(), t_))
    pr = (s_[1].get("properties") or s_[1].get("items", {}).get("properties") or {}).get(c_, {}) if s_ else {}
    return pr.get("x-role", ""), pr.get("x-role-reason", "")


col_usage = []
for (L, t_, c_), (rd_, dn, ru) in sorted(usage.items(), key=lambda kv: (["Raw", "Harmonized", "Curated", "Golden", "Seed"].index(kv[0][0]) if kv[0][0] in ("Raw", "Harmonized", "Curated", "Golden", "Seed") else 9, kv[0][1], kv[0][2])):
    if L == "Seed":
        continue
    role, why = role_of(L, t_, c_)
    status_ = "Terminal (consumed by Athena / activation)" if L == "Golden" else ("Used downstream" if (rd_ or dn or ru)
                                                                               else ROLE_STATUS.get(role) or unused_status(c_))
    fl = fill_of.get((L, t_), {}).get(c_)
    fl = round(fl, 3) if fl is not None else None
    col_usage.append([L, t_, c_, status_, role, why, fl, "sparse" if fl is not None and fl < 0.05 else "", "; ".join(rd_), "; ".join(dn[:12]) + (f" (+{len(dn) - 12} more)" if len(dn) > 12 else ""), "; ".join(ru[:12]) + (f" (+{len(ru) - 12} more)" if len(ru) > 12 else ""),
                      len(dn) + len(ru)])

# ---- end-to-end lineage: one row per raw column, traced forward
lineage_e2e = []
for row in sorted(r2h, key=lambda r_: (list(RAW_IN_SCOPE).index(r_[0]), r_[1])):
    if not row[1]:
        continue
    ch, _ = classify_raw(row)
    ht, hc = row[3], row[4]
    cur = sorted(x for x in used_h.get((ht, hc), ()) if "(row condition)" not in x) if hc else []
    sig, gold = set(), set()
    for x in cur:
        ct, cc = x.split(".", 1)
        rd_, dn, ru = usage.get(("Curated", ct, cc), ([], [], []))
        gold |= {d for d in dn if d.split(".")[0] in GOLDEN_TABLES}
        sig |= {r_ for r_ in ru if r_.startswith(("indicator", "evidence"))}
        for s_ in sorted(d for d in dn if d.split(".")[0] in CURATED_SIGNAL):           # domain column -> signal column -> golden / rules
            sig.add(s_)
            st_, sc_ = s_.split(".", 1)
            r2_ = usage.get(("Curated", st_, sc_), ([], [], []))
            gold |= {d for d in r2_[1] if d.split(".")[0] in GOLDEN_TABLES}
            sig |= {r_ for r_ in r2_[2] if r_.startswith("indicator")}
    for r_ in list(sig):
        if r_.startswith("indicator "):
            code = r_.split(" ", 1)[1]
            gold |= ind_golden.get(code, set())
            for ev_ in ev_by_ind.get(code, ()):
                sig.add(f"evidence {ev_}")
    for r_ in list(sig):
        if r_.startswith("evidence "):
            uc = ev_uc.get(r_.split(" ", 1)[1])
            gold |= uc_golden.get(uc, set()) | uc_golden_all
    end = "golden" if gold else "signals" if sig else "curated" if cur else "harmonized" if hc else "raw only (dropped)"
    lineage_e2e.append([row[0], row[1], ch, f"{ht}.{hc}" if hc else "", "; ".join(cur[:6]) + (" ..." if len(cur) > 6 else ""),
                        "; ".join(sorted(sig)[:6]) + (" ..." if len(sig) > 6 else ""), "; ".join(sorted(gold)[:6]) + (" ..." if len(gold) > 6 else ""), end, row[9]])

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
     "data/raw/<area>/<system>/<object>/", "data_model/data_schema/raw/", "build_raw_contract.py; datagen (spec-driven generator)"],
    ["Harmonized", "One clean table per source object.", "Rename to snake_case, type casting, identifier normalization, value mapping, flattening, declarative repairs, dedup of exact duplicates, load metadata.",
     "Derived measures, joins across sources, business rules, merging people.", "one row per source record (latest extract)", "Source key renamed (e.g. contact_id) + as_of_date",
     "data/harmonized/<area>/<system>/<object>/", "data_model/data_schema/harmonized/", "harmonize.py (contract-driven engine)"],
    ["Curated - domain", "Source-agnostic business entities in three domains: customer, commerce, engagement. Identity resolution runs first, as its own stage (build_identity.py) right after harmonize.",
     "Entity ids, lineage columns, canonical values, identity references, customer_id stamped from the identity stage.", "Aggregations and scores.",
     "one row per source record (no merging)", "<system>:<object>:<record id> + lineage columns", "data/curated/<domain>/", "data_model/data_schema/curated/<domain>/",
     "build_identity.py, then build_curated_domain.py"],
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
          "Allowed values", "Pattern", "Description", "Derivation / source", "Status", "Downstream use", "Read by"]
coldict.sort(key=lambda r: (["Seed", "Raw", "Harmonized", "Curated", "Golden"].index(r[0]), r[1], r[2], r[3]))
for r_ in coldict:
    u_ = usage.get((r_[0], r_[2], r_[4]))
    if r_[0] == "Seed":
        r_ += ["n/a (generator input)", "datagen"]
    else:
        r_ += ([("Used downstream" if any(u_) else unused_status(r_[4])) if r_[0] != "Golden" else "Terminal", "; ".join(u_[0])] if u_ else ["", ""])
last = table(ws, cd_hdr, coldict, [12, 24, 30, 5, 34, 11, 14, 9, 6, 26, 10, 16, 36, 24, 60, 50, 10, 18, 40], layer_col=0, status_col=16, wrap={12, 14, 15}, freeze_cols=5,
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
            ("Social conversation (Sprinklr), read per category the customer bought" if e["evidence_code"] == "HS01_SOCIAL_BALANCE_TALK"
             else "Market context (Google Trends), read per category the customer bought") if e["evidence_source"] == "market" else ""] for e in evidence]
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

# ---------------------------------------------------------------- v2.1 sheets
ws = sheet("Layer Changes", "Layer changes", "Per table and hop: how many columns are kept, renamed, flattened, transformed, added and dropped. Detail in Column Changes.", "C55A11")
table(ws, ["Hop", "Table", "Source columns", "Kept / used", "Name standardized", "Renamed", "Flattened / pivoted", "Values transformed / derived only",
           "Added", "Dropped / not used", "Carried share"], layer_changes, [28, 32, 10, 10, 12, 10, 12, 12, 9, 12, 10], freeze_cols=2,
      notes={"Name standardized": "Same name in snake_case (e.g. MailingPostalCode -> mailing_postal_code); Renamed = a different name.",
             "Values transformed / derived only": "Raw -> harmonized: type cast, value mapped or standardized. Harmonized -> curated: used only to derive other columns (ids, mapped values).",
             "Carried share": "Share of source columns that reach the next layer (or are used by it)."})
for i in range(5, 5 + len(layer_changes)):
    ws.cell(row=i, column=11).number_format = "0%"

ws = sheet("Column Changes", "Column changes", "Every column that is dropped, renamed, standardized, flattened, pivoted, added or not used, at every hop, with the reason or the transformation.", "C55A11")
table(ws, ["Hop", "Source layer", "Source table", "Source column", "Change", "Target table", "Target column", "Reason / transformation"],
      changes, [28, 12, 24, 36, 34, 24, 30, 70], wrap={7}, freeze_cols=4)

ws = sheet("Column Usage", "Column usage", "For every column: which stage reads it, the downstream columns built from it and the rules (indicators, evidence, checks) that use it.", "548235")
last = table(ws, ["Layer", "Table", "Column", "Status", "Role", "Why kept", "Filled", "Fill flag", "Read by", "Downstream columns", "Used in rules", "Downstream uses"],
             col_usage, [12, 30, 34, 26, 11, 60, 9, 9, 40, 60, 60, 10], layer_col=0, wrap={5, 8, 9, 10}, freeze_cols=3,
             notes={"Read by": "Curated and golden readers come from a static read of the build scripts; raw and harmonized from the mappings.",
                    "Role": "Harmonized only, from the harmonize spec (column_roles): identity / reserved declared, audit derived (raw value next to a value-mapped column).",
                    "Filled": "Share of rows with a value in the current build (harmonized and curated). Sparse: under 5%; judge on the client's real loads, not on synthetic data."})
for i in range(5, last + 1):
    ws.cell(row=i, column=7).number_format = "0%"

ws = sheet("Table Usage", "Table usage", "For every table: what writes it, what reads it (script and Glue job), its neighbours, how many of its columns are used downstream, and its Athena view.", "2F5597")
last = table(ws, ["Layer", "Area / domain", "Table", "Written by", "Glue job", "Read by", "Read by Glue jobs", "Upstream", "Downstream", "Columns",
                  "Columns used downstream", "Used share", "Athena view"], table_usage, [12, 22, 30, 26, 20, 46, 32, 44, 44, 9, 12, 9, 40],
             layer_col=0, wrap={5, 7, 8}, freeze_cols=3)
for i in range(5, last + 1):
    ws.cell(row=i, column=12).number_format = "0%"

ws = sheet("Column Lineage", "End-to-end column lineage", "Every raw column traced forward: what happens to it in harmonized, the curated columns built from it, the signal rules that use it and the golden columns it reaches.", "548235")
table(ws, ["Raw table", "Raw column", "Change into harmonized", "Harmonized column", "Curated columns", "Signals (indicators / evidence)",
           "Golden columns", "Reaches", "PII"], lineage_e2e, [22, 34, 26, 40, 56, 56, 56, 16, 9], wrap={4, 5, 6}, freeze_cols=2)

# ---------------------------------------------------------------- curated domain lineage + audit (build_domain_lineage.py, audit_lineage.py)
LIN_DIR = ROOT / "data_model" / "lineage"
rd_lin = lambda n: list(csv.reader((LIN_DIR / n).open(encoding="utf-8")))
LIN_DOMAINS = ("customer", "commerce", "engagement")


def all_domains(kind):
    """One table over the three domains, with a Domain column first (header from the customer file)."""
    parts = [rd_lin(f"{d}_domain_{kind}.csv") for d in LIN_DOMAINS]
    return ["Domain"] + parts[0][0], [[d] + r for d, rows in zip(LIN_DOMAINS, parts) for r in rows[1:]]


cur_lin_h, cur_lin = all_domains("lineage")
cur_rules_h, cur_rules = all_domains("row_rules")
audit = rd_lin("curated_lineage_audit.csv")
down = rd_lin("downstream_lineage_audit.csv")
ws = sheet("Curated Lineage", "Curated domain: column lineage raw -> harmonized -> curated",
           "Every column of every curated domain table: the curated rule, the harmonized column and its rule, the raw field and its type, and a worked example (Contact 00380000P09U004 and her orders and visits). Generated by scripts/build_domain_lineage.py.", "C55A11")
table(ws, cur_lin_h, cur_lin, [12, 20, 7, 34, 24, 10, 46, 18, 26, 22, 34, 12, 24, 24, 30, 44], wrap={3, 6, 15}, freeze_cols=5)
ws = sheet("Curated Row Rules", "Curated domain: row rules",
           "How many curated rows each harmonized row produces: one rule per mapping emit (identity and curated stages), with its condition, explode or de-duplication, and the rows it produced in this build.", "C55A11")
table(ws, cur_rules_h, cur_rules, [12, 20, 7, 52, 10, 22, 52, 30, 22, 10], wrap={3, 6}, freeze_cols=4)
ws = sheet("Lineage Audit", "Curated domain: lineage audit",
           "Every curated domain column classified: traced (from raw), traced through a value map, traced with a fallback, structural (names the raw field the row came from), derived (identity, state changes), lineage, assumed or not delivered (none left). Every curated row is also traced to its harmonized and raw record. Generated by scripts/audit_lineage.py; run as a test.", "C55A11")
table(ws, audit[0], audit[1:], [12, 22, 26, 16, 40, 40, 70, 40], wrap={4, 5, 6, 7}, freeze_cols=3)
ws = sheet("Downstream Lineage", "Signals and golden: lineage audit",
           "Every signal and golden column: its source columns, the class of its chain (traced to raw, catalogue / parameter, derived or previous run) and the raw fields it reaches. Stored values are also recomputed independently from curated. Generated by scripts/audit_downstream_lineage.py; run as a test.", "C55A11")
table(ws, down[0], down[1:], [10, 26, 30, 30, 60, 60, 30], wrap={4, 5, 6}, freeze_cols=3)

# ---------------------------------------------------------------- Change Log
ws = sheet("Change Log", "Change log", "Versions of this workbook.", "7F7F7F")
table(ws, ["Version", "Date", "Change", "Repo commit"],
      [["1.0", "2026-11-24", "First detailed data model: seed, raw, harmonized, curated (domain + signals), golden (proposed); column dictionary, three mapping sheets, relationships, identity, signals, rules, value maps, decisions.", "schema/customer-model @ 119469d"],
       ["2.0", "2026-11-24", "Golden built (customer_360, customer_need_state, customer_audience, customer_features) for HS01-HS05 and HS08-HS10. New sheets: Subject Areas, Use Cases, Audiences, Evidence Lineage, Data Quality, Volumetrics, Test Coverage, Standards, Glossary. Signal Catalog shows evidence strength and seasonal adjustment; decisions and relationships brought up to date.", "schema/customer-model @ ba615cf"],
       ["2.1", "2026-11-24", "Column changes and usage: Layer Changes, Column Changes (dropped, renamed, standardized, flattened, added, unused at every hop), Column Lineage (raw column to golden), Column Usage, Table Usage (writers, readers, Glue jobs, Athena views); Column Dictionary gains Downstream use and Read by.", "schema/customer-model @ bf34874"],
       ["2.2", "2026-11-25", "Returns, refunds and cancellations: Salesforce reduction orders (IsReductionOrder, OriginalOrderId, OriginalOrderItemId, Type Return Order / Credit Order, custom Return_Reason__c) and cancelled orders; GA4 refund event; curated sales_order.order_type / original_order_id / return_reason and sales_order_line.original_order_line_id; signals net of returns with return_orders, returned_units, preference_returned_units, refund_amount; HS03 counter HS03_COUNTER_TRIAL_RETURNED; golden returns_window and refund_amount_window; plausibility PL14-PL16.", "schema/customer-model @ 25c0b3f"],
       ["2.3", "2026-11-25", "Realism gap G01 and realism per profile: OrderItem.Substituted_For__c and Return_Reason__c out_of_stock (supply episodes: substitute or refund at fulfilment); curated sales_order_line.ordered_product_id / is_substitution; signals measure the product ordered, out-of-stock refunds net spend only, new out_of_stock_units and substituted_lines; family_pack_orders threshold 2; plausibility PL17, realism R18; control profile P19; every profile shows the realism cases its segment rates make likely.", "realism/gaps @ 878d112"],
       ["2.4", "2026-11-26", "One client per environment: client_id removed from every harmonized, curated domain and golden table and from the identity keys (identity_link, customer_identity_map). The client is the S3 folder and the --client run setting; it still salts customer_id as a constant, so customer ids are unchanged.", "main @ 3672125"],
       ["2.5", "2026-11-26", "Customer domain lineage: new sheets Customer Lineage (every customer-domain column: curated rule, harmonized column and rule, raw field and type, worked example) and Customer Row Rules (condition, explode / de-duplicate, rows produced per emit), generated by scripts/build_domain_lineage.py.", "main @ 7d599e4"],
       ["2.6", "2026-11-26", "Identity stage before curated (OD17): build_identity.py resolves identity from the harmonized tables (identity mappings), and the curated domain stamps customer_id and identity_match_rule on individual, contact_point, consent, profile_attribute, login, loyalty_membership, sales_order, sales_order_line, digital_session and digital_event. Signals and golden read customer_id directly; their output is unchanged.", "main @ 8b2fb33"],
       ["2.7", "2026-11-26", "No assumed values and leaner harmonized: raw delivers Product2.CurrencyIsoCode and Contact loyalty programme / points, preferred language, household and channel update dates; value-map defaults removed (PL20 stops on unknown values); phones converted with the row's own country; 55 Salesforce housekeeping and User joined-person columns excluded at harmonize (OD16 decided); unused columns labelled Kept for tracing / Analysis only; lineage audit for every curated column and row.", "main @ 17511bc"],
       ["2.8", "2026-11-26", "Lineage for every curated domain table: sheets Curated Lineage and Curated Row Rules (customer, commerce, engagement; replace Customer Lineage / Customer Row Rules) and Lineage Audit (every column classified, rows traced to raw). CSV mirror 29-31.", "main @ d400768"],
       ["2.9", "2026-11-26", "Signals and golden lineage: every signal column has explicit source_columns; sheet Downstream Lineage traces all 316 signal and golden columns to curated and raw, and their stored values are recomputed independently from curated. Indicator minimum denominators are explicit in indicator_catalog.min_denominator.", "main @ 69a0e79"],
       ["3.0", "2026-11-26", "Pega consumer care (OD18): raw contract pega_service_request, harmonized table, identity through email / phone, curated engagement.service_case with customer_id, signal customer_service_monthly, four care indicators, evidence for HS05 / HS02 / HS09 and an HS05 counter, customer_360 care columns, plausibility and realism rules R19 / R20, control profile P20.", "source/pega @ efe0a2e"],
       ["3.1", "2026-11-26", "Pega feed checks and identity realism: plausibility rules PL21-PL26 (case dates, status vs resolution, order and product references, case before the care refund); consumers present themselves like real callers (no email on many calls, another email, capitals, no phone on digital contacts); Contact primary phone as an identifier; email and phone linked both ways on a case (a different email resolves through the phone, via_linked_record); the export's duplicate request rows declared as a known defect and quarantined; service failures counted once per order from the case or its refund.", "source/pega @ 7080e3f"],
       ["3.2", "2026-11-26", "Pega lifecycle, use cases and activation guard: Pega standard statuses (Pending-Investigation for quality complaints, Pending-Customer, Resolved-Withdrawn with No Action), Replacement for bloom, follow-up requests with parent_service_request_id (curated service_case.parent_case_id, rule PL27); care evidence HS04_CARE_SOURCING_QUESTIONS (P04) and HS10_CARE_SUITABILITY_QUESTIONS (P14), compliments (P16, golden only); customer_service_monthly sourcing / suitability questions, compliments, follow-ups; customer_360 has_open_complaint, care_follow_ups_window, care_compliments_window; customer_audience.suppression_reason (open care complaint holds activation); richer verbatims; identity_tolerance for care evidence lost to unresolved cases.", "main @ 9f8f2e8"],
       ["3.3", "2026-11-26", "Reopened Pega cases in the full load: raw service_request_reopen_count, service_request_first_resolved_on, service_request_last_reopened_on (Pega keeps them on the case); curated service_case.reopen_count / first_resolved_at / last_reopened_at; rules PL28-PL29; signal customer_service_monthly.reopened_cases; a reopened service failure counts once more (the fix failed); customer_360.care_reopened_cases_window; P20 refunds that never arrive. Daily change-only deliveries (G16) stay for the incremental layer.", "main @ 1d722a7"],
       ["3.4", "2026-11-26", "Why harmonized columns are kept (OD19): harmonize specs declare column_roles (identity, reserved; audit derived from the value maps), written to the harmonized schemas as x-role / x-role-reason; Column Usage gains Role, Why kept, Filled and a sparse flag (under 5%); Column Changes gives the role reason; harmonize run report (and the raw-to-harmonized notebook) report a fill-rate profile and sparse_columns. Contact Description, OtherLatitude and OtherLongitude dropped at harmonize (stay in raw); contact_point no longer maps the second address geocodes.", "main @ 6c1104b"],
       ["3.5", "2026-11-26", "Google Trends in scope (OD20): source contract google_trends (month as text, is_partial), datagen extract (US HS01 pattern, GB control, seasonality), harmonize spec, rules PL30-PL33, curated market tables built from harmonized (build_curated_market.py replaces the synthetic curated generator), keyword_theme_map moved to the signal_model catalogue, HS01 market evidence read per category the customer bought, realism R21-R22, every signal and golden column traced to raw (no synthetic market data).", "main @ 1568cf7"],
       ["3.6", "2026-11-26", "CRM realism on the Contact: bounced emails (contact_point is_bounced; golden can_email false), home and work phones (identity: phone identifiers), second addresses, and merged duplicates (IsDeleted + MasterRecordId: identity links them to the survivor, golden builds the record from surviving records only; gap G04 in progress); clickstream event_page_section kept for later.", "data/crm-fields @ be3ebb2"],
       ["3.7", "2026-11-27", "Sprinklr in scope (OD21): source contract social_interactions, datagen posts (brand, influencer, consumer; balance talk rising in the window), harmonize spec (earned_engagement separator stripped, hashtags lower-cased, country code), rules PL34-PL36, social web visits name their post (clickstream), curated social_post and social_theme_monthly (social_topic_map catalogue), web counts social_values_post_sessions / social_self_care_post_sessions with two indicators, evidence HS01_SOCIAL_BALANCE_TALK, HS04_WEB_FROM_VALUES_POST, HS03_WEB_FROM_SELF_CARE_POST (all supporting); nothing parked.", "main @ 5596865"],
       [VERSION, AS_OF, "HS06 and HS07 in the data (OD22): profiles P21 Tradition Keeper (HS07), P22 Mainstream Adopter (HS06) and P23 One-time Trier (HS06 control); evidence HS06_WEB_NICHE_FROM_SOCIAL, HS06_ORD_NICHE_ADOPTED, HS06_ORD_TREATS_KEPT, HS06_MARKET_NICHE_RISING, HS06_SOCIAL_NICHE_TALK, HS06_COUNTER_RESTRICTION, HS07_WEB_TRADITION_CONTENT, HS07_ORD_TRADITION_FORMAT, HS07_ORD_OCCASION_KEPT, HS07_COUNTER_CATEGORY_EXIT; indicators tradition_content_views, web_social_wellness_post_sessions, better_for_you_orders, classic_units, cookie_units; customer_360 hs06 / hs07 columns; audiences hs06_niche_adopters and hs07_tradition_keepers; brand and influencer wellness posts, consumer talk shifting Jul-Oct.", f"{BRANCH} @ {COMMIT}"]],
      [10, 12, 110, 30], wrap={2})

# ---------------------------------------------------------------- README content
ws = readme
for col, w in zip("ABCDEFGH", [26, 16, 16, 16, 60, 4, 4, 12]):
    ws.column_dimensions[col].width = w
meta = [("Client", CLIENT), ("Version", VERSION), ("As of", AS_OF), ("Repository", f"{BRANCH} @ {COMMIT}"),
        ("Generated by", "scripts/build_data_model_workbook.py (do not edit by hand; edit the model files and regenerate)"),
        ("Status doc", DOC_URL),
        ("In scope", "Salesforce Contact, User, Product2, Order, OrderItem; web clickstream; Pega service requests; Google Trends; Sprinklr"),
        ("Parked", "none")]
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
         ("Layer Changes", "Per table and hop: columns kept, renamed, flattened, transformed, added and dropped."),
         ("Column Changes", "Every dropped, renamed, standardized, flattened, added or unused column, with the reason."),
         ("Column Lineage", "Every raw column traced forward to harmonized, curated, signal rules and golden."),
         ("Curated Lineage", "Every curated domain table column by column: curated rule, harmonized column and rule, raw field and type, worked example."),
         ("Curated Row Rules", "Curated domain row rules (identity and curated stages): condition, explode / de-duplicate and rows produced per emit."),
         ("Lineage Audit", "Every curated domain column classified (traced / mapped / fallback / structural / derived / lineage); rows traced to raw."),
         ("Downstream Lineage", "Every signal and golden column traced to curated and raw; stored values recomputed independently."),
         ("Column Usage", "Every column: which stage reads it, downstream columns and rules that use it."),
         ("Table Usage", "Every table: writer, readers, Glue jobs, neighbours, columns used downstream, Athena view."),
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
         "Layer Changes", "Column Changes", "Column Lineage", "Curated Lineage", "Curated Row Rules", "Lineage Audit", "Downstream Lineage", "Column Usage", "Table Usage",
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
    "24_layer_changes.csv": (["Hop", "Table", "Source columns", "Kept / used", "Name standardized", "Renamed", "Flattened / pivoted", "Values transformed",
                              "Added", "Dropped / not used", "Carried share"], layer_changes),
    "25_column_changes.csv": (["Hop", "Source layer", "Source table", "Source column", "Change", "Target table", "Target column", "Reason / transformation"], changes),
    "26_column_lineage.csv": (["Raw table", "Raw column", "Change into harmonized", "Harmonized column", "Curated columns", "Signals (indicators / evidence)",
                               "Golden columns", "Reaches", "PII"], lineage_e2e),
    "27_column_usage.csv": (["Layer", "Table", "Column", "Status", "Role", "Why kept", "Filled", "Fill flag", "Read by", "Downstream columns", "Used in rules",
                             "Downstream uses"], col_usage),
    "28_table_usage.csv": (["Layer", "Area / domain", "Table", "Written by", "Glue job", "Read by", "Read by Glue jobs", "Upstream", "Downstream", "Columns",
                            "Columns used downstream", "Used share", "Athena view"], table_usage),
    "29_curated_lineage.csv": (cur_lin_h, cur_lin),
    "30_curated_row_rules.csv": (cur_rules_h, cur_rules),
    "31_lineage_audit.csv": (audit[0], audit[1:]),
    "32_downstream_lineage.csv": (down[0], down[1:]),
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
