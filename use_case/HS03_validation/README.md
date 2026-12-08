# HS03 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS03 "A new routine is taking hold".
It works in plain pandas and only reads files. Same method as [HS01_validation](../HS01_validation/README.md).

## The five customers

Exactly five customers are at HS03 **fit level 1**, the strongest, in `data/golden/customer_hidden_signal.csv`. All five
are here, ordered by golden's strength score (the growth in self-care reading).

| # | Notebook | Customer | Self-care weeks, baseline → window | What is specific to this customer |
| --- | --- | --- | --- | --- |
| 1 | [hs03_1_cus_a46c4c28.ipynb](hs03_1_cus_a46c4c28.ipynb) | Michelle Murphy, CA | 2 → 6 | second serum never arrived (out of stock); rebought the first and returned it: *did not suit*; back to *"how to start"* |
| 2 | [hs03_2_cus_9b066c16.ipynb](hs03_2_cus_9b066c16.ipynb) | Keith Rodriguez, CO | 2 → 5 | same stock-out, but he reordered the serum in November and kept it; asks about sunscreen |
| 3 | [hs03_3_cus_236c8fa0.ipynb](hs03_3_cus_236c8fa0.ipynb) | Marcus Huber, WA | 3 → 5 | every order came from a campaign; rebought and kept; still asks *"is a simple routine enough"* |
| 4 | [hs03_4_cus_3cdf879d.ipynb](hs03_4_cus_3cdf879d.ipynb) | Cindy Kline, CA | 3 → 4 | serum arrived damaged, no replacement for a month; *"what serum should i use first"* |
| 5 | [hs03_5_cus_38569c35.ipynb](hs03_5_cus_38569c35.ipynb) | Ricky Webb, WA | 4 → 4 | learning didn't grow at all; same question three months apart; reading slowing |

## How each notebook proves it

| Step | What it does | Reads |
| --- | --- | --- |
| 1 | Golden's claim: fit level, status, which evidence fired | golden `customer_hidden_signal` |
| 2 | Who the customer is; the identity links (also evidence here: when each id was first seen) | golden `customer_360`, curated `customer_identity_map` |
| 3–4 | Web visits rebuilt: anonymous or logged in, self-care content by calendar week, beginner views, question-like searches, arrivals from self-care posts | curated `digital_session`, `digital_event`, `social_post` |
| 5 | **Must-have 1: repeated learning**: self-care content in 3+ different weeks of the window | (from step 4) |
| 6 | Purchases and returns over the whole history: first time a sub-brand is bought, repeat of an earlier SKU, returns that didn't suit | curated `sales_order`, `sales_order_line`, `product` |
| 7 | **Must-have 2: product side still open**: 2+ new sub-brands, no repeat SKU | (from step 6) |
| 8 | **Must-have 3: self-identification**: declared the routine, anonymous to logged in, or first-person questions | curated `profile_attribute`, web |
| 9–10 | Strengtheners, and counter-evidence (settled, trials returned, already established): all must be false | (from steps 4 and 6) |
| 11 | **Did the learning grow?** The change in self-care weeks against every self-care reader | (from step 4), golden strength |
| 12 | **The product journey**: every skincare product up to the as-of date, kept, rebought or sent back, and why | curated orders |
| 13 | **The benefit response**: `self_care` enters the basket | curated `product_benefit`, `benefit_lookup` |
| 14 | **One timeline** across web, orders, returns and profile | all of the above |
| 15–16 | **Customer care**, and **the customer's own words**: starting out, didn't suit, a life event | curated `service_case`, `digital_event` |
| 17 | **The household**: the profile's household, and whether it was a change or just recorded when the profile was created | curated `profile_attribute`, `customer_identity_map` |
| 18 | **What brought them to the self-care content**: self-driven or a campaign | curated `digital_session`, `social_post` |
| 19 | **The other use cases**: every rule that fires elsewhere | curated `hs_customer_evidence` |
| 20 | **Market context, rebuilt** (not counted as proof) | curated Google Trends and Sprinklr tables |
| 21 | **Is it still happening?** The recent reading, one measure rebuilt by hand | curated `customer_recent_*` |
| 22 | **Robustness**: spare self-care weeks; drop any one window order and recheck must-have 2 | (from step 6) |
| 23 | **Our numbers vs the pipeline's**: every indicator value and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 24 | **How rare is each piece of evidence?** Fire rates by golden status | curated `hs_customer_evidence`, golden |
| 25 | **What golden does with it**: need state, audience, consent | golden `customer_need_state`, `customer_audience`, `customer_360` |
| 26–27 | Verdict, and a scorecard of every rule and extra signal | |
| 28 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |
| 29 | **Analyst's conclusion**, written for this customer | |

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 (and all three kinds of self-identification) | web, orders, profile, identity | none | 9/9 values, 11/11 rules | supported, level 1, *Routine builders* audience | HS03 positive (P52 for 2–5) |

