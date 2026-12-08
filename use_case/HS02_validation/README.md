# HS02 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS02 "A familiar ritual no longer
fits". It works in plain pandas and only reads files. Same method as [HS01_validation](../HS01_validation/README.md).

## The five customers

Nineteen customers are at HS02 **fit level 1**, the strongest, in `data/golden/customer_hidden_signal.csv`. These are
the five with the highest evidence scores.

| # | Notebook | Customer | From → to | What is specific to this customer |
| --- | --- | --- | --- | --- |
| 1 | [hs02_1_cus_0ed89ba5.ipynb](hs02_1_cus_0ed89ba5.ipynb) | Veronica Harrison, NY | Oreo family pack → Oreo Thins | *"The kids have left home"*, but the profile still says young children; reads *small get-together ideas* |
| 2 | [hs02_2_cus_1d26a4ef.ipynb](hs02_2_cus_1d26a4ef.ipynb) | Larry Coleman, OR | Oreo family pack → Oreo Thins | *"half of it goes stale"*: eats 62% more Oreo once the packs are fresh; the ritual is movie night |
| 3 | [hs02_3_cus_3fa25a06.ipynb](hs02_3_cus_3fa25a06.ipynb) | Justin Gonzales, AZ | belVita 12-pack → belVita single packs | a breakfast ritual, not a treat: two HS02 rules can't see it; complained first, then switched |
| 4 | [hs02_4_cus_759f935d.ipynb](hs02_4_cus_759f935d.ipynb) | Sheila Morales, FL | Oreo Party Size → Oreo Regular Pack | thinnest case: still a sharing pack, *"cannot be closed again"*, occasion content all from the newsletter |
| 5 | [hs02_5_cus_84c50328.ipynb](hs02_5_cus_84c50328.ipynb) | Brian Wright, CA | Oreo family pack → Oreo Thins + Cadbury singles | a boundary user: exactly 2 occasion views; the family pack came back on 12 Nov |

## How each notebook proves it

| Step | What it does | Reads |
| --- | --- | --- |
| 1 | Golden's claim: fit level, status, which evidence fired | golden `customer_hidden_signal` |
| 2 | Who the customer is, and whether all ids really belong to them | golden `customer_360`, curated `customer_identity_map` |
| 3–4 | Purchases and returns rebuilt line by line, monthly, then baseline (May–Jul) vs window (Aug–Oct), plus the seasonal change of all customers | curated `sales_order`, `sales_order_line`, `product` |
| 5 | **Must-have 1: the established format declines**: family-pack orders at least halve | (from step 4) |
| 6 | **Must-have 2: the ritual's brand is kept**: the brands bought in family packs are still bought, in other formats | (from step 3) |
| 7 | **Must-have 3: the meaning is still valued**: occasion-ideas content on the web, or a care complaint that the big pack no longer fits | curated `digital_session`, `digital_event`, `service_case` |
| 8–9 | Strengtheners, and counter-evidence (the ritual ends, promotion-led): both must be false | (from step 4) |
| 10 | **The benefit response**: units move from `sharing` to `portion_control` while `pleasure` holds | curated `product_benefit`, `benefit_lookup` |
| 11 | **The ritual brand in grams** and price per 100 g: units hide volume | curated `product` (net weight) |
| 12 | **One timeline** across orders, web, care, profile and returns | all of the above |
| 13 | **The customer's own words**: the pack no longer fitting, the occasion, a life event | curated `digital_event`, `service_case` |
| 14 | **The household**: the profile's household and how old it is, against the customer's words | curated `profile_attribute` |
| 15 | **What brought them to the occasion content**: self-driven or a campaign | curated `digital_session`, `social_post` |
| 16 | **The other use cases**: every rule that fires elsewhere | curated `hs_customer_evidence` |
| 17 | **Market context, rebuilt** (not counted as proof) | curated Google Trends and Sprinklr tables |
| 18 | **Is it still happening?** The recent reading, one measure rebuilt by hand | curated `customer_recent_*` |
| 19 | **Robustness**: drop any one order or return and recheck must-haves 1 and 2 | (from step 3) |
| 20 | **Our numbers vs the pipeline's**: every indicator value, its direction, and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 21 | **How rare is each piece of evidence?** Fire rates by golden status | curated `hs_customer_evidence`, golden |
| 22 | **What golden does with it**: need state, audience, consent | golden `customer_need_state`, `customer_audience`, `customer_360` |
| 23–24 | Verdict, and a scorecard of every rule and extra signal | |
| 25 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |
| 26 | **Analyst's conclusion**, written for this customer | |

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 | orders, web, care | none | 8/8 values, 10/10 rules | supported, level 1, primary reading, activated | HS02 positive (P09, P28, P29) |

## What this does and doesn't show

- **It shows** that every piece of HS02 evidence for these five can be traced to real rows in curated tables. Each
  rule gives the same result whether you compute it by hand or take it from the pipeline.
- **The five are five different rituals.**

| | Veronica | Larry | Justin | Sheila | Brian |
| --- | --- | --- | --- | --- | --- |
| The occasion (from what they read) | small get-togethers | movie night | breakfast | small get-togethers | (2 views only) |
| Ritual brand in grams | +27% | +62% | **−67%** | −9% | +14% |
| Price per 100 g | +49% | +49% | +75% | +14% | +49% |
| What came first | the switch | the switch | **the complaint** | the newsletter | the switch |
| Occasion visits they started themselves | 4 of 4 | 3 of 5 | 3 of 5 | **0 of 2** | 2 of 2 |
| Recent reading | not seen (a gift) | seen | seen | not seen (can't measure) | not seen (family pack back) |

### What the rules miss

1. **Life events live in care text, not in the profile.** Veronica and Justin say *"the kids have left home"*; their
   profiles (unchanged for 32 and 35 months) say young children and no children. HS10 needs a profile change, so it
   can't fire; personalisation could address a household that no longer exists. Reading verbatims for life events
   would be cheap and strong.
2. **Fresh small packs often mean more eaten.** Three of five buy more of the ritual brand by weight, at about 49%
   more per 100 g. "Too big" means too much per opening (*"goes stale"*), not per month. For the brand, the adapted
   ritual is worth more.
3. **HS02's treat rules can't see a non-treat ritual.** Justin's ritual is belVita breakfast. The counter-rule *"the
   ritual ends"* reads treat units, so it could never fire for him. It should read the ritual brand.
4. **"Small" is a label, not a weight.** The Oreo Thins *Regular Pack* (261 g) is `mini`; Sheila's Regular Pack
   (377 g) is `sharing`, so her step down from the Party Size (685 g) is invisible to the recent reading, which says
   *not seen* whatever she does. Reading a step down in pack weight would fix both.
5. **The recent reading can't tell a gift from a relapse.** Veronica's and Brian's Cadbury 6-bar packs on 21–22 Nov
   (after *gift ideas*) count against them; Brian's Oreo family pack on 12 Nov is the ritual's own format and may be a
   real return.
6. **Thresholds hide fragility.** Brian (a *boundary user* in the answer key) has exactly the 2 occasion views
   must-have 3 needs; one of them isn't his occasion.

These are suggestions; nothing in the pipeline was changed.

- **These are the easiest cases.** To test a harder one, change `CUSTOMER_ID` in the setup cell, for example to a
  level 5–7 customer, or to a P10 Promo Pack Switcher, which the promotion counter-rule must reject. The per-customer
  notes then don't appear.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks.

```bash
.venv/bin/python use_case/HS02_validation/build_notebooks.py        # or: build_notebooks.py 3   (only notebook 3)
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS02_validation/hs02_*.ipynb
```
