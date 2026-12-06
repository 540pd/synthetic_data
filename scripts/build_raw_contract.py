"""Compose raw-layer source contracts (JSON Schema) from reusable building blocks.

    standard field dictionary  (data_model/source_contracts/<system>/standard/<object>.fields.csv)
  + client custom fields       (data_model/source_contracts/<system>/clients/<client>/<object>.custom_fields.csv, optional)
  + client extract spec        (data_model/source_contracts/<system>/clients/<client>/<object>.extract.json)
  = raw contract               (data_model/data_schema/raw/<raw_path>/<dataset>.schema.json)

The standard dictionary is shared by every client on that source system; a new client
only supplies its own custom fields + extract spec (delivered columns, aliases,
picklist overrides, encoding). The contract describes what the source SHOULD deliver;
--check validates the sample files against it (defects in the sample show up as
violations rather than being baked into the schema).

Flat sources (CSV, JSON array of flat records) list top-level columns. Nested sources
(delivery.structure = "nested", e.g. NDJSON events) list LEAF PATHS in column_order:
    session.startTime            field inside an object
    userProperties{userid}       key of a key-value array  [{"key": "userid", "value": ...}]
    consents.purposes[].name     field of each object in an array of objects
Container paths (session, userProperties, consents.purposes) are declared in the dictionary
with sf_type object / kv_array / object_array.

Usage:
    python scripts/build_raw_contract.py                     # client cpg_demo, all objects
    python scripts/build_raw_contract.py --client cpg_demo --check
"""
import argparse, csv, fnmatch, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = ROOT / "data_model" / "source_contracts"
RAW_SCHEMA = ROOT / "data_model" / "data_schema" / "raw"
SAMPLE = ROOT / "data" / "raw"

OBJECTS = [("salesforce", "contact"), ("salesforce", "user"), ("salesforce", "order"), ("salesforce", "order_item"),
           ("salesforce", "product2"), ("salesforce", "product_claim"), ("web_analytics", "event"), ("pega", "service_request"), ("google_trends", "search_trends"),
           ("sprinklr", "social_interactions")]
CONTAINERS = {"object", "kv_array", "object_array"}

ID_RE = r"^[a-zA-Z0-9]{15}([a-zA-Z0-9]{3})?$"
DATETIME_RE = {
    "YYYY-MM-DDThh:mm:ssZ": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$",
    "YYYY-MM-DD hh:mm:ss.ffffff UTC": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(\.\d+)? UTC$",
    "YYYY-MM-DD hh:mm:ss+00:00": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(\.\d+)?[+-]\d{2}:\d{2}$",
    "YYYY-MM-DD hh:mm:ss": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$",
}
SIMPLE_RE = {
    "date": r"^\d{4}-\d{2}-\d{2}$",
    "double": r"^-?\d+(\.\d+)?$",
    "int": r"^-?\d+$",
    "email": r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    "phone": r"^[+0-9 ().\-x]{7,25}$",
    "ga_client_id": r"^\d{6,12}\.\d{6,12}$",
    "month": r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}$",
}
NATIVE_TYPE = {"boolean": "boolean", "int": "integer", "double": "number"}


def read_fields(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["api_name"]: r for r in csv.DictReader(f)}


def lookup(api, standard, custom):
    if api in custom:
        return custom[api], "custom"
    if api in standard:
        return standard[api], "standard"
    for name, d in standard.items():
        if "*" in name and fnmatch.fnmatchcase(api, name):
            return d, "standard_family"
    return None, None


