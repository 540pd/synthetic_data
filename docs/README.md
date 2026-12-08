# Docs: start here

The CDF (Customer Data Foundation) turns a client's customer data into one view per customer, and finds which
customers show a **Hidden Signal**: a shift in need, such as HS01 "indulgence is being renegotiated". To test it we
generate realistic customer data whose answers we already know, run the pipeline on it, and check that it finds them.

```
profile specs ──▶ generator ──▶ raw files ──▶ pipeline: harmonized ─▶ curated ─▶ golden ──▶ checked against the specs
```

## Read these

| | Page | What you get |
| --- | --- | --- |
| 1 | [how_it_works.md](how_it_works.md) | The idea, the folders, a profile spec explained, how it is checked |
| 2 | [how_to_run.md](how_to_run.md) | Every step as one command: what it reads, what it writes, what to look for |
| 3 | [walkthrough.ipynb](walkthrough.ipynb) | Runs each step and opens the output in pandas; follows one customer from start to finish |

## Topics

- [identity_resolution.md](identity_resolution.md): how ids from every source become one `customer_id`

## Everything else

[reference/](reference/README.md): the profiles in detail, the status doc, per-source pages, lineage and generated use-case pages.
Look things up there when you need them.

To run the pipeline on AWS (to create the data in S3) instead of locally, see [aws/README.md](../aws/README.md).
