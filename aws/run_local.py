"""Run the whole AWS pipeline locally: the Glue job code against a folder that stands in for the S3 bucket.

    python aws/run_local.py [--store /tmp/cdf_bucket] [--load_date 2026-11-24]

Builds the code bundle, bootstraps the lake, runs every stage in order exactly as the Glue jobs would, then checks that
each table it produced is byte-identical to the reference build in data/ (the output the local tests verify).
"""
import argparse
import filecmp
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aws" / "glue"))
sys.path.insert(0, str(ROOT / "aws"))
import cdf_glue_job as job  # noqa: E402
import build_bundle  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", default=None)
    ap.add_argument("--load_date", default="2026-11-24")
    ap.add_argument("--prefix", default="cdf")
    a = ap.parse_args()
    store_dir = Path(a.store or tempfile.mkdtemp(prefix="cdf_bucket_"))
    shutil.rmtree(store_dir, ignore_errors=True)
    store = job.LocalStore(store_dir)
    store.put(f"{a.prefix}/code/cdf_code.zip", build_bundle.build().read_bytes())
    sys.argv = ["bootstrap", "--local_store", str(store_dir), "--prefix", a.prefix]
    import bootstrap
    bootstrap.main()
    work = Path(tempfile.mkdtemp(prefix="cdf_work_"))
    for stage in job.ORDER:
        job.run_stage(store, stage, a.load_date, a.prefix, work=work / stage, log=lambda m: print(m) if m else None)
    # compare every lake table with the reference build
    mismatches, checked = [], 0
    for layer in job.LAYERS:
        import json
        manifest = json.loads(store.get(f"{a.prefix}/_manifest/{layer}.json"))
        for t, rel in sorted(manifest.items()):
            ref = ROOT / rel
            d = job.latest_partition(store, f"{a.prefix}/{layer}/{t}/", a.load_date)
            key = store.list(f"{a.prefix}/{layer}/{t}/load_date={d}/")[0]
            checked += 1
            if not ref.exists() or ref.read_bytes() != store.get(key):
                mismatches.append(rel)
    print(f"\nlake: {store_dir}")
    print(f"tables checked against the reference build: {checked}; mismatches: {len(mismatches)} {mismatches[:5]}")
    sys.exit(1 if mismatches else 0)


if __name__ == "__main__":
    main()