def value_schema(d, delivery, overrides, field_formats, col):
    """Schema for one delivered value. Values inside key-value arrays are always strings."""
    t = d["sf_type"]
    values = overrides.get(d["api_name"], d["picklist_values"])
    native = delivery.get("value_encoding") == "native" and "{" not in col
    if t == "address":
        return {"type": ["object", "null"]}
    if native and t in NATIVE_TYPE:
        return {"type": NATIVE_TYPE[t]}
    s = {}
    if t in ("id", "reference"):
        s["pattern"] = ID_RE
    elif t == "boolean":
        s["enum"] = ["true", "false"]
    elif t == "datetime":
        s["pattern"] = DATETIME_RE[field_formats.get(col, delivery["datetime"])]
    elif t in SIMPLE_RE:
        s["pattern"] = SIMPLE_RE[t]
    elif t == "url":
        s["format"] = "uri"
    if t == "picklist" and values:
        s["enum"] = values.split(";")
    if t == "multipicklist" and values:
        alt = "|".join(re.escape(v) for v in values.split(";"))
        s["pattern"] = f"^({alt})(;({alt}))*$"
        s["x-picklist-values"] = values.split(";")
    s["type"] = "string"
    return s


def parse_path(path):
    """'a.b{k}' -> [('a','object'),('b','kv'),('k','key')]; 'a.b[].c' -> [('a','object'),('b','array'),('c','field')]."""
    out = []
    for part in path.split("."):
        m = re.fullmatch(r"(\w+)\{(\w+)\}", part)
        if m:
            out += [(m.group(1), "kv"), (m.group(2), "key")]
        elif part.endswith("[]"):
            out.append((part[:-2], "array"))
        else:
            out.append((part, "field"))
    return out


def nest(fields, containers):
    """Build a nested JSON Schema object from flat leaf schemas keyed by path."""
    root = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}

    def container_desc(prefix):
        d = containers.get(prefix)
        return d["description"] if d else ""

    for path, s in fields.items():
        node, prefix = root, ""
        parts = parse_path(path)
        for i, (name, kind) in enumerate(parts):
            prefix = f"{prefix}.{name}" if prefix else name
            last = i == len(parts) - 1
            if kind == "kv":
                arr = node["properties"].setdefault(name, {
                    "type": "array", "description": container_desc(prefix), "x-container": "kv_array",
                    "items": {"type": "object", "required": ["key", "value"], "additionalProperties": False,
                              "properties": {"key": {"type": "string", "enum": []}, "value": {"type": ["string", "null"]}}},
                    "x-kv-keys": {}})
                key = parts[i + 1][0]
                arr["items"]["properties"]["key"]["enum"].append(key)
                arr["x-kv-keys"][key] = s
                break
            if kind == "array":
                arr = node["properties"].setdefault(name, {
                    "type": "array", "description": container_desc(prefix), "x-container": "object_array",
                    "items": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}})
                node, prefix = arr["items"], prefix + "[]"
                continue
            if last:
                node["properties"][name] = s
                if s.get("x-required"):
                    node["required"].append(name)
            else:
                child = node["properties"].setdefault(name, {
                    "type": "object", "description": container_desc(prefix), "x-container": "object",
                    "properties": {}, "required": [], "additionalProperties": False})
                if s.get("x-required") and name not in node["required"]:
                    node["required"].append(name)
                node = child
    return root


