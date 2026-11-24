# Segments and seed profiles

Snapshot of the "Segments & profiles" tab of the Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-24. This is the design; the generated data follows the specs in `datagen/specs/`, which use 10 users per profile and the US calendar of May–Nov 2026 (baseline May–Jul, window Aug–Oct). See [CDF Synthetic Data Generation](synthetic_data_generation.md) for how each profile is built and its status.

Eighteen profiles turn the use cases into testable customers: 15 need-state profiles across 8 Hidden Signals plus 3 controls, totalling 50 known customers and about 10 anonymous browsers. Each profile states its foundation segment, zero-party profile, behaviour in the baseline (Jan–Mar 2026) and window (Apr–Jun 2026), the evidence it must and must not trigger, and the golden output expected for it.

## Overview

Every use case has a positive profile and at least one contrast profile, so the model is tested on what it should *not* flag as well as what it should. Personas from the brief are kept as background attributes only: one need state draws from several personas.

| ID | Profile | Use case | Role | Understanding Need → Brand Act | Customers |
| --- | --- | --- | --- | --- | --- |
| P01 | Mindful Treater | HS01 | Positive | UN06 Values Alignment → AU02 Permission Granting | 5 |
| P02 | Cutting Back | HS01 | Negative control | — (category exit) | 3 |
| P03 | Treat & Values Juggler | HS01 / HS04 | Ambiguous | UN06 → AU02 or AU07 | 2 |
| P04 | Values-Led Switcher | HS04 | Positive | UN06 Values Alignment → AU07 Values Activation | 4 |
| P05 | Claim-Curious Browser | HS04 | Negative control | — (interest without behaviour change) | 2 |
| P06 | Restarter | HS08 | Positive | UN08 Renewal & Reignition → AU06 Recommitment / Restart | 4 |
| P07 | Drifting Away | HS08 | Negative control | — (true lapse) | 2 |
| P08 | Seasonal Pauser | HS08 | Ambiguous | UN08 → AU06, or no signal (seasonal replenishment) | 2 |
| P09 | Ritual Adapter | HS02 | Positive | UN08 Renewal & Reignition → AU13 Ritual Refresh | 4 |
| P10 | Promo Pack Switcher | HS02 | Negative control | — (price-driven) | 2 |
| P11 | Routine Builder | HS03 | Positive | UN01 Identity Confirmation → AU01 Identity Affirmation | 4 |
| P12 | One-off Browser | HS03 | Negative control | — (single burst) | 2 |
| P13 | Undecided Comparer | HS09 | Positive (wave 2) | UN09 Ambivalence Resolution → AU04 Sufficiency Assurance | 2 |
| P14 | Life-Stage Shifter | HS10 | Positive (wave 2) | UN03 Timing & Readiness → AU15 Maturity Reframe | 2 |
| P15 | Fading Favourite | HS05 / HS01 | Ambiguous (wave 2) | UN09 → AU15, or UN06 → AU02 | 2 |
| P16 | Settled Loyalist | — | Control | — (no change) | 4 |
| P17 | Promo-Driven Family Shopper | — | Control | — (promotion explains change) | 4 |
| P18 | Anonymous Explorer | identity | Control | — (not attributable until login) | ~10 browsers |
|  | **Total** |  |  |  | **50 known + ~10 anonymous** |

Decided 2026-11-24: every profile is generated with 10 users (P18: 10 anonymous browsers), so 170 known customers in total. The Customers column above is the original 50-customer allocation and is kept only for reference; it still shows each profile's relative weight.

Catalogue used throughout: cookies (Indulge indulgent, Wellness better-for-you with wholegrain / fibre / reduced-sugar claims), chocolate (Indulge indulgent, Classic with responsibly sourced cocoa), beauty (Hydra01 and AgeCare serums, Daily SPF30 and Protection SPF50 sunscreens); pack sizes mini, single, sharing, family; loyalty tiers bronze, silver, gold; channels web, app, customer care.

## HS01 — Indulgence is being renegotiated

The consumer question is "Can enjoyment still belong in the way I want to live?". These profiles use the evidence codes already in the HS01 catalogue.

### P01 Mindful Treater — positive (5)

