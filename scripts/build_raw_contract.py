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
SAMPLE = ROOT / "data" / "sample"

OBJECTS = [("salesforce", "contact"), ("salesforce", "user")]

ID_RE = r"^[a-zA-Z0-9]{15}([a-zA-Z0-9]{3})?$"
DATETIME_RE = {
    "YYYY-MM-DDThh:mm:ssZ": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$",
    "YYYY-MM-DD hh:mm:ss.ffffff UTC": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(\.\d+)? UTC$",
}
SIMPLE_RE = {
    "date": r"^\d{4}-\d{2}-\d{2}$",
    "double": r"^-?\d+(\.\d+)?$",
    "int": r"^-?\d+$",
    "email": r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    "phone": r"^[+0-9 ().\-x]{7,25}$",
}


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


def value_schema(d, delivery, overrides):
    t = d["sf_type"]
    values = overrides.get(d["api_name"], d["picklist_values"])
    s = {}
    if t in ("id", "reference"):
        s["pattern"] = ID_RE
    elif t == "boolean":
        s["enum"] = ["true", "false"]
    elif t == "datetime":
        s["pattern"] = DATETIME_RE[delivery["datetime"]]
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
    if t == "address":
        return {"type": ["object", "null"]}
    s["type"] = "string"
    return s


def compose(system, obj, client):
    base = CONTRACTS / system
    standard = read_fields(base / "standard" / f"{obj}.fields.csv")
    cdir = base / "clients" / client
    custom = read_fields(cdir / f"{obj}.custom_fields.csv")
    ext = json.loads((cdir / f"{obj}.extract.json").read_text(encoding="utf-8"))
    aliases, overrides = ext.get("field_aliases", {}), ext.get("picklist_overrides", {})
    envelope = ext.get("envelope_fields", {})
    delivery = ext["delivery"]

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
        s = value_schema({**d, "api_name": api}, delivery, overrides)
        nullable = not (d["required"] == "true" and origin != "standard_family")
        if nullable and s.get("type") == "string":
            s["type"] = ["string", "null"]
        if not nullable:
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

    not_delivered = sorted(a for a in list(standard) + list(custom) if "*" not in a and a not in delivered_api)
    meta = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": ext["dataset"],
        "description": f"Raw source contract: {system} {ext['source_object']} as delivered for client {client}.",
        "x-schema-kind": "source_contract",
        "x-layer": "raw",
        "x-client-id": client,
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
        "x-column-order": ext["column_order"],
        "x-standard-fields-not-delivered": not_delivered,
        "x-known-delivery-issues": ext.get("known_delivery_issues", []),
    }
    body = {"type": "object", "required": required, "properties": props, "additionalProperties": False}
    if delivery["format"].startswith("json"):
        schema = {**meta, "type": "array", "items": body}
    else:
        schema = {**meta, **body}
    out = RAW_SCHEMA / ext["raw_path"] / f"{ext['dataset']}.schema.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = Counter(p.get("x-origin", "?") for p in props.values())
    print(f"{ext['dataset']:16} columns={len(props):3} required={len(required):2} "
          f"origin={dict(counts)} not_delivered={len(not_delivered)} -> {out.relative_to(ROOT)}")
    return schema, ext


def load_sample(ext):
    files = sorted((SAMPLE / ext["raw_path"]).glob(ext["file_pattern"].split("<")[0] + "*"))
    if not files:
        return None, None
    p = files[-1]
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        recs = [{h: (v if v != "" else None) for h, v in zip(header, r)} for r in data]
        return p, (header, recs, Counter(len(r) for r in data))
    recs = json.loads(p.read_text(encoding="utf-8"))
    return p, (list(recs[0]), recs, None)


def check(schema, ext):
    p, loaded = load_sample(ext)
    if not p:
        print(f"  no sample file for {ext['dataset']}")
        return
    header, recs, widths = loaded
    body = schema.get("items", schema)
    props, req = body["properties"], set(body["required"])
    print(f"  check {p.relative_to(ROOT)} ({len(recs)} records)")
    if header != schema["x-column-order"]:
        missing = [c for c in schema["x-column-order"] if c not in header]
        extra = [c for c in header if c not in props]
        print(f"    column order differs; missing={len(missing)} {missing[:6]} undeclared={extra}")
    if widths and len(widths) > 1:
        print(f"    row widths vary (header={len(header)}): {dict(widths)}")
    issues = defaultdict(lambda: [0, None])
    for r in recs:
        for col, v in r.items():
            s = props.get(col)
            if s is None:
                continue
            if v is None:
                if col in req:
                    issues[(col, "required but null")][0] += 1
                continue
            if isinstance(v, (dict, list)):
                continue
            v = str(v)
            bad = ("enum" in s and v not in s["enum"]) or ("pattern" in s and not re.match(s["pattern"], v))
            if bad:
                i = issues[(col, "value violates contract")]
                i[0] += 1
                i[1] = i[1] or v
    if not issues:
        print("    no violations")
    for (col, kind), (n, ex) in sorted(issues.items(), key=lambda x: -x[1][0]):
        print(f"    {col:28} {kind:24} n={n:3}" + (f"  e.g. {ex[:45]!r}" if ex else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    ap.add_argument("--check", action="store_true", help="validate sample files against the contracts")
    a = ap.parse_args()
    for system, obj in OBJECTS:
        schema, ext = compose(system, obj, a.client)
        if a.check:
            check(schema, ext)


if __name__ == "__main__":
    main()