def compose(system, obj, client):
    base = CONTRACTS / system
    standard = read_fields(base / "standard" / f"{obj}.fields.csv")
    cdir = base / "clients" / client
    custom = read_fields(cdir / f"{obj}.custom_fields.csv")
    ext = json.loads((cdir / f"{obj}.extract.json").read_text(encoding="utf-8"))
    aliases, overrides = ext.get("field_aliases", {}), ext.get("picklist_overrides", {})
    field_formats = ext.get("field_formats", {})
    envelope = ext.get("envelope_fields", {})
    delivery = ext["delivery"]
    nested = delivery.get("structure") == "nested"
    containers = {k: v for k, v in {**standard, **custom}.items() if v["sf_type"] in CONTAINERS}

    props, required, errors = {}, [], []
    delivered_api = set()
    for col in ext["column_order"]:
        if col in envelope:
            props[col] = {"type": ["object", "null"], "x-origin": "envelope", "description": envelope[col]}
            continue
        api = aliases.get(col, col)
        d, origin = lookup(api, standard, custom)
        if d is None:
            errors.append(f"{obj}: delivered column {col!r} (api {api!r}) not in standard or custom fields")
            continue
        delivered_api.add(api)
        s = value_schema({**d, "api_name": api}, delivery, overrides, field_formats, col)
        nullable = not (d["required"] == "true" and origin != "standard_family")
        if nullable:
            s["type"] = [s["type"], "null"] if isinstance(s["type"], str) else s["type"]
        else:
            required.append(col)
        s.update({
            "description": d["description"],
            "x-sf-api-name": api,
            "x-sf-type": d["sf_type"],
            "x-origin": origin + ("_aliased" if col != api else ""),
            "x-pii": d["pii"],
            "x-group": d["group"],
        })
        if d["references"]:
            s["x-references"] = d["references"]
        props[col] = s
    if errors:
        sys.exit("\n".join(errors))

    dictionary = list(standard) + list(custom)
    not_delivered = sorted(a for a in dictionary if "*" not in a and a not in delivered_api and a not in containers)
    meta = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": ext["dataset"],
        "description": f"Raw source contract: {system} {ext['source_object']} as delivered for client {client}.",
        "x-schema-kind": "source_contract",
        "x-layer": "raw",
        "x-client": client,
        "x-source-system": system,
        "x-source-object": ext["source_object"],
        "x-contract-version": ext["contract_version"],
        "x-composed-from": [
            f"data_model/source_contracts/{system}/standard/{obj}.fields.csv",
            *([f"data_model/source_contracts/{system}/clients/{client}/{obj}.custom_fields.csv"] if custom else []),
            f"data_model/source_contracts/{system}/clients/{client}/{obj}.extract.json",
        ],
        "x-file-pattern": ext["file_pattern"],
        "x-delivery": delivery,
        "x-primary-key": ext["primary_key"],
        **({"x-consumer-link": ext["consumer_link"]} if "consumer_link" in ext else {}),
        **({"x-identity-fields": ext["identity_fields"]} if "identity_fields" in ext else {}),
        "x-column-order": ext["column_order"],
        "x-standard-fields-not-delivered": not_delivered,
        **({"x-dropped-from-extract": ext["dropped_from_extract"]} if "dropped_from_extract" in ext else {}),
        "x-known-delivery-issues": ext.get("known_delivery_issues", []),
        "x-expected-defects": ext.get("expected_defects", []),          # defects the source is known to deliver (still quarantined downstream)
        **({"x-repairs": ext["repairs"]} if "repairs" in ext else {}),
    }
    if nested:
        for col in required:
            props[col]["x-required"] = True
        body = nest(props, containers)
        for s in props.values():
            s.pop("x-required", None)
        schema = {**meta, "x-fields": props, **body}
    else:
        body = {"type": "object", "required": required, "properties": props, "additionalProperties": False}
        schema = {**meta, "type": "array", "items": body} if delivery["format"].startswith("json") else {**meta, **body}
    out = RAW_SCHEMA / ext["raw_path"] / f"{ext['dataset']}.schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = Counter(p.get("x-origin", "?") for p in props.values())
    print(f"{ext['dataset']:18} columns={len(props):3} required={len(required):2} "
          f"origin={dict(counts)} not_delivered={len(not_delivered)} -> {out.relative_to(ROOT)}")
    return schema, ext


def flatten(rec, kv_paths, prefix=""):
    """Yield (path, value) leaves of a nested record, using the contract's kv-array containers."""
    for k, v in rec.items():
        p = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            yield from flatten(v, kv_paths, p)
        elif isinstance(v, list) and p in kv_paths:
            for item in v:
                yield f"{p}{{{item.get('key')}}}", item.get("value")
        elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            for item in v:
                yield from flatten(item, kv_paths, p + "[]")
        else:
            yield p, v


