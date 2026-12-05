"""CDF pipeline stage as an AWS Glue Python shell job (Python 3.9, standard library + boto3).

The pipeline logic is NOT reimplemented here. Each job:
  1. downloads the code bundle (scripts/ + data_model/) from S3 into a local workspace,
  2. downloads the input tables it needs from the lake in S3 into the workspace's data/ tree,
  3. runs the unchanged pipeline script (the same code the 586 local tests verify),
  4. uploads every file the script wrote back to S3, one prefix per table (what Athena needs).

All layers are CSV for now (Parquet later). S3 layout under s3://<bucket>/<prefix>/:
  raw/<source hierarchy>/<file as delivered>                      raw extracts, unchanged (date in the file name)
  <layer>/<table>/load_date=YYYY-MM-DD/<table>.csv                harmonized, curated, golden tables
  <layer>/_quarantine/<table>/load_date=YYYY-MM-DD/<table>.csv    rows that failed their schema, with the reason
  <layer>/_reports/<stage>/load_date=YYYY-MM-DD/<report>.json     run and plausibility reports, one prefix per stage
  _manifest/<layer>.json                                          table -> path inside the workspace (to download)
  code/cdf_code.zip                                               the code bundle (aws/build_bundle.py)
load_date is the extract date of the raw files the run processed (--load_date).

Glue job parameters: --stage, --bucket, --prefix (default cdf), --load_date (YYYY-MM-DD), --code_key (default
<prefix>/code/cdf_code.zip). Locally the same code runs against a folder that stands in for the bucket
(aws/run_local.py), which is how the adapter is tested.
"""
import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

# ---------------------------------------------------------------- stages: script, input layers, output roots (in the workspace)
STAGES = {
    "harmonize":       {"script": "harmonize.py",               "inputs": ["raw"],                  "writes": ["data/harmonized"]},
    "plausibility":    {"script": "check_plausibility.py",      "inputs": ["harmonized"],           "writes": ["data/harmonized"]},
    "identity":        {"script": "build_identity.py",          "inputs": ["harmonized"],           "writes": ["data/curated"]},
    "curated_domain":  {"script": "build_curated_domain.py",    "inputs": ["harmonized", "curated"], "writes": ["data/curated"]},
    "curated_market":  {"script": "build_curated_market.py", "inputs": ["harmonized"],           "writes": ["data/curated"]},
    "curated_signals": {"script": "build_curated_signals.py",   "inputs": ["curated"],              "writes": ["data/curated"]},
    "curated_benefit": {"script": "build_curated_benefit.py",   "inputs": ["curated"],              "writes": ["data/curated"]},
    "golden":          {"script": "build_golden.py",            "inputs": ["curated", "golden"],    "writes": ["data/golden"]},
}
ORDER = ["harmonize", "plausibility", "identity", "curated_domain", "curated_market", "curated_signals", "curated_benefit", "golden"]
LAYERS = ("harmonized", "curated", "golden")
DATED = re.compile(r"_(\d{6}|\d{8})_\d+$")          # parked harmonized files carry the extract date in the name


# ---------------------------------------------------------------- storage: S3, or a local folder standing in for a bucket
class S3Store:
    def __init__(self, bucket):
        import boto3
        self.bucket, self.s3 = bucket, boto3.client("s3")

    def list(self, prefix):
        keys = []
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            keys += [o["Key"] for o in page.get("Contents", [])]
        return keys

    def get(self, key):
        return self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def put(self, key, data):
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data)      # encrypted by the bucket's default encryption

    def delete(self, key):
        self.s3.delete_object(Bucket=self.bucket, Key=key)


class LocalStore:
    def __init__(self, root):
        self.root = Path(root)

    def list(self, prefix):
        base = self.root
        return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file() and p.relative_to(base).as_posix().startswith(prefix))

    def get(self, key):
        return (self.root / key).read_bytes()

    def put(self, key, data):
        (self.root / key).parent.mkdir(parents=True, exist_ok=True)
        (self.root / key).write_bytes(data)

    def delete(self, key):
        (self.root / key).unlink(missing_ok=True)


# ---------------------------------------------------------------- layout: workspace path <-> S3 key
def table_name(path):
    return DATED.sub("", Path(path).stem)


def key_for(prefix, rel, load_date, stage=""):
    """Workspace path (relative, e.g. data/curated/customer/individual.csv) -> (S3 key, manifest entry or None)."""
    parts = Path(rel).parts
    if parts[:2] == ("data", "raw"):
        return f"{prefix}/raw/{'/'.join(parts[2:])}", None
    layer = parts[1]
    if layer not in LAYERS:
        return None, None
    name = parts[-1]
    if "_identity" in parts:                                     # identity stage working data (not a published table)
        return f"{prefix}/{layer}/_identity/{table_name(name)}/load_date={load_date}/{name}", None
    if "_quarantine" in parts:
        t = table_name(name)
        return f"{prefix}/{layer}/_quarantine/{t}/load_date={load_date}/{name}", None
    if name.startswith("_") and name.endswith(".json"):
        return f"{prefix}/{layer}/_reports/{stage or 'unknown'}/load_date={load_date}/{name.lstrip('_')}", None
    if not name.endswith(".csv"):
        return None, None
    t = table_name(name)
    return f"{prefix}/{layer}/{t}/load_date={load_date}/{name}", (t, rel)


def latest_partition(store, table_prefix, load_date):
    """The newest load_date=... partition at or before load_date under table_prefix (None if there is none)."""
    dates = sorted({m.group(1) for k in store.list(table_prefix + "load_date=") for m in [re.search(r"load_date=(\d{4}-\d{2}-\d{2})/", k)] if m})
    dates = [d for d in dates if d <= load_date]
    return dates[-1] if dates else None


