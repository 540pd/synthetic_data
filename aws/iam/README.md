# IAM for the CDF Glue jobs

Create one role for the Glue jobs (trusted entity: `glue.amazonaws.com`) and attach:

1. the AWS managed policy `service-role/AWSGlueServiceRole` (CloudWatch logs and Glue basics), and
2. `glue_job_policy.json` from this folder, with `<bucket>` and `<prefix>` replaced: list, read, write and delete
   only under the lake prefix.

If the bucket uses SSE-KMS with a customer managed key, also allow `kms:Decrypt` and `kms:GenerateDataKey` on that key.

People querying with Athena need `athena:*Query*` on the workgroup, `glue:Get*` on the `cdf_*` databases and tables,
`s3:GetObject` / `s3:ListBucket` on the lake prefix and read/write on the Athena results prefix
(`<prefix>/athena-results/`). Raw and golden hold personal data: grant raw only to the pipeline, and expose golden
to analysts through the typed views; Lake Formation column-level permissions are the next step (see the doc).
