# Recent signals: last 3 vs usual (design, OD23)

Decided 2026-12-07. Status: **built in curated signals** (2026-12-07): `scripts/build_curated_recent_signals.py` writes `customer_recent_content` and `customer_recent_timing` for every customer; the signals Glue notebook runs the same code and the lineage audit recomputes them independently. Golden does not read them yet.

## Why

Today's signals compare one fixed window with one fixed baseline (Aug–Oct vs May–Jul, monthly). That can't tell when a change started, whether it is still going on, or whether it is fading. It also mixes in a population seasonal adjustment, so adding customers moves everyone.

The new design reads every customer against **their own history, by occurrence instead of by calendar**: the last time, the second-last time and the third-last time, compared with what they usually do. It needs no extra months of data. Seven months give the last three occurrences plus a usual baseline before them.

## Principle: generic signals for every customer

The signal tables are built **for every customer, every source and every measure**. No column, row or rule in them names a use case. Use cases (and any later model) only **read** them. The use case is the lens used to test and explain the design, not the shape of the tables.

## Two reading types

| | A. Content reading: *what was in it* | B. Timing reading: *when it happened* |
|---|---|---|
| Question | Did the last three occurrences look different from usual? | Is the customer doing this more or less often than usual, or is it overdue? |
| Unit | one measure on one occurrence (e.g. small-pack share of an order) | one behaviour (e.g. bought the favourite, viewed treat-occasion content) and the dates it happened |
| Last 3 | the measure at the last, second-last, third-last occurrence where it applies | the last, second-last, third-last time the behaviour happened, and the gaps between them |
| Usual | mean of the measure over all earlier occurrences | mean gap over all earlier times |
| Reads | basket mix, pack, tier, promotion, content mix | frequency, slowing down, speeding up, lapse, return |
| Example | `small_pack_treat_share  usual 0.31 \| 1.0 > 1.0 > 1.0  holding higher` | `favourite purchase gaps  usual 11.7 \| 17 > 16 > 85  pace 3.4x, overdue 2.7x` |

Why both are needed (from the prototype):
- A change in **what** someone buys (HS01) shows in reading A: 17 of 18 HS01 strong customers.
- A change in **how often** someone buys (HS05) is invisible to A: the favourite is still 100% of each basket, the orders just come further apart. Reading B finds it.
- **Sparse behaviours** (a content theme seen once every few weeks) can't be read from "the last 3 web days": those days mostly don't contain it. Reading B reads the last 3 times the behaviour actually happened.

## Occurrences

| Occurrence type | One occurrence = | A (content) | B (timing) |
|---|---|---|---|
| `order` | one sale order of a known customer (not cancelled, not a return / credit) | yes | yes: every order, orders with the favourite, per category, channel, claim, late / weekend |
| `web_day` | one active web day of a known customer (several sessions in a day = one day) | yes | yes: per behaviour (theme or topic viewed, favourite viewed, cart added, cart abandoned, search) |
| `care_case` | one service case | no: median 1 case per customer | last case only: days since, type, reason (no usual) |
| `profile_change` | a CRM change (address, phone, declared preference) | no | last change only: days since, what changed |

A measure that doesn't apply to an occurrence is left empty, not zero (e.g. treat share of an order with no food). "Last 3" counts only occurrences where the measure applies.

## Rules (fixed before tuning)

| Rule | Value | Why |
|---|---|---|
| Recent occurrences | 3 | the user's last / second-last / third-last |
| Usual needs at least | 3 earlier occurrences | otherwise `too_little_history`, no reading |
| Share measures differ when | moved ≥ 0.25 (absolute) | |
| Count measures differ when | moved ≥ 50% of usual and ≥ 1 | |
| Pace (B) slower when | mean of last 3 gaps ≥ 1.5 × usual gap | three single gaps are noisy (`54 > 15 > 7`); their mean is stable |
| Pace (B) faster when | mean of last 3 gaps ≤ 0.67 × usual gap | |
| Overdue (B) when | days since the last time ≥ 2 × usual gap | catches a lapse before a new occurrence exists |
| Favourite | the customer's top product group (and category) in the usual period, **only if ≥ 50% of usual food units** | without dominance, the usual period's top item drifts down by chance (regression to the mean): 72 false HS05 readings in the prototype |

## Status values

Reading A, from which of the last three differ from usual and in which direction:

| Status | last_3 | last_2 | last_1 | Meaning |
|---|---|---|---|---|
| `holding` | ≠ | ≠ | ≠ | changed and has stayed changed |
| `emerging` | two of three differ, including last_1 | | | changing now |
| `new` | | | ≠ | only the latest occurrence differs: a moment |
| `fading` | ≠ | ≠ | = | changed, now back to usual |
| `none` | | | | as usual |
| `too_little_history` | | | | fewer than 3 usual occurrences |

`direction` = `higher` or `lower`.

Reading B: `slower`, `faster`, `overdue`, `steady`, `too_little_history`.

## Tables (curated signals)

Every table carries `customer_id` and `as_of_date`.

The occurrence-level values (customer × occurrence × measure, about 200k rows) are computed in memory and not stored.

