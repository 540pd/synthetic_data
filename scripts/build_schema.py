"""Extract sample rows from raw files and infer a JSON Schema for each dataset.

Reads every .csv / .ndjson / .json file in data/raw, writes the first N records
to data/sample/<same sub-folder as raw> (same file name and format) and writes an inferred JSON Schema to
data_model/data_schema/raw/<same sub-folder as raw>/<dataset>.schema.json.

With --layer harmonized it instead reads data/harmonized/*.csv (already flat,
already sample-sized) and writes data_model/data_schema/harmonized/<same sub-folder>/<dataset>.schema.json,
including primary-key / relationship metadata.

Usage (from anywhere):
    python scripts/build_schema.py                       # raw layer (default)
    python scripts/build_schema.py --layer harmonized    # harmonized layer
    python scripts/build_schema.py [--layer X] <project_root>
"""
import csv, json, re, sys
from pathlib import Path

ARGS = sys.argv[1:]
LAYER = "raw"
if "--layer" in ARGS:
    i = ARGS.index("--layer")
    LAYER = ARGS[i + 1]
    del ARGS[i:i + 2]
if LAYER not in ("raw", "harmonized"):
    sys.exit(f"Unknown layer {LAYER!r}; use raw or harmonized")
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SAMPLE = ROOT / "data" / "sample"
SCHEMA = ROOT / "data_model" / "data_schema" / "raw"
N = 100  # sample size

SAMPLE.mkdir(parents=True, exist_ok=True)
SCHEMA.mkdir(parents=True, exist_ok=True)

# Columns that must stay strings even if values look numeric (leading zeros / identifiers)
FORCE_NUMBER = re.compile(r"(latitude|longitude|amount|price|score)", re.I)
THOUSANDS = re.compile(r"^-?\d{1,3}(,\d{3})+$")

NOTES = {
    "contact": [
        "Header has 56 columns but most data rows have 55: one of the empty HomePhone/OtherPhone/Fax/AssistantName/AssistantPhone fields is missing, shifting AssistantPhone..LastReferencedDate one position left. Schema types were inferred after realigning short rows (empty value inserted at AssistantPhone). Sample file is an unmodified copy of raw.",
    ],
    "social_interactions": [
        "File is mostly UTF-8 but contains stray Windows-1252 bytes (e.g. 0x92 right single quote at byte offset 367044). Read with a tolerant decoder or fix upstream.",
        "earned_engagement is mostly integers but some values use thousands separators (e.g. \"1,247\"); kept as string - strip commas and cast to integer downstream.",
    ],
}

FORCE_STRING = re.compile(r"(id$|_id$|postal|zip|phone|fax|code$|version)", re.I)

PATTERNS = [
    ("date", re.compile(r"^\d{4}-\d{2}-\d{2}$")),
    ("date-time", re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}(:?\d{2})?| UTC)?$")),
]
MONTH_YEAR = re.compile(r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}$")


def classify_str(v):
    s = v.strip()
    if s.lower() in ("true", "false"):
        return "boolean", None
    if re.fullmatch(r"[+-]?\d+", s):
        return "integer", None
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?", s):
        return "number", None
    for fmt, rx in PATTERNS:
        if rx.match(s):
            return "string", fmt
    if MONTH_YEAR.match(s):
        return "string", "month-year (Mon YYYY)"
    return "string", None


def merge_scalar_types(kinds):
    kinds = set(kinds)
    if kinds == {"integer", "number"}:
        return "number"
    if len(kinds) == 1:
        return kinds.pop()
    return "string"


