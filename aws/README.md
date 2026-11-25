# CDF on AWS (S3 + Glue + Athena)

Runs the CDF pipeline on AWS: S3 holds every layer (CSV for now), one AWS Glue Python shell job runs each stage with the
unchanged pipeline scripts, and Athena queries harmonized, curated and golden through typed views.

Full documentation: [docs/cdf_on_aws.md](../docs/cdf_on_aws.md) (snapshot of the Claude Doc "CDF on AWS").

| File | Purpose |
| --- | --- |
| `glue/cdf_glue_job.py` | The Glue job: storage adapter (S3 or a local folder) and stage runner |
| `build_bundle.py` | Builds `dist/cdf_code.zip`: pipeline scripts + model files |
| `bootstrap.py` | Loads raw extracts and the frozen parked inputs into the lake |
| `deploy.py` | Uploads code, creates or updates the Glue jobs `cdf-<stage>`, runs the Athena DDL (`--dry_run` first) |
| `run_pipeline.py` | Runs the six jobs in order for one `--load_date` |
| `run_local.py` | Runs the same jobs against a local folder and checks every table against the reference build |
| `athena_ddl.py`, `athena/ddl.sql` | Athena databases, CSV tables (partition projection on `load_date`) and typed views |
| `iam/` | Glue job policy and IAM notes |

Quick start:

```bash
python aws/run_local.py                                   # verify locally (also part of pytest)
python aws/deploy.py --bucket <bucket> --role <role-arn> --dry_run
python aws/deploy.py --bucket <bucket> --role <role-arn>
python aws/bootstrap.py --bucket <bucket>
python aws/run_pipeline.py --load_date 2026-11-24
```

Not yet run against a real AWS account: the adapter and DDL are tested locally; deploy and run scripts are dry-run only.