Keeps buying treats, but in smaller packs and alongside better-for-you products, while reading balance and portion content.

| Field | Value |
| --- | --- |
| Personas | health_and_wellness_seeker (2), indulgence_seeker (2), loyal_premium_buyer (1) |
| Foundation segment | Active repeat · digital-first (web / app orders) · snacks only · rewards silver or gold · can_email and can_personalize |
| Profile (zero-party) | Young professional or established family; couple or family with teens; declared_preference balanced_lifestyle + treats, valid_from May 2026; preferred_category cookies;chocolate; preferred_channel email |
| Baseline (Jan–Mar) | About 2 orders a month: Cookies Indulge Sharing 300g, Chocolate Indulge Sharing Bar 200g. 2–3 sessions a month, mostly product pages |
| Window (Apr–Jun) | Still about 2 orders a month with indulgent items. Indulgent units move to Cookies Indulge Mini 6x30g and Chocolate Indulge Minis 150g (small-pack share from 0 to at least 0.5). At least one order pairs an indulgent item with Cookies Wellness. 3+ returning sessions a month mixing indulgence, balance, portion and nutrition content; at least one question-like search ("is a treat every day ok"); visit conversion share at or below 0.5 |
| Must trigger | HS01_WEB_THEME_MIX, HS01_WEB_UNSETTLED_RETURNS, HS01_WEB_QUESTIONS, HS01_ORD_CONTINUED_TREATS, HS01_ORD_PACK_MIX, HS01_ORD_CO_PURCHASE, HS01_PROFILE_DECLARED_BALANCE |
| Must not show | Restriction content outweighing balance content; indulgent orders stopping; promotion codes on the pack change |
| Golden output | hs01_status = supported; member of audience hs01_balance_treaters; activatable by email and web |
| Brand Act in practice | Permission Granting: frame the familiar treat as part of balance (portion and occasion ideas) without defining balance for them. Not "lower sugar" |

### P02 Cutting Back — negative control (3)

Looks like HS01 at first (nutrition interest, fewer treats) but is leaving the category in a restriction-led way.

| Field | Value |
| --- | --- |
| Personas | health_and_wellness_seeker, indulgence_seeker, promotion_driven_family_shopper |
| Foundation segment | Lapsing · snacks only · rewards bronze · can_email |
| Profile (zero-party) | declared_preference low_sugar, valid_from April 2026 |
| Baseline (Jan–Mar) | Monthly indulgent orders: Cookies Indulge Family 600g, Chocolate Indulge Bar 45g |
| Window (Apr–Jun) | Indulgent orders stop by May; at most Cookies Wellness. Restriction content (low sugar, cutting back) outweighs balance content and is rising. Few sessions |
| Must trigger | HS01_COUNTER_CATEGORY_EXIT, HS01_COUNTER_RESTRICTION; may also show HS01_WEB_THEME_MIX through nutrition views |
| Must not show | Balance or portion content, small-pack shift, indulgent orders in the window |
| Golden output | hs01_status = counter; not in the HS01 audience |
| Brand Act in practice | None for HS01: the model should respect the exit rather than push permission |

### P03 Treat & Values Juggler — ambiguous HS01 / HS04 (2)

The same switch can be read as balance or as values. Tests that the model reports confidence and an alternative.

| Field | Value |
| --- | --- |
| Personas | loyal_premium_buyer, brand_advocate |
| Foundation segment | Active repeat · loyal premium (gold) · snacks only · can_email |
| Profile (zero-party) | declared_preference treats + sustainability, valid_from May 2026 |
| Baseline (Jan–Mar) | Chocolate Indulge Sharing Bar 200g twice a month |
| Window (Apr–Jun) | Indulgent orders continue but part of the chocolate moves to Chocolate Classic 100g (classic tier, responsibly sourced cocoa). Web mixes indulgence and balance content with sourcing and sustainability content |
| Must trigger | HS01_WEB_THEME_MIX, HS01_ORD_CONTINUED_TREATS, plus the HS04 web and claim evidence (see P04) |
| Expected reading | HS01 primary at medium confidence; HS04 named as the credible alternative. Both share UN06 Values Alignment; the Brand Act differs (AU02 vs AU07) |
| Golden output | hs01_status = partial; hs04 evidence recorded; not in either audience until one reading dominates |

