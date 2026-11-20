# Session notes — 2026-11-20

Project: CDP synthetic data for the **CPG Golden Signal Brief** (Hidden Signals HS01–HS10,
Understanding Need `UN` / Brand Act `AU` taxonomies).
Personas: Loyal Premium Buyer, Promotion-Driven Family Shopper, Digital-First New Customer,
Health and Wellness Seeker, Indulgence Seeker, Lapsed Customer, Socially Influenced Prospect,
Brand Advocate, At-Risk Customer, Unknown or Anonymous Visitor.
Products: cookies, chocolate, beauty.

## Working agreements
- Pipelines work from **`data/sample`** (100-record samples), never `data/raw`.
- Small volume, high quality synthetic data; short-term perspective (3 vs 3 month views).
- Schemas are **discussed before** anything is written to curated; the same schemas are
  updated use case by use case.
- Current preference: **granular attributes** in sample/harmonized that fulfil each use case,
  tracked in a variable map — rather than piling up derived variables.
- Golden layer contains only `customer_360`.

## Layer rules
| Layer | Allowed |
|---|---|
| harmonized | schema alignment, type casting, renaming, identifier normalization, taxonomy mapping, flattening. **No derived variables.** Extra columns only for pipeline metadata (e.g. upload datetime) — parked for now. |
| curated | validated business datasets, domain aggregations, derived metrics |
| golden | MDM / Customer 360 / feature stores — only `golden/customer_360` |

## Folder hierarchy (mirrored in raw, sample, harmonized, data_schema/raw, data_schema/harmonized)
```
commercial/commerce/salesforce/order_management/salesforce_order
consumer/consumer_care/pega/service_operations/pega_data
consumer/digital_engagement/web_analytics/web_behavior/clickstream_events
consumer/user_management/salesforce/user_directory/{contact, salesforce_user}
intelligence/market_intelligence/google_trends/search_trends/{google_trends, keyword_theme_map}
intelligence/social_intelligence/sprinklr/social_listening/social_interactions
```
Curated (data + schema): `commercial/commerce`, `consumer/{consumer_care,digital_engagement,user_management}`,
`intelligence/{market_intelligence,social_intelligence}`. Golden: `customer_360`.

## Scripts (`scripts/`)
| Script | Purpose |
|---|---|
| `build_schema.py` | raw → sample + raw schemas; `--layer harmonized` → harmonized schemas (PK/FK/enums/notes) |
| `harmonize.py` | sample → harmonized flat CSVs (row-shift fixes, ID crosswalks, clickstream flattening) |
| `build_curated_synthetic.py` | seeded synthetic curated Trends tables, validated against curated schemas |
| `build_use_case_map.py` | writes `data_model/use_case_mapping/use_case_variable_map.csv` |

## Key decisions
- **Identity:** `contact` is the identity hub; `customer_id` = Salesforce User Id (005…).
  Linkage today: orders 47 % (malformed IDs), Pega 79 % (email match), clickstream 100 %.
- **Google Trends:** index 0–100 is relative per request → curated uses **point changes**, not %;
  theme rollups **count keyword directions** rather than averaging indices. `magnitude` and
  `trend_score` kept as source metrics.
- **Theme mapping:** hand-maintained `keyword_theme_map.csv` (26 keywords; themes balance,
  mindful_indulgence, restriction, self_permission, treat_occasion, wellness, self_care).
- **Curated Trends tables** (`search_interest_monthly`, `search_interest_theme_monthly`):
  parameters rising ≥ +5 pts, declining ≤ −5 pts, min 6 months history; theme_direction
  rising/stable/mixed/declining. 33 rows each, Apr–Jun 2026.
- **Seeded test design:** US = HS01 positive, GB = negative control (restriction rising,
  treat_occasion declining), US wellness rising = ambiguity with HS04. No seasonal bumps.
- **Ground truth columns:** `_seed_persona`, `_seed_scenario` (validation only, never model input).
- ERD: `data_model/erd/harmonized_erd.md` (current + target state).

## Known data issues
Trends sample is 2025 while other sources are 2026; one visit per customer in clickstream;
B2B-shaped contact data; inconsistent country values (USA / United States / US); Pega "Praise"
labels on complaint verbatims; duplicate Pega SR IDs with different consumers; contact and
salesforce_user column shifts in raw (handled in harmonize).

## HS01 variable map status
`data_model/use_case_mapping/use_case_variable_map.csv` — 75 rows:
41 exists · 14 update_sample_values · 20 add_to_sample.
Biggest gaps: Orders (`order_item`, `product` tables with indulgence tier / pack size) and
Sprinklr (`theme`, `emotion`, `occasion`).

## Next steps
1. Salesforce contact first: assign `_seed_persona` / `_seed_scenario`, fix country codes,
   add `declared_preferences`.
2. Then orders (+ `order_item`, `product`), web, Pega, Sprinklr, Trends sample updates.
3. Remaining HS01 curated datasets to discuss: social_post_theme, social_theme_weekly,
   web_session, customer_content_journey_weekly, customer_category_purchase_monthly,
   service_case_theme, customer_profile.
4. HS02–HS10, one by one.
