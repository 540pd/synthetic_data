"""Rebuild the four generated Glue notebooks from the repo, then test each one against the local build.

    .venv/bin/python aws/build/rebuild_all.py

Run it after any change to the pipeline scripts, mappings or models. Each test runs the notebook's code against a fake
S3 seeded from data/ and compares its output byte for byte with the local build (data/ must hold a current build).
cdf_test_curated2uat.ipynb is hand-written and not touched here.
"""
import subprocess
import sys
from pathlib import Path

AWS = Path(__file__).resolve().parent.parent
REPO = AWS.parent

# (builder, test, notebook), in run order
NOTEBOOKS = [
    ("build_harmonize_notebook.py", "test_harmonize_notebook.py", "cdf_test_raw2harmonized.ipynb"),
    ("build_curated_notebook.py", "test_curated_notebook.py", "cdf_test_harmonized2curated.ipynb"),
    ("build_signals_notebook.py", "test_signals_notebook.py", "cdf_test_curated2signals.ipynb"),
    ("build_golden_notebook.py", "test_golden_notebook.py", "cdf_test_curated2golden.ipynb"),
]

for builder, test, notebook in NOTEBOOKS:
    for script in (builder, test):
        command = [sys.executable, str(AWS / "build" / script), str(REPO), str(AWS / notebook)]
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True)
        last_line = (result.stdout.strip().splitlines() or [""])[-1]
        print(f"{script:30s} {'ok  ' if result.returncode == 0 else 'FAIL'} {last_line[:110]}")
        if result.returncode != 0:
            print(result.stdout[-2000:], result.stderr[-2000:])
            sys.exit(f"stopped: {script} failed for {notebook}")
print("all four notebooks rebuilt and tested")