def csv_column_schema(name, values):
    non_null = [v for v in values if v is not None and v.strip() != ""]
    nullable = len(non_null) < len(values)
    col = {}
    if not non_null:
        col["type"] = ["string", "null"]
        col["description"] = "All values null in sample; type assumed string."
        return col, nullable
    results = [classify_str(v) for v in non_null]
    t = merge_scalar_types(r[0] for r in results)
    if FORCE_STRING.search(name) and t in ("integer", "number"):
        t = "string"
    if FORCE_NUMBER.search(name) and t == "integer":
        t = "number"
    if t == "string" and any(THOUSANDS.match(v.strip()) for v in non_null) and all(
            THOUSANDS.match(v.strip()) or re.fullmatch(r"-?\d+", v.strip()) for v in non_null):
        col["description"] = "Integer, sometimes formatted with thousands separators."
    fmts = {r[1] for r in results}
    if t == "string" and len(fmts) == 1 and None not in fmts:
        col["format"] = fmts.pop()
    col["type"] = [t, "null"] if nullable else t
    uniq = list(dict.fromkeys(non_null))
    col["examples"] = uniq[:3]
    if t == "string" and "format" not in col and len(uniq) <= 10 and len(non_null) >= 20:
        col["enum_observed"] = sorted(uniq)
    if t in ("integer", "number"):
        nums = [float(v) for v in non_null]
        col["minimum_observed"], col["maximum_observed"] = min(nums), max(nums)
    return col, nullable


def json_type(v):
    if v is None: return "null"
    if isinstance(v, bool): return "boolean"
    if isinstance(v, int): return "integer"
    if isinstance(v, float): return "number"
    if isinstance(v, str): return "string"
    if isinstance(v, list): return "array"
    return "object"


def infer_json(values):
    """Infer schema from a list of JSON values (all occurrences of a field)."""
    types = {json_type(v) for v in values}
    if {"integer", "number"} <= types:
        types.discard("integer")
    schema = {}
    non_null_types = sorted(types - {"null"})
    if not non_null_types:
        schema["type"] = ["string", "null"]
        schema["description"] = "All values null in sample; type assumed string."
        return schema
    schema["type"] = non_null_types[0] if len(non_null_types) == 1 else non_null_types
    if "null" in types:
        schema["type"] = (schema["type"] if isinstance(schema["type"], list) else [schema["type"]]) + ["null"]
    objs = [v for v in values if isinstance(v, dict)]
    if objs:
        keys = list(dict.fromkeys(k for o in objs for k in o))
        schema["properties"] = {k: infer_json([o.get(k) for o in objs]) for k in keys}
        schema["required"] = [k for k in keys if all(k in o for o in objs)]
    arrs = [v for v in values if isinstance(v, list)]
    if arrs:
        items = [i for a in arrs for i in a]
        schema["items"] = infer_json(items) if items else {}
    strs = [v for v in values if isinstance(v, str)]
    if strs and non_null_types == ["string"]:
        fmts = {classify_str(s)[1] for s in strs}
        if len(fmts) == 1 and None not in fmts:
            schema["format"] = fmts.pop()
        uniq = list(dict.fromkeys(strs))
        schema["examples"] = uniq[:3]
        if "format" not in schema and len(uniq) <= 10 and len(strs) >= 20:
            schema["enum_observed"] = sorted(uniq)
    elif non_null_types in (["integer"], ["number"]):
        nums = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        schema["examples"] = list(dict.fromkeys(nums))[:3]
        schema["minimum_observed"], schema["maximum_observed"] = min(nums), max(nums)
    return schema


def dataset_name(path):
    # strip trailing _<date>_<seq> suffix
    return re.sub(r"_\d{6,8}_\d+$", "", path.stem)


def header(path, fmt, n):
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": dataset_name(path),
        "x-source-file": path.name,
        "x-file-format": fmt,
        "x-sample-file": f"data/sample/{path.relative_to(RAW).as_posix()}",
        "x-inferred-from-rows": n,
    }


