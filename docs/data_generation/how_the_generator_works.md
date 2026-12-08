# How the synthetic data generator works (and how to do it again)

Written 2026-12-08, from the code as it stands at commit `e356d49`. This is a guide to the build, not a snapshot of a Claude Doc.
For the realism rules, gates and seasonal baseline in detail, see [synthetic_data_generation.md](synthetic_data_generation.md).
For the stories behind each profile, see [segments_and_profiles.md](segments_and_profiles.md).

Contents:

1. [The idea in one paragraph](#1-the-idea-in-one-paragraph)
2. [The order it was built in](#2-the-order-it-was-built-in)
3. [Folder structure](#3-folder-structure)
4. [What happens when you run it](#4-what-happens-when-you-run-it)
5. [The profile spec, line by line](#5-the-profile-spec-line-by-line)
6. [Five techniques that make it work](#6-five-techniques-that-make-it-work)
7. [How it is checked](#7-how-it-is-checked)
8. [Everyday commands](#8-everyday-commands)
9. [Replication playbook for a new project](#9-replication-playbook-for-a-new-project)
10. [Point of view: what worked, what I would change](#10-point-of-view-what-worked-what-i-would-change)

---

## 1. The idea in one paragraph

We need test data that proves the CDF pipeline finds each Hidden Signal (HS01-HS10) and ignores look-alikes. Real client
data has no labels, so we write down **who each kind of customer is and what they do** (a *profile spec*), generate
customers who behave that way, and write them out **exactly as the source systems deliver files** (Salesforce CSV and JSON, web
analytics NDJSON, Pega CSV, Google Trends and Sprinklr exports). The pipeline then runs on those raw files as if they
were real, and a test compares what the pipeline concluded with what the spec said it should conclude. The *answer key*
(which profile each customer belongs to) is kept in `data/seed/`, away from the raw files, so the pipeline can never cheat.

```
  use case cards        source contracts          profile specs (YAML)
  (what HS01 means)     (what files look like)    (who does what, what must be found)
          \                     |                        /
           \                    v                       /
            +-----------> datagen/  (generator) <------+
                               |
                               v
         data/raw/  (files as delivered)  +  data/seed/  (answer key, kept apart)
                               |
                               v
        scripts/  pipeline: harmonize -> identity -> curated -> signals -> golden
                               |
                               v
        datagen/tests/  does golden say what each spec's `expect` says?
```

Today: **84 profiles, 549 generated people** (46 positive, 13 negative-control, 19 ambiguous and 6 control profiles), a
fixed extract date of 2026-11-24, data from May 2026 (baseline) to 23 Nov 2026, and about 6,200 orders, 7,700 order lines,
27,600 web events and 550 care cases.

---

## 2. The order it was built in

The order matters more than the code. The git history (20 Nov to 7 Dec 2026) shows this sequence:

| # | Step | Where it lives | Why it comes here |
| --- | --- | --- | --- |
| 1 | **Source contracts**: what each delivered file looks like (columns, types, order, file name) | `data_model/source_contracts/`, `data_model/data_schema/raw/` | The generator writes to these and the pipeline reads them. Both must agree before any data is made. |
| 2 | **Layered schema**: raw → harmonized → curated → golden | `data_model/data_schema/`, `data_model/mappings/` | You need to know which fields the pipeline uses before deciding which fields need realistic behaviour. |
| 3 | **Signal catalogue**: the evidence rules per use case (e.g. `HS01_ORD_PACK_MIX`) | `data_model/signal_model/`, `data_model/data_model_csv/10_signal_catalog.csv` | The spec's constraints copy these rules. Without them you don't know what "a Mindful Treater's data" means. |
| 4 | **Profiles on paper**: positive, negative control, ambiguous and control customers per use case | `docs/data_generation/segments_and_profiles.md` | Decide the stories before writing YAML. |
| 5 | **Generator + first profile (P01)**, then one test per profile | `datagen/`, `datagen/tests/test_p01_raw.py` | Make one profile work end to end before adding more. |
| 6 | **Realism layers** added one at a time: US calendar, returns, stock-outs, care, CRM noise, Trends, Sprinklr | `datagen/us_calendar.py`, `care.py`, `trends.py`, `social.py`, `config.yaml` | Each is a separate random stream, so adding one does not reshuffle the others (see §6). |
| 7 | **End-to-end test** driven by each spec's `expect` block | `datagen/tests/test_pipeline.py` | A new profile needs no new test code. |
| 8 | **Freeze**: git tag `synthetic-data-v1` (24 Nov) | git | Later work extends v1 instead of rebuilding it. |
| 9 | **Variants** for a focused dataset (HS01 with the real product catalogue) | `datagen/variants/hs01_modified/`, `scripts/build_curated_hs01_modified.py` | Changes the products without touching the main data. |

---

## 3. Folder structure

Only the parts that matter for data generation are listed. `data_model/` and `scripts/` hold more than this (lineage, workbooks, diagrams).

```
cdf/
├── requirements-datagen.txt        pinned packages: pydantic, pyyaml, faker, numpy, jsonschema, pytest, openpyxl
│
├── datagen/                        THE GENERATOR
│   ├── config.yaml                 global settings: extract date, phases (M-6..M0), promotion, seasonality,
│   │                               returns, stock-outs, care reasons and wording, Trends, CRM noise, Sprinklr
│   ├── specs/P01_*.yaml … P84_*    one YAML per profile: who, what they do per phase, constraints, expect
│   ├── model.py                    pydantic classes for config + spec, so a typo or impossible range fails on load
│   ├── catalog.py                  reference data: SKUs and product pools, web pages and topics, search terms,
│   │                               US places / time zones / area codes, birth years by persona
│   ├── us_calendar.py              US time behaviour: weekday/hour rhythm, holidays and retail events, email send days
│   ├── simulate.py                 spec → people in memory: orders, sessions, returns, stock-outs; metrics; redraw loop
│   ├── care.py                     Pega cases that follow from each customer's own orders and the spec's care patterns
│   ├── trends.py                   Google Trends series (market data, no people)
│   ├── social.py                   Sprinklr posts (brand, influencer, consumer), linked to social web visits
│   ├── emit.py                     people in memory → raw files in the exact contract format; writes the answer key
│   ├── raw_check.py                validates every written file against its raw contract
│   ├── realism.py / realism.yaml   gate 3: US behaviour benchmarks measured from the raw files only
│   ├── build.py                    entry point: generate all profiles → write → check → print report
│   ├── tests/                      gates as pytest: per-profile raw tests, realism, plausibility, end-to-end pipeline
│   └── variants/hs01_modified/     an overlay: replacement specs, seed files and signal-model rows for one variant dataset
│
├── data/
│   ├── client_input/              product.csv, product_claim.csv: the client's catalogue and claims (input)
│   ├── seed/                       cpg_demo_skus.csv, cpg_demo_products.csv   ← generator INPUT (built by
│   │                               scripts/build_seed_from_catalogue.py from client_input/product.csv + product_catalogue_map.csv)
│   │                               cpg_demo_people.csv, seed_manifest.csv     ← generator OUTPUT: the answer key
│   ├── raw/<domain>/<area>/<source>/<dataset>/<file>_20261124_1.<ext>   ← generator OUTPUT, as delivered
│   ├── harmonized/, curated/, golden/    ← pipeline output (scripts/), rebuilt from raw
│   ├── curated_HS01/, curated_modified/  ← cut-down / variant datasets for HS01 work
│   └── use_case/, validation/
│
├── data_model/
│   ├── source_contracts/<system>/standard + clients/cpg_demo   what the source sends (standard fields + client extras)
│   ├── data_schema/raw/…/*.schema.json                         the raw contract the generator and pipeline both use
│   ├── data_schema/harmonized|curated|golden|seed               the later layers
│   ├── mappings/cpg_demo/                                       raw → harmonized → curated mappings, identity rules
│   └── signal_model/                                            evidence rules, keyword/topic theme maps (read by trends.py, social.py)
│
├── scripts/                        THE PIPELINE (the thing under test), run in this order by the end-to-end test:
│                                   harmonize → check_plausibility → build_identity → build_curated_domain →
│                                   build_curated_market → build_curated_signals → build_curated_recent_signals →
│                                   build_curated_benefit → build_golden_schema → build_golden
│
└── docs/data_generation/           this guide, the generation snapshot, the profile catalogue
```

**The one rule to remember:** `datagen/` only writes `data/raw/` and the answer key in `data/seed/`. Everything after raw is
made by `scripts/`, the same code that would run on real client data.

---

## 4. What happens when you run it

`.venv/bin/python -m datagen.build` (see `datagen/build.py`):

1. **Load and validate.** `model.load_config()` and `model.load_profiles()` read `config.yaml` and every `specs/P*.yaml` into
   pydantic classes. An unknown key, a range like `[3, 1]` or a constraint like `">> 2"` stops the run here.
2. **Make each person** (`simulate.generate`, once per user of each profile):
   - `person()` draws the identity once: name (Faker), address and time zone, birth year, household, loyalty, consent,
     Salesforce ids built from the profile and user number (`00380000P01U001` = P01 user 1). Identity never changes on a redraw.
   - `draw()` simulates behaviour month by month for each phase (baseline M-6..M-4, window M-3..M-1, current M0):
     how many orders (`orders_per_month`), when (`us_calendar.pick_datetime`: local weekday and hour rhythm, holidays,
     minimum gap between orders), which channel, what basket (pools or SKUs plus seasonal extras), and web sessions of
     four kinds: *buy*, *explore* (content pages by topic), *compare* (two products, add to cart, leave) and *browse*.
     Then returns, credits, stock-outs and care cases, each on its own random stream.
   - `metrics()` measures the person **the same way the curated signals will** (e.g. small-pack share in window vs baseline).
   - `failures()` checks those metrics against the spec's `constraints`. If any fails, draw again with the next attempt number
     (up to 400). This is the core trick, explained in §6.
3. **Check the group.** For each profile, `coverage_misses()` checks that the realism cases (cancellations, credits, returns,
   substitutions, cart removals) appear about as often as the rates say *within that profile*. If not, the whole profile is
   redrawn with a new `salt` (up to 40 times).
4. **Write raw files** (`emit.write_all`): Contact CSV, User JSON, Product2 and Product_Claim CSV, Order and OrderItem CSV,
   web clickstream NDJSON, Pega CSV, Google Trends CSV, Sprinklr CSV. Column order comes from the contract
   (`x-column-order`). Older extracts of the same source are deleted, so there is one full daily extract per source. The
   answer key (`cpg_demo_people.csv`, `seed_manifest.csv`) goes to `data/seed/`.
5. **Validate files.** `raw_check.check_file()` checks every file against its raw contract, using the same functions
   as the contract tooling (`scripts/build_raw_contract.py`), so the two cannot disagree.
6. **Report.** It prints row counts, realism coverage per profile, the realism benchmarks (gate 3) and each user's
   metrics against their constraints.

---

## 5. The profile spec, line by line

Using `specs/P01_mindful_treater.yaml` (HS01 positive). Every key is defined in `model.py`.

```yaml
profile_id: P01
use_case: HS01
role: positive              # positive | negative_control | ambiguous | control
users:
  count: 8
  personas: [...]           # one per user
  boundary_user: 8          # this user sits exactly on the thresholds (see `boundary` below)

identity:                   # WHO: Contact / User fields
  market: US
  web_login: true
  created_between: [2024-01-15, 2025-12-15]
  loyalty: {tiers: [silver, gold], status: active}

profile_attributes:         # zero-party data on the Contact
  household: [[couple, 2, young_professional], ...]
  declared_preferences: {values: [balanced_lifestyle, treats], updated: M-2}

phases:                     # WHAT THEY DO, per phase, in relative months
  baseline:                 # M-6..M-4: large indulgent packs
    orders_per_month: [2, 2]
    basket: [{pool: indulgent_large, qty: [1, 2]}, ...]
  window:                   # M-3..M-1: the shift the signal must detect
    basket: [{pool: indulgent_small, ...}, {skus: [BELV-..., OREO-ZS-...], share_of_orders: 0.75}]
    explore_topics: {indulgence_treats: 0.35, mindful_balance: 0.3, ...}
    question_searches: [1, 3]

care:                       # Pega patterns for this segment
  - {phase: window, reason: question_compare, product: favourite, cases: [0, 1]}

constraints:                # EVERY generated user must meet these (copied from the signal rules)
  window.returning_sessions: ">= 3"            # HS01_WEB_UNSETTLED_RETURNS
  change.indulgent_small_pack_share: ">= 0.7"  # HS01_ORD_PACK_MIX
  window.promotion_orders: "== 0"              # must not look promotion-driven
  window.abandoned_cart_adds: "<= 2"           # must not look like HS09

boundary:                   # the boundary user gets these overrides and tighter constraints
  constraints: {window.returning_sessions: "== 3"}

expect:                     # WHAT THE PIPELINE MUST CONCLUDE (checked by test_pipeline.py)
  must_trigger: [HS01_WEB_THEME_MIX, HS01_ORD_PACK_MIX, ...]
  must_not: [HS01_COUNTER_RESTRICTION, ...]
  golden: {hs01_status: supported, audience: hs01_balance_treaters, hs04_status: "!supported", ...}
```

How to read it: **phases** describe behaviour loosely (ranges and shares), **constraints** make sure each person really
shows the pattern, and **expect** says what the pipeline must find. A control such as `P81_steady_regular.yaml` uses the same
format with `role: control` and an `expect` that only has `must_not` codes and `!supported` statuses.

Profile roles and why each is needed:

| Role | Purpose | Example |
| --- | --- | --- |
| positive | The signal must fire | P01 Mindful Treater → HS01 supported |
| negative_control | Looks similar but must **not** fire | P02 Cutting Back: smaller packs because of restriction, not balance |
| ambiguous | Two readings possible; the pipeline must pick the right one or say "unsure" | P03 Treat & Values Juggler (HS01 or HS04) |
| control | A population baseline, so "change" is measured against normal seasonal behaviour | P81 Steady Regular (20 users, same basket every month) |

---

## 6. Five techniques that make it work

**1. Draw, measure, redraw (rejection sampling).** Random behaviour sometimes misses the pattern: a Mindful Treater
might get only two return visits by chance. Instead of tuning probabilities by hand, the generator draws a person, measures
them like the pipeline would, and draws again if a constraint fails. Each attempt uses seed `[profile, user, attempt]`, so
the result is the same every run. Without this step the spec could not promise anything about each individual person.

**2. Determinism through separate random streams.** Every random choice comes from a numpy generator seeded by fixed
numbers, so the same specs give byte-identical files. Realism layers have their own streams
(`[profile, user, attempt, 41, salt]` for returns, `43` for care, and so on). Adding returns did not move any order date;
adding a profile does not change anyone else's data. That is why changes can be reviewed as small git diffs.

**3. Relative time.** Specs say `M-3`, not `2026-08`. `config.yaml` pins `data_through: 2026-11-23` and the phases. To move
the whole dataset forward a year you change two dates, and holidays move with it (`us_calendar.py` computes them by rule,
e.g. "fourth Thursday of November").

**4. Contracts first, generator second.** `emit.py` takes column order and file names from the raw contracts, and
`raw_check.py` validates every file against them. The generator only sets fields that carry behaviour; everything else
follows the contract. If a contract changes, the generator fails loudly instead of drifting.

**5. Answer key outside raw.** Profile, persona and expected need state are written only to `data/seed/seed_manifest.csv`.
No raw field gives the answer away, so a signal firing on synthetic data means the pipeline really worked it out from behaviour.
The end-to-end test reads the manifest only to look up which customer to judge, never to feed the pipeline.

---

## 7. How it is checked

| Gate | What fails it | Where |
| --- | --- | --- |
| Spec validity | Unknown keys, bad ranges, bad constraint syntax | `model.py` (on load) |
| Per-person constraints | A person who cannot meet the spec after 400 attempts | `simulate.generate` |
| Segment realism coverage | A profile with too few or too many returns, credits, stock-outs or cart removals for its rates | `simulate.coverage_misses` |
| Raw contract | Column order, types or required values differ from the contract | `raw_check.py`, `test_g01_raw.py` |
| Realism benchmarks (R01…) | Weekend share, night orders, evening mobile share, replenishment gap and more outside US ranges (99% Wilson interval) | `realism.yaml`, `test_realism.py` |
| Plausibility | Impossible combinations (e.g. an order before the account existed) | `scripts/check_plausibility.py`, `test_plausibility.py` |
| Per-profile raw tests | Profile-specific facts in the raw files | `test_p01_raw.py`, `test_hs0x_raw.py`, … |
| End to end | After the full pipeline: nothing quarantined, every seeded Contact resolves to one customer, every `must_trigger` fires, no `must_not` fires, golden columns equal `expect.golden`, audience membership right | `test_pipeline.py` |

---

## 8. Everyday commands

To run each step on its own, with outputs, timings and checks, see the runbook [run_stepwise.md](../pipeline/run_stepwise.md).

```bash
# one-time setup
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements-datagen.txt

# generate the raw sample (all profiles, or only some)
.venv/bin/python -m datagen.build
.venv/bin/python -m datagen.build P01 P24

# everything: generate, run the pipeline, check every gate (rebuilds the full sample at the end)
.venv/bin/python -m pytest datagen/tests
```

To **add a profile**: copy the closest spec to `datagen/specs/P85_<name>.yaml`, change the story, copy the constraints from
the signal rules it should (or should not) trip, fill `expect`, run the full test suite, and add the profile to
`segments_and_profiles.md`. No test code changes.

To **change a rate** (e.g. the return rate): edit `config.yaml` (globally) or the spec's `returns:` block (one profile),
run the tests, and check the realism report.

Before committing data, always run the full test suite: tests that build a subset write into `data/raw`, and
`conftest.py` puts the full sample back at the end.

---

## 9. Replication playbook for a new project

A sequence to follow, with what to produce at each step. Steps 1-4 are thinking work and take most of the value.

| # | Step | Produce | Done when |
| --- | --- | --- | --- |
| 1 | **Collect what the client gives**: file samples or schemas per source, product catalogue, business questions | `data_model/source_contracts/<system>/clients/<client>/` | Every source has a contract with column order, types and file naming |
| 2 | **Write the use case cards**: for each question, the evidence that supports it, what disqualifies it, look-alikes | signal catalogue (one row per evidence code with its rule) | Every rule names real fields of the contracts |
| 3 | **Plan the profiles**: per use case at least one positive, one negative control (the main look-alike), one ambiguous; plus 1-2 population controls | profile list with one-line stories (like `segments_and_profiles.md`) | Each evidence code is triggered by some profile and blocked by another |
| 4 | **Decide the frame**: extract date, phases (baseline / window / current), market calendar, sizes (≈10 per profile, ≥20 for the baseline control) | `config.yaml` top section | Dates are fixed and relative months are defined |
| 5 | **Reuse the engine**: copy `datagen/` and replace the client-specific parts (see table below) | a working `build.py` that writes one source | One profile writes valid raw files |
| 6 | **One profile end to end** (raw → pipeline → golden) before adding more | first spec + `test_pipeline.py` passing for it | `expect` passes for every user of that profile |
| 7 | **Add profiles in waves** (positives, then controls, then ambiguous) | specs | The full test suite passes after each wave |
| 8 | **Add realism layers one at a time**, each on its own random stream | config blocks + benchmark rows in `realism.yaml` | Gate 3 passes; earlier diffs don't move |
| 9 | **Freeze**: tag the commit, write down the extract date and seeds | git tag | Rebuilding gives byte-identical files |

What is generic and what is CPG-demo specific in `datagen/`:

| Reuse as-is (generic) | Replace per client |
| --- | --- |
| `model.py` structure (phases, ranges, constraints, expect, boundary) | `catalog.py`: SKUs, pools, site pages, topics, search terms, places |
| The redraw loop and constraint check in `simulate.py` | `config.yaml`: rates, care reasons and wording, seasonality, Trends/Sprinklr themes |
| `us_calendar.py` (if the market is the US; otherwise its holiday rules) | The `metrics()` definitions in `simulate.py`, which must match the new signal rules |
| `raw_check.py`, `build.py`, `realism.py` (benchmarks change) | `emit.py` row builders per source (field names follow the contracts) |
| `test_pipeline.py` (driven by `expect`) | The pipeline stage list at the top of `test_pipeline.py` |

---

## 10. Point of view: what worked, what I would change

**What worked well and is worth keeping**

- **One YAML per profile as the only source of truth.** Behaviour, constraints and expected answers sit together, so a reviewer
  can read one file and see the whole story. Adding P24-P84 needed no new test code.
- **Constraints copied from the signal rules plus redraw.** This is what makes the data trustworthy as a *test*: every positive
  customer is guaranteed to carry the evidence, and every negative control is guaranteed not to.
- **Negative controls, ambiguous profiles and population controls.** Positives alone would only prove the signals fire. Look-alikes
  prove they don't fire too easily, and P81-style steady buyers keep "change vs baseline" honest. The P81 note in the spec
  records a real bug this caught (the population median drifted as story profiles were added).
- **Determinism with separate streams.** Small, reviewable diffs, and every bug can be reproduced.
- **Raw files as delivered, answer key apart.** The pipeline is tested on the same kind of files it will meet in production.

**Weaknesses to be aware of**

- **Data that is too clean per person.** Redrawing until every constraint passes means no positive customer is a *weak* positive.
  Real data has people who show half a pattern. Boundary users and ambiguous profiles help, but the dataset still tends to
  overstate how well signals separate. `docs/project/realism_gaps.md` tracks the known gaps.
- **Signal logic written twice.** `simulate.metrics()` re-implements what `scripts/build_curated_signals.py` computes. If one changes
  and the other doesn't, the generator promises something the pipeline doesn't measure. The end-to-end test catches it, but only
  late and indirectly.
- **Client vocabulary inside the engine.** Pools, page paths, search terms and care wording live in `catalog.py` and
  `config.yaml`, and some logic (sunscreen seasonality, chocolate heat) is CPG-specific code. Replicating for a bank or a
  retailer means editing the engine, not only the inputs.
- **Dense code.** `simulate.draw()` and `emit.py` are long functions with compact Python. They work, but they don't match the
  plain, step-by-step pandas style that is easier to own. A new build should be written that way from the start.
- **Size of the spec set.** 84 profiles grew wave by wave. Many are small variations of each other, and keeping the population
  balanced (so medians and baselines don't drift) now takes care with every addition.
- **Tests write to the real `data/raw`.** Convenient, but a test run that is interrupted leaves a partial sample on disk.
  Building in a temporary folder would be safer.

**If I were starting again**

1. Keep the spec format, the redraw loop, the controls and the end-to-end `expect` test. They are the valuable part.
2. Put the metric definitions in **one** shared module that both the generator and the signal build import, so they cannot diverge.
3. Split the engine (generic) from the client pack (catalogue, site map, wording, rates) on day one, so "replicate" means
   "write a new client pack".
4. Add **graded positives** on purpose: some users who meet only part of the pattern, with `expect` saying "partial", so the
   test checks the pipeline's confidence and not only yes or no.
5. Write each step as a small pandas function that reads and writes files, so any step can be rerun and inspected alone.
6. Decide the profile list and sizes up front (≈20 strong per use case, controls sized for stable baselines) instead of
   growing it wave by wave.
