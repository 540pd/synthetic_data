"""The customer domain lineage (docs and data_model/lineage) is generated: it must match the current mappings."""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUTS = ["data_model/lineage/customer_domain_lineage.csv", "data_model/lineage/customer_domain_row_rules.csv", "docs/customer_domain_lineage.md"]


def test_customer_lineage_is_current():
    from datagen.build import build
    build(None, quiet=True)          # raw examples need the full sample (raw tests leave subsets in data/sample)
    before = {p: (REPO / p).read_bytes() for p in OUTS}
    run = subprocess.run([sys.executable, "scripts/build_domain_lineage.py"], cwd=REPO, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    stale = [p for p in OUTS if (REPO / p).read_bytes() != before[p]]
    assert not stale, f"regenerated lineage differs (run scripts/build_domain_lineage.py and commit): {stale}"


def test_every_customer_table_and_mapped_column_is_traced():
    import csv
    rows = list(csv.DictReader((REPO / OUTS[0]).open(encoding="utf-8")))
    assert {r["Table"] for r in rows} == {"individual", "identity_link", "contact_point", "consent", "profile_attribute", "login",
                                          "loyalty_membership", "customer_identity_map", "customer_registry"}
    mapped = [r for r in rows if r["Rule #"] and r["Harmonized column"]]
    assert mapped and all(r["Raw field"] for r in mapped), [r["Curated column"] for r in mapped if not r["Raw field"]][:5]