def download_layer(store, prefix, layer, load_date, work, log):
    if layer == "raw":
        compact = load_date.replace("-", "")
        n = 0
        for key in store.list(f"{prefix}/raw/"):
            name = key.rsplit("/", 1)[-1]
            if compact in name or compact[2:] in name:              # <yyyymmdd> or <yymmdd> in the file name
                dest = work / "data" / "raw" / key[len(f"{prefix}/raw/"):]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(store.get(key))
                n += 1
        log(f"  raw: {n} extract file(s) for {load_date}")
        if not n:
            raise SystemExit(f"no raw extract for {load_date} under s3 {prefix}/raw/")
        return
    mkey = f"{prefix}/_manifest/{layer}.json"
    if mkey not in store.list(mkey):
        log(f"  {layer}: no manifest yet (first run)")
        return
    manifest = json.loads(store.get(mkey))
    n = 0
    for t, rel in sorted(manifest.items()):
        d = latest_partition(store, f"{prefix}/{layer}/{t}/", load_date)
        if not d:
            continue
        keys = store.list(f"{prefix}/{layer}/{t}/load_date={d}/")
        dest = work / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(store.get(keys[0]))
        n += 1
    log(f"  {layer}: {n} table(s) downloaded")


def snapshot(work, roots):
    """File -> (mtime, size). A file the stage wrote (even with unchanged content) gets a new mtime, so it is published
    for this load_date; inputs downloaded into the same folders and left alone are not re-uploaded."""
    out = {}
    for r in roots:
        for p in (work / r).rglob("*"):
            if p.is_file():
                st = p.stat()
                out[p.relative_to(work).as_posix()] = (st.st_mtime_ns, st.st_size)
    return out


def upload_outputs(store, prefix, work, before, after, load_date, log, stage=""):
    """Upload every file the stage created or changed; each table partition is replaced as a whole."""
    changed = sorted(rel for rel, h in after.items() if before.get(rel) != h)
    upload_files(store, prefix, work, changed, load_date, log, stage)


def upload_files(store, prefix, work, changed, load_date, log, stage=""):
    manifest_add, partitions, n = {}, {}, 0
    for rel in changed:
        key, entry = key_for(prefix, rel, load_date, stage)
        if not key:
            continue
        partitions.setdefault(key.rsplit("/", 1)[0] + "/", set()).add(key)
        if entry:
            manifest_add.setdefault(Path(rel).parts[1], {})[entry[0]] = entry[1]
    for part, keys in partitions.items():                          # stale files from an earlier run of the same day
        for old in store.list(part):
            if old not in keys:
                store.delete(old)
    for rel in changed:
        key, _ = key_for(prefix, rel, load_date, stage)
        if key:
            store.put(key, (work / rel).read_bytes())
            n += 1
    for layer, entries in manifest_add.items():
        mkey = f"{prefix}/_manifest/{layer}.json"
        manifest = json.loads(store.get(mkey)) if mkey in store.list(mkey) else {}
        clash = {t for t, rel in entries.items() if manifest.get(t, rel) != rel}
        if clash:
            raise SystemExit(f"table name clash in {layer}: {sorted(clash)}")
        manifest.update(entries)
        store.put(mkey, json.dumps(manifest, indent=2, sort_keys=True).encode())
    log(f"  uploaded {n} file(s)")


# ---------------------------------------------------------------- a stage, end to end
def run_stage(store, stage, load_date, prefix="cdf", code_key=None, work=None, log=print):
    spec = STAGES[stage]
    work = Path(work or "/tmp/cdf_work")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    code_key = code_key or f"{prefix}/code/cdf_code.zip"
    zipfile.ZipFile(io.BytesIO(store.get(code_key))).extractall(work)
    log(f"[{stage}] load_date={load_date} code={code_key}")
    for layer in spec["inputs"]:
        download_layer(store, prefix, layer, load_date, work, log)
    before = snapshot(work, spec["writes"])
    time.sleep(0.01)                                                   # mtimes of files written by the stage differ from the downloads
    run = subprocess.run([sys.executable, str(work / "scripts" / spec["script"])], cwd=work, capture_output=True, text=True)
    log(run.stdout.rstrip())
    if run.returncode != 0:
        log(run.stderr[-4000:])
        raise SystemExit(f"[{stage}] {spec['script']} failed with exit code {run.returncode}")
    after = snapshot(work, spec["writes"])
    upload_outputs(store, prefix, work, before, after, load_date, log, stage)
    return work


def parse_args(argv):
    """Glue passes job parameters as '--name value' pairs (plus its own, e.g. --JOB_ID), which argparse accepts as is."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=list(STAGES) + ["all"])
    ap.add_argument("--load_date", required=True)
    ap.add_argument("--bucket")
    ap.add_argument("--local_store", help="folder standing in for the bucket (testing)")
    ap.add_argument("--prefix", default="cdf")
    ap.add_argument("--code_key")
    return ap.parse_known_args(argv[1:])[0]


def main(argv=None):
    a = parse_args(argv or sys.argv)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.load_date):
        raise SystemExit("--load_date must be YYYY-MM-DD")
    store = LocalStore(a.local_store) if a.local_store else S3Store(a.bucket)
    for stage in (ORDER if a.stage == "all" else [a.stage]):
        run_stage(store, stage, a.load_date, a.prefix, a.code_key)


if __name__ == "__main__":
    main()
