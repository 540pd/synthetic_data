# CDF on AWS: Glue notebooks on S3

Data is created on AWS only with the Glue interactive notebooks in [`notebooks/`](notebooks/): each one reads its
input layer from `s3://cpg-cdf/test/`, processes in memory and writes the next layer back. Run them in order:
raw2harmonized -> harmonized2curated -> curated2signals -> curated2golden (then curated2uat for the HS01 UAT subset).

How they are built and tested: [notebooks/README.md](notebooks/README.md). Background: [docs/pipeline/cdf_on_aws.md](../docs/pipeline/cdf_on_aws.md).

The Glue job pipeline (code bundle, deploy / bootstrap / run scripts, Athena DDL, IAM policy) was removed on
2026-12-07; it is in git history before that date.