Measures (content reading):
- **order**: `units, food_units, treat_units, better_for_you_units, product_groups, treat_unit_share, better_for_you_unit_share, small_pack_unit_share, large_pack_unit_share, small_pack_treat_share, treat_and_better_for_you, uses_promotion, favourite_group_unit_share, favourite_category_unit_share, late_order, weekend_order` (local time of the customer's first web login: 21:00-05:59, Sat/Sun, as in the monthly signals), `channel:<channel>` and `claim_unit_share:<claim>` for every product claim
- **web_day**: `sessions, content_views, product_views, favourite_product_views, cart_adds, abandoned_cart, searches, campaign_sessions`, `topic_views_<topic>` and `theme_views_<theme>` for every topic and theme in the content topic catalogue, `medium_sessions:<medium>`, `level_views:<level>` (beginner / how_to / advanced)

Behaviours (timing reading):
- **order**: `order, favourite_bought, category_bought:<category>, tier_bought:treat, tier_bought:better_for_you, pack_bought:small, pack_bought:large, promotion_used, late_order, weekend_order, channel_used:<channel>, claim_bought:<claim>`
- **web_day**: `visit, content_viewed, product_viewed, favourite_viewed, cart_added, cart_abandoned, searched, purchased_online, campaign_visit, topic_viewed:<topic>, theme_viewed:<theme>, level_viewed:<level>, arrived_from:<medium>`
- **care_case**: `case, case_type:<type>, reason:<reason_category>` (in the test data every care row is `too_little_history`: the median customer has one case)
- **profile_change**: `profile_changed:<attribute>, profile_set:<attribute>=<value>` on each attribute's valid_from date (life stage, household, declared preference, ...)

**`customer_recent_content`** (reading A): one row per customer × occurrence type × measure.

| Column | |
|---|---|
| `occurrence_type, measure` | key |
| `measure_kind` | `share` (compared on 0.25) or `count` (compared on 50% and 1) |
| `usual, usual_count` | mean over earlier occurrences, how many |
| `last_3, last_2, last_1, last_1_on, days_since_last_1` | the recent values, oldest first |
| `differs_3, differs_2, differs_1` | -1 / 0 / +1 against usual |
| `status, direction` | see above |
| `pattern` | readable: `usual 0.31 \| 1.0 > 1.0 > 1.0` |

**`customer_recent_timing`** (reading B): one row per customer × occurrence type × behaviour.

| Column | |
|---|---|
| `occurrence_type, behaviour` | key, e.g. `order / favourite_bought`, `web_day / theme_viewed:treat_occasion` |
| `times_total` | how many dates it happened |
| `last_1_on, last_2_on, last_3_on` | the last three times it happened |
| `gap_1, gap_2, gap_3` | days between them (gap_1 = before last_1) |
| `usual_gap, usual_count` | mean earlier gap, how many |
| `pace_vs_usual` | mean(gap_1..3) / usual_gap |
| `days_since_last_1, open_gap_vs_usual` | the gap still open today / usual_gap |
| `timing_status` | `slower / faster / overdue / steady / too_little_history` |
| `pattern` | readable: `usual 11.7 \| 17 > 16 > 85` |

## How use cases use them

Each use-case definition card says, for shift, continuity and reason, which reading and which measure or behaviour it uses. For example:

| | HS01 Indulgence renegotiated | HS05 Favourite reconsidered |
|---|---|---|
| Shift | A: `small_pack_treat_share`, `treat_and_better_for_you`, `better_for_you_unit_share`, `small_pack_unit_share` emerging / holding higher | B: `favourite_bought` slower or overdue; or A: favourite share emerging / holding lower |
| Continuity | A: `treat_units` not lower | B: `theme_viewed:treat_occasion` steady (attention kept) |
| Reason | A: balance / wellness theme views higher | care and web questions (to add) |

Golden `customer_hidden_signal` will carry the recent reading next to today's verdict (shift / continuity / reason), quoting the `pattern` in the reason text.

## Prototype results (2026-12-07)

`scripts/prototype_recent_vs_usual.py` builds A and B (A and B are in one table there, split in the design) for all 549 customers in about 8 seconds, then reads HS01 and HS05 and compares the result with today's fit tiers. The lenses have no disqualifiers or separators yet.

| | Strong | Good | Possible | Not a fit today |
|---|---|---|---|---|
| HS01 recent reading | 17 / 18 | 11 / 15 | 4 / 37 | 62 / 479 |
| HS05 recent reading | 15 / 24 | 4 / 8 | 9 / 11 | 26 / 506 |

Most extra customers have a neighbouring use case as their primary reading today (HS06, HS04, HS07, HS02), or none. The remaining HS05 misses slowed down partway through the window, so their pace doesn't show it.

## Built (2026-12-07)

| | |
|---|---|
| Builder | `scripts/build_curated_recent_signals.py` (pandas), stage after `build_curated_signals.py` in the pipeline test |
| Tables | `data/curated/signals/customer_recent_content.csv` (37,491 rows), `customer_recent_timing.csv` (21,665 rows), 0 quarantined, deterministic |
| Schema | `data_model/signal_model/tables.json` + `fields.csv` -> `data_model/data_schema/curated/signals/customer_recent_*.schema.json` |
| Glue | `aws/notebooks/cdf_test_curated2signals.ipynb`, section 8; the notebook test gives byte-identical files |
| Audit | `scripts/audit_downstream_lineage.py` traces every column to raw and recomputes order and visit dates, last-order units and the overdue status |
| Check | reading the real tables, HS01 finds 17 of 18 strong customers and HS05 15 of 24 (18 not-a-fit flags), as in the prototype |

## Open

1. Monthly trend (today's window vs baseline): keep alongside the recent readings, or replace it?
2. Guards on each occurrence (promotion, stock-out, care failure, holiday) before a reading counts.
3. Readings per category for content measures (last 3 *cookie* orders); timing already has `category_bought:<category>`.
4. Golden: read both tables in `customer_hidden_signal` (shift / continuity / reason) and the use-case definition cards.
