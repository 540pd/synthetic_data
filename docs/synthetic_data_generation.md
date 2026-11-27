# CDF Synthetic Data Generation

Snapshot of the Claude Doc [CDF Synthetic Data Generation](https://claude.ai/artifact/6wq7Gij2fp35pV9cGp2Fap), exported 2026-11-26. The live doc is updated as work progresses; see [README](README.md).

How the CDF test data is created: one spec per customer profile becomes realistic US raw data for Salesforce and web analytics, checked by validation gates before the pipeline must find the expected Hidden Signal.

## Purpose and principles

The data exists to prove that the CDF finds each Hidden Signal in data that looks like a real US client's, and ignores look-alikes. Every customer belongs to one of 23 profiles (see [Segments and seed profiles](segments_and_profiles.md); P19 and P20 were added for stock-outs and consumer care, P21–P23 for HS06 and HS07); each profile is a spec, and the spec is the only source of truth for its data.

- **Spec-driven.** One YAML spec per profile states who the customers are, what they do month by month, the constraints they must meet, and what the pipeline must conclude. Code never hard-codes a profile.
- **Raw looks delivered.** Files follow the raw source contracts exactly: Salesforce Contact, Product2, Order and OrderItem as CSV, User as REST-style JSON, web analytics as nested NDJSON, Pega service requests as CSV, one daily full extract per source.
- **Realistic US behaviour.** Activity follows local time zones, weekly and daily rhythms, replenishment cycles, the 2026 US holiday calendar and product seasons.
- **Deterministic.** The same specs always produce byte-identical files: every random draw is seeded by profile, user and attempt.
- **Ground truth outside raw.** Persona, profile and expected answer live in the seed manifest, used only for validation, never as a pipeline input.
- **Gated.** Data counts only after it passes the raw contracts, the realism benchmarks, the plausibility rules and its own spec constraints; then the end-to-end tests check the Hidden Signal.
- **Relative time.** Specs speak in months relative to the extract date (M-6 … M0), so moving the extract date moves everything with it.

## How it works

```mermaid
flowchart TD
    spec["Profile spec (YAML)<br/>behaviour, constraints, expect"] --> gen
    cfg["Config + US calendar<br/>dates, holidays, seasons"] --> gen
    sku["SKU catalogue<br/>16 SKUs, pools, prices"] --> gen
    gen["Generator (datagen)<br/>draw each user, check the spec's constraints, redraw if one is missed<br/>seeded by profile, user and attempt"]
    gen --> raw["Raw extracts (data/sample)<br/>Contact, Product2, Order, OrderItem: CSV<br/>User: JSON · clickstream: nested NDJSON"]
    gen --> man["Seed manifest (data/seed)<br/>profile, role, expected need and Brand Act<br/>ground truth: never a pipeline input"]
    raw --> g13["Gates 1–3<br/>raw contracts · spec fidelity · realism benchmarks"]
    g13 --> harm["Harmonized<br/>gate 4: plausibility"] --> dom["Curated domain<br/>identity resolution"] --> sig["Curated signals<br/>evidence per customer"] --> gold["Golden<br/>3 consumption tables"]
    gold --> g5["Gate 5: end-to-end Hidden Signal test<br/>every user's evidence and golden row must match the spec's expect block"]
    man -. "ground truth, validation only" .-> g5
```

The generator reads a spec, the US calendar and the SKU catalogue, and writes raw extracts plus the seed manifest. The raw files pass the data gates and then the real pipeline; the manifest is used only at the end, to judge whether the pipeline found the expected Hidden Signal.

## Time and the US calendar

The extract is dated 2026-11-24 and holds data through 2026-11-23, the way a daily full extract would. Specs use months relative to that date; moving `extract_date` and `data_through` in `datagen/config.yaml` moves every profile.

| Phase | Relative months | 2026 dates | Role |
| --- | --- | --- | --- |
| Baseline | M-6 … M-4 | May 1 – Jul 31 | How the customer behaved before |
| Window | M-3 … M-1 | Aug 1 – Oct 31 | Where the Hidden Signal must show |
| Current | M0 | Nov 1 – Nov 23 | The pattern continues, lighter |

Behaviour is drawn in each customer's local time zone (Pacific, Mountain, Arizona, Central, Eastern) and stored in UTC, which is how Salesforce and the web analytics platform deliver it. An evening app order in New York therefore carries a UTC time after midnight. Phases and months follow the UTC date, as the pipeline sees them.

**Weekly rhythm (share of activity by local weekday)**

|  | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Orders | 11% | 11% | 12% | 15% | 17% | 19% | 15% |
| Web visits | 14% | 14% | 14% | 14% | 13% | 15% | 16% |

**Daily rhythm.** Almost nothing between midnight and 6am, a lunchtime bump, and the main peak between 7pm and 10pm local; weekend mornings start an hour later. Desktop visits cluster in weekday working hours, mobile in evenings and weekends.

**US holiday and retail calendar.** Dates come from calendar rules in `datagen/us_calendar.py` (for example Memorial Day = last Monday of May), so any year works. Each event lifts orders and visits in its build-up and lowers them on the day itself.

| Event (2026) | Build-up window | Order uplift | On the day | Content that rises |
| --- | --- | --- | --- | --- |
| Mother's Day, Sun May 10 | May 3 – 9 | ×1.3 | ×0.7 | Gifting |
| Memorial Day weekend, Mon May 25 | May 22 – 25 | ×1.4 | ×0.8 | Treat occasions |
| Father's Day, Sun Jun 21 | Jun 16 – 20 | ×1.15 | ×0.8 | Gifting |
| Independence Day, Sat Jul 4 | Jun 28 – Jul 4 | ×1.7 | ×0.4 | Treat occasions |
| Back to school | Aug 3 – Sep 4 | ×1.15 | — | — |
| Labor Day weekend, Mon Sep 7 | Sep 4 – 7 | ×1.4 | ×0.8 | Treat occasions |
| Halloween, Sat Oct 31 | Oct 10 – 31 | ×1.5 | ×0.6 | Treat occasions, gifting |
| Veterans Day, Wed Nov 11 | Nov 11 | — | — | — |
| Thanksgiving build-up, Thu Nov 26 | Nov 16 – 26 | ×1.35 | ×0.3 | Recipes, gifting |

Thanksgiving itself falls after the data ends; its build-up shows in the current month. Email newsletters go out on Tuesday and Thursday mornings plus three days before each holiday, and email-driven visits land on a send day or the day after.

## Realism rules

Every profile inherits these behaviours; a spec changes only what makes its story.

| Area | Rule | Where it lives |
| --- | --- | --- |
| Replenishment | Orders keep at least 4 days apart (spec `min_days_between_orders`), so a customer shops on a rhythm instead of random days | Profile spec |
| Holiday baskets | Snack orders inside an event window gain event items: Halloween minis (45%), July 4 sharing and family packs (45%), lunchbox singles for families with children during back to school (50%), Memorial and Labor Day sharing packs (30%), Mother's Day gift chocolate (25%), Thanksgiving and holiday-season gatherings (35–40%) | `seasonality` in config; a spec can override a probability, e.g. a cutting-back customer buys less Halloween candy |
| Holiday content | During an event, about 30% of content pages in a visit switch to that event's topics (gifting, recipes, treat occasions) | `us_calendar.py` |
| Product seasons | Sunscreen weighted 2–3× in May–Aug and 0.2–0.3× in winter; serum steady all year | `sunscreen_month_weight` in config |
| Devices | 60% of customers use a second device. Desktop in weekday working hours, mobile in evenings and weekends; iOS and Android mobiles, Windows and macOS desktops | Generator |
| Traffic | Organic search, direct, email (on send days), paid search and social, weighted per phase in the spec | Profile spec |
| People | Names and streets from Faker (seeded); city, state, ZIP, area code and time zone come together from a fixed list of 14 US and 3 Canadian cities. Phones use the reserved fictional 555-01xx range; emails use example.com | `catalog.py` |
| Age | Birth year follows life stage (e.g. established family: born 1972–1988), and household type, size and life stage are drawn together | Profile spec + catalogue |
| Prices | USD list prices from the SKU catalogue; promotion codes only where the spec says so. The raw contracts carry no tax or shipping, so order totals are item totals | SKU seed |
| Identity | Salesforce-style 15-character ids per profile and user (e.g. Contact `00380000P01U001`), one stable GA client id per browser, session numbers counted per browser | Generator |

The products are the 16 SKUs already in `data/seed/cpg_demo_skus.csv` (cookies, chocolate, serum, sunscreen); profiles choose from named pools such as indulgent small packs or better-for-you.

## The profile spec

A spec is one YAML file in `datagen/specs/`, loaded into strict models (`datagen/model.py`): an unknown field, a reversed range or a missing basket fails before any data is drawn.

| Block | What it says | Example (P01) |
| --- | --- | --- |
| Header | Profile id, name, use case, role (positive, negative\_control, ambiguous, control), Understanding Need and Brand Act | P01, Mindful Treater, HS01, positive, UN06 → AU02 |
| `users` | How many users, the persona of each, and which user sits on the rule thresholds | 10 users (every profile has 10); user 10 is the boundary user |
| `identity` | Market, web login, account creation range, loyalty tiers, consent, preferred channel, devices | US, silver or gold, email opt-in, mobile + desktop |
| `profile_attributes` | Household (type, size, life stage drawn together), declared preferences with the relative month they changed, preferred categories | balanced\_lifestyle + treats declared in M-2 (September) |
| `phases` | Per phase: orders per month, channel mix, basket lines (SKU pools or exact SKUs, quantities, share of orders), promotion, explore and browse visits per month, content topic weights, pages per visit, question-like searches, traffic mix | Window: 2 orders a month, 75% app; indulgent small packs, Wellness single or sharing in 75% of orders; 1–2 content visits a month |
| `seasonal_effects` | Per-profile overrides of holiday basket probabilities | Not used by P01 |
| `constraints` | Conditions every generated user must meet, using the same definitions as the curated signals; a user who misses one is redrawn (identity stays, behaviour changes) | `window.returning_sessions >= 3`, `change.indulgent_small_pack_share >= 0.7` |
| `boundary` | Phase overrides and exact constraints for the boundary user | Exactly 3 return visits and 1 question search in the window |
| `expect` | What the pipeline must conclude: evidence that must and must not fire, golden values and audience | 7 HS01 evidence codes; `hs01_status = supported`; audience hs01\_balance\_treaters |

The P01 window phase, as written in the spec:

```yaml
window:                                # M-3..M-1: treats continue in small packs + better-for-you
  orders_per_month: [2, 2]
  channel_mix: {app: 0.75, web: 0.25}
  basket:
    - {pool: indulgent_small, qty: [1, 2]}
    - {skus: [CKI-WEL-SGL-045, CKI-WEL-SHR-250], qty: [1, 1], share_of_orders: 0.75}
  explore_sessions_per_month: [1, 2]
  explore_topics: {indulgence_treats: 0.35, mindful_balance: 0.3, portion_guidance: 0.2, nutrition_facts: 0.15}
  question_searches: [1, 3]
  traffic: {organic: 0.45, email: 0.3, none: 0.25}
```

The window keeps most orders in the app so that web visits stay exploratory; that is what makes the HS01 “unsettled return visits” evidence possible (3+ return visits with no more than half ending in a purchase).

## Validation gates

Data passes five gates in order; the first four judge the data, the last judges the pipeline. All five run today, and each has a test proving it can fail.

| # | Gate | Question it answers | Applies to | Where | Proof it can fail |
| --- | --- | --- | --- | --- | --- |
| 1 | Raw contracts | Does every file look exactly like the source delivers it (columns, types, picklists, patterns, keys)? | Any data | `datagen/raw_check.py`, reusing the repo's contract checker | Contract violations listed per file |
| 2 | Spec fidelity | Does each user do what its spec says? Measures are recomputed from the raw files, independently of the generator | Synthetic data | `datagen/tests/test_<profile>_raw.py` | Assertions per user |
| 3 | Realism benchmarks | Does the whole dataset behave like US consumers? | Synthetic data | `datagen/realism.yaml`, `datagen/realism.py`; printed by every build | A benchmark expecting a 60–90% weekend share fails |
| 4 | Plausibility rules | Is anything impossible or implausible, whoever delivered it? | Any data, including a real client's | `data_model/quality/plausibility_rules.csv`, `scripts/check_plausibility.py` on harmonized; report in `data/harmonized/_plausibility_report.json` | A copy with a future order date and a wrong total fails PL01 and PL08 |
| 5 | End-to-end Hidden Signal | Does the pipeline reach the spec's `expect` block, from raw through golden? | Synthetic data | `datagen/tests/test_pipeline.py` | Breaking P01's expectations gave 10 failures |

**Realism benchmarks (gate 3).** Measured from the raw files on the whole dataset. A proportion fails only when its 99% confidence interval lies entirely outside the expected range, so a handful of customers cannot fail it by chance; too few observations counts as insufficient, not failed. Design values come from the generator's own weights. Results on P01 (10 customers, 123 orders, 121 visits):

| Id | Benchmark | Expected | P01 result |
| --- | --- | --- | --- |
| R01 | Weekend share of orders | 25–45% | 37% (pass) |
| R02 | Orders between midnight and 6am local | at most 5% | 0.8% (pass) |
| R03 | Visits between midnight and 6am local | at most 5% | 1.7% (pass) |
| R04 | Orders between 5pm and 10pm local | 40–65% | 50% (pass) |
| R05 | Visits between 5pm and 10pm local | 35–60% | 54% (pass) |
| R06 | Orders per day in pre-holiday build-ups (Memorial Day, July 4, Labor Day, Halloween) vs other days | 1.1–3.0× | 1.27× (pass) |
| R07 | Sunscreen units sold in May–Aug | at least 70% | no sunscreen in P01 (insufficient) |
| R08 | Email visits on a send day or the day after | at least 90% | 100% (pass) |
| R09 | Mobile share of evening visits | at least 50% | 94% (pass) |
| R10 | Median days between a customer's orders | 5–45 | 14.3 (pass) |
| R11 | Lines per order | 1–4 | 1.4 (pass) |
| R12 | Visits per active browser-month | 1–20 | 1.7 (pass) |

R08 found a real defect on its first run: email-driven web orders were dated without regard to send days (89%). Those orders are now placed on a send day.

**Plausibility rules (gate 4).** Pipeline rules that protect against bad deliveries from any source. They never change data; error rules stop the pipeline test, warnings are reported. All 13 pass on P01.

| Id | Severity | Rule |
| --- | --- | --- |
| PL01 | error | No timestamp after the extract date |
| PL02 | error | No order before its buyer's Contact was created |
| PL03 | error | Every purchase event has an add-to-cart earlier in the same visit |
| PL04 | error | Every web order has its purchase event, and every purchase event its web order |
| PL05 | warning | A visit has 1–30 events |
| PL06 | warning | No event earlier than its visit's start |
| PL07 | warning | Engagement time per event at most 30 minutes |
| PL08 | error | Order total equals the sum of its line totals |
| PL09 | warning | Line total equals quantity × unit price − discount (a known Salesforce quirk, so a warning) |
| PL10 | error | Every order has lines; quantities are whole numbers of at least 1 |
| PL11 | warning | Order total above 0 and at most 500 |
| PL12 | warning | Age 13–110 at the extract date |
| PL13 | warning | Phone numbers in E.164 after harmonization |

**End-to-end checks (gate 5).** For every user of every profile: no stage quarantines rows; the Contact resolves to one known customer; every `must_trigger` evidence code supports and no `must_not` code does; customer\_360 matches the `golden` values and the customer is in the named audience. The test is generic, so a new profile needs only its spec. A deliberate break of P01's expectations produced 10 failures, which shows the test can fail.

## Seasonal baseline

Decision (2026-11-24): signal rules measure a customer's change beyond the change everyone shows in the same months, because realistic US seasonality imitates Hidden Signals. The window (Aug–Oct) contains back to school and Halloween, which push lunchbox singles and chocolate minis into every snack buyer's basket; the baseline (May–Jul) contains July 4 and Memorial Day sharing packs. A settled customer's small-pack share therefore rises between the two periods without any change of need, and today's HS01 rule (`indulgent_small_pack_share` rising by 0.25) would flag them.

**The rule change.** For each indicator, the expected change is the median change across all customers active in both periods (the population baseline). Evidence fires on the customer's excess change:

```latex
\text{excess} = (w_c - b_c) - \operatorname{median}_{j}(w_j - b_j)
```

where *b* and *w* are baseline and window values for customer *c* and every comparable customer *j*. “Rising” then means excess ≥ the indicator's threshold. The median keeps the baseline stable while positives are a minority.

| Indicator | Seasonal push between May–Jul and Aug–Oct | Adjusted |
| --- | --- | --- |
| indulgent\_small\_pack\_share | Up: lunchbox singles, Halloween minis | Yes |
| indulgent\_with\_bfy\_share | Slightly up: lunchbox singles include Wellness | Yes |
| orders\_total, indulgent\_orders | Up in Halloween weeks, down after July 4 | Yes |
| theme\_views (treat occasion, gifting) | Up around Halloween | Yes |
| Profile and question evidence | None | No |

**Status: built (2026-11-24).** Indicators carry `seasonal_adjust` in `indicator_catalog.csv` (the order indicators and treat-occasion content); `customer_signal_change` records `expected_change` and `excess_change` next to the raw change, so every decision can be traced. Two companion rules came with it:

- **Minimum data.** A share needs at least 3 orders, units or sessions underneath it in each period; otherwise it is insufficient data. One P17 customer had a “100%” co-purchase share from a single order.
- **Chance tolerance.** A control spec may allow a small share of its users (20%) to trip a noisy order item by chance; the golden status must still be right for every user, because convergence is what protects the conclusion.

Measured seasonal baseline on the current population (P01, P16, P17; 30 customers), window Aug–Oct vs baseline May–Jul:

| Indicator | Expected change |
| --- | --- |
| Indulgent small-pack share | +0.39 |
| Indulgent orders with better-for-you | +0.29 |
| Better-for-you units | −1 |
| Orders, indulgent orders, treat-occasion views, sourcing-claim units | 0 |

| Profile | Before (raw rules) | After |
| --- | --- | --- |
| P01 Mindful Treater | 10 supported | 10 supported |
| P16 Settled Loyalist | 5 tripped pack mix or co-purchase | 0 tripped; all 10 none |
| P17 Promo-Driven Family Shopper | 6 tripped pack mix or co-purchase | 0 tripped; all 10 none |

While one profile is a large share of the population its own change lifts the median (P01 is a third of it today), so P01's spec keeps margins above the baseline: pack-mix change at least 0.7 and co-purchase change at least 0.6. The effect shrinks as more profiles join.

## Returns, refunds and cancellations

About 5% of orders now end in a return, a credit or a cancellation, at US DTC benchmark rates. Returns and credits are Salesforce reduction orders, so net revenue is correct without changing the original sale.

| Case | Rate (config) | Observed | When | Channel | Salesforce shape |
| --- | --- | --- | --- | --- | --- |
| Cancellation | 1.2% of web / app orders | 1.1% (17) | within hours, before fulfilment | web, app | Status and StatusCode Cancelled |
| Snack refund or credit (no goods back) | 2.5% of snack orders, ×2.5–3 for chocolate in Jun–Aug | 3.7% (52) | 1–7 days after | customer care | Type Credit Order, one line credited |
| Beauty return | 6% of beauty lines | 5.4% (12) | 5–30 days after | web 60% (GA4 refund event), else customer care | Type Return Order, the whole line returned |

Every reduction order has IsReductionOrder = true, OriginalOrderId pointing at the sale, negative TotalAmount and Quantity, OriginalOrderItemId on each line, and a custom Return_Reason__c. Credit reasons: damaged in transit, missing item, quality issue, wrong item, and melted (70% of summer chocolate credits). Return reasons: did not suit, changed mind, damaged in transit, skin reaction. Web returns start on /account/orders with a refund event that carries the original transaction id. In addition, 12% of buying visits add an item and then remove it (remove_from_cart) before checkout.

**Downstream.** Curated sales_order gains order_type (sale / return / credit), original_order_id and return_reason; sales_order_line gains original_order_line_id. Signals count sales only as orders and net spend and units, with new return_orders, returned_units, preference_returned_units (did not suit, skin reaction, changed mind) and refund_amount. Customer_360 gains returns_window and refund_amount_window. A new HS03 counter, HS03_COUNTER_TRIAL_RETURNED, fires when window(preference_returned_units) >= 2: trials sent back are not a routine. It fires for nobody in this build.

**Gates.** Plausibility PL10 and PL11 accept negative reduction orders. New PL14 checks that the original is an earlier sale of the same buyer, PL15 that no more units are returned than were bought, and PL16 that each line points at the original line with the same product. Realism adds R13 (cancellations), R14 (snack credits), R15 (beauty returns), R16 (melting in summer) and R17 (median 5.3 days to return); all pass.

## Consumer care (Pega)

Added 2026-11-26 (datagen/care.py, config care:). Service requests are generated inside each customer's own draw, after their orders and refunds, so care, refunds and orders always agree. The extract is pega\_data\_<yymmdd>\_1.csv in the client's Pega export format (contract pega\_service\_request).

| Kind | Who | Rule |
| --- | --- | --- |
| Credit cases | Any customer | Every credit raised by customer care (damaged, missing, wrong item, melted, stale) has its case, 5–120 minutes before the refund, on the same order and product |
| Return requests | Beauty buyers | A beauty return handled by customer care starts as a return request |
| Segment patterns | From the spec's care: list | Each pattern names a phase, a Pega reason, a product (favourite, family\_pack or ordered), a number of cases, and optionally with\_credit (the case also creates its refund), reopened (the fix fails and the case is reopened) or last\_month. P04, P09, P13, P14, P15, P16 and P20 use them |
| Background | Any customer | A product or price question (0.8% a month) and a compliment about the favourite (0.4% a month) |
| Follow-ups | Complaints open over 2 days | 35% are chased by the consumer: a new request with parent\_service\_request\_id |
| Not in the CRM | 12 retail consumers | One case for each reason that fits a shop purchase; they stay unresolved |

**Lifecycle.** Each case carries the Pega standard status on the extract date: taste and bloom complaints are investigated with the lot (Pending-Investigation, 5–18 days); 30% of return requests and packaging complaints wait on the consumer (Pending-Customer); 10% of questions and packaging complaints are never answered back (Resolved-Withdrawn, No Action); bloom is resolved with a Replacement. A resolved complaint settled by a refund or replacement is reopened 6% of the time (all P20 missing-item refunds): 3–10 days after the first resolve, resolved again 1–3 days later; the case carries service\_request\_reopen\_count, service\_request\_first\_resolved\_on and service\_request\_last\_reopened\_on, as Pega keeps them. Lifecycle and wording draws use their own random stream seeded by the case, so adding them moves no order or refund.

**How consumers present themselves.** The agent records what the consumer gives: no email on 40% of calls, another email 8%, capitals 6%, no phone on 30% of digital contacts. Two request rows are repeated with another consumer's details, the export defect seen in the client's first sample; the contract declares it (expected\_defects) and harmonize quarantines the copies.

**Verbatims.** Two to four sentences per reason, some naming the order number, with greetings and sign-offs that fit the kind of contact.

**Constraints and expectations.** Specs constrain care counts per phase and category (for example window.care\_delivery\_cases >= 2, window.care\_delivery\_orders >= 2 and window.care\_reopened\_cases >= 1 for P20). Supporting care evidence may be missed when a case cannot be tied to the customer; identity\_tolerance in expect allows this for up to 20% of a profile's users, and the test checks every miss against an unresolved case.

**Gates.** Realism R19 care contacts per online sale (1–10%; 9.0%) and R20 customer-care credits with a case (95–100%; 100%). Plausibility PL21–PL29: closed after opened; status and resolution agree; order reference and product SKU exist; a case about an order follows it; every care refund follows a complaint case; a follow-up's parent exists and is earlier; a reopen comes after the first resolve and before the last one, and only a complaint is reopened. Tests in datagen/tests/test\_pega\_raw.py check each segment's pattern, the lifecycle, follow-ups, reopened cases, the callers and the verbatims in the raw extract.

## Google Trends (market data)

Added 2026-11-26 (datagen/trends.py, config trends:). The extract is google\_trends\_<yyyymmdd>\_1.csv in the client's export format (contract google\_trends): one series per keyword and market, the month as text ("Feb 2025"), the interest index 0–100, a momentum score, the year-on-year change, the Google category and is\_partial for the current month.

| Part | Rule |
| --- | --- |
| Keywords | The 26 keywords of the keyword theme map (data\_model/signal\_model/keyword\_theme\_map.csv) plus 6 the export tracks outside the client's categories (laundry detergent, green tea, ...) |
| Markets and months | US (our customers) and GB (the control); Nov 2024 to Nov 2026, 25 months, the last one partial |
| Series | Its own level (40–65), the theme's seasonality every year, a drift that ramps from Apr to Oct 2026 and then holds, and noise (sd 1.5); scaled like Google to the series' own peak = 100, exactly once |
| US drift | Balance +16, mindful indulgence +18, self-permission +14, wellness +10, treats 0, restriction −14: the HS01 market pattern |
| GB drift | Restriction +16, treats −16, wellness +4, the rest flat: restriction and category exit, not renegotiated indulgence |
| Seasonality | Treats: Valentine's (+12), Halloween (+4), November (+6), December (+22); self-permission February and December; restriction and wellness January (+18, +14); self-care January and December |

Each series draws from its own random stream, so generating the extract moves no customer data. Gates: realism R21 (treat searches peak in December) and R22 (restriction and wellness lift in January); plausibility PL30–PL33 (index range and one peak per series, no gap in a series, only the latest month partial, every mapped keyword tracked in every market). Tests in datagen/tests/test\_trends\_raw.py check the format, the scaling, the US pattern, the GB control and the seasonality.

## Sprinklr (social listening)

Added 2026-11-26 (datagen/social.py, config social:). The export is social\_interactions\_<yyyymmdd>\_1.csv in the client's format (contract social\_interactions): one row per post with perspective, platform, hashtags, text, sentiment and reach; engagement of 1000 and more is written with a thousands separator.

| Part | Rule |
| --- | --- |
| Posts | Every month Nov 2025 to Nov 2026: 6 brand posts (values, self-care, treats, balance in turn), 4 influencer posts, 40 consumer mentions; Instagram 35%, Facebook 25%, X 25%, YouTube 15% |
| Themes | Each post carries a theme hashtag and a brand hashtag from data\_model/signal\_model/social\_topic\_map.csv |
| Consumer talk | Ramps over Apr to Oct 2026: balance 10% → 27% of mentions, restriction 16% → 7%, treats 34% steady (the US HS01 conversation); sentiment by theme |
| Web link | Every event of a social web visit names a brand or influencer post (eventProperties social\_post\_id, social\_message\_id, social\_platform) on the visit's theme, published up to 14 days before; a shop landing comes from a product post (self-care for beauty, else treats). The session source is the platform |

Posts have their own random stream; in the clickstream only social visits change. Gates: plausibility PL34–PL36 (unique posts ingested after publication, every web post reference exists on the same platform and before the visit, perspective matches post type). Tests in datagen/tests/test\_social\_raw.py.

## How to run it and add a profile

One-time setup creates the project's Python 3.12 environment with the pinned packages (pydantic, PyYAML, Faker, numpy, jsonschema, pytest):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-datagen.txt
```

Generate the raw sample from every spec (or only some), then run the pipeline and the tests:

```bash
.venv/bin/python -m datagen.build              # all specs; P01 P02 for some; prints gate 1 and gate 3
.venv/bin/python -m datagen.realism            # gate 3 report on the current raw sample
.venv/bin/python scripts/harmonize.py
.venv/bin/python scripts/check_plausibility.py    # gate 4; exit 1 on error rules
.venv/bin/python scripts/build_curated_domain.py
.venv/bin/python scripts/build_curated_signals.py
.venv/bin/python scripts/build_golden_schema.py
.venv/bin/python scripts/build_golden.py
.venv/bin/python -m pytest datagen/tests       # rebuilds and reruns everything end to end
```

The build prints each source file with its row count and contract status, then every user's measures against its constraints. Every run rewrites the full extract of each source from all specs, so files never mix runs.

**Adding a profile**

1. Write `datagen/specs/Pnn_<name>.yaml` from the Segments & profiles tab: users and personas, identity, profile attributes, phases, constraints mirroring the use case's evidence rules, a boundary user, and `expect`.
2. Add any evidence rules, indicators or content topics the use case needs to the signal model and contracts first (schema before data).
3. Write `datagen/tests/test_pnn_raw.py`: recompute the use case's measures from the raw files.
4. Build and run the tests. A user who cannot meet the constraints after 400 draws fails loudly with the constraint it missed; fix the spec, not the generator.
5. If the profile defines a new audience, add a row to `data_model/golden_model/audiences.csv`.
6. Commit spec, test and regenerated data together, and update the status table below.

## Status by profile

HS01 and HS04 are verified from raw through golden (210 tests pass): P01 10 HS01 supported, P02 10 counter, P04 10 HS04 supported, P05 10 HS04 partial; the controls never reach supported. P03, the HS01/HS04 ambiguous case, is verified too: golden's customer\_need\_state names a primary reading, its confidence and the alternative, and audiences only take confident readings (241 tests pass). HS08 is verified as well: P06 10 supported (in hs08\_restarters), P08 10 partial at low confidence, P07 10 none (335 tests pass). HS02 too: P09 10 supported (in hs02\_ritual\_adapters), P10 10 counter (398 tests pass). HS03 too: P11 10 supported (in hs03\_routine\_builders), P12 10 none (461 tests pass). Wave 2 too: P13 HS09, P14 HS10 and P15 HS05 each 10 supported and in their audiences (555 tests pass). P18 too: 10 anonymous browsers resolve as anonymous customers and stay out of every audience (586 tests pass; 170 known customers plus 10 anonymous browsers). Final regression (2026-11-24): all generated layers deleted and rebuilt from the 18 specs; two full rebuilds are byte-identical; 586 tests pass, including the tests that prove the realism and plausibility gates can fail; realism R01-R12 pass; plausibility 13/13; no row quarantined at any stage. Raw extract: 170 Contacts, 174 Users, 16 products, 1,543 orders with 2,100 lines, 7,979 clickstream events. Golden: 180 customers (170 known, 10 anonymous), 80 audience memberships across 8 audiences. The curated market-intelligence tables (parked Google Trends source) are now rebuilt by a pipeline stage instead of being read from earlier output.

| Profile | Use case and role | Users | Status | Notes |
| --- | --- | --- | --- | --- |
| P01 Mindful Treater | HS01 positive | 10 | Verified end to end | All 10 supported; 7/7 evidence; in hs01\_balance\_treaters. Pack mix and co-purchase hold beyond the seasonal baseline |
| P02 Cutting Back | HS01 negative control | 10 | Verified end to end | All 10 counter (category exit + restriction-led content). New raw topic `sugar_reduction` maps to `restriction`; Halloween and back-to-school treats off for this profile |
| P03 Treat & Values Juggler | HS01 / HS04 ambiguous | 10 | Verified end to end | HS01 and HS04 both supported; need state: HS01 primary, low confidence, HS04 alternative; in no audience until one reading dominates |
| P04 Values-Led Switcher | HS04 positive | 10 | Verified end to end | All 10 HS04 supported (values content + claim shift, spend held); in hs04\_values\_led. New `values` theme on sourcing and sustainability content |
| P05 Claim-Curious Browser | HS04 negative control | 10 | Verified end to end | All 10 HS04 partial: values content only, basket unchanged, so it never converges |
| P06 Restarter | HS08 positive | 10 | Verified end to end | All 10 HS08 supported, high confidence, in hs08\_restarters: AgeCare serum May-Jun, nothing Jul-Aug, beginner routine content then a simpler Hydra serum at full price |
| P07 Drifting Away | HS08 negative control | 10 | Verified end to end | All 10 HS08 none: orders stop after June, one shallow email visit at most |
| P08 Seasonal Pauser | HS08 ambiguous | 10 | Verified end to end | All 10 HS08 partial, low confidence: the same SPF50 bottle in May and August; gap and return only, no basics, same basket |
| P09 Ritual Adapter | HS02 positive | 10 | Verified end to end | All 10 HS02 supported, in hs02\_ritual\_adapters: Thu/Fri family packs give way to minis on varied weekdays, occasion-ideas views rise, no promotion. HS01 is the partial alternative (medium confidence) |
| P10 Promo Pack Switcher | HS02 negative control | 10 | Verified end to end | All 10 HS02 counter: the same pack change, but every window order carries FAMILY20 |
| P11 Routine Builder | HS03 positive | 10 | Verified end to end | All 10 HS03 supported, in hs03\_routine\_builders: anonymous reading in Jun-Jul attached through the browser, then 4+ weeks of routine content, how-to searches and one product per sub-brand |
| P12 One-off Browser | HS03 negative control | 10 | Verified end to end | All 10 HS03 none: one social visit in a single week, one serum or nothing |
| P13 Undecided Comparer | HS09 positive | 10 | Verified end to end | 10 users. All 10 HS09 supported, in hs09\_undecided\_comparers: compare indulgent vs better-for-you, 3+ cart adds left, trade-off questions, orders fall to one or none |
| P14 Life-Stage Shifter | HS10 positive | 10 | Verified end to end | 10 users. All 10 HS10 supported, in hs10\_life\_stage\_shifters: new\_parent recorded in August, then basket and content mix shift by 0.7+. HS10 requires the life-stage change (guardrail) |
| P15 Fading Favourite | HS05 / HS01 ambiguous | 10 | Verified end to end | 10 users. All 10 HS05 supported at medium confidence, HS01 the alternative; in hs05\_fading\_favourites |
| P16 Settled Loyalist | Control | 10 | Verified end to end | All 10 none; holiday baskets no longer trip pack mix or co-purchase (seasonal baseline) |
| P17 Promo-Driven Family Shopper | Control | 10 | Verified end to end | Orders cluster in FAMILY20 holiday windows, phone orders included. Exposed the weak status rule (all 10 were 'supported'); now all 10 none with the seasonal baseline |
| P18 Anonymous Explorer | Identity control | 10 browsers | Verified end to end | 10 anonymous browsers (no Contact, never logged in): resolve to anonymous customers on their GA client id; 8 HS01 partial at low confidence, 2 none; never supported, in no audience |

Added later (2026-11-25 and 2026-11-26): P19 Stocked-Out Family Shopper (control, 10 users) never reaches supported although shipped family packs fall during the stock-out; P20 Service-Hit Shopper (control, 10 users) is HS05 counter for all 10 and never joins the HS05 audience. Consumer care adds one supporting item for P04, P09, P13, P15 (all 10) and P14 (9 of 10). The full suite has 686 tests.
