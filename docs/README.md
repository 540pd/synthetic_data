# Docs

Markdown snapshots of the project's Claude Docs, so the documentation lives next to the code. The live docs are updated as work progresses; re-export when they change.

Last exported 2026-11-24, after the final regression: all 18 profiles generated and verified raw → harmonized → curated → golden (586 tests, two byte-identical rebuilds). The status by profile is in [synthetic_data_generation.md](synthetic_data_generation.md); what was built versus the profile design is in the "As built" section of [segments_and_profiles.md](segments_and_profiles.md).

| Document | Live doc | Snapshot |
| --- | --- | --- |
| CDF Synthetic Data Generation: how the spec-driven test data is created, US realism rules, validation gates, seasonal baseline, status by profile | [Claude Doc](https://claude.ai/artifact/6wq7Gij2fp35pV9cGp2Fap) | [synthetic_data_generation.md](synthetic_data_generation.md) |
| CDF Customer Data Schema — Status: context, data model (raw → harmonized → curated → golden), step tracker, open decisions, decision log | [Claude Doc](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak) | [cdf_customer_data_schema_status.md](cdf_customer_data_schema_status.md) |
| Segments and seed profiles (second tab of the status doc): the 18 customer profiles behind the test data | [Claude Doc](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak) | [segments_and_profiles.md](segments_and_profiles.md) |
| Raw to harmonized (fourth tab of the status doc): the nine harmonize steps, results per table, what the layer is for, where it lives | [Claude Doc](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak) | [raw_to_harmonized.md](raw_to_harmonized.md) |
| Realism gaps (third tab of the status doc): 19 ways the synthetic data is cleaner than real CPG data, with risk, plan, priority and status | [Claude Doc](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak) | [realism_gaps.md](realism_gaps.md) |
| CDF on AWS: S3 layout, the Glue Python shell jobs, Athena tables and typed views, IAM, deploy and run, path to Parquet and Spark | [Claude Doc](https://claude.ai/artifact/UTVVNDxS3Qz6iPurCKd2Tc) | [cdf_on_aws.md](cdf_on_aws.md) |

Other docs in the repo: `session_notes_2026-11-20.md`, the generated diagrams in [`data_model/erd/`](../data_model/erd/README.md) (an ERD per layer and table-level lineage), `data_model/source_contracts/README.md`, `data_model/mappings/README.md`, and the generated data model workbook `data_model/CDF_Data_Model_Detailed.xlsx`.