## HS04 — Values are entering everyday choice

The consumer is trying to make routine purchases consistent with what matters to them. Evidence codes for HS04 onward are proposed (marked *new*); they follow the HS01 pattern.

### P04 Values-Led Switcher — positive (4)

Keeps the category and the spend, but moves to products whose claims match a value they have started to act on.

| Field | Value |
| --- | --- |
| Personas | brand_advocate, loyal_premium_buyer, health_and_wellness_seeker, digital_first_new_customer |
| Foundation segment | Active repeat · loyal premium (gold) · chocolate-led snacks · can_email and can_personalize |
| Profile (zero-party) | declared_preference sustainability + natural_ingredients, valid_from in the window; preferred_category chocolate |
| Baseline (Jan–Mar) | Chocolate Indulge Bar 45g and Cookies Indulge Sharing 300g; product-page browsing only |
| Window (Apr–Jun) | 2+ sessions a month with sourcing and sustainability content. Chocolate moves to Chocolate Classic 100g and the Classic Sharing Box 300g (responsibly sourced cocoa), so sourcing-claim units rise. Monthly spend stays level or rises, so the switch is not price-driven |
| Must trigger | *new* HS04_WEB_VALUES_CONTENT (values-theme views in the window ≥ 2); *new* HS04_ORD_CLAIM_SHIFT (direction of sourcing_claim_units = rising or new); *new* HS04_PROFILE_DECLARED_VALUES; *new* HS04_ORD_SPEND_HELD (window spend ≥ 90% of baseline) |
| Must not show | Promotion codes on the switched items; leaving the category |
| Golden output | hs04 status supported; audience hs04_values_led |
| Brand Act in practice | Values Activation: make the value usable at the moment of choice (where the cocoa comes from, on the product they already buy), not a sustainability campaign |

### P05 Claim-Curious Browser — negative control (2)

Reads about sourcing, often arriving from social, but nothing in the basket changes. One source only, so it must not converge.

| Field | Value |
| --- | --- |
| Personas | socially_influenced_prospect, digital_first_new_customer |
| Foundation segment | Active, low frequency · social traffic · snacks only · can_personalize only |
| Profile (zero-party) | No values preference declared |
| Baseline (Jan–Mar) | Occasional Cookies Indulge Single 60g |
| Window (Apr–Jun) | 2–3 sessions from social with sourcing and sustainability content; orders unchanged, no claim-bearing products |
| Must trigger | *new* HS04_WEB_VALUES_CONTENT only |
| Must not show | Claim shift, declared values |
| Golden output | hs04 status partial (web only); not in the audience |

## HS08 — An aspiration is hard to sustain

The question is whether disengagement means "I want to start again" or "I am done". These profiles need at least three time points (active, gap, return), so they use monthly data across the full six months.

### P06 Restarter — positive (4)

Built a skincare routine, fell off it, and comes back through the basics with a smaller, simpler purchase.

| Field | Value |
| --- | --- |
| Personas | lapsed_customer (2), health_and_wellness_seeker, digital_first_new_customer |
| Foundation segment | Re-engaged · beauty only · rewards bronze or none · can_email |
| Profile (zero-party) | Young professional; declared_preference natural_ingredients; preferred_category beauty |
| Timeline | Jan–Feb: Serum AgeCare 30ml monthly and weekly self-care content. Mar–Apr: no orders and no sessions (gap of 6+ weeks). May–Jun: returns to beginner self-care routine content over several sessions, then buys Sunscreen Daily SPF30 50ml (smaller, simpler than the serum), with no promotion code |
| Must trigger | *new* HS08_ORD_GAP_AND_RETURN (orders in the baseline, at least one empty month, an order in the window); *new* HS08_WEB_RETURN_TO_BASICS (beginner-level self-care views after a gap of 30+ days); *new* HS08_ORD_SIMPLER_REENTRY (re-entry basket value below the baseline average) |
| Must not show | A discount on the return order; a straight repeat of the old basket |
| Golden output | hs08 status supported; audience hs08_restarters |
| Brand Act in practice | Recommitment / Restart: welcome them back from where they were, with a manageable step, not a lapsed-buyer discount |

