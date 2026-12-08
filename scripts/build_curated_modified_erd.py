"""Build data_model/erd/curated_modified_erd.md: the entity relationships of the files in data/curated_modified.

Read from the folder itself, so the diagram shows what is there: every CSV (curated tables, the variant's reference and
use-case tables, the raw intelligence extracts), its row count, its column count and its key columns.
  * primary and foreign keys: the curated schemas (data_model/data_schema/curated/**: x-primary-key, x-foreign-keys);
    tables without a curated schema (variant reference / use-case tables, raw extracts) declare theirs in EXTRA below
  * logical joins (no physical key, e.g. a theme or a lookup value): LOGICAL below, drawn dotted
  * optional or required: read from the data (a foreign key with empty values is drawn optional, o|)
Three Mermaid diagrams: customer, commerce and engagement; signals and use case; intelligence. Mermaid renders on
GitHub, in VS Code and at mermaid.live.

Run: .venv/bin/python scripts/build_curated_modified_erd.py [folder under data/, default curated_modified]
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "curated_modified"
D = ROOT / "data" / FOLDER
SCHEMAS = ROOT / "data_model" / "data_schema" / "curated"
OUT = ROOT / "data_model" / "erd" / f"{FOLDER}_erd.md"
RAW = re.compile(r"_\d{8}_\d+$")
RAW_NAME = {"social_interactions": "sprinklr_social_interactions_raw", "google_trends": "google_trends_raw"}

# tables without a curated schema: primary key, foreign keys (column, table.column)
EXTRA = {
    "benefit_lookup": (["source_table", "source_field", "source_value"], []),
    "customer_variant": (["customer_id"], [("customer_id", "customer_registry.customer_id")]),
    "customer_use_case_rank": (["use_case", "customer_id"], [("customer_id", "customer_registry.customer_id")]),
    "sprinklr_social_interactions_raw": (["post_id"], []),
    "google_trends_raw": (["keyword", "market_code", "date"], []),
}
# signal tables carry customer_id without a declared foreign key: all of them hang off the registry, and so does the
# identity map (the table that resolves every identifier to its customer_id)
SIGNAL_FK = ("customer_id", "customer_registry.customer_id")
REGISTRY_FK_TABLES = {"customer_identity_map"}
# joins that are not physical keys: (from table, column, to table, column, label)
LOGICAL = [
    ("product_claim", "benefit_code", "benefit_lookup", "benefit_code", "benefit_code"),
    ("digital_event", "content_topic", "benefit_lookup", "source_value", "content_topic -> benefit"),
    ("profile_attribute", "attribute_value", "benefit_lookup", "source_value", "declared_preference -> benefit"),
    ("digital_session", "social_post_ref", "social_post", "social_post_id", "social_post_ref"),
    ("social_post", "social_post_id", "sprinklr_social_interactions_raw", "post_id", "built from (post_id)"),
    ("search_interest_monthly", "keyword", "google_trends_raw", "keyword", "built from (keyword, market, month)"),
    ("search_interest_theme_monthly", "primary_theme", "search_interest_monthly", "primary_theme", "rollup (theme, category, market, month)"),
    ("social_theme_monthly", "signal_theme", "social_post", "signal_theme", "rollup (theme, category, market, month)"),
    ("hs_customer_evidence", "evidence_code", "search_interest_theme_monthly", "primary_theme", "market evidence (market, category)"),
    ("hs_customer_evidence", "evidence_code", "social_theme_monthly", "signal_theme", "social evidence (market, category)"),
    ("customer_use_case_rank", "customer_id", "hs_customer_evidence", "customer_id", "ranked from (use_case)"),
    ("customer_content_theme_monthly", "signal_theme", "social_theme_monthly", "signal_theme", "same theme vocabulary"),
]
GROUPS = [
    ("Customer, commerce and engagement",
     "Every behaviour table carries customer_id, resolved through customer_identity_map; customer_registry is the "
     "hub. The benefit layer (product_claim.benefit_code, benefit_lookup) is the HS01 variant's addition.",
     {"customer", "commerce", "engagement", "reference"}),
    ("Signals and use case",
     "Monthly per-customer signals, the baseline-vs-window changes, the use-case evidence, and the rank built from "
     "it (customer_use_case_rank: one block of rows per use_case).",
     {"signals", "use_case"}),
    ("Intelligence (market and social)",
     "Market-level: no customer_id. Each raw extract sits beside the curated tables built from it. The only customer "
     "link is a web session that arrived from a social post (digital_session.social_post_ref).",
     {"intelligence"}),
]


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def main():
    tables = {}   # name -> dict(area, file, cols, rows, pk, fks)
    for f in sorted(D.rglob("*.csv")):
        rel = f.relative_to(D)
        stem = f.stem
        name = RAW_NAME.get(RAW.sub("", stem), stem) if RAW.search(stem) else stem
        cols, rows = read(f)
        sch = next(SCHEMAS.rglob(f"{stem}.schema.json"), None)
        if sch:
            s = json.loads(sch.read_text(encoding="utf-8"))
            pk = s.get("x-primary-key", [])
            fks = [(k["column"], k["references"]) for k in s.get("x-foreign-keys", [])]
        else:
            pk, fks = EXTRA.get(name, ([], []))
        if (rel.parts[0] == "signals" or name in REGISTRY_FK_TABLES) and "customer_id" in cols and not any(c == "customer_id" for c, _ in fks):
            fks = fks + [SIGNAL_FK]
        fks = [(c, ref) for c, ref in fks if c in cols]
        tables[name] = {"area": rel.parts[0], "file": str(rel), "cols": cols, "rows": rows, "pk": [c for c in pk if c in cols], "fks": fks}

    def entity(name):
        t = tables[name]
        fkc = {c for c, _ in t["fks"]}
        lines = [f"    {name} {{"]
        for c in t["pk"]:
            lines.append(f"        string {c} {'PK,FK' if c in fkc else 'PK'}")
        for c, _ in t["fks"]:
            if c not in t["pk"]:
                lines.append(f"        string {c} FK")
        lines.append(f'        string rows_columns "{len(t["rows"])} rows, {len(t["cols"])} columns"')
        lines.append("    }")
        return lines

    out = [f"# {FOLDER}: entity relationships", "",
           f"Generated by `scripts/build_curated_modified_erd.py` from the files in `data/{FOLDER}` (do not edit by hand).",
           "Keys come from the curated schemas (`data_model/data_schema/curated`); tables without one declare theirs in the",
           "script. Notation: `||` exactly one, `|o` zero or one (the key has empty values), `o{` many; solid lines are",
           "physical keys, dotted lines logical joins (a lookup value, a theme, a build step). A table from another",
           "diagram appears where a join reaches it.", ""]
    names = {t: tables[t] for t in tables}
    for title, note, areas in GROUPS:
        members = [n for n, t in names.items() if t["area"] in areas]
        lines = ["erDiagram"]
        shown = set(members)
        rels = []
        for n in members:
            for c, ref in tables[n]["fks"]:
                to, to_col = ref.split(".")
                if to == n:
                    continue                                   # self references are listed in the table below
                if to not in tables:
                    continue
                optional = any(not r[c] for r in tables[n]["rows"])
                rels.append(f'    {to} {"|o" if optional else "||"}--o{{ {n} : "{c}"')
                shown.add(to)
        for a, ac, b, bc, label in LOGICAL:                   # drawn wherever one side belongs (the other shown too)
            if a in tables and b in tables and (tables[a]["area"] in areas or tables[b]["area"] in areas):
                rels.append(f'    {b} }}o..o{{ {a} : "{label}"')
                shown |= {a, b}
        for n in sorted(shown, key=lambda n: (tables[n]["area"], n)):
            lines += entity(n)
        lines += sorted(set(rels))
        out += [f"## {title}", "", note, "", "```mermaid", *lines, "```", ""]
    out += ["## Files", "", "| File | Rows | Columns | Primary key | Foreign keys |", "|---|---|---|---|---|"]
    for n, t in sorted(tables.items(), key=lambda x: x[1]["file"]):
        fk = "; ".join(f"{c} → {ref}" for c, ref in t["fks"]) or "—"
        out.append(f"| `{t['file']}` | {len(t['rows'])} | {len(t['cols'])} | {', '.join(t['pk']) or '—'} | {fk} |")
    out += ["", "## Logical joins (dotted)", "", "| From | To | Join |", "|---|---|---|"]
    out += [f"| `{a}.{ac}` | `{b}.{bc}` | {l} |" for a, ac, b, bc, l in LOGICAL if a in tables and b in tables]
    customers = {r["customer_id"] for t in tables.values() if "customer_id" in t["cols"] for r in t["rows"] if r["customer_id"]}
    out += ["", f"Customers: {len(customers)} distinct customer_id across the folder; {len(tables)} files."]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(tables)} files, {len(customers)} customers")
    write_html("\n".join(out))


def write_html(md):
    """docs/reference/generated/<folder>_erd.html: the same diagrams drawn in the browser (Mermaid from a CDN), for a quick look."""
    import html as h
    parts, blocks, title = [], md.split("```"), md.splitlines()[0].lstrip("# ")
    for i, b in enumerate(blocks):
        if i % 2:
            parts.append(f'<pre class="mermaid">{h.escape(b.removeprefix("mermaid").strip())}</pre>')
        else:
            for line in b.strip().splitlines():
                if line.startswith("## "):
                    parts.append(f"<h2>{h.escape(line[3:])}</h2>")
                elif line.startswith("# ") or line.startswith("|") or not line.strip():
                    continue
                else:
                    parts.append(f"<p>{h.escape(line)}</p>")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{h.escape(title)}</title>
<style>body{{font-family:-apple-system,Segoe UI,Arial,sans-serif;max-width:1400px;margin:2rem auto;padding:0 1rem;color:#1d1d1f}}
h2{{margin-top:2.5rem}} p{{color:#444;max-width:75ch}} pre.mermaid{{background:#fafafa;border:1px solid #e5e5e5;border-radius:8px;padding:1rem;overflow:auto}}</style>
</head><body><h1>{h.escape(title)}</h1>
<p>Generated by scripts/build_curated_modified_erd.py; the file list with keys is in {OUT.relative_to(ROOT)}.</p>
{chr(10).join(parts)}
<script type="module">import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({{startOnLoad: true, er: {{layoutDirection: "LR"}}, securityLevel: "strict"}});</script>
</body></html>
"""
    page_path = ROOT / "docs" / "reference" / "generated" / f"{FOLDER}_erd.html"
    page_path.write_text(page, encoding="utf-8")
    print(f"wrote {page_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
