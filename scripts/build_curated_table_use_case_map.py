"""Link curated domain / intelligence tables (not signals) to use cases, rule by rule.

Restored from the first build_curated_use_case_map.py (that name now builds curated/use_case/customer_use_case_map).
Run after audit_lineage.py and audit_downstream_lineage.py, which write the two lineage inputs below; every rule in
hs_evidence_catalog.csv is covered, with its definition role (must_have / strengthener / disqualifier / context) and
must-have group for use cases that have a definition card.

Reads 18_evidence_lineage (use case -> signal table.column) and
32_downstream_lineage (signal column -> source columns), resolves signal-to-signal
hops, and writes:
  data_model/use_case_mapping/curated_table_use_case_map.csv   (one row per use case x evidence x curated table)
  data_model/use_case_mapping/curated_table_use_case_matrix.csv (curated table x HS01..HS10)
"""
import csv, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1] / "data_model"
EVID = ROOT / "data_model_csv/18_evidence_lineage.csv"
DOWN = ROOT / "data_model_csv/32_downstream_lineage.csv"
TBL = ROOT / "data_model_csv/28_table_usage.csv"
CAT = ROOT / "signal_model/hs_evidence_catalog.csv"
OUT = ROOT / "use_case_mapping"

tables = {r["Table"]: r["Area / domain"] for r in csv.DictReader(open(TBL, encoding="utf-8")) if r["Layer"] == "Curated"}
signal_tables = {t for t, a in tables.items() if a == "signals"}
src = {(r["Table"], r["Column"]): [s.strip() for s in r["Source columns"].split(";") if s.strip()]
       for r in csv.DictReader(open(DOWN, encoding="utf-8")) if r["Layer"] == "Signals"}

def resolve(table, col, seen=()):
    """Return set of (curated_table, column) reached from a signal column."""
    if table not in signal_tables:
        return {(table, col)}
    out = set()
    for s in src.get((table, col), []):
        t, c = s.split(".", 1)
        if (t, c) in seen:
            continue
        if t in signal_tables:
            out |= resolve(t, c, seen + ((t, c),))
        elif t in tables:
            out.add((t, c))
    return out

defn = {r["evidence_code"]: r for r in csv.DictReader(open(CAT, encoding="utf-8"))}
order = {c: i for i, c in enumerate(defn)}
rows = collections.OrderedDict()
for e in csv.DictReader(open(EVID, encoding="utf-8")):
    sig_t = e["Signal table"].split(".")[-1]
    tables.setdefault(sig_t, e["Signal table"].split(".")[1])
    via = f'{sig_t}.{e["Signal column"]}' if sig_t in signal_tables else "(read directly)"
    for t, c in sorted(resolve(sig_t, e["Signal column"])):
        k = (e["Use case"], e["Evidence"], t)
        r = rows.setdefault(k, {"use_case": e["Use case"], "evidence": e["Evidence"],
                                "strength": e["Strength"], "role": e["Role"],
                                "definition_role": defn.get(e["Evidence"], {}).get("definition_role", ""),
                                "definition_group": defn.get(e["Evidence"], {}).get("definition_group", ""),
                                "curated_domain": tables.get(t, ""), "curated_table": t,
                                "curated_columns": set(), "indicators": set(), "via_signal": set(),
                                "original_source": e["Original source"]})
        r["curated_columns"].add(c); r["indicators"].add(e["Indicator"]); r["via_signal"].add(via)

missing = sorted(set(defn) - {k[1] for k in rows})
assert not missing, f"rules with no curated table in the lineage: {missing}"
rows = collections.OrderedDict(sorted(rows.items(), key=lambda kv: (kv[0][0], order.get(kv[0][1], 999), kv[0][2])))
fields = ["use_case", "evidence", "strength", "role", "definition_role", "definition_group", "curated_domain", "curated_table",
          "curated_columns", "indicators", "via_signal", "original_source"]
with open(OUT / "curated_table_use_case_map.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fields); w.writeheader()
    for r in rows.values():
        w.writerow({k: "; ".join(sorted(v)) if isinstance(v, set) else v for k, v in r.items()})

ucs = sorted({r["use_case"] for r in rows.values()})
mx = collections.defaultdict(lambda: collections.defaultdict(set))
for r in rows.values():
    mx[r["curated_table"]][r["use_case"]].add(r["role"])
with open(OUT / "curated_table_use_case_matrix.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["curated_domain", "curated_table", *ucs, "use_case_count"])
    for t in sorted(mx, key=lambda t: (tables.get(t, ""), t)):
        w.writerow([tables.get(t, ""), t, *["/".join(sorted(mx[t][u])) for u in ucs], sum(1 for u in ucs if mx[t][u])])
print(len(rows), "rows;", len(mx), "curated tables")
