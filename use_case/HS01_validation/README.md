# HS01 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS01 "Indulgence is being
renegotiated". It works in plain pandas and only reads files.

## The five customers

All five are at HS01 **fit level 1**, the strongest level, in `data/golden/customer_hidden_signal.csv`. Seven customers
are at level 1. These five have the highest evidence scores, and together they cover both ways the benefit shift can
show: smaller packs, and treats bought with better-for-you products.

| # | Notebook | Customer | Mainly cookies or chocolate | Strongest shift |
| --- | --- | --- | --- | --- |
| 1 | [hs01_1_cus_7260cace.ipynb](hs01_1_cus_7260cace.ipynb) | Joseph Fisher, IL | cookies | smaller packs |
| 2 | [hs01_2_cus_0189afa7.ipynb](hs01_2_cus_0189afa7.ipynb) | Gregory Perez, OR | cookies | smaller packs |
| 3 | [hs01_3_cus_0e8295f3.ipynb](hs01_3_cus_0e8295f3.ipynb) | Jose Taylor, AZ | chocolate | smaller packs |
| 4 | [hs01_4_cus_11b5c6dd.ipynb](hs01_4_cus_11b5c6dd.ipynb) | Katie Little, NC | chocolate | smaller packs |
| 5 | [hs01_5_cus_f5aa796d.ipynb](hs01_5_cus_f5aa796d.ipynb) | Joshua Lozano, CA | cookies | treats with better-for-you |

## How each notebook proves it

| Step | What it does | Reads |
| --- | --- | --- |
| 1 | Golden's claim: fit level, status, which evidence fired | golden `customer_hidden_signal` |
| 2 | Who the customer is, and whether all ids really belong to them | golden `customer_360`, curated `customer_identity_map` |
| 3–4 | Purchases rebuilt line by line, monthly, then baseline (May–Jul) vs window (Aug–Oct) | curated `sales_order`, `sales_order_line`, `product` |
| 5 | **Must-have 1: category kept**: still buying treats | (from step 4) |
| 6 | **Must-have 2: benefit shift**: smaller packs or treats with better-for-you, beyond the seasonal change of all customers | (from step 4) |
| 7 | **Must-have 3: a reason outside the orders**: web content mixing treats and balance, a care question, a declared preference | curated `digital_session`, `digital_event`, `service_case`, `profile_attribute` |
| 8 | Strengtheners: question-like searches, return visits without buying | curated web tables |
| 9 | Counter-evidence: leaving the category, diet-led, swapping treats for better-for-you, promotion-led. All must be false | (from above) |
| 10–11 | Market context (not counted) and the other nine use cases | golden `customer_hidden_signal` |
| 12 | **Our numbers vs the pipeline's**: every indicator value and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 13 | Verdict | |
| 14 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |

Steps 3–9 don't use the pipeline's signal tables: they rebuild the evidence from the curated domain tables. Step 12
then checks that the pipeline got the same answer.

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 | orders, web, care, profile | none | all values, all rules | supported, level 1, primary reading | HS01 positive (P01, P24, P26) |

## What this does and doesn't show

- **It shows** that, for these five, every piece of HS01 evidence can be traced to real rows in curated tables. Each
  rule gives the same result whether you compute it by hand or take it from the pipeline. Golden's level and status
  follow from those rules.
- **The pack-mix shift is a weaker signal than it looks.** Across all customers, the small-pack share rises by 0.22 from
  baseline to window anyway, the seasonal change. These customers sit at the 75th–88th percentile on that change. The
  treat-with-better-for-you change separates them more clearly, at the 94th–97th percentile.
- **These are the easiest cases.** Level 1 customers meet every rule. A harder test would apply the same notebook to a
  level 5–7 customer (partial evidence) and to a negative control such as P02 Cutting Back (leaving the category).
  Changing `CUSTOMER_ID` in the setup cell is all it takes.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks.

```bash
.venv/bin/python use_case/HS01_validation/build_notebooks.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS01_validation/hs01_*.ipynb
```

To open one: `.venv/bin/jupyter lab use_case/HS01_validation/`.
