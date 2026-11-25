"""Generate the data model diagrams (Mermaid) from the data model CSVs, so they never drift from the model.

    python scripts/build_diagrams.py        (after scripts/build_data_model_workbook.py)

Reads data_model/data_model_csv/: 02_table_catalog, 03_column_dictionary, 07_relationships, 28_table_usage.
Writes data_model/erd/:
  README.md               index and notation
  lineage.md              layer overview + table-level lineage raw -> harmonized -> curated -> golden
  raw_erd.md, harmonized_erd.md, curated_domain_erd.md, curated_signals_erd.md, golden_erd.md
Each ERD shows every table of the layer with its primary key, its join columns and its column count; full column
lists are in the workbook (Column Dictionary). Mermaid renders on GitHub, in VS Code and at mermaid.live.
"""
import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data_model" / "data_model_csv"
OUT = ROOT / "data_model" / "erd"
rd = lambda n: list(csv.DictReader((CSV / n).open(encoding="utf-8")))

catalog = [r for r in rd("02_table_catalog.csv") if r["Status"] != "Parked"]
cols = defaultdict(list)
for r in rd("03_column_dictionary.csv"):
    cols[(r["Layer"], r["Table"])].append(r)
rels = rd("07_relationships.csv")
usage = {(r["Layer"], r["Table"]): r for r in rd("28_table_usage.csv")}

SIGNAL_TABLES = sorted(r["Table"] for r in catalog if r["Layer"] == "Curated" and r["Area / domain"] == "signals")
REF_TABLES = {"use_case_catalog", "audiences catalogue", "indicator_catalog", "hs_evidence_catalog", "content_topic_catalog"}
LEFT = {"many": "}o", "1": "||", "0..1": "|o"}
RIGHT = {"many": "o{", "1": "||", "0..1": "o|"}
TYPE = {"string": "string", "integer": "int", "number": "decimal", "boolean": "boolean", "date": "date", "datetime": "datetime",
        "timestamp": "datetime", "picklist": "string", "reference": "string", "id": "string", "double": "decimal", "currency": "decimal",
        "email": "string", "phone": "string", "textarea": "string", "url": "string", "object": "object", "array": "array"}


def ident(name):
    return re.sub(r"[^A-Za-z0-9_]", "_", name).strip("_")


def label(text):
    return text.replace('"', "'")[:60]


def mtype(t):
    t = (t or "string").split("|")[0].strip().lower()
    return TYPE.get(t, "string")


def expand(table):
    return SIGNAL_TABLES if table == "customer_* signal tables" else [table]


def erd(layer, tables, title, intro, include_refs=False):
    tables = set(tables)
    keys = defaultdict(dict)                       # table -> {column: marker}
    edges = []
    for r in rels:
        if r["Layer"] != layer:
            continue
        for frm in expand(r["From table"]):
            to = r["To table"]
            if frm not in tables or (to not in tables and not (include_refs and to in REF_TABLES)):
                continue
            card = [c.strip() for c in r["Cardinality"].split(":")]
            if len(card) != 2 or card[0] not in LEFT or card[1] not in RIGHT:
                continue
            style = ".." if r["Join type"] in ("Conformed attribute", "Business key", "Identity reference", "Reference") else "--"
            edges.append(f'    {ident(frm)} {LEFT[card[0]]}{style}{RIGHT[card[1]]} {ident(to)} : "{label(r["From column(s)"])}"')
            for c in re.split(r"[,/]", r["From column(s)"]):
                c = c.strip()
                if re.fullmatch(r"[a-z][a-z0-9_]*", c):
                    keys[frm][c] = "FK"
    lines = [f"# {title}", "", intro, "", "```mermaid", "erDiagram"]
    for t in sorted(tables):
        cs = cols.get((layer, t), [])
        pk = [c["Column"] for c in cs if c["PK"] == "Y"]
        shown = list(dict.fromkeys(pk + sorted(keys.get(t, {}))))
        lines.append(f"    {ident(t)} {{")
        for c in shown:
            meta = next((x for x in cs if x["Column"] == c), None)
            marker = ",".join(m for m in (("PK" if c in pk else ""), ("FK" if c in keys.get(t, {}) else "")) if m)
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", c):
                continue
            lines.append(f"        {mtype(meta['Data type'] if meta else 'string')} {c}{' ' + marker if marker else ''}")
        lines.append(f'        string column_count "{len(cs)} columns"')
        lines.append("    }")
    if include_refs:
        for t in sorted(REF_TABLES):
            if any(f" {ident(t)} :" in e for e in edges):                 # only catalogues this diagram links to
                lines.append(f'    {ident(t)} {{\n        string reference "catalogue in data_model"\n    }}')
    lines += edges + ["```", "", "Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a",
                      "dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's",
                      "full column count (all columns: workbook sheet Column Dictionary).", ""]
    return "\n".join(lines)


def node(layer, table):
    return f"{layer[0].lower()}_{ident(table)}"


