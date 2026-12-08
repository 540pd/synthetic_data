"""The use-case scenario documents are current: regenerating them from the reference build changes nothing.
If this fails after a data change, run scripts/build_use_case_scenarios.py and update the Claude Doc tab "Use-case scenarios"."""
import subprocess
import sys

from datagen.build import build
from datagen.catalog import REPO

DOCS = ["docs/reference/use_cases/use_case_scenarios.md", "docs/reference/use_cases/use_case_scenarios_summary.md"]


def test_scenarios_match_the_data():
    build(None, quiet=True)               # the full seed manifest (raw tests leave a subset behind until the session ends)
    before = {d: (REPO / d).read_text(encoding="utf-8") for d in DOCS}
    run = subprocess.run([sys.executable, "scripts/build_use_case_scenarios.py"], cwd=REPO, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr[-2000:]
    stale = [d for d in DOCS if (REPO / d).read_text(encoding="utf-8") != before[d]]
    assert not stale, f"regenerated and changed: {stale} - commit them and update the doc tab"