### P07 Drifting Away — negative control (2)

A real lapse: nothing brings them back.

| Field | Value |
| --- | --- |
| Personas | at_risk_customer, lapsed_customer |
| Foundation segment | Lapsed · beauty or snacks · rewards lapsed · can_email |
| Timeline | Regular orders in Jan–Feb; nothing after. At most one email-click session in the window with no content depth |
| Must trigger | Nothing for HS08 (gap without return) |
| Golden output | No HS08 status; lifecycle = lapsed |

### P08 Seasonal Pauser — ambiguous HS08 / no signal (2)

A gap and return that seasonality explains just as well, so the model must offer the plain explanation as the alternative.

| Field | Value |
| --- | --- |
| Personas | loyal_premium_buyer, brand_advocate |
| Foundation segment | Active repeat · beauty (sunscreen) · rewards silver · can_email |
| Timeline | Sunscreen Protection SPF50 in January; nothing in Feb–Mar; the same SKU again in May. Returns straight to the product page, no beginner content |
| Must trigger | HS08_ORD_GAP_AND_RETURN only |
| Expected reading | Low-confidence HS08; alternative = seasonal replenishment (summer sun care). Return to basics and a simpler basket are missing |
| Golden output | hs08 status partial; not in the audience |

## HS02 — A familiar ritual no longer fits

The consumer asks "How do I keep what this ritual gives me when the old version no longer fits my day?". Pack format is evidence of the ritual adapting, not the answer.

### P09 Ritual Adapter — positive (4)

A family treat ritual (Friday movie night) keeps its meaning but the big-pack version stops fitting a busier week.

| Field | Value |
| --- | --- |
| Personas | promotion_driven_family_shopper (2, no promotions used in the window), loyal_premium_buyer, brand_advocate |
| Foundation segment | Active repeat · app-first · snacks only · rewards silver · can_email, preferred_channel app |
| Profile (zero-party) | Established family; household family_teens or family_young_children; household_size 4 |
| Baseline (Jan–Mar) | Cookies Indulge Family Pack 600g every 2–3 weeks, ordered Thursday or Friday; occasional occasion-ideas views |
| Window (Apr–Jun) | Family-pack orders fall to at most one. The category stays: first orders of Cookies Indulge Mini Packs 6x30g and Chocolate Indulge Minis 150g on varied weekdays. Web moves from product pages to occasion-ideas content (movie night, quick shared treats) |
| Must trigger | *new* HS02_ORD_FAMILY_PACK_DECLINE (direction of family-pack orders = declining or stopped); *new* HS02_ORD_SMALL_FORMAT_TRIAL (first mini or single SKU in the window); HS01_ORD_CONTINUED_TREATS (category kept); *new* HS02_WEB_OCCASION_SHIFT (occasion-ideas share of content views rising) |
| Must not show | FAMILY20 or other promotion codes on the new formats; leaving the category |
| Golden output | hs02 status supported; audience hs02_ritual_adapters |
| Brand Act in practice | Ritual Refresh: keep the movie-night ritual recognisable in a form that fits the week, not "customers prefer smaller packs" |

### P10 Promo Pack Switcher — negative control (2)

The same pack change, but promotions explain it.

| Field | Value |
| --- | --- |
| Personas | promotion_driven_family_shopper |
| Foundation segment | Active repeat · promotion-driven · snacks only · can_email |
| Baseline (Jan–Mar) | Family packs bought only when FAMILY20 runs |
| Window (Apr–Jun) | Format changes track the promotion calendar: sharing and mini packs bought with FAMILY20. No occasion content |
| Must trigger | HS02_ORD_FAMILY_PACK_DECLINE and HS02_ORD_SMALL_FORMAT_TRIAL, plus *new* HS02_COUNTER_PROMO_DRIVEN (promotion share of window orders ≥ 0.5) |
| Golden output | hs02 status counter; not in the audience |

## HS03 — A new routine is taking hold

The consumer asks "Is this something I actually do, or only something I am interested in?". The brief requires repeated behaviour over time, so a single burst never qualifies.

### P11 Routine Builder — positive (4)

