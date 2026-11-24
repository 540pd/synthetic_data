"""Gate 4 - plausibility rules can fail: corrupt a copy of the harmonized layer and expect the right rules to fire."""
import csv
import json
import os
import shutil
import subprocess
import sys

from datagen.catalog import REPO

SCRIPT = REPO / "scripts" / "check_plausibility.py"


def run(directory):
    env = {**os.environ, "CDF_HARMONIZED_DIR": str(directory)}
    out = subprocess.run([sys.executable, SCRIPT], cwd=REPO, env=env, capture_output=True, text=True)
    report = json.loads((directory / "_plausibility_report.json").read_text(encoding="utf-8"))
    return out.returncode, {r["rule_id"]: r["status"] for r in report["rules"]}


def test_clean_harmonized_layer_passes():
    code, status = run(REPO / "data" / "harmonized")
    assert code == 0 and set(status.values()) == {"pass"}, status


def test_corrupted_copy_is_caught(tmp_path):
    copy = tmp_path / "harmonized"
    shutil.copytree(REPO / "data" / "harmonized", copy)
    path = next(copy.rglob("salesforce_order.csv"))
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    rows[0]["ordered_date"] = "2031-01-01T10:00:00Z"                    # PL01 from the future
    rows[1]["total_amount"] = f"{float(rows[1]['total_amount']) + 5:.2f}"  # PL08 total no longer adds up
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    code, status = run(copy)
    assert code == 1
    assert status["PL01"] == "fail" and status["PL08"] == "fail"
