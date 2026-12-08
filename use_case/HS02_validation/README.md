# HS02 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS02 "A familiar ritual no longer
fits". It works in plain pandas and only reads files. Same method as [HS01_validation](../HS01_validation/README.md).

## The five customers

Nineteen customers are at HS02 **fit level 1**, the strongest, in `data/golden/customer_hidden_signal.csv`. These are
the five with the highest evidence scores.

| # | Notebook | Customer | Ritual brand | Family-pack orders, baseline → window | What care heard |
| --- | --- | --- | --- | --- | --- |
| 1 | [hs02_1_cus_0ed89ba5.ipynb](hs02_1_cus_0ed89ba5.ipynb) | Veronica Harrison, NY | Oreo | 4 → 0 | "The kids have left home … family size is just too much" |
| 2 | [hs02_2_cus_1d26a4ef.ipynb](hs02_2_cus_1d26a4ef.ipynb) | Larry Coleman, OR | Oreo | 5 → 0 | "too big for us now; half of it goes stale" |
| 3 | [hs02_3_cus_3fa25a06.ipynb](hs02_3_cus_3fa25a06.ipynb) | Justin Gonzales, AZ | belVita | 6 → 0 | "The kids have left home … just too much" |
| 4 | [hs02_4_cus_759f935d.ipynb](hs02_4_cus_759f935d.ipynb) | Sheila Morales, FL | Oreo | 5 → 0 | "cannot be closed again and goes soft" |
| 5 | [hs02_5_cus_84c50328.ipynb](hs02_5_cus_84c50328.ipynb) | Brian Wright, CA | Oreo | 4 → 0 | "too big for us now; half of it goes stale" |

## How each notebook proves it

| Step | What it does | Reads |
| --- | --- | --- |
| 1 | Golden's claim: fit level, status, which evidence fired | golden `customer_hidden_signal` |
| 2 | Who the customer is, and whether all ids really belong to them | golden `customer_360`, curated `customer_identity_map` |
| 3–4 | Purchases and returns rebuilt line by line, monthly, then baseline (May–Jul) vs window (Aug–Oct), plus the seasonal change of all customers | curated `sales_order`, `sales_order_line`, `product` |
| 5 | **Must-have 1: the established format declines**: family-pack orders at least halve | (from step 4) |
| 6 | **Must-have 2: the ritual's brand is kept**: the brands bought in family packs are still bought, in other formats | (from step 3) |
| 7 | **Must-have 3: the meaning is still valued**: occasion-ideas content holds or grows on the web, or a care complaint that the big pack no longer fits | curated `digital_session`, `digital_event`, `service_case` |
| 8 | Strengtheners: first small snack packs, treat orders carry on | (from step 4) |
| 9 | Counter-evidence: the ritual ends (treats halve), or the change follows promotions. Both must be false | (from step 4) |
| 10–11 | Market context (not counted) and the other nine use cases, HS01 in particular | golden `customer_hidden_signal` |
| 12 | **Our numbers vs the pipeline's**: every indicator value, its direction, and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 13 | Verdict | |
| 14 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 | orders, web, care | none | 8/8 values, 10/10 rules | supported, level 1, primary reading | HS02 positive (P09, P28, P29) |

## What this does and doesn't show

- **It shows** that every piece of HS02 evidence for these five can be traced to real rows in curated tables. Each
  rule gives the same result whether you compute it by hand or take it from the pipeline.
- **The family-pack decline is a weak signal on its own.** Across all customers, family-pack orders fall by 1 from
  baseline to window anyway, the seasonal change. These five fall by 4–6, lower than 67–88% of family-pack buyers. HS02
  is convincing because the decline comes **with** the brand kept in smaller packs and occasion content holding up.
- **HS01 is not the reading.** These customers buy smaller packs too, but without the balance evidence HS01 needs
  (treats with better-for-you, balance content). Golden puts HS01 at level 7–10.
- **The care text hints at HS10 (a life transition), and nothing reads it.** Two complaints say "the kids have left
  home". The pipeline uses the case's reason code (`pack_too_large`), not its free text. So this life event counts
  neither for HS10 (level 7–8 here) nor against HS02. Today that's fine: HS02 is still the right reading. But on real
  data, reading care verbatims for life events would be a cheap, strong signal for HS10.
- **These are the easiest cases.** To test a harder one, change `CUSTOMER_ID` in the setup cell, for example to a
  level 5–7 customer, or to a P10 Promo Pack Switcher, which the promotion counter-rule must reject.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks.

```bash
.venv/bin/python use_case/HS02_validation/build_notebooks.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS02_validation/hs02_*.ipynb
```
