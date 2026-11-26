"""AWS adapter: the Glue job code run end to end against a local stand-in for the S3 bucket must reproduce the
reference build exactly, and the generated Athena DDL must match every CSV's column order."""
import csv
import subprocess
import sys
from pathlib import Path

from datagen.catalog import REPO

sys.path.insert(0, str(REPO / "aws"))
sys.path.insert(0, str(REPO / "aws" / "glue"))
import athena_ddl  # noqa: E402
import cdf_glue_job as job  # noqa: E402


def test_glue_jobs_reproduce_the_reference_build(tmp_path):
    run = subprocess.run([sys.executable, "aws/run_local.py", "--store", str(tmp_path / "bucket")], cwd=REPO, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
    assert "mismatches: 0" in run.stdout


def test_athena_columns_match_the_csv_headers():
    checked = 0
    for layer, t, s, _ in athena_ddl.tables():
        f = REPO / s["x-file"] if s.get("x-file") else next((REPO / "data" / layer).rglob(f"{t}.csv"), None)
        if f and f.exists():
            assert next(csv.reader(f.open(encoding="utf-8-sig"))) == athena_ddl.columns(s), f"{layer}.{t}"
            checked += 1
    assert checked >= 36                                            # identity_link is stage working data, not in Athena


def test_lake_keys():
    assert job.key_for("cdf", "data/curated/customer/individual.csv", "2026-11-24")[0] == "cdf/curated/individual/load_date=2026-11-24/individual.csv"
    assert job.key_for("cdf", "data/curated/_quarantine/consent.csv", "2026-11-24")[0] == "cdf/curated/_quarantine/consent/load_date=2026-11-24/consent.csv"
    assert job.key_for("cdf", "data/harmonized/_run_report.json", "2026-11-24", "harmonize")[0] == "cdf/harmonized/_reports/harmonize/load_date=2026-11-24/run_report.json"
    assert job.key_for("cdf", "data/sample/consumer/x/contact_261124_1.csv", "2026-11-24")[0] == "cdf/raw/consumer/x/contact_261124_1.csv"
    assert job.table_name("pega_data_261119_1.csv") == "pega_data"
