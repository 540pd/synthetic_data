"""Validate generated raw files against the raw source contracts. Uses the repo's own contract checker functions
(scripts/build_raw_contract.py: flatten, value_ok) so this check and the contract tooling can never disagree."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from .catalog import REPO

sys.path.insert(0, str(REPO / "scripts"))
from build_raw_contract import flatten, value_ok  # noqa: E402


def check_file(schema_path: Path, data_path: Path) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    issues: Counter = Counter()
    if data_path.suffix == ".csv":
        with data_path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        header = rows[0]
        if header != schema["x-column-order"]:
            issues["header differs from contract column order"] += 1
        bad_width = sum(len(r) != len(header) for r in rows[1:])
        if bad_width:
            issues["row width differs from header"] += bad_width
        recs = [{h: (v if v != "" else None) for h, v in zip(header, r)} for r in rows[1:]]
    elif data_path.suffix == ".ndjson":
        recs = [json.loads(line) for line in data_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        recs = json.loads(data_path.read_text(encoding="utf-8"))
    nested = "x-fields" in schema
    if nested:
        props = schema["x-fields"]
        req = {c for c in schema["x-column-order"] if "null" not in (props[c]["type"] if isinstance(props[c]["type"], list) else [props[c]["type"]])}
        kv_paths = {c.split("{")[0] for c in props if "{" in c}
    else:
        body = schema.get("items", schema)
        props, req, kv_paths = body["properties"], set(body["required"]), set()
    for r in recs:
        leaves = list(flatten(r, kv_paths)) if nested else list(r.items())
        present = {k for k, v in leaves if v is not None}
        for col in req - present:
            if not nested or "[]" not in col:
                issues[f"{col}: required but missing"] += 1
        for col, v in leaves:
            s = props.get(col)
            if s is None:
                issues[f"{col}: undeclared field"] += 1
                continue
            if v is None or isinstance(v, (dict, list)):
                continue
            ok = value_ok(s, v) if nested else value_ok({**s, "type": "string"}, str(v))
            if not ok:
                issues[f"{col}: value violates contract (e.g. {str(v)[:40]!r})"] += 1
    pk = schema.get("x-primary-key", [])
    if pk:
        keys = Counter(tuple(r.get(k) for k in pk) for r in recs)
        dup = sum(n - 1 for n in keys.values() if n > 1)
        if dup and "duplicate_primary_key" not in schema.get("x-expected-defects", []):   # a declared, known defect is not a surprise
            issues[f"{'+'.join(pk)}: duplicate primary key"] += dup
    return [f"{k} (n={n})" for k, n in issues.items()]
