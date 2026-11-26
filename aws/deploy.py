"""Deploy the CDF pipeline to AWS: code to S3, one Glue Python shell job per stage, Athena tables.

    python aws/deploy.py --bucket <bucket> --role <glue-role-arn> [--prefix cdf] [--region us-east-1] [--dry_run]

Steps (each idempotent - rerun after any model or code change):
  1. build the code bundle and upload it with the job script to s3://<bucket>/<prefix>/code/
  2. create or update the Glue jobs cdf-<stage> (Python shell, Python 3.9)
  3. generate the Athena DDL and run it statement by statement (results to s3://<bucket>/<prefix>/athena-results/)
--dry_run prints what it would do and calls nothing.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aws"))
sys.path.insert(0, str(ROOT / "aws" / "glue"))
import athena_ddl  # noqa: E402
import build_bundle  # noqa: E402
import cdf_glue_job as job  # noqa: E402

CAPACITY = {"identity": 1.0, "curated_domain": 1.0, "curated_signals": 1.0, "golden": 1.0}   # DPU; other stages 0.0625 (1 GB)


def job_definition(stage, bucket, prefix, role):
    return {"Role": role, "Description": f"CDF pipeline stage {stage}: scripts/{job.STAGES[stage]['script']}",
            "Command": {"Name": "pythonshell", "ScriptLocation": f"s3://{bucket}/{prefix}/code/cdf_glue_job.py", "PythonVersion": "3.9"},
            "DefaultArguments": {"--stage": stage, "--bucket": bucket, "--prefix": prefix},
            "MaxCapacity": CAPACITY.get(stage, 0.0625), "Timeout": 60, "MaxRetries": 0,
            "ExecutionProperty": {"MaxConcurrentRuns": 1}, "Tags": {"project": "cdf"}}


def statements(sql):
    buf, out = [], []
    for line in sql.splitlines():
        if line.startswith("--") or not line.strip():
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            out.append("\n".join(buf).rstrip().rstrip(";"))
            buf = []
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--role", required=True, help="IAM role ARN the Glue jobs run as (aws/iam/README.md)")
    ap.add_argument("--prefix", default="cdf")
    ap.add_argument("--region")
    ap.add_argument("--workgroup", default="primary")
    ap.add_argument("--dry_run", action="store_true")
    a = ap.parse_args()
    bundle = build_bundle.build()
    sql = athena_ddl.ddl(a.bucket, a.prefix)
    (ROOT / "aws" / "athena" / "ddl.sql").write_text(sql, encoding="utf-8")
    stmts = statements(sql)
    if a.dry_run:
        print(f"would upload {bundle.name} and cdf_glue_job.py to s3://{a.bucket}/{a.prefix}/code/")
        for s in job.ORDER:
            d = job_definition(s, a.bucket, a.prefix, a.role)
            print(f"would create/update Glue job cdf-{s} ({d['MaxCapacity']} DPU)")
        print(f"would run {len(stmts)} Athena statements")
        return
    import boto3
    session = boto3.Session(region_name=a.region)
    s3, glue, athena = session.client("s3"), session.client("glue"), session.client("athena")
    s3.upload_file(str(bundle), a.bucket, f"{a.prefix}/code/cdf_code.zip")
    s3.upload_file(str(ROOT / "aws" / "glue" / "cdf_glue_job.py"), a.bucket, f"{a.prefix}/code/cdf_glue_job.py")
    print(f"uploaded code to s3://{a.bucket}/{a.prefix}/code/")
    for s in job.ORDER:
        name, d = f"cdf-{s}", job_definition(s, a.bucket, a.prefix, a.role)
        try:
            glue.get_job(JobName=name)
            d.pop("Tags")
            glue.update_job(JobName=name, JobUpdate=d)
            print(f"updated Glue job {name}")
        except glue.exceptions.EntityNotFoundException:
            glue.create_job(Name=name, **d)
            print(f"created Glue job {name}")
    import time
    for stmt in stmts:
        q = athena.start_query_execution(QueryString=stmt, WorkGroup=a.workgroup,
                                         ResultConfiguration={"OutputLocation": f"s3://{a.bucket}/{a.prefix}/athena-results/"})
        while True:
            st = athena.get_query_execution(QueryExecutionId=q["QueryExecutionId"])["QueryExecution"]["Status"]
            if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
            time.sleep(1)
        if st["State"] != "SUCCEEDED":
            raise SystemExit(f"Athena statement failed: {st.get('StateChangeReason')}\n{stmt[:300]}")
    print(f"ran {len(stmts)} Athena statements")


if __name__ == "__main__":
    main()