# ---------------------------------------------------------------- harmonized layer
# Grain / keys / relationships of each harmonized table (dataset name -> metadata).
HARMONIZED_META = {
    "contact": {"source": "contact (Salesforce Contact)", "grain": "one row per contact",
                "primary_key": ["customer_id"]},
    "salesforce_user": {"source": "salesforce_user (Salesforce User)", "grain": "one row per user",
                        "primary_key": ["customer_id"]},
    "salesforce_order": {"source": "salesforce_order (Salesforce Order)", "grain": "one row per order",
                         "primary_key": ["order_number"],
                         "foreign_keys": [{"column": "customer_id", "references": "salesforce_user.customer_id",
                                           "note": "Resolved via customerauthorizedbyid -> contact; empty when no match"}]},
    "pega_data": {"source": "pega_data (Pega customer service)", "grain": "one row per service request x consumer",
                  "primary_key": ["service_request_id", "consumer_email"],
                  "foreign_keys": [{"column": "customer_id", "references": "salesforce_user.customer_id",
                                    "note": "Resolved via consumer_email -> contact/user email; empty when no match"}]},
    "social_interactions": {"source": "social_interactions (social listening)", "grain": "one row per social post",
                            "primary_key": ["social_post_id"]},
    "google_trends": {"source": "google_trends", "grain": "one row per keyword x market x month",
                      "primary_key": ["keyword", "market_code", "month"]},
    "keyword_theme_map": {
        "source": "keyword_theme_map (manually maintained reference / taxonomy mapping for google_trends keywords)",
        "grain": "one row per tracked search keyword",
        "primary_key": ["keyword"],
        "foreign_keys": [{"column": "keyword", "references": "google_trends.keyword",
                          "note": "Every keyword requested from Google Trends must have a mapping row"}],
        "allowed_values": {
            "primary_theme": ["balance", "mindful_indulgence", "restriction", "self_permission",
                              "treat_occasion", "wellness", "self_care"],
            "secondary_theme": ["balance", "mindful_indulgence", "restriction", "self_permission",
                                "treat_occasion", "wellness", "self_care"],
            "product_category": ["cookies", "chocolate", "beauty", "other"],
            "mapping_source": ["manual", "rule"],
        },
        "column_notes": {
            "persona_relevance": "Pipe-separated persona names (see persona list). Assumed relevance - context only, not a person-level link.",
            "use_case": "Pipe-separated Hidden Signals codes the keyword is tracked for (e.g. HS01).",
            "valid_from": "Date from which this mapping applies; change a mapping by adding a new row/version rather than editing history.",
        },
    },
    "clickstream_events": {"source": "clickstream_events (web analytics)", "grain": "one row per web event",
                           "primary_key": ["event_id"],
                           "foreign_keys": [{"column": "customer_id", "references": "salesforce_user.customer_id"},
                                            {"column": "social_post_id", "references": "social_interactions.social_post_id"}]},
}
COMMON_FK = [{"column": "customer_id", "references": "salesforce_user.customer_id"}]
PRODUCT_FK_NOTE = "product_key / brand / sub_brand are conformed product attributes shared by salesforce_order, pega_data, clickstream_events and social_interactions."

if LAYER == "harmonized":
    HARM = ROOT / "data" / "harmonized"
    OUTDIR = ROOT / "data_model" / "data_schema" / "harmonized"
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(HARM.rglob("*.csv")):
        if path.relative_to(HARM).parts[0].startswith("_") or json.loads((OUTDIR / path.parent.relative_to(HARM) / f"{dataset_name(path)}.schema.json").read_text()).get("x-schema-kind") == "harmonized" if (OUTDIR / path.parent.relative_to(HARM) / f"{dataset_name(path)}.schema.json").exists() else False:
            # contract-driven harmonized tables: schemas are generated by build_harmonized_model.py
            continue
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            cols = next(reader)
            rows = list(reader)
        name = dataset_name(path)
        meta = HARMONIZED_META.get(name, {})
        props, required = {}, []
        for i, c in enumerate(cols):
            vals = [r[i] if i < len(r) else None for r in rows]
            props[c], nullable = csv_column_schema(c, vals)
            if not nullable:
                required.append(c)
            if c in meta.get("allowed_values", {}):
                props[c].pop("enum_observed", None)
                props[c]["enum"] = meta["allowed_values"][c] + ([None] if nullable else [])
            if c in meta.get("column_notes", {}):
                props[c]["description"] = meta["column_notes"][c]
        pk = meta.get("primary_key", [])
        keys = [tuple(r[cols.index(k)] for k in pk) for r in rows] if pk and all(k in cols for k in pk) else []
        fks = meta.get("foreign_keys")
        if fks is None and "customer_id" in cols and pk != ["customer_id"]:
            fks = COMMON_FK
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": name,
            "description": f"Harmonized (flattened, cleaned) {meta.get('source', name)}. Grain: {meta.get('grain', 'n/a')}.",
            "x-layer": "harmonized",
            "x-file": f"data/harmonized/{path.relative_to(HARM).as_posix()}",
            "x-file-format": "csv (UTF-8, header row, comma-delimited, empty string = null)",
            "x-lineage": (" / ".join(f"data/sample/{s.relative_to(ROOT / 'data' / 'sample').as_posix()}" for s in (ROOT / "data" / "sample").rglob(f"{path.stem}.*")) + " -> scripts/harmonize_legacy.py") if any((ROOT / "data" / "sample").rglob(f"{path.stem}.*")) else "Manually maintained reference file (no upstream source); edit the CSV directly.",
            "x-inferred-from-rows": len(rows),
            "x-primary-key": pk,
            "x-primary-key-unique-in-sample": (len(set(keys)) == len(keys)) if keys else None,
            "x-foreign-keys": fks or [],
            "x-conformed-dimensions": PRODUCT_FK_NOTE if "product_key" in cols or "sub_brand" in cols else None,
            "type": "object",
            "x-column-order": cols,
            "properties": props,
            "required": required,
        }
        schema = {k: v for k, v in schema.items() if v is not None}
        out = OUTDIR / path.parent.relative_to(HARM) / f"{name}.schema.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{path.name:45} rows={len(rows):4} cols={len(cols):3} pk_unique={schema.get('x-primary-key-unique-in-sample')} -> {out.relative_to(OUTDIR.parent).as_posix()}")
    sys.exit(0)


