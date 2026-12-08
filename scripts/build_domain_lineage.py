"""Column lineage raw -> harmonized -> curated for one curated domain, generated from the mappings and schemas.

    python scripts/build_domain_lineage.py [--domain customer] [--client cpg_demo]

For every curated table of the domain it records:
  * the table: purpose, grain, primary key, rows x columns, harmonized sources;
  * the row rules (one per mapping emit): source, condition (when), explode, de-duplication, rows produced;
  * every column: the curated rule, the harmonized column(s) it reads and their rule, the raw field(s) behind them
    with their raw type, and one worked example (raw value -> harmonized value -> curated value);
  * columns the model defines but no mapping fills (not delivered by this client), and derived tables
    (identity resolution) with their derivation.
Writes:
  data_model/lineage/<domain>_domain_lineage.csv      one row per table x emit x curated column
  data_model/lineage/<domain>_domain_row_rules.csv    one row per table x emit
  docs/reference/generated/<domain>_domain_lineage.md                    readable version (one section per table)
The workbook (scripts/build_data_model_workbook.py) turns the two CSVs into sheets. Regenerate after any change to
contracts, harmonize specs, curated mappings or the domain model; never edit the outputs by hand.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from mapping_engine import PLACEHOLDER, chosen, evaluate, get, holds, load_harmonized, load_records  # noqa: E402

LINEAGE = ("source_system", "source_object", "source_record_id", "as_of_date")
EXAMPLE = {"contact": ("contact_id", "00380000P09U004"), "salesforce_user": ("user_id", "00580000P09U004"),
           "salesforce_order": ("bill_to_contact_id", "00380000P09U004"), "clickstream_events": ("login_user_id", "00580000P09U004")}
DERIVED = {"customer_identity_map": "identity resolution over identity_link + individual (scripts/build_curated_domain.py)",
           "customer_registry": "one row per resolved customer of customer_identity_map (scripts/build_curated_domain.py)"}


def rule_text(e):
    """A mapping expression as plain text: from / template / const / coalesce / var, with its transforms."""
    if "const" in e:
        return f"fixed value '{e['const']}'" if not isinstance(e["const"], bool) else f"fixed value {str(e['const']).lower()}"
    if "coalesce" in e:
        return "first present of: " + " or ".join(rule_text(x) for x in e["coalesce"])
    if "template" in e:
        s = f"pattern {e['template']}"
    elif "var" in e:
        s = "each value of the exploded list"
    else:
        s = e["from"]
    tr = []
    for t in e.get("transform", []):
        if isinstance(t, str):
            tr.append(t)
        else:
            k, v = next(iter(t.items()))
            tr.append(f"{k} {v}" if not isinstance(v, (dict, list)) else k)
    return s + (" -> " + ", ".join(tr) if tr else "")


def refs(e, explode_from=None):
    """Harmonized columns an expression reads."""
    if "const" in e:
        return []
    if "coalesce" in e:
        return list(OrderedDict.fromkeys(c for x in e["coalesce"] for c in refs(x, explode_from)))
    if "template" in e:
        return [p for p in PLACEHOLDER.findall(e["template"]) if not p.startswith("$")]
    if "var" in e:
        return [explode_from] if explode_from else []
    return [e["from"].split("{")[0].split(".")[0]]


def cond_text(c):
    if not c:
        return "every row"
    if "not_null" in c:
        return f"{c['not_null']} is present"
    if "any_not_null" in c:
        return "any of " + ", ".join(c["any_not_null"]) + " is present"
    if "equals" in c:
        return f"{c['equals']['field']} = {c['equals']['value']}"
    if "any" in c:
        return " OR ".join(cond_text(x) for x in c["any"])
    if "all" in c:
        return " AND ".join(cond_text(x) for x in c["all"])
    return json.dumps(c)


def raw_rule(hprop):
    std = hprop.get("x-standardization") or {}
    fr = std.get("from") or hprop.get("x-raw-field")
    tr = [t if isinstance(t, str) else next(iter(t)) + (f" {next(iter(t.values()))}" if not isinstance(next(iter(t.values())), (dict, list)) else "")
          for t in std.get("transform", [])]
    if "map" in std:
        tr.append(f"map {std['map']}")
    return fr, (", ".join(tr) if tr else "copied")


def raw_type(raw_schema, field):
    if not field:
        return ""
    props = raw_schema.get("properties") or raw_schema.get("items", {}).get("properties", {})   # CSV row, or JSON array of records
    p = props.get(field.split(".")[0].split("{")[0].split("[")[0])
    if any(ch in field for ch in ".{["):
        return "nested"
    if not p:
        return ""
    t = p.get("x-sf-type") or p.get("x-source-type") or p.get("type")
    return t if isinstance(t, str) else "/".join(x for x in t if x != "null")


def show(v):
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    s = str(v)
    return s if len(s) <= 60 else s[:57] + "..."


def resolution_text(rule):
    if "ref" in rule:
        return f"identity reference {rule['ref']}"
    if "id" in rule:
        return f"{rule['id'][0]} = {rule['id'][1]}"
    return f"the {rule['parent'][0]} row of {rule['parent'][1]}"


def stamped_example(ent, col):
    """The example customer's value of a stamped column in the built curated table (first matching row)."""
    for dom in ("customer", "commerce", "engagement"):
        p = ROOT / "data/curated" / dom / f"{ent}.csv"
        if p.exists():
            with p.open(encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if "00380000P09U004" in " ".join(r.values()) or "00580000P09U004" in " ".join(r.values()):
                        return r.get(col, "")
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="customer")
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    dom = a.domain
    model = json.loads((ROOT / "data_model/domain_model" / dom / "entities.json").read_text(encoding="utf-8"))
    ents = model["entities"]
    fields = [r for r in csv.DictReader((ROOT / "data_model/domain_model" / dom / "fields.csv").open(encoding="utf-8"))]
    fdef = {(r["entity"], r["column"]): r for r in fields}
    vmaps = json.loads((ROOT / "data_model/mappings" / a.client / "value_maps.json").read_text())["maps"]

    col_rows, emit_rows, sources, rule_no = [], [], {e: [] for e in ents}, Counter()
    stage_maps = [mp for st in ("identity", "curated") for mp in sorted((ROOT / "data_model/mappings" / a.client / st).rglob("*.mapping.json"))]
    for mp in stage_maps:                     # identity stage first (identity_link), then the curated domain mappings
        m = json.loads(mp.read_text(encoding="utf-8"))
        targets = [t for t in m["targets"] if t["entity"] in ents]
        if not targets:
            continue
        hschema = json.loads((ROOT / m["source_schema"]).read_text(encoding="utf-8"))
        htable = hschema.get("title") or Path(m["source_schema"]).name.split(".")[0]
        _, hrecs, _ = load_harmonized(hschema)
        hm = next((h for h in (json.loads(x.read_text()) for x in (ROOT / "data_model/mappings" / a.client / "harmonized").rglob("*.mapping.json"))
                   if h.get("dataset") == htable), None)                       # the raw -> harmonized mapping of this table
        raw_schema = json.loads((ROOT / hm["source_contract"]).read_text()) if hm else {}
        _, raw_recs, _ = load_records(hm, Counter()) if hm else (None, [], None)
        raw_id = hm["record_id"] if hm else None
        h_id = next((k for k, p in hschema["properties"].items() if (p.get("x-standardization") or {}).get("from") == raw_id), None)
        raw_by_id = {str(get(r, raw_id)): r for r in raw_recs} if raw_id else {}
        ctx = {"maps": vmaps, "defaults": m.get("defaults", {})}
        hprops = hschema["properties"]
        key, want = EXAMPLE.get(htable, (None, None))
        for t in targets:
            ent = t["entity"]
            sources[ent].append(htable)
            for e in t["emit"]:
                rule_no[ent] += 1                                     # rules numbered per table, across sources
                ei = rule_no[ent]
                label = e.get("label") or "one row per source row"
                ex = e.get("explode")
                ex_from = (ex.get("from") or ex.get("array")) if ex else None
                allowed = chosen(e, hrecs, ctx)
                n, sample = 0, None
                for i, r in enumerate(hrecs):
                    if allowed is not None and i not in allowed:
                        continue
                    if not holds(e.get("when"), r):
                        continue
                    k = (len([x for x in str(r.get(ex_from) or "").split(ex.get("separator", ";")) if x.strip()]) if ex else 1)
                    n += k
                    if sample is None and k and (want is None or str(r.get(key)) == str(want)):
                        sample = r
                if sample is None:
                    sample = next((r for i, r in enumerate(hrecs) if (allowed is None or i in allowed) and holds(e.get("when"), r)), None)
                var = None
                if sample is not None and ex:
                    var = next((x.strip() for x in str(sample.get(ex_from) or "").split(ex.get("separator", ";")) if x.strip()), None)
                raw_rec = raw_by_id.get(str(sample.get(h_id))) if (sample is not None and h_id) else None
                dist = e.get("distinct_on")
                dist = (dist if isinstance(dist, str) else dist.get("key")) if dist else ""
                emit_rows.append({"Table": ent, "Rule #": ei, "Row rule": label, "Stage": m.get("stage", ""), "Harmonized source": htable,
                                  "Condition": cond_text(e.get("when")), "Explode": f"split {ex_from} on '{ex.get('separator', ';')}'" if ex else "",
                                  "De-duplicate on": dist, "Rows produced": n})
                for col, expr in e["columns"].items():
                    hcols = refs(expr, ex_from) or [""]
                    try:
                        cur = evaluate(expr, sample, var, ctx) if sample is not None else None
                    except Exception:
                        cur = None
                    for hc in hcols:
                        hp = hprops.get(hc, {})
                        rf, rr = raw_rule(hp) if hc else ("", "")
                        col_rows.append({
                            "Table": ent, "Rule #": ei, "Row rule": label, "Curated column": col,
                            "Curated type": fdef.get((ent, col), {}).get("type", ""),
                            "Curated rule": rule_text(expr), "Harmonized table": htable if hc else "",
                            "Harmonized column": hc, "Harmonized rule": rr, "Raw field": rf or "",
                            "Raw type": raw_type(raw_schema, rf), "Example raw": show(get(raw_rec, rf)) if (raw_rec and rf) else "",
                            "Example harmonized": show(sample.get(hc)) if (sample is not None and hc) else "",
                            "Example curated": show(cur) if sample is not None else "(no rows in this build)",
                            "Meaning": fdef.get((ent, col), {}).get("description", "")})

    # columns the model defines that no mapping fills; derived tables
    filled = {(r["Table"], r["Curated column"]) for r in col_rows}
    gaps = {}
    for (ent, col), d in fdef.items():
        if col in LINEAGE or (ent, col) in filled:
            continue
        if ent in DERIVED:
            col_rows.append({"Table": ent, "Rule #": "", "Row rule": DERIVED[ent], "Curated column": col, "Curated type": d["type"],
                             "Curated rule": d.get("derivation") or d.get("description", ""), "Harmonized table": "", "Harmonized column": "",
                             "Harmonized rule": "", "Raw field": "", "Raw type": "", "Example raw": "", "Example harmonized": "",
                             "Example curated": "", "Meaning": d.get("description", "")})
        elif col not in ents[ent].get("resolution_columns", []):
            gaps.setdefault(ent, []).append(col)
        else:
            how = d.get("derivation") or d.get("description", "")
            if col == "customer_id" and ents[ent].get("customer_resolution"):
                how = "looked up in customer_identity_map, first rule that resolves: " + "; then ".join(resolution_text(x) for x in ents[ent]["customer_resolution"])
            ex = stamped_example(ent, col)
            col_rows.append({"Table": ent, "Rule #": "", "Row rule": "set from the identity stage", "Curated column": col,
                             "Curated type": d["type"], "Curated rule": how,
                             "Harmonized table": "", "Harmonized column": "", "Harmonized rule": "", "Raw field": "", "Raw type": "",
                             "Example raw": "", "Example harmonized": "", "Example curated": ex, "Meaning": d.get("description", "")})

    out = ROOT / "data_model/lineage"
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in ((f"{dom}_domain_lineage.csv", col_rows), (f"{dom}_domain_row_rules.csv", emit_rows)):
        with (out / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    # readable version
    data = ROOT / "data/curated" / dom
    md = [f"# {dom.capitalize()} domain: lineage raw → harmonized → curated", "",
          "> Generated by `scripts/build_domain_lineage.py` from the curated mappings, harmonized schemas, raw contracts and the "
          "domain model. Do not edit; regenerate. The same content is in the data model workbook (sheets Curated Lineage and "
          "Curated Row Rules) and in `data_model/lineage/`.", "",
          "Every curated row also carries `source_system`, `source_object`, `source_record_id` and `as_of_date` (added "
          "automatically), so it traces back to its harmonized and raw record. Examples follow one customer: Contact "
          "`00380000P09U004` (Veronica Harrison, New York), her User and her web visits.", "",
          "| Table | Rows × cols | Grain | Built from |", "| --- | --- | --- | --- |"]
    dims = {}
    for ent in ents:
        p = data / f"{ent}.csv"
        p = p if p.exists() else ROOT / (ents[ent].get("location") or str(p))
        if p.exists():
            rr = list(csv.reader(p.open(encoding="utf-8")))
            dims[ent] = (len(rr) - 1, len(rr[0]))
        srcs = ", ".join(dict.fromkeys(sources[ent])) or ("identity resolution" if ent in DERIVED else "")
        md.append(f"| [{ent}](#{ent.replace('_', '-')}) | {dims.get(ent, (0, 0))[0]:,} × {dims.get(ent, (0, 0))[1]} | {ents[ent].get('grain', '')} | {srcs} |")
    for ent, spec in ents.items():
        md += ["", f"## {ent}", "", spec.get("description", ""), "",
               f"**Grain:** {spec.get('grain', '')}. **Key:** {', '.join(spec.get('primary_key', []))}. "
               f"**Size:** {dims.get(ent, (0, 0))[0]:,} rows × {dims.get(ent, (0, 0))[1]} columns."]
        er = [r for r in emit_rows if r["Table"] == ent]
        if er:
            md += ["", "**Row rules.** One rule per mapping emit; a harmonized row can produce one row per rule that applies.", "",
                   "| # | Rule | Stage | From | Condition | Explode / de-duplicate | Rows |", "| --- | --- | --- | --- | --- | --- | --- |"]
            md += [f"| {r['Rule #']} | {r['Row rule']} | {r['Stage']} | {r['Harmonized source']} | {r['Condition']} | {r['Explode'] or r['De-duplicate on'] or ''} | {r['Rows produced']:,} |" for r in er]
        elif ent in DERIVED:
            md += ["", f"**Built by:** {DERIVED[ent]}."]
        cr = [r for r in col_rows if r["Table"] == ent]
        if er:
            md += ["", "**Columns.** Raw field → harmonized column → curated column, with one worked example.", "",
                   "| # | Curated column | Curated rule | Harmonized column (rule) | Raw field (type) | Example raw → harmonized → curated |",
                   "| --- | --- | --- | --- | --- | --- |"]
            for r in cr:
                if r["Rule #"] == "":
                    continue
                h = f"{r['Harmonized column']} ({r['Harmonized rule']})" if r["Harmonized column"] else "—"
                rf = f"{r['Raw field']} ({r['Raw type']})" if r["Raw field"] else "—"
                exm = (r["Example curated"] if r["Example curated"] == "(no rows in this build)" else
                       " → ".join(x or "∅" for x in (r["Example raw"], r["Example harmonized"], r["Example curated"])) if r["Harmonized column"] else (r["Example curated"] or ""))
                md.append(f"| {r['Rule #']} | {r['Curated column']} | {r['Curated rule']} | {h} | {rf} | {exm} |".replace("\n", " "))
        dr = [r for r in cr if r["Rule #"] == ""]
        if dr:
            if ent in DERIVED:
                md += ["", "**Derived columns.**", "", "| Column | Type | Derivation |", "| --- | --- | --- |"]
                md += [f"| {r['Curated column']} | {r['Curated type']} | {r['Curated rule']} |" for r in dr]
            else:
                md += ["", "**Set from the identity stage** (scripts/build_identity.py runs before the curated domain).", "",
                       "| Column | Type | Rule | Example |", "| --- | --- | --- | --- |"]
                md += [f"| {r['Curated column']} | {r['Curated type']} | {r['Curated rule']} | {r['Example curated']} |" for r in dr]
        if gaps.get(ent):
            md += ["", f"**Defined but not filled** (this client's extract does not deliver them): {', '.join(gaps[ent])}."]
    (ROOT / "docs" / "reference" / "generated" / f"{dom}_domain_lineage.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{dom}: {len(ents)} tables, {len(emit_rows)} row rules, {len(col_rows)} column lineage rows -> data_model/lineage/, docs/reference/generated/{dom}_domain_lineage.md")


if __name__ == "__main__":
    main()