## What this does and doesn't show

- **It shows** that every piece of HS03 evidence for these five can be traced to real rows in curated tables, and each
  rule gives the same result by hand as in the pipeline. The shared story holds for all five: anonymous reading in
  June–July, a profile created in August, a declared routine in September, two new serums.
- **But the five end up in different places**, which the rules don't see:

| | Michelle | Keith | Marcus | Cindy | Ricky |
| --- | --- | --- | --- | --- | --- |
| Self-care weeks, baseline → window | 2 → 6 | 2 → 5 | 3 → 5 | 3 → 4 | **4 → 4** |
| Must-have 1, spare weeks | 3 | 2 | 2 | 1 | 1 |
| Product that didn't arrive or arrived broken | out of stock | out of stock | none | damaged | none |
| After the window | rebought, **returned: did not suit** | reordered, kept | rebought, kept | rebought 22 Nov | rebought 23 Nov |
| Orders that came straight from a campaign | 2 of 3 | 1 of 3 | **3 of 3** | **3 of 3** | 2 of 3 |
| Last beginner question | *how to start a routine* (1 Nov) | *how often should i wear sunscreen* (5 Nov) | *how to start a routine* (13 Nov) | *is a simple routine enough* (8 Nov) | *how to layer serum and sunscreen* (22 Nov) |
| Reading | not taking hold; HS08 to watch | taking hold | settling in the basket | thin, held back by delivery | buying is new, learning isn't |

### What the rules miss

1. **Must-have 1 checks the level, not growth.** Marcus, Cindy and Ricky already read self-care content in 3–4 weeks of
   the baseline. Ricky's reading didn't grow at all (golden strength 0) and he is still at level 1. Golden's strength
   score measures growth but doesn't affect the level.
2. **The *already established* counter-rule can't fire for a new customer.** It needs baseline reading *and* baseline
   orders; someone who read before they had an account has no orders to count. Ricky has four baseline weeks.
3. **Must-have 2 counts orders, not products received, and rests on exactly two orders for all five.** Drop either
   window order and it fails. For Michelle and Keith one of the two was refunded the next day as out of stock.
4. **The routine's key product was hard to get.** 13 of the 33 customers golden supports for HS03 had Hydro Boost
   refunded as out of stock in the window. Cindy's serum arrived damaged and wasn't replaced for a month.
5. **Nothing after the window is read.** Michelle's rebuy-and-return (*did not suit*, 8 Nov) and the November rebuys by
   the other four decide whether the routine took hold. The recent reading needs a usual order pattern, which a
   three-order customer doesn't have, so it says *not seen* for all five, whatever they did.
6. ***Household updated* fires on new profiles.** All five had their household recorded the day their profile was
   created, so HS10's must-have and HS07's strengthener read it as a change in who they buy for. 15 of the 50 customers
   for whom HS10's household rule fires are new profiles like these.
7. **None of the five has bought a sunscreen,** though all read about it and three asked about it. 28 of the 33
   supported HS03 customers do buy one: an obvious next step for these five.

These are suggestions for the rules; nothing in the pipeline was changed.

- **These are the easiest cases.** Level 1 customers meet every rule. To test a harder one, change `CUSTOMER_ID` in the
  setup cell; the per-customer notes then don't appear.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks. Sections shared with
HS01 and HS02 are in `use_case/validation_cells.py`.

```bash
.venv/bin/python use_case/HS03_validation/build_notebooks.py        # or: build_notebooks.py 2   (only notebook 2)
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS03_validation/hs03_*.ipynb
```
