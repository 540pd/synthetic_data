"""Audit: can every curated domain column be traced back to harmonized and raw, without assumed values?

    python scripts/audit_lineage.py      (after scripts/build_domain_lineage.py for customer, commerce, engagement)

Reads the generated column lineage (data_model/lineage/<domain>_domain_lineage.csv), the harmonized schemas, the raw
sample and the value maps, and classifies every curated column:
  traced            value comes from raw field(s), possibly cleaned / cast / pattern-built
  traced, mapped    value comes from raw through a value map (checked: every raw value delivered is in the map)
  traced, fallback  first present of several raw fields (the later fields stand in when the first is empty)
  structural        a fixed value that only names the source field the row came from (e.g. channel 'email' on the
                    row built from Contact.Email) - traceable through the row rule
  assumed           a fixed or default value the raw data does not deliver (a modelling assumption)
  derived           computed by a stage from traced columns (identity resolution, state changes, parent stamp)
  lineage           record lineage: source system / object (mapping config), record id and extract date (raw)
  not delivered     defined in the model, never filled by this client's extract
Writes data_model/lineage/curated_lineage_audit.csv and prints a summary; exit 1 if any column is untraced.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from mapping_engine import get, load_records  # noqa: E402

DOMAINS = ("customer", "commerce", "engagement")
LINEAGE = {"source_system": "mapping config (the source system the mapping reads)",
           "source_object": "mapping config, or the emit's lineage.source_object (e.g. visit)",
           "source_record_id": "raw record id (mapping record_id, e.g. Contact.Id, visitId)",
           "as_of_date": "raw file name date (extract date), carried by harmonized as_of_date"}
STRUCTURAL = {"channel", "usage", "purpose", "attribute_group", "attribute_name", "value_type", "source_field", "id_namespace", "id_type",
              "claim_type", "touchpoint",
              "is_primary"}   # documented rule: Salesforce's standard Email / Phone / Mailing address are the primary contact points
VMAPS = json.loads((ROOT / "data_model/mappings/cpg_demo/value_maps.json").read_text())["maps"]


def raw_values():
    """(harmonized table, raw field) -> set of raw values delivered (for checking value-map coverage)."""
    out = {}
    for p in (ROOT / "data_model/mappings/cpg_demo/harmonized").rglob("*.mapping.json"):
        m = json.loads(p.read_text())
        _, recs, _ = load_records(m, Counter())
        out[m["dataset"]] = recs
    return out


def maps_in(text):
    return re.findall(r"map ([a-z0-9_]+)", text or "")


def state_change_columns():
    """Columns filled by a keep_state_changes rule (derived from later observations of the same state)."""
    out = {}
    for p in (ROOT / "data_model/mappings/cpg_demo/curated").rglob("*.mapping.json"):
        for t in json.loads(p.read_text())["targets"]:
            for e in t["emit"]:
                k = e.get("keep_state_changes")
                if k:
                    out[(t["entity"], k["last_seen"])] = f"last {k['order_by']} of the same {', '.join(k['state'])} (keep_state_changes over {', '.join(k['key'])})"
    return out


def row_backtrace():
    """Every curated row's source_record_id must exist in its harmonized source table and in the raw extract."""
    problems, checked = [], 0
    hm = {json.loads(p.read_text())["dataset"]: json.loads(p.read_text()) for p in (ROOT / "data_model/mappings/cpg_demo/harmonized").rglob("*.mapping.json")}
    for st in ("identity", "curated"):
        for p in sorted((ROOT / "data_model/mappings/cpg_demo" / st).rglob("*.mapping.json")):
            m = json.loads(p.read_text())
            hs = json.loads((ROOT / m["source_schema"]).read_text())
            htab = hs["title"]
            with (ROOT / hs["x-file"]).open(encoding="utf-8") as f:
                hrows = list(csv.DictReader(f))
            raw_m = hm[htab]
            _, raw_recs, _ = load_records(raw_m, Counter())
            for t in m["targets"]:
                for e in t["emit"]:
                    lin = e.get("lineage", {})
                    rid = lin.get("record_id", m["record_id"])
                    obj = lin.get("source_object", m["source_object"])
                    hids = {r.get(rid) for r in hrows}
                    raw_col = (hs["properties"].get(rid, {}).get("x-standardization") or {}).get("from")
                    rids = {str(get(r, raw_col)).strip() for r in raw_recs} if raw_col else set()
                    ent = t["entity"]
                    path = next((x for x in [ROOT / "data/curated" / d / f"{ent}.csv" for d in DOMAINS] + [ROOT / "data/curated/_identity" / f"{ent}.csv"] if x.exists()), None)
                    with path.open(encoding="utf-8") as f:
                        cur = [r for r in csv.DictReader(f) if r["source_object"] == obj and r["source_system"] == m["source_system"]]
                    for r in cur:
                        checked += 1
                        if r["source_record_id"] not in hids:
                            problems.append((ent, r["source_record_id"], f"not in harmonized {htab}.{rid}"))
                        elif raw_col and r["source_record_id"] not in rids:
                            problems.append((ent, r["source_record_id"], f"not in raw {raw_col}"))
    return problems, checked