Moves from curiosity to a daily skincare routine, exploring several products before settling on any.

| Field | Value |
| --- | --- |
| Personas | digital_first_new_customer (2), socially_influenced_prospect, health_and_wellness_seeker |
| Foundation segment | New (first order in April) · digital-first · beauty only · no loyalty · can_personalize, can_email |
| Profile (zero-party) | Student or young professional; declared_preference natural_ingredients and preferred_category beauty, both valid_from April 2026 |
| Baseline (Jan–Mar) | Anonymous: one browser (GA client id) reads self-care routine content in Feb–Mar without logging in |
| Window (Apr–Jun) | Logs in during April, which attaches the earlier anonymous history. Self-care routine content in 3+ separate weeks; question searches ("how to start a skincare routine"); small exploratory orders across sub-brands (Serum Hydra01, then Sunscreen Daily SPF30), with no SKU repeated |
| Must trigger | *new* HS03_WEB_REPEATED_LEARNING (self-care views in 3+ distinct weeks); *new* HS03_ORD_EXPLORATORY (2+ sub-brands, no repeated SKU); *new* HS03_WEB_QUESTIONS; *new* HS03_IDENTITY_PROGRESSION (pre-login history attached through the browser) |
| Must not show | A single burst; repeat buying of one SKU (that is settled loyalty) |
| Golden output | hs03 status supported; audience hs03_routine_builders; customer_type known with browser_count ≥ 1 |
| Brand Act in practice | Identity Affirmation: reflect who they are becoming and make the next repeatable step feel attainable, not "top serums this month" |

### P12 One-off Browser — negative control (2)

One burst of interest from a social campaign, then nothing.

| Field | Value |
| --- | --- |
| Personas | socially_influenced_prospect |
| Foundation segment | New · social traffic · beauty · can_personalize only |
| Window (Apr–Jun) | Self-care content in a single week from a social link; one Serum Hydra01 order or none; no return |
| Must trigger | Nothing beyond a single week of self-care views |
| Golden output | No HS03 status |

## Wave 2 — HS09, HS10, HS05

Two customers each, enough to prove the rule paths; scale up when these use cases enter validation.

### P13 Undecided Comparer — HS09 positive (2)

A trade-off keeps them from committing: they compare the indulgent and better-for-you versions repeatedly and buy little.

| Field | Value |
| --- | --- |
| Personas | health_and_wellness_seeker, indulgence_seeker |
| Foundation segment | Active, low conversion · web · snacks · can_personalize |
| Window (Apr–Jun) | Product views alternating Cookies Indulge and Cookies Wellness in the same sessions; 3+ add-to-cart events without a purchase; question searches ("is wholegrain still a treat"); one small order at most |
| Must trigger | *new* HS09_WEB_CART_NO_BUY; *new* HS09_WEB_ALTERNATING_VIEWS; *new* HS09_WEB_QUESTIONS |
| Must not show | Continued treat purchasing (that points to HS01) |
| Brand Act in practice | Sufficiency Assurance: either choice is good enough as it is |

### P14 Life-Stage Shifter — HS10 positive (2)

A life change (a new baby) changes what the familiar categories are for.

| Field | Value |
| --- | --- |
| Personas | digital_first_new_customer, loyal_premium_buyer |
| Foundation segment | Active repeat · app-first · snacks and beauty · can_email, can_sms |
| Profile (zero-party) | life_stage young_professional → new_parent; household couple → family_young_children; household_size 2 → 3; all valid_from May 2026 |
| Baseline (Jan–Mar) | Chocolate Indulge single bars, Serum AgeCare |
| Window (Apr–Jun) | After the profile change: Cookies Wellness family and sharing packs appear, Sunscreen Protection SPF50 replaces the serum; nutrition and portion content rises |
| Must trigger | *new* HS10_PROFILE_LIFE_STAGE_CHANGE; *new* HS10_ORD_BASKET_SHIFT (category and tier mix changes after the profile change) |
| Must not show | Profile change alone. A single record is not enough under the brief's guardrail; the basket shift must follow it |
| Brand Act in practice | Maturity Reframe: the change is growing, not giving something up |

### P15 Fading Favourite — ambiguous HS05 / HS01 (2)

