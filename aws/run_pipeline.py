"""Run the pipeline in AWS for one extract date: start each Glue job in order and wait for it.

    python aws/run_pipeline.py --load_date 2026-11-24 [--from_stage curated_signals] [--region us-east-1]

A failed stage stops the run (later stages would read stale inputs). Each job's log is in CloudWatch under
/aws-glue/python-jobs/output and /aws-glue/python-jobs/error.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "glue"))
import cdf_glue_job as job  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--load_date", required=True)
    ap.add_argument("--from_stage", choices=job.ORDER, default=job.ORDER[0])
    ap.add_argument("--region")
    a = ap.parse_args()
    import boto3
    glue = boto3.Session(region_name=a.region).client("glue")
    for stage in job.ORDER[job.ORDER.index(a.from_stage):]:
        name = f"cdf-{stage}"
        run_id = glue.start_job_run(JobName=name, Arguments={"--load_date": a.load_date})["JobRunId"]
        print(f"{name}: started {run_id}", flush=True)
        while True:
            r = glue.get_job_run(JobName=name, RunId=run_id)["JobRun"]
            if r["JobRunState"] in ("SUCCEEDED", "FAILED", "STOPPED", "TIMEOUT", "ERROR"):
                break
            time.sleep(15)
        print(f"{name}: {r['JobRunState']} in {r.get('ExecutionTime', 0)}s", flush=True)
        if r["JobRunState"] != "SUCCEEDED":
            raise SystemExit(f"{name} {r['JobRunState']}: {r.get('ErrorMessage', '')}")
    print("pipeline complete")


if __name__ == "__main__":
    main()
