"""Validate curated Hidden Signals evidence against the seed manifest (ground truth used ONLY here, after the fact).

Joins data/curated/signals/hs_customer_evidence.csv to the seed roles (Contact -> customer through the identity map;
anonymous browsers through their GA client id) and reports, per seeded role, how often each evidence item is present,
how many individual sources converge, and how much counter-evidence appears.
Writes data/validation/hs01_seed_separation.csv and prints the summary.

Caveat: the evidence rules were written knowing how the synthetic sample was generated, so separation here checks the
plumbing (sources -> harmonized -> domain -> signals -> evidence), not the real-world power of the rules.

Usage: python scripts/validate_hs_evidence.py
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rd = lambda p: list(csv.DictReader((ROOT / p).open(encoding="utf-8")))
imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
role = {}
for s in rd("data/seed/seed_manifest.csv"):
    ns = "salesforce.contact_id" if s["source_system"] == "salesforce" else "web.ga_client_id"
    cust = imap.get((ns, s["source_id"]))
    if cust:
        role[cust] = "anonymous" if s["seed_persona"] == "unknown_or_anonymous_visitor" else s["seed_role"]
ev = defaultdict(dict)
meta = {}
for r in rd("data/curated/signals/hs_customer_evidence.csv"):
    ev[r["customer_id"]][r["evidence_code"]] = r["supports"]
    meta[r["evidence_code"]] = (r["evidence_source"], r["is_counter_evidence"] == "true")
SOURCE_ORDER = ["web", "orders", "profile", "care", "market", "identity"]   # display order; a new source sorts last
codes = sorted(meta, key=lambda c: (meta[c][1], SOURCE_ORDER.index(meta[c][0]) if meta[c][0] in SOURCE_ORDER else len(SOURCE_ORDER), c))
ROLES = ["positive", "negative_control", "ambiguous", "none", "anonymous"]
groups = defaultdict(list)
for cust, items in ev.items():
    groups[role.get(cust, "none")].append(items)

rows = []
for rl in ROLES:
    L = groups.get(rl, [])
    if not L:
        continue
    row = {"role": rl, "customers": len(L)}
    for c in codes:
        row[c] = f"{sum(x.get(c) == 'true' for x in L)}/{sum(x.get(c) in ('true', 'false') for x in L)}"
    conv = [len({meta[c][0] for c in codes if not meta[c][1] and meta[c][0] in ("web", "orders") and x.get(c) == "true"}) for x in L]
    row["both_web_and_orders_support"] = sum(v == 2 for v in conv)
    row["any_counter_evidence"] = sum(any(x.get(c) == "true" for c in codes if meta[c][1]) for x in L)
    rows.append(row)
out = ROOT / "data" / "validation" / "hs01_seed_separation.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
short = {c: c.replace("HS01_", "").replace("COUNTER_", "X_")[:14] for c in codes}
print(f"{'role':17}{'n':>4} " + " ".join(f"{short[c]:>14}" for c in codes) + f" {'web+orders':>11} {'counter':>8}")
for r in rows:
    print(f"{r['role']:17}{r['customers']:4} " + " ".join(f"{r[c]:>14}" for c in codes) +
          f" {r['both_web_and_orders_support']:>11} {r['any_counter_evidence']:>8}")
print(f"\n(cells = customers where the evidence is present / customers with data for it) -> {out.relative_to(ROOT)}")
