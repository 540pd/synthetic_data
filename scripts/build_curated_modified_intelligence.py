"""Build the curated intelligence tables of data/curated_modified from the raw extracts kept in that folder.

data/curated_modified/intelligence holds the original (raw) Sprinklr and Google Trends extracts, flat in their area folder:
  market_intelligence/google_trends_<date>_<n>.csv            (Google Trends search_trends contract)
  social_intelligence/social_interactions_<date>_<n>.csv      (Sprinklr social_listening contract)
This script derives the supporting tables HS01 data preparation uses, next to them, with the real pipeline code
(scripts/harmonize.py, then scripts/build_curated_market.py), so they follow the same contracts, maps and schemas:
  market_intelligence/search_interest_monthly         keyword x market x month: interest, 1/3-month change, direction
  market_intelligence/search_interest_theme_monthly   primary_theme x category x market x month (HS evidence, showcase)
  social_intelligence/social_post                     one row per post: theme, category, sentiment (social_post_ref target)
  social_intelligence/social_theme_monthly            signal_theme x category x market x month: consumer share, direction

How: a temporary project root with a copy of scripts/, data_model/ linked, and data/sample with the two raw files of
curated_modified in place of the sample's intelligence extracts. Only the intelligence outputs are copied back.
Edit a raw file, rerun this, and the four tables follow. scripts/build_curated_hs01_modified.py calls it after a rebuild.

Run: .venv/bin/python scripts/build_curated_modified_intelligence.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "curated_modified" / "intelligence"
RAW = re.compile(r"_\d{8}_\d+\.csv$")  # raw extract file names: <dataset>_<yyyymmdd>_<n>.csv
# raw extract -> where the source contract expects it under data/sample/intelligence
SOURCES = {"market_intelligence": ("google_trends", "market_intelligence/google_trends/search_trends"),
           "social_intelligence": ("social_interactions", "social_intelligence/sprinklr/social_listening")}
TABLES = {"market_intelligence": ["search_interest_monthly", "search_interest_theme_monthly"],
          "social_intelligence": ["social_post", "social_theme_monthly"]}


def is_raw(path):
    return bool(RAW.search(path.name))


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copytree(ROOT / "scripts", tmp / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "data_model").symlink_to(ROOT / "data_model")
        shutil.copytree(ROOT / "data" / "sample", tmp / "data" / "sample", ignore=shutil.ignore_patterns(".DS_Store"))
        for area, (dataset, contract_dir) in SOURCES.items():
            raws = sorted(f for f in (OUT / area).glob(f"{dataset}_*.csv") if is_raw(f))
            if not raws:
                raise SystemExit(f"no raw {dataset} extract in {OUT / area}")
            dest = tmp / "data" / "sample" / "intelligence" / contract_dir
            shutil.rmtree(dest)
            dest.mkdir(parents=True)
            for f in raws:
                shutil.copy(f, dest / f.name)
            print(f"raw  {area}/{', '.join(f.name for f in raws)}")
        run([sys.executable, "scripts/harmonize.py"], tmp)
        run([sys.executable, "scripts/build_curated_market.py", str(tmp)], tmp)
        for area, tables in TABLES.items():
            for t in tables:
                src = tmp / "data" / "curated" / "intelligence" / area / f"{t}.csv"
                text = src.read_bytes().replace(b"\r\n", b"\n")  # LF like the rest of the folder
                (OUT / area / src.name).write_bytes(text)
                rows = text.count(b"\n") - 1
                print(f"made {area}/{t}.csv  {rows} rows")


if __name__ == "__main__":
    main()
