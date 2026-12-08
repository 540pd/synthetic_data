# HS03 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS03 "A new routine is taking hold".
It works in plain pandas and only reads files. Same method as [HS01_validation](../HS01_validation/README.md).

## The five customers

Exactly five customers are at HS03 **fit level 1**, the strongest, in `data/golden/customer_hidden_signal.csv`. All five
are here, ordered by golden's strength score (the growth in self-care reading).

| # | Notebook | Customer | Self-care weeks, baseline → window | Declared the routine |
| --- | --- | --- | --- | --- |
| 1 | [hs03_1_cus_a46c4c28.ipynb](hs03_1_cus_a46c4c28.ipynb) | Michelle Murphy, CA | 2 → 6 | 2026-09-06 |
| 2 | [hs03_2_cus_9b066c16.ipynb](hs03_2_cus_9b066c16.ipynb) | Keith Rodriguez, CO | 2 → 5 | 2026-09-15 |
| 3 | [hs03_3_cus_236c8fa0.ipynb](hs03_3_cus_236c8fa0.ipynb) | Marcus Huber, WA | 3 → 5 | 2026-09-29 |
| 4 | [hs03_4_cus_3cdf879d.ipynb](hs03_4_cus_3cdf879d.ipynb) | Cindy Kline, CA | 3 → 4 | 2026-09-22 |
| 5 | [hs03_5_cus_38569c35.ipynb](hs03_5_cus_38569c35.ipynb) | Ricky Webb, WA | 4 → 4 | 2026-09-28 |

## How each notebook proves it

| Step | What it does | Reads |
| --- | --- | --- |
| 1 | Golden's claim: fit level, status, which evidence fired | golden `customer_hidden_signal` |
| 2 | Who the customer is; the identity links (also evidence here: when each id was first seen) | golden `customer_360`, curated `customer_identity_map` |
| 3–4 | Web visits rebuilt for all customers: anonymous or logged in, self-care content and its calendar week, beginner views, question-like searches, arrivals from Sprinklr self-care posts | curated `digital_session`, `digital_event`, `social_post` |
| 5 | **Must-have 1: repeated learning**: self-care content in 3+ different weeks of the window | (from step 4) |
| 6 | Purchases and returns rebuilt over the whole history: first time a sub-brand is bought, repeat of an earlier SKU, returns because a product didn't suit | curated `sales_order`, `sales_order_line`, `product` |
| 7 | **Must-have 2: product side still open**: 2+ new sub-brands, no repeat SKU | (from step 6) |
| 8 | **Must-have 3: self-identification**: declared the routine, an anonymous interest that became a logged-in customer, or first-person questions | curated `profile_attribute`, web (from step 4) |
| 9 | Strengtheners: arrivals from self-care posts, beginner content | (from step 4) |
| 10 | Counter-evidence: settled repeat buying, trials returned, routine already established in the baseline. All must be false | (from steps 4 and 6) |
| 11–12 | Market context (not counted) and the other nine use cases | golden `customer_hidden_signal` |
| 13 | **Our numbers vs the pipeline's**: every indicator value and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 14 | Verdict | |
| 15 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 (and all three kinds of self-identification) | web, orders, profile, identity | none | 9/9 values, 11/11 rules | supported, level 1, primary reading | HS03 positive |

## What this does and doesn't show

- **It shows** that every piece of HS03 evidence for these five can be traced to real rows in curated tables. Each rule
  gives the same result whether you compute it by hand or take it from the pipeline. The story is consistent: visits
  were anonymous in the baseline, the customer logged in, declared a skincare routine in September, and tried two new
  sub-brands without buying any of them again.
- **"Repeated learning" checks the level in the window, not growth.** Customers 4 and 5 read self-care content in 3–4
  weeks of the baseline already. Ricky Webb's reading didn't grow at all (4 → 4, strength 0), and with 4 weeks he reads
  more than only 35% of the 82 customers who read self-care content. He still reaches level 1, carried by the other
  evidence. What is new for him is the buying and the declaration, not the learning. The rule could require growth
  over the baseline (golden's strength score already measures it, but doesn't affect the level). That's a design
  choice to discuss, not a bug.
- **Golden's recent reading is "not seen" for all five.** It compares each customer's last 3 actions with their usual
  behaviour, and finds no product-side shift continuing into November. Customer 1 even bought the first serum again in
  November and returned it as "did not suit". After the window, the routine may be wobbling. Worth re-checking after the
  next monthly run.
- **These are the easiest cases.** Level 1 customers meet every rule. To test a harder one, change `CUSTOMER_ID` in the
  setup cell: for example a level 2 customer that has only some of the self-identification evidence, or a profile the
  "already established" counter-rule must reject.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks.

```bash
.venv/bin/python use_case/HS03_validation/build_notebooks.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS03_validation/hs03_*.ipynb
```
