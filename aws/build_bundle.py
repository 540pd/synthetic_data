"""Build the code bundle the Glue jobs run: the pipeline scripts plus the model files they read.

    python aws/build_bundle.py                         -> aws/dist/cdf_code.zip
    python aws/build_bundle.py --upload s3://<bucket>/<prefix>   (also uploads it to <prefix>/code/cdf_code.zip)

The bundle is deterministic (sorted entries, fixed timestamps), so an unchanged model gives an identical zip.
"""
import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "aws" / "dist" / "cdf_code.zip"
SCRIPTS = ["mapping_engine.py", "harmonize.py", "check_plausibility.py", "build_identity.py", "build_curated_domain.py", "build_curated_market.py",
           "build_curated_signals.py", "build_curated_benefit.py", "use_case_definition.py", "use_case_levels.py",
           "build_golden_schema.py", "build_golden.py"]
MODEL_DIRS = ["data_schema", "mappings", "domain_model", "signal_model", "golden_model", "quality"]
SKIP = {".DS_Store"}


def files():
    for s in SCRIPTS:
        yield ROOT / "scripts" / s
    for d in MODEL_DIRS:
        for p in sorted((ROOT / "data_model" / d).rglob("*")):
            if p.is_file() and p.name not in SKIP:
                yield p


def build(out=OUT):
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files()):
            info = zipfile.ZipInfo(p.relative_to(ROOT).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", help="s3://<bucket>/<prefix>")
    a = ap.parse_args()
    out = build()
    n = len(zipfile.ZipFile(out).namelist())
    print(f"wrote {out.relative_to(ROOT)} ({n} files, {out.stat().st_size // 1024} KB)")
    if a.upload:
        import boto3
        bucket, prefix = a.upload[5:].split("/", 1)
        boto3.client("s3").upload_file(str(out), bucket, f"{prefix.rstrip('/')}/code/cdf_code.zip")
        print(f"uploaded to s3://{bucket}/{prefix.rstrip('/')}/code/cdf_code.zip")
