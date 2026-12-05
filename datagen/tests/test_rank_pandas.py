"""The pandas ranker (scripts/rank_use_case_customers_pandas.py) reproduces the pipeline's use-case fit from the curated
layer alone: same tier, score and rank for every customer x use case."""
import csv
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pandas")
REPO = Path(__file__).resolve().parents[2]


def test_pandas_ranker_matches_the_pipeline():
    run = subprocess.run([sys.executable, "scripts/rank_use_case_customers_pandas.py", "--top", "0"], cwd=REPO, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    rd = lambda p: {(r["use_case"], r["customer_id"]): r for r in csv.DictReader((REPO / p).open(encoding="utf-8"))}
    mine, pipe = rd("data/use_case/use_case_customer_rank_pandas.csv"), rd("data/use_case/use_case_customer_fit.csv")
    assert mine.keys() == pipe.keys()
    diff = [k for k in pipe if (mine[k]["fit_tier"], float(mine[k]["fit_score"]), mine[k]["rank"])
            != (pipe[k]["fit_tier"], float(pipe[k]["fit_score"]), pipe[k]["rank"])]
    assert not diff, f"{len(diff)} rows differ, e.g. {diff[:3]}"
