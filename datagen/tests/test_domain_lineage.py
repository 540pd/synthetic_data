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


ASSUMED_KNOWN = {"contact_point.is_primary", "loyalty_membership.program_code", "loyalty_membership.program_scope",
                 "loyalty_membership.member_status", "product.currency", "sales_order_line.is_substitution"}


def test_every_curated_column_and_row_traces_back_to_raw():
    """All curated domain columns are traced, structural, derived or lineage; assumed values are only the known ones
    (a new assumption must be reviewed and added here); every row reaches its harmonized and raw record."""
    from datagen.build import build
    build(None, quiet=True)
    for d in ("customer", "commerce", "engagement"):
        subprocess.run([sys.executable, "scripts/build_domain_lineage.py", "--domain", d], cwd=REPO, check=True, capture_output=True)
    run = subprocess.run([sys.executable, "scripts/audit_lineage.py"], cwd=REPO, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:]
    import csv
    rows = list(csv.DictReader((REPO / "data_model/lineage/curated_lineage_audit.csv").open(encoding="utf-8")))
    assumed = {f"{r['Table']}.{r['Column']}" for r in rows if r["Class"] == "assumed"}
    assert assumed == ASSUMED_KNOWN, assumed ^ ASSUMED_KNOWN
    assert "problems: 0" in run.stdout and "differ between events of the same visit: none" in run.stdout