Still attached to a long-standing favourite, but buying it less. Without balance content it reads as HS05; with it, HS01.

| Field | Value |
| --- | --- |
| Personas | indulgence_seeker, brand_advocate |
| Foundation segment | Active, declining · loyal premium (gold) · chocolate-led · can_email |
| Profile (zero-party) | preferred_category chocolate (since 2025) |
| Window (Apr–Jun) | Chocolate orders decline but do not stop; indulgence and gifting content continues; little or no balance content |
| Must trigger | *new* HS05_ORD_FAVOURITE_DECLINING; *new* HS05_WEB_ATTACHMENT_KEPT; not HS01_COUNTER_CATEGORY_EXIT |
| Expected reading | HS05 (UN09 Ambivalence Resolution → AU15 Maturity Reframe) at medium confidence; HS01 as the alternative |

## Controls

These profiles must produce no Hidden Signal. They catch false positives from stability, promotions and missing identity.

### P16 Settled Loyalist — control (4)

| Field | Value |
| --- | --- |
| Personas | loyal_premium_buyer (2), brand_advocate (2) |
| Foundation segment | Active repeat · loyal premium (gold) · snacks, or snacks and beauty · can_email |
| Behaviour | The same SKUs at the same rhythm in baseline and window (e.g. Chocolate Classic Sharing Box monthly, Serum Hydra01 every six weeks); product-page browsing; every indicator stable |
| Must trigger | Nothing; every indicator direction = stable |
| Golden output | Foundation segments only; no audience |

### P17 Promo-Driven Family Shopper — control (4)

| Field | Value |
| --- | --- |
| Personas | promotion_driven_family_shopper (3), at_risk_customer |
| Foundation segment | Active, irregular · promotion-driven · snacks only · rewards bronze · can_email, can_sms |
| Behaviour | Buying spikes in the months FAMILY20 runs and dips between them, in both baseline and window; family and sharing packs; no change in content interest |
| Must trigger | Only counters (HS02_COUNTER_PROMO_DRIVEN) if any pack or frequency rule fires |
| Golden output | Foundation segment promotion-driven; no need-state audience |

### P18 Anonymous Explorer — identity control (~10 browsers)

| Field | Value |
| --- | --- |
| Personas | unknown_or_anonymous_visitor |
| Foundation segment | Anonymous browser · not activatable |
| Behaviour | HS01-like content mixes (indulgence, balance, portion) with no login. Three or four of them log in during the window and become P01 or P11 customers, which attaches their earlier history; the rest stay anonymous |
| Must trigger | Nothing at customer level while anonymous; after login, the attached history counts toward that customer's evidence |
| Golden output | customer_type anonymous; never in an activation audience |

## What the model needs

Most of these profiles fit the current schema. The additions are catalogue rows, two content tags and one seed column; no new source is needed.

| Area | Change | For |
| --- | --- | --- |
| Content topic catalogue | Give sourcing and sustainability the signal theme `values` | P03, P04, P05 |
| Content tagging | Add a content level (beginner, how_to, advanced) to self-care and nutrition pages | P06, P11 |
| Indicator catalogue | New indicators: family_pack_orders, small_format_first_purchase, occasion_view_share, values_theme_views, order_gap_months, reentry_basket_ratio, distinct_sub_brands, repeated_sku_share, cart_adds_without_purchase, alternating_product_views, favourite_category_orders, promotion_order_share | HS02, HS03, HS04, HS05, HS08, HS09 |
| Evidence catalogue | Rules for HS02, HS03, HS04, HS05, HS08, HS09 and HS10 (the *new* codes above), each with a counter rule | All new use cases |
| Profile attributes | Already time-stamped (valid_from); life-stage and household changes need a second row per change | P14 |
| Golden | Generalize the hs01_* columns in customer_360 to one status per use case (or a customer_need_state table); one audience per positive profile | All |
| Seed manifest | Add profile_id (P01–P18) so each seeded customer traces to its profile; seed_role values stay positive / negative_control / ambiguous / none | Data generation |

Open question for the volume decision: keep the 50-customer allocation above, or scale each positive profile toward the brief's 15–25 per scenario.