def lineage():
    by_layer = defaultdict(list)
    for r in catalog:
        if r["Layer"] != "Seed":
            by_layer[r["Layer"]].append(r["Table"])
    out = ["# Data lineage", "",
           "How data moves through the layers, from the tables' upstream lists (workbook sheet Table Usage). Each arrow is labelled",
           "with the stage that does the work; the Glue job of each stage is in the last section.", "",
           "## Layer overview", "", "```mermaid", "flowchart LR",
           '    SRC["Sources<br/>Salesforce Contact, User, Product2, Order, OrderItem<br/>web analytics clickstream"]',
           '    RAW["Raw<br/>CSV / JSON / NDJSON as delivered"]',
           '    HARM["Harmonized<br/>one clean table per source object"]',
           '    DOM["Curated domain<br/>customer, commerce, engagement<br/>+ identity resolution"]',
           '    SIG["Curated signals<br/>monthly facts, indicator changes,<br/>Hidden Signal evidence"]',
           '    GOLD["Golden<br/>customer_360, need state,<br/>audiences, features"]',
           '    USE["Athena views, activation"]',
           "    SRC -->|daily extract| RAW",
           "    RAW -->|harmonize + plausibility| HARM",
           "    HARM -->|curated mappings + identity| DOM",
           "    DOM -->|signal catalogues| SIG",
           "    DOM --> GOLD",
           "    SIG -->|evidence, need state| GOLD",
           "    GOLD --> USE", "```", "", "## Table lineage", "", "```mermaid", "flowchart LR"]
    titles = {"Raw": "Raw", "Harmonized": "Harmonized", "Curated": "Curated", "Golden": "Golden"}
    sub = {"Curated": [("Curated domain", [t for t in by_layer["Curated"] if t not in SIGNAL_TABLES]), ("Curated signals", SIGNAL_TABLES)]}
    for layer in ("Raw", "Harmonized", "Curated", "Golden"):
        groups = sub.get(layer, [(titles[layer], by_layer[layer])])
        for gname, ts in groups:
            out.append(f'    subgraph {ident(gname)}["{gname}"]')
            out += [f'        {node(layer, t)}["{t}"]' for t in sorted(ts)]
            out.append("    end")
    edges = set()
    for r in catalog:
        if r["Layer"] == "Seed":
            continue
        cur = None
        for chunk in r["Upstream"].split(";"):
            chunk = chunk.strip()
            if not chunk:
                continue
            if ":" in chunk:
                cur, chunk = [x.strip() for x in chunk.split(":", 1)]
            if cur in ("Raw", "Harmonized", "Curated", "Golden") and chunk in by_layer.get(cur, []) and (cur, chunk) != (r["Layer"], r["Table"]):
                edges.add(f"    {node(cur, chunk)} --> {node(r['Layer'], r['Table'])}")
    out += sorted(edges) + ["```", "", "## Stages and Glue jobs", "", "| Layer | Table | Written by | Glue job | Read by |", "| --- | --- | --- | --- | --- |"]
    for (layer, t), u in sorted(usage.items(), key=lambda kv: (["Raw", "Harmonized", "Curated", "Golden"].index(kv[0][0]), kv[0][1])):
        out.append(f"| {layer} | {t} | {u['Written by']} | {u['Glue job']} | {u['Read by']} |")
    return "\n".join(out) + "\n"


def tables_of(layer, area=None, exclude_area=None):
    return [r["Table"] for r in catalog if r["Layer"] == layer and (area is None or r["Area / domain"] == area)
            and (exclude_area is None or r["Area / domain"] != exclude_area)]


DOCS = {
    "raw_erd.md": erd("Raw", tables_of("Raw"), "Raw layer: entity relationships",
                      "Source extracts as delivered (Salesforce and web analytics). Joins use source keys; Salesforce ids are 18 characters\n"
                      "and match on their first 15. Raw clickstream join fields are nested paths, so they appear on the relationship labels only."),
    "harmonized_erd.md": erd("Harmonized", tables_of("Harmonized"), "Harmonized layer: entity relationships",
                             "One clean table per source object, with snake_case keys. Replaces the earlier hand-drawn harmonized ERD,\n"
                             "which predated the curated and golden layers."),
    "curated_domain_erd.md": erd("Curated", tables_of("Curated", exclude_area="signals"), "Curated domain: entity relationships",
                                 "Source-agnostic customer, commerce and engagement entities plus identity resolution. Behaviour tables hold\n"
                                 "identity references (dotted), never customer_id; customer_id comes only from customer_identity_map.", include_refs=True),
    "curated_signals_erd.md": erd("Curated", SIGNAL_TABLES + ["customer_registry"], "Curated signals: entity relationships",
                                  "Per-customer monthly facts, indicator changes and Hidden Signal evidence, all keyed by customer_id.",
                                  include_refs=True),
    "golden_erd.md": erd("Golden", tables_of("Golden"), "Golden layer: entity relationships",
                         "The consumption layer: one row per customer per as_of_date, plus audience membership.", include_refs=True),
    "lineage.md": lineage(),
}
DOCS["README.md"] = "\n".join([
    "# Data model diagrams", "",
    "Generated by `scripts/build_diagrams.py` from the data model CSVs (`data_model/data_model_csv/`); regenerate after",
    "`scripts/build_data_model_workbook.py` rather than editing by hand. Mermaid renders on GitHub, in VS Code and at mermaid.live.", "",
    "| Diagram | Shows |", "| --- | --- |",
    "| [lineage.md](lineage.md) | Layer overview and table-level lineage raw → harmonized → curated → golden, with stages and Glue jobs |",
    "| [raw_erd.md](raw_erd.md) | Raw source extracts and their source-key joins |",
    "| [harmonized_erd.md](harmonized_erd.md) | Harmonized tables and keys |",
    "| [curated_domain_erd.md](curated_domain_erd.md) | Customer, commerce, engagement entities and identity resolution |",
    "| [curated_signals_erd.md](curated_signals_erd.md) | Signal tables and the catalogues they reference |",
    "| [golden_erd.md](golden_erd.md) | customer_360, need state, audiences, features |", ""])

OUT.mkdir(parents=True, exist_ok=True)
for name, text in DOCS.items():
    (OUT / name).write_text(text, encoding="utf-8")
    print(f"wrote {(OUT / name).relative_to(ROOT)} ({text.count(chr(10))} lines)")