def load_sample(ext):
    files = sorted(SAMPLE.rglob(ext["file_pattern"].split("<")[0] + "[0-9]*"), key=lambda p: p.name)  # digit: salesforce_order_ must not match salesforce_order_item_; any folder
    if not files:
        return None, None
    p = files[-1]
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        recs = [{h: (v if v != "" else None) for h, v in zip(header, r)} for r in data]
        return p, (header, recs, Counter(len(r) for r in data))
    if p.suffix == ".ndjson":
        recs = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
        return p, (None, recs, None)
    recs = json.loads(p.read_text(encoding="utf-8"))
    return p, (list(recs[0]), recs, None)


def value_ok(s, v):
    t = s.get("type")
    types = t if isinstance(t, list) else [t]
    if "boolean" in types:
        return isinstance(v, bool)
    if "integer" in types:
        return isinstance(v, int) and not isinstance(v, bool)
    if "number" in types:
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if not isinstance(v, str):
        return False
    return not (("enum" in s and v not in s["enum"]) or ("pattern" in s and not re.match(s["pattern"], v)))


def check(schema, ext):
    p, loaded = load_sample(ext)
    if not p:
        print(f"  no sample file for {ext['dataset']}")
        return
    header, recs, widths = loaded
    nested = "x-fields" in schema
    if nested:
        props = schema["x-fields"]
        req = {c for c in schema["x-column-order"] if "null" not in (props[c]["type"] if isinstance(props[c]["type"], list) else [props[c]["type"]])}
        kv_paths = {c.split("{")[0] for c in props if "{" in c}
    else:
        body = schema.get("items", schema)
        props, req = body["properties"], set(body["required"])
    print(f"  check {p.relative_to(ROOT)} ({len(recs)} records)")
    if header is not None and header != schema["x-column-order"]:
        missing = [c for c in schema["x-column-order"] if c not in header]
        extra = [c for c in header if c not in props]
        print(f"    column order differs; missing={len(missing)} {missing[:6]} undeclared={extra}")
    if widths and len(widths) > 1:
        print(f"    row widths vary (header={len(header)}): {dict(widths)}")
    issues = defaultdict(lambda: [0, None])
    for r in recs:
        leaves = list(flatten(r, kv_paths)) if nested else list(r.items())
        present = {k for k, v in leaves if v is not None}
        for col in req - present:
            if not nested or "[]" not in col:
                issues[(col, "required but missing")][0] += 1
        for col, v in leaves:
            s = props.get(col)
            if s is None:
                i = issues[(col, "undeclared field / key")]
                i[0] += 1
                continue
            if v is None or (isinstance(v, (dict, list)) and not nested):
                continue
            if not nested and isinstance(v, (dict, list)):
                continue
            ok = value_ok(s, v) if nested else value_ok({**s, "type": "string"}, str(v))
            if not ok:
                i = issues[(col, "value violates contract")]
                i[0] += 1
                i[1] = i[1] if i[1] is not None else v
    pk = schema.get("x-primary-key", [])
    if pk:
        keys = Counter(tuple(r.get(k) for k in pk) for r in recs)
        dup = sum(n - 1 for n in keys.values() if n > 1)
        if dup:
            issues[("+".join(pk), "duplicate primary key")] = [dup, next(k for k, n in keys.items() if n > 1)[0]]
    if not issues:
        print("    no violations")
    for (col, kind), (n, ex) in sorted(issues.items(), key=lambda x: -x[1][0]):
        print(f"    {col:30} {kind:24} n={n:4}" + (f"  e.g. {str(ex)[:45]!r}" if ex is not None else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    ap.add_argument("--check", action="store_true", help="validate sample files against the contracts")
    a = ap.parse_args()
    for system, obj in OBJECTS:
        if not (CONTRACTS / system / "clients" / a.client / f"{obj}.extract.json").exists():
            continue
        schema, ext = compose(system, obj, a.client)
        if a.check:
            check(schema, ext)


if __name__ == "__main__":
    main()
