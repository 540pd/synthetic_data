# HS01 validation: five customers, one notebook each

Each notebook proves, for one customer, that the curated and golden layers carry HS01 "Indulgence is being
renegotiated". It works in plain pandas and only reads files.

## The five customers

All five are at HS01 **fit level 1**, the strongest level, in `data/golden/customer_hidden_signal.csv`. Seven customers
are at level 1. These five have the highest evidence scores, and together they cover both ways the benefit shift can
show: smaller packs, and treats bought with better-for-you products.

| # | Notebook | Customer | What is specific to this customer |
| --- | --- | --- | --- |
| 1 | [hs01_1_cus_7260cace.ipynb](hs01_1_cus_7260cace.ipynb) | Joseph Fisher, IL | Oreo party size to Thins and Zero Sugar overnight; searched *"can i still enjoy chocolate"*; treat grams −72% |
| 2 | [hs01_2_cus_0189afa7.ipynb](hs01_2_cus_0189afa7.ipynb) | Gregory Perez, OR | self-driven, no campaign; *"should i stop"* → *"how many cookies is a portion"*; cookies paused, then came back as Thins |
| 3 | [hs01_3_cus_0e8295f3.ipynb](hs01_3_cus_0e8295f3.ipynb) | Jose Taylor, AZ | the newsletter came three days before the switch; more protein bar than chocolate by weight; the 6-bar pack creeps back |
| 4 | [hs01_4_cus_11b5c6dd.ipynb](hs01_4_cus_11b5c6dd.ipynb) | Katie Little, NC | HS07 is supported too, so golden holds her back: in no audience; *"is a daily treat ok"* |
| 5 | [hs01_5_cus_f5aa796d.ipynb](hs01_5_cus_f5aa796d.ipynb) | Joshua Lozano, CA | family of five: keeps the family pack and adds portion packs; treat volume grew; declared before the change |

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
| 10 | **The benefit response**: does the benefit bought move from pleasure and sharing to balance and portion control? (the brief's question) | curated `product_benefit`, `benefit_lookup` |
| 11 | **Grams and price**: units hide volume; treat grams and price per 100 g | curated `product` (net weight) |
| 12 | **One timeline** across orders, web, care, profile and returns, with a chart | all of the above |
| 13 | **The customer's own words**: searches and care texts, marked for balance, restriction and life-event words | curated `digital_event`, `service_case` |
| 14 | **What brought them to the balance content**: self-driven or a brand campaign | curated `digital_session`, `social_post` |
| 15 | **The other use cases**: every rule that fires elsewhere, and why HS01 is the better reading | curated `hs_customer_evidence` |
| 16 | **Market context, rebuilt** from trends and social, per category bought (not counted as proof) | curated `market_trend`, `social_post` |
| 17 | **Is it still happening?** The recent reading (last 3 vs usual), with one measure rebuilt by hand | curated `customer_recent_*` |
| 18 | **Robustness**: does the order evidence survive dropping any one window order? | (from step 3) |
| 19 | **Our numbers vs the pipeline's**: every indicator value and every rule result | curated `customer_signal_change`, `hs_customer_evidence` |
| 20 | **How rare is each piece of evidence?** Fire rates by golden status | curated `hs_customer_evidence`, golden |
| 21 | **What golden does with it**: need state, audience, consent | golden `customer_need_state`, `customer_audience`, `customer_360` |
| 22–23 | Verdict and a scorecard of every rule and extra signal (supports / caution / clear) | |
| 24 | Blind check against the answer key, read only after the verdict | `data/seed/seed_manifest.csv` |
| 25 | **Analyst's conclusion**, written for this customer | |

Steps 3–18 don't use the pipeline's signal tables: they rebuild the evidence from the curated domain tables. Step 19
then checks that the pipeline got the same answer. Sections 10, 14, 16, 17, 20 and 21 are shared with HS02 and HS03
(`use_case/validation_cells.py`); the timeline, the readings and the conclusion are written per customer.

## Result

| # | Must-haves met | Sources | Counter-evidence | Matches pipeline | Golden | Answer key |
| --- | --- | --- | --- | --- | --- | --- |
| 1–5 | all 3 | orders, web, care, profile | none | 9/9 values, 15/15 rules | supported, level 1, primary reading | HS01 positive (P01, P24, P26) |

Golden acts on four of the five. Katie Little (4) is held back: see below.

## What this does and doesn't show

- **It shows** that, for these five, every piece of HS01 evidence can be traced to real rows in curated tables. Each
  rule gives the same result whether you compute it by hand or take it from the pipeline.
- **The five tell different stories.** Who started the change (the customer or a campaign), what came first (the
  orders or the declaration), and what "balance" means (smaller packs, protein bars next to single bars, or portion packs
  added to a family basket) all differ. The rules see the same thing in all five; the notebooks show the differences.

| | Joseph | Gregory | Jose | Katie | Joshua |
| --- | --- | --- | --- | --- | --- |
| Treat grams, baseline → window | −72% | −70% | −56% | −73% | **+5%** |
| Better-for-you grams vs treat grams in the window | 0.5x | 0.5x | **1.6x** | **5x** | 0.3x |
| Balance visits started by a campaign | 2 of 3 | 0 of 4 | **4 of 5** | 2 of 4 | 1 of 3 |
| Holds without any one window order | **4 of 5** | 5 of 5 | 6 of 6 | 6 of 6 | 6 of 6 |
| Golden activates | yes | yes | yes | **no: ambiguous with HS07** | yes |

### What the rules miss

1. **Units hide volume.** Four of the five cut their treat grams by 56–73%, and for two of them better-for-you products
   now outweigh the treats. HS01's substitution guard counts units, so it never fires; counted in grams, it would for
   four of five. "Renegotiated" still fits (they buy a treat every month), but they are closer to cutting back than
   level 1 suggests.
2. **Words aren't read, only their form.** *"should i stop eating chocolate"* (Gregory, Katie) counts as HS01 support
   because it's a question. Care cases count by reason code: *"what is in the 6-bar pack?"* (Jose, Katie) and
   *"suitable for young children?"* (Joshua) count as balance questions.
3. **Campaign-led and self-driven reasons count the same.** For Jose the newsletter came three days before the
   switch.
4. **Ambiguity ignores the size of the lead.** Katie's HS01 leads HS07 on score (15 vs 11), sources and recency, and
   HS07's only reason is two newsletter visits to gifting pages in October. Golden still calls it ambiguous and keeps
   her out of every audience. She is a true positive (P24).
5. **Price per pack is the wrong unit** for HS07's price rule: it fires for all five, while their price per 100 g went
   up.
6. **Some rules don't separate.** The care question fires for 24% of *counter* customers and 27% of *supported* ones;
   unsettled return visits for 82% and 94%. Pack mix, co-purchase, the web theme mix and the declared preference are
   the rules that separate.

These are suggestions for the rules; nothing in the pipeline was changed.

- **These are the easiest cases.** Level 1 customers meet every rule. A harder test would apply the same notebook to a
  level 5–7 customer and to a negative control such as P02 Cutting Back. Changing `CUSTOMER_ID` in the setup cell is
  all it takes; the per-customer notes then don't appear.

## Rebuild

The notebooks are written by `build_notebooks.py`: edit the cells there, not in the notebooks.

```bash
.venv/bin/python use_case/HS01_validation/build_notebooks.py        # or: build_notebooks.py 2   (only notebook 2)
.venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS01_validation/hs01_*.ipynb
```

To open one: `.venv/bin/jupyter lab use_case/HS01_validation/`.