def sample_path(path):
    """Sample file mirrors the raw sub-folder hierarchy."""
    out = SAMPLE / path.relative_to(RAW)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


summary = []
for path in sorted(p for p in RAW.rglob("*") if p.is_file()):
    ext = path.suffix.lower()
    if ext == ".csv":
        with path.open(encoding="utf-8-sig", errors="replace", newline="") as f:
            reader = csv.reader(f)
            cols = next(reader)
            rows = [r for _, r in zip(range(N), reader)]
        with sample_path(path).open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        infer_rows = rows
        if dataset_name(path) == "contact":
            ai = cols.index("AssistantPhone")
            infer_rows = [r[:ai] + [""] + r[ai:] if len(r) == len(cols) - 1 else r for r in rows]
        props, required = {}, []
        for i, c in enumerate(cols):
            vals = [r[i] if i < len(r) else None for r in infer_rows]
            props[c], nullable = csv_column_schema(c, vals)
            if not nullable:
                required.append(c)
        schema = header(path, "csv", len(rows))
        schema.update({"type": "object", "x-column-order": cols, "properties": props, "required": required})
    elif ext == ".ndjson":
        records = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
                if len(records) >= N:
                    break
        with sample_path(path).open("w", encoding="utf-8", newline="\n") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        schema = header(path, "ndjson", len(records))
        schema.update(infer_json(records))
    elif ext == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        records = data[:N] if isinstance(data, list) else [data]
        sample_path(path).write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
        schema = header(path, "json (array of records)", len(records))
        item = infer_json(records)
        schema.update({"type": "array", "items": item})
    else:
        continue
    if dataset_name(path) in NOTES:
        schema["x-data-quality-notes"] = NOTES[dataset_name(path)]
    out = SCHEMA / path.parent.relative_to(RAW) / f"{dataset_name(path)}.schema.json"
    # Never overwrite a composed source contract (scripts/build_raw_contract.py); keep the inferred one beside it.
    if out.exists() and json.loads(out.read_text(encoding="utf-8")).get("x-schema-kind") == "source_contract":
        out = out.with_name(f"{dataset_name(path)}.inferred.schema.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schema, indent=2, ensure_ascii=False), encoding="utf-8")
    nprops = len(schema.get("properties") or schema.get("items", {}).get("properties", {}))
    summary.append((path.name, len(records) if ext != ".csv" else len(rows), nprops, out.relative_to(SCHEMA.parent).as_posix()))

for s in summary:
    print(f"{s[0]:45} sample_rows={s[1]:4} top_level_fields={s[2]:4} -> {s[3]}")
