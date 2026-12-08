# How it works

## The idea

We need to prove that the CDF pipeline finds each Hidden Signal (HS01–HS10) in customer data, and does not find it where
it isn't. Real client data has no labels, so we make our own:

1. Write down each **kind of customer** we want to test (a *profile*): who they are, what they do, and what the
   pipeline should conclude about them.
2. **Generate** customers who behave that way, and write them out exactly as the source systems deliver files.
3. **Run the real pipeline** on those files.
4. **Compare** what the pipeline concluded with what each profile said it should.

```
profile specs ──▶ datagen/ ──▶ data/raw/ ──▶ scripts/ pipeline ──▶ data/golden/ ──▶ tests compare with the specs
```

Today: 84 profiles, 549 people, sales and web data from May to November 2026.

## Where things are

| Folder | What it holds |
| --- | --- |
| `data_model/` | The definitions: what each source file looks like, the schema of every layer, the mappings, the signal rules |
| `datagen/` | The generator: `config.yaml` (dates and rates), `specs/` (one file per profile), the code, the tests |
| `scripts/` | The pipeline (raw → harmonized → curated → golden) and other tools ([list](../scripts/README.md)) |
| `data/` | The data, in flow order: `client_input/`, `seed/`, `raw/`, `harmonized/`, `curated/`, `golden/` |

The generator writes only `data/raw/`, plus an **answer key** in `data/seed/` saying which profile each person belongs
to. Everything after `data/raw/` is made by the pipeline, the same code that would run on real data. The pipeline
never reads the answer key, so it can't cheat.

## A profile spec

One YAML file per profile in `datagen/specs/`. Shortened example, `P01_mindful_treater.yaml`:

```yaml
profile_id: P01
use_case: HS01
role: positive                 # the signal must be found

phases:
  baseline:                    # May–July: large indulgent packs
    basket: [{pool: indulgent_large}]
  window:                      # Aug–Oct: small packs plus better-for-you, reading about balance
    basket: [{pool: indulgent_small}, {skus: [BELV-BLU-SGL-1P76OZ]}]
    explore_topics: {mindful_balance: 0.3, portion_guidance: 0.2}

constraints:                   # every generated person must meet these
  change.indulgent_small_pack_share: ">= 0.7"
  window.promotion_orders: "== 0"

expect:                        # what the pipeline must conclude
  must_trigger: [HS01_ORD_PACK_MIX, HS01_WEB_THEME_MIX]
  golden: {hs01_status: supported}
```

Each use case has four kinds of profile:

| Role | Purpose |
| --- | --- |
| positive | Has the signal; the pipeline must find it |
| negative control | Looks similar, but the signal must **not** be found |
| ambiguous | Could be read two ways; the pipeline must pick the right one or say "partial" |
| control | Ordinary steady customers, so "change" is measured against normal behaviour |

The stories behind every profile: [segments_and_profiles.md](reference/data_generation/segments_and_profiles.md).

## How a person is made

For each person, the generator:

1. draws **who** they are: name, place, household (this never changes);
2. draws **what they do**, month by month: orders, web visits, returns, care cases;
3. **measures** them the way the pipeline will;
4. if a measurement misses the spec's constraints, **draws again** (up to 400 times).

Step 4 is what makes the data trustworthy as a test: every positive person really carries the signal, and every
negative control really doesn't.

Every random choice uses a fixed seed, so the same specs always give the same files. Any change you see in `data/` after
a rebuild is a real change.

## How it is checked

| Check | Fails when |
| --- | --- |
| Spec | A spec has a typo or an impossible range |
| Raw contract | A file's columns or values don't match what the source would send |
| Realism | Behaviour isn't like US shoppers (weekend share, night orders, gaps between orders …) |
| Plausibility | Something impossible, e.g. an order before the customer existed |
| End to end | The pipeline's conclusion for a person differs from their spec's `expect` |

All of them run with `.venv/bin/python -m pytest datagen/tests`.

## Doing it again for another project

1. Get the client's file samples and write a **contract** for each source.
2. Write the **use case cards**: what evidence supports each signal, and what looks similar but isn't.
3. List the **profiles**: for each use case at least a positive, a negative control and an ambiguous one, plus steady controls.
4. Copy `datagen/`, replace the client-specific parts (`catalog.py`, `config.yaml`, the source writers in `emit.py`),
   and make **one profile** work end to end before adding more.
5. Add realism one piece at a time, then **tag** the finished data in git.

## Known limits

- **Too clean.** Every positive person fully meets their pattern; real customers often show half a pattern.
- **Signal logic written twice.** The generator measures people with its own code, separate from the pipeline's signal code. If one changes and the other doesn't, only the end-to-end test catches it.
- **Client details inside the engine.** Product pools, web pages and wording live in the generator's code, so a new client means editing it.

More detail on the generation rules (calendar, returns, care, Trends, Sprinklr):
[synthetic_data_generation.md](reference/data_generation/synthetic_data_generation.md).