def session_consistency():
    """digital_session takes its visit fields from one event per visit: they must be the same on every event of the visit."""
    m = json.loads((ROOT / "data_model/mappings/cpg_demo/curated/web_analytics/clickstream.mapping.json").read_text())
    emit = next(t for t in m["targets"] if t["entity"] == "digital_session")["emit"][0]
    hs = json.loads((ROOT / m["source_schema"]).read_text())
    with (ROOT / hs["x-file"]).open(encoding="utf-8") as f:
        ev = list(csv.DictReader(f))
    cols = sorted({c for x in emit["columns"].values() for c in (re.findall(r"\{([a-z_]+)\}", x.get("template", "")) + [x.get("from", "")]) if c})
    by = defaultdict(list)
    for r in ev:
        by[r["visit_id"]].append(r)
    varying = Counter(c for rows in by.values() for c in cols if c in rows[0] and len({r[c] for r in rows}) > 1)
    return varying, len(by), cols


def main():
    raws = raw_values()
    derived_extra = state_change_columns()
    hschemas = {}
    for p in (ROOT / "data_model/data_schema/harmonized").rglob("*.schema.json"):
        s = json.loads(p.read_text())
        hschemas[s["title"]] = s
    rows = []
    for dom in DOMAINS:
        ents = json.loads((ROOT / "data_model/domain_model" / dom / "entities.json").read_text())["entities"]
        fields = list(csv.DictReader((ROOT / "data_model/domain_model" / dom / "fields.csv").open(encoding="utf-8")))
        lin = list(csv.DictReader((ROOT / "data_model/lineage" / f"{dom}_domain_lineage.csv").open(encoding="utf-8")))
        by_col = defaultdict(list)
        for r in lin:
            by_col[(r["Table"], r["Curated column"])].append(r)
        for f in fields:
            ent, col = f["entity"], f["column"]
            src = by_col.get((ent, col), [])
            issues, cls, raw_fields, rules = [], "", sorted({r["Raw field"] for r in src if r["Raw field"]}), sorted({r["Curated rule"] for r in src})
            hcols = sorted({f"{r['Harmonized table']}.{r['Harmonized column']}" for r in src if r["Harmonized column"]})
            if col in LINEAGE:
                cls, why = "lineage", LINEAGE[col]
            elif (ent, col) in derived_extra:
                cls, why = "derived", derived_extra[(ent, col)]
            elif not src:
                cls, why = "not delivered", "no mapping fills it; no raw field in this client's extract"
            elif all(r["Rule #"] == "" for r in src):
                cls, why = "derived", src[0]["Curated rule"]
            else:
                mapped = [r for r in src if r["Rule #"]]
                consts = [r for r in mapped if r["Curated rule"].startswith("fixed value") or "or fixed value" in r["Curated rule"]]
                untraced = [r for r in mapped if r["Harmonized column"] and not r["Raw field"]]
                if untraced:
                    issues.append("harmonized column without a raw field: " + ", ".join(sorted({r["Harmonized column"] for r in untraced})))
                pure_const = [r for r in consts if not r["Harmonized column"]]
                if pure_const and len(pure_const) == len({r["Rule #"] for r in mapped}) * 1 and all(not r["Harmonized column"] for r in mapped):
                    vals = sorted({r["Curated rule"].replace("fixed value ", "") for r in pure_const})
                    if col in STRUCTURAL:
                        cls, why = "structural", "fixed per row rule: " + ", ".join(vals)
                    else:
                        cls, why = "assumed", "fixed value not delivered by raw: " + ", ".join(vals)
                elif all(re.search(r"-> is_not_null or fixed value false$", r["Curated rule"]) for r in mapped):
                    cls, why = "derived", "presence of " + ", ".join(sorted({r["Harmonized column"] for r in mapped})) + " (filled -> true, empty -> false)"
                elif any("or fixed value" in r["Curated rule"] for r in mapped):
                    cls, why = "assumed", "raw value, else a default: " + "; ".join(sorted({r["Curated rule"] for r in mapped}))
                elif any(r["Curated rule"].startswith("first present of") for r in mapped):
                    cls, why = "traced, fallback", "; ".join(sorted({r["Curated rule"] for r in mapped}))
                elif any(maps_in(r["Curated rule"]) or maps_in(r["Harmonized rule"]) for r in mapped):
                    cls, why = "traced, mapped", "; ".join(sorted({m for r in mapped for m in maps_in(r["Curated rule"]) + maps_in(r["Harmonized rule"])}))
                elif pure_const:
                    cls, why = ("structural" if col in STRUCTURAL else "assumed"), "fixed on some rules: " + ", ".join(sorted({r["Curated rule"] for r in pure_const}))
                else:
                    cls, why = "traced", "; ".join(rules)[:200]
                # value maps: every raw value delivered must be in the map (a _default would otherwise hide it)
                for r in mapped:
                    for mname in maps_in(r["Curated rule"]) + maps_in(r["Harmonized rule"]):
                        vm = VMAPS.get(mname, {})
                        recs = raws.get(r["Harmonized table"], [])
                        seen = {str(get(x, r["Raw field"])).strip() for x in recs if r["Raw field"] and get(x, r["Raw field"]) not in (None, "")}
                        keys = {k.lower() for k in vm if k != "_default"}
                        miss = sorted(v for v in seen if v.lower() not in keys and v.strip().lower() not in keys)
                        if miss and "_default" in vm:
                            issues.append(f"map {mname}: raw values {miss[:5]} not in the map, silently set to '{vm['_default']}'")
                        elif miss and mname not in ("country_name_to_iso2",):
                            issues.append(f"map {mname}: raw values {miss[:5]} not in the map (become empty)")
            if cls in ("assumed",):
                issues.append("assumed value (not in raw)")
            rows.append({"Domain": dom, "Table": ent, "Column": col, "Class": cls, "Raw fields": "; ".join(raw_fields),
                         "Harmonized columns": "; ".join(hcols), "How": why, "Issue": " | ".join(dict.fromkeys(issues))})
    out = ROOT / "data_model/lineage/curated_lineage_audit.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(Counter(r["Class"] for r in rows))
    for r in rows:
        if r["Issue"]:
            print(f"  {r['Table']}.{r['Column']}: [{r['Class']}] {r['Issue']} :: {r['How'][:120]}")
    problems, checked = row_backtrace()
    print(f"row backtrace: {checked} curated rows checked against harmonized and raw; problems: {len(problems)} {problems[:5]}")
    varying, visits, cols = session_consistency()
    print(f"digital_session: {visits} visits; visit fields that differ between events of the same visit: {dict(varying) or 'none'}")
    untraced = [r for r in rows if r["Class"] == "" or "without a raw field" in r["Issue"]] + problems
    print(f"{len(rows)} columns audited -> {out.relative_to(ROOT)}; untraced: {len(untraced)}")
    sys.exit(1 if untraced else 0)


if __name__ == "__main__":
    main()
