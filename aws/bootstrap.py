"""One-time (and per-extract) loads into the lake.

    python aws/bootstrap.py --bucket <bucket> [--prefix cdf]            raw extracts in data/sample + frozen parked inputs
    python aws/bootstrap.py --local_store <folder> ...                   the same into a folder standing in for the bucket

- Raw: every file under data/sample/ goes to <prefix>/raw/<source hierarchy>/<file> unchanged. In production the source
  systems deliver here instead.
- Frozen parked inputs: the Pega, Sprinklr and Google Trends harmonized files (out of scope, not rebuilt) are loaded as
  harmonized tables, partitioned by the extract date in their file name, so the curated market stage can read them.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aws" / "glue"))
import cdf_glue_job as job  # noqa: E402

PARKED = ["data/harmonized/intelligence/social_intelligence"]   # Sprinklr (Pega and Google Trends are built from raw since 2026-11-26)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--bucket")
    g.add_argument("--local_store")
    ap.add_argument("--prefix", default="cdf")
    ap.add_argument("--skip_raw", action="store_true")
    a = ap.parse_args()
    store = job.LocalStore(a.local_store) if a.local_store else job.S3Store(a.bucket)
    if not a.skip_raw:
        raw = sorted(p for p in (ROOT / "data" / "sample").rglob("*") if p.is_file() and p.name != ".DS_Store")
        for p in raw:
            key, _ = job.key_for(a.prefix, p.relative_to(ROOT).as_posix(), "")
            store.put(key, p.read_bytes())
        print(f"raw: {len(raw)} file(s)")
    by_date = {}
    for d in PARKED:
        for p in sorted((ROOT / d).rglob("*.csv")):
            m = re.search(r"_(\d{6}|\d{8})_\d+$", p.stem)
            digits = m.group(1) if m else None
            date = None
            if digits:
                digits = digits if len(digits) == 8 else "20" + digits
                date = f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"
            by_date.setdefault(date or "2026-11-18", []).append(p.relative_to(ROOT).as_posix())   # undated map: the Trends extract date
    for date, rels in sorted(by_date.items()):
        job.upload_files(store, a.prefix, ROOT, rels, date, print, "bootstrap")
    print(f"frozen parked inputs: {sum(len(v) for v in by_date.values())} table(s)")


if __name__ == "__main__":
    main()
