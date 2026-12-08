# Segments and seed profiles

Snapshot of the "Segments & profiles" tab of the Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26 (P19 and P20 added after the final regression). The profile cards are the design; "As built" at the end records the generated data and where it differs. See [CDF Synthetic Data Generation](synthetic_data_generation.md) for how each profile is built.

Twenty-three profiles turn the use cases into testable customers: 17 need-state profiles across all 10 Hidden Signals plus 6 controls (P19 and P20 added for stock-outs and consumer care, P21–P23 for HS06 and HS07). The cards below were designed for 50 known customers and about 10 anonymous browsers; the build has 10 users per profile (220 known, 10 anonymous). Each profile states its foundation segment, zero-party profile, behaviour in the baseline and window, the evidence it must and must not trigger, and the golden output expected for it (dates as built are in "As built").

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
| P18 | Anonymous Explorer | identity | Control | — (not attributable until login) | \~10 browsers |
| P19 | Stocked-Out Family Shopper | — | Control (realism gap G01, added 2026-11-25) | — (a stock-out explains what ships) | 10 |
| P20 | Service-Hit Shopper | — | Control (consumer care, added 2026-11-26) | — (delivery failures explain buying less) | 10 |
| P21 | Tradition Keeper | HS07 | Positive (added 2026-11-27) | UN07 Legacy & Continuity → AU08 Legacy Elevation | 10 |
| P22 | Mainstream Adopter | HS06 | Positive (added 2026-11-27) | UN10 Belonging & Norm Validation → AU09 Empathy & Mirroring | 10 |
| P23 | One-time Trier | HS06 | Negative control (added 2026-11-27) | — (a trial, not adoption) | 10 |
|  | **Total** |  |  |  | **Cards: 50 known + \~10 anonymous. Built: 10 per profile, 220 known + 10 anonymous** |

Decided 2026-11-24: every profile is generated with 10 users (P18: 10 anonymous browsers), so 170 known customers in total. The Customers column above is the original 50-customer allocation and is kept only for reference; it still shows each profile's relative weight.

Catalogue used throughout: cookies (Indulge indulgent, Wellness better-for-you with wholegrain / fibre / reduced-sugar claims), chocolate (Indulge indulgent, Classic with responsibly sourced cocoa), beauty (Hydra01 and AgeCare serums, Daily SPF30 and Protection SPF50 sunscreens); pack sizes mini, single, sharing, family; loyalty tiers bronze, silver, gold; channels web, app, customer care.

## HS01 — Indulgence is being renegotiated

The consumer question is “Can enjoyment still belong in the way I want to live?”. These profiles use the evidence codes already in the HS01 catalogue.

### P01 Mindful Treater — positive (5)

Keeps buying treats, but in smaller packs and alongside better-for-you products, while reading balance and portion content.

| Field | Value |
| --- | --- |
| Personas | health\_and\_wellness\_seeker (2), indulgence\_seeker (2), loyal\_premium\_buyer (1) |
| Foundation segment | Active repeat · digital-first (web / app orders) · snacks only · rewards silver or gold · can\_email and can\_personalize |
| Profile (zero-party) | Young professional or established family; couple or family with teens; declared\_preference balanced\_lifestyle + treats, valid\_from May 2026; preferred\_category cookies;chocolate; preferred\_channel email |
| Baseline (Jan–Mar) | About 2 orders a month: Cookies Indulge Sharing 300g, Chocolate Indulge Sharing Bar 200g. 2–3 sessions a month, mostly product pages |
| Window (Apr–Jun) | Still about 2 orders a month with indulgent items. Indulgent units move to Cookies Indulge Mini 6x30g and Chocolate Indulge Minis 150g (small-pack share from 0 to at least 0.5). At least one order pairs an indulgent item with Cookies Wellness. 3+ returning sessions a month mixing indulgence, balance, portion and nutrition content; at least one question-like search (“is a treat every day ok”); visit conversion share at or below 0.5 |
| Must trigger | HS01\_WEB\_THEME\_MIX, HS01\_WEB\_UNSETTLED\_RETURNS, HS01\_WEB\_QUESTIONS, HS01\_ORD\_CONTINUED\_TREATS, HS01\_ORD\_PACK\_MIX, HS01\_ORD\_CO\_PURCHASE, HS01\_PROFILE\_DECLARED\_BALANCE |
| Must not show | Restriction content outweighing balance content; indulgent orders stopping; promotion codes on the pack change |
| Golden output | hs01\_status = supported; member of audience hs01\_balance\_treaters; activatable by email and web |
| Brand Act in practice | Permission Granting: frame the familiar treat as part of balance (portion and occasion ideas) without defining balance for them. Not “lower sugar” |

### P02 Cutting Back — negative control (3)

Looks like HS01 at first (nutrition interest, fewer treats) but is leaving the category in a restriction-led way.

| Field | Value |
| --- | --- |
| Personas | health\_and\_wellness\_seeker, indulgence\_seeker, promotion\_driven\_family\_shopper |
| Foundation segment | Lapsing · snacks only · rewards bronze · can\_email |
| Profile (zero-party) | declared\_preference low\_sugar, valid\_from April 2026 |
| Baseline (Jan–Mar) | Monthly indulgent orders: Cookies Indulge Family 600g, Chocolate Indulge Bar 45g |
| Window (Apr–Jun) | Indulgent orders stop by May; at most Cookies Wellness. Restriction content (low sugar, cutting back) outweighs balance content and is rising. Few sessions |
| Must trigger | HS01\_COUNTER\_CATEGORY\_EXIT, HS01\_COUNTER\_RESTRICTION; may also show HS01\_WEB\_THEME\_MIX through nutrition views |
| Must not show | Balance or portion content, small-pack shift, indulgent orders in the window |
| Golden output | hs01\_status = counter; not in the HS01 audience |
| Brand Act in practice | None for HS01: the model should respect the exit rather than push permission |

### P03 Treat & Values Juggler — ambiguous HS01 / HS04 (2)

The same switch can be read as balance or as values. Tests that the model reports confidence and an alternative.

| Field | Value |
| --- | --- |
| Personas | loyal\_premium\_buyer, brand\_advocate |
| Foundation segment | Active repeat · loyal premium (gold) · snacks only · can\_email |
| Profile (zero-party) | declared\_preference treats + sustainability, valid\_from May 2026 |
| Baseline (Jan–Mar) | Chocolate Indulge Sharing Bar 200g twice a month |
| Window (Apr–Jun) | Indulgent orders continue but part of the chocolate moves to Chocolate Classic 100g (classic tier, responsibly sourced cocoa). Web mixes indulgence and balance content with sourcing and sustainability content |
| Must trigger | HS01\_WEB\_THEME\_MIX, HS01\_ORD\_CONTINUED\_TREATS, plus the HS04 web and claim evidence (see P04) |
| Expected reading | HS01 primary at medium confidence; HS04 named as the credible alternative. Both share UN06 Values Alignment; the Brand Act differs (AU02 vs AU07) |
| Golden output | hs01\_status = partial; hs04 evidence recorded; not in either audience until one reading dominates |

## HS04 — Values are entering everyday choice

The consumer is trying to make routine purchases consistent with what matters to them. Evidence codes for HS04 onward are proposed (marked *new*); they follow the HS01 pattern.

### P04 Values-Led Switcher — positive (4)

Keeps the category and the spend, but moves to products whose claims match a value they have started to act on.

| Field | Value |
| --- | --- |
| Personas | brand\_advocate, loyal\_premium\_buyer, health\_and\_wellness\_seeker, digital\_first\_new\_customer |
| Foundation segment | Active repeat · loyal premium (gold) · chocolate-led snacks · can\_email and can\_personalize |
| Profile (zero-party) | declared\_preference sustainability + natural\_ingredients, valid\_from in the window; preferred\_category chocolate |
| Baseline (Jan–Mar) | Chocolate Indulge Bar 45g and Cookies Indulge Sharing 300g; product-page browsing only |
| Window (Apr–Jun) | 2+ sessions a month with sourcing and sustainability content. Chocolate moves to Chocolate Classic 100g and the Classic Sharing Box 300g (responsibly sourced cocoa), so sourcing-claim units rise. Monthly spend stays level or rises, so the switch is not price-driven |
| Must trigger | *new* HS04\_WEB\_VALUES\_CONTENT (values-theme views in the window ≥ 2); *new* HS04\_ORD\_CLAIM\_SHIFT (direction of sourcing\_claim\_units = rising or new); *new* HS04\_PROFILE\_DECLARED\_VALUES; *new* HS04\_ORD\_SPEND\_HELD (window spend ≥ 90% of baseline) |
| Must not show | Promotion codes on the switched items; leaving the category |
| Golden output | hs04 status supported; audience hs04\_values\_led |
| Brand Act in practice | Values Activation: make the value usable at the moment of choice (where the cocoa comes from, on the product they already buy), not a sustainability campaign |

### P05 Claim-Curious Browser — negative control (2)

Reads about sourcing, often arriving from social, but nothing in the basket changes. One source only, so it must not converge.

| Field | Value |
| --- | --- |
| Personas | socially\_influenced\_prospect, digital\_first\_new\_customer |
| Foundation segment | Active, low frequency · social traffic · snacks only · can\_personalize only |
| Profile (zero-party) | No values preference declared |
| Baseline (Jan–Mar) | Occasional Cookies Indulge Single 60g |
| Window (Apr–Jun) | 2–3 sessions from social with sourcing and sustainability content; orders unchanged, no claim-bearing products |
| Must trigger | *new* HS04\_WEB\_VALUES\_CONTENT only |
| Must not show | Claim shift, declared values |
| Golden output | hs04 status partial (web only); not in the audience |

## HS08 — An aspiration is hard to sustain

The question is whether disengagement means “I want to start again” or “I am done”. These profiles need at least three time points (active, gap, return), so they use monthly data across the full six months.

### P06 Restarter — positive (4)

Built a skincare routine, fell off it, and comes back through the basics with a smaller, simpler purchase.

| Field | Value |
| --- | --- |
| Personas | lapsed\_customer (2), health\_and\_wellness\_seeker, digital\_first\_new\_customer |
| Foundation segment | Re-engaged · beauty only · rewards bronze or none · can\_email |
| Profile (zero-party) | Young professional; declared\_preference natural\_ingredients; preferred\_category beauty |
| Timeline | Jan–Feb: Serum AgeCare 30ml monthly and weekly self-care content. Mar–Apr: no orders and no sessions (gap of 6+ weeks). May–Jun: returns to beginner self-care routine content over several sessions, then buys Sunscreen Daily SPF30 50ml (smaller, simpler than the serum), with no promotion code |
| Must trigger | *new* HS08\_ORD\_GAP\_AND\_RETURN (orders in the baseline, at least one empty month, an order in the window); *new* HS08\_WEB\_RETURN\_TO\_BASICS (beginner-level self-care views after a gap of 30+ days); *new* HS08\_ORD\_SIMPLER\_REENTRY (re-entry basket value below the baseline average) |
| Must not show | A discount on the return order; a straight repeat of the old basket |
| Golden output | hs08 status supported; audience hs08\_restarters |
| Brand Act in practice | Recommitment / Restart: welcome them back from where they were, with a manageable step, not a lapsed-buyer discount |

### P07 Drifting Away — negative control (2)

A real lapse: nothing brings them back.

| Field | Value |
| --- | --- |
| Personas | at\_risk\_customer, lapsed\_customer |
| Foundation segment | Lapsed · beauty or snacks · rewards lapsed · can\_email |
| Timeline | Regular orders in Jan–Feb; nothing after. At most one email-click session in the window with no content depth |
| Must trigger | Nothing for HS08 (gap without return) |
| Golden output | No HS08 status; lifecycle = lapsed |

### P08 Seasonal Pauser — ambiguous HS08 / no signal (2)

A gap and return that seasonality explains just as well, so the model must offer the plain explanation as the alternative.

| Field | Value |
| --- | --- |
| Personas | loyal\_premium\_buyer, brand\_advocate |
| Foundation segment | Active repeat · beauty (sunscreen) · rewards silver · can\_email |
| Timeline | Sunscreen Protection SPF50 in January; nothing in Feb–Mar; the same SKU again in May. Returns straight to the product page, no beginner content |
| Must trigger | HS08\_ORD\_GAP\_AND\_RETURN only |
| Expected reading | Low-confidence HS08; alternative = seasonal replenishment (summer sun care). Return to basics and a simpler basket are missing |
| Golden output | hs08 status partial; not in the audience |

## HS02 — A familiar ritual no longer fits

The consumer asks “How do I keep what this ritual gives me when the old version no longer fits my day?”. Pack format is evidence of the ritual adapting, not the answer.

### P09 Ritual Adapter — positive (4)

A family treat ritual (Friday movie night) keeps its meaning but the big-pack version stops fitting a busier week.

| Field | Value |
| --- | --- |
| Personas | promotion\_driven\_family\_shopper (2, no promotions used in the window), loyal\_premium\_buyer, brand\_advocate |
| Foundation segment | Active repeat · app-first · snacks only · rewards silver · can\_email, preferred\_channel app |
| Profile (zero-party) | Established family; household family\_teens or family\_young\_children; household\_size 4 |
| Baseline (Jan–Mar) | Cookies Indulge Family Pack 600g every 2–3 weeks, ordered Thursday or Friday; occasional occasion-ideas views |
| Window (Apr–Jun) | Family-pack orders fall to at most one. The category stays: first orders of Cookies Indulge Mini Packs 6x30g and Chocolate Indulge Minis 150g on varied weekdays. Web moves from product pages to occasion-ideas content (movie night, quick shared treats) |
| Must trigger | *new* HS02\_ORD\_FAMILY\_PACK\_DECLINE (direction of family-pack orders = declining or stopped); *new* HS02\_ORD\_SMALL\_FORMAT\_TRIAL (first mini or single SKU in the window); HS01\_ORD\_CONTINUED\_TREATS (category kept); *new* HS02\_WEB\_OCCASION\_SHIFT (occasion-ideas share of content views rising) |
| Must not show | FAMILY20 or other promotion codes on the new formats; leaving the category |
| Golden output | hs02 status supported; audience hs02\_ritual\_adapters |
| Brand Act in practice | Ritual Refresh: keep the movie-night ritual recognisable in a form that fits the week, not “customers prefer smaller packs” |

### P10 Promo Pack Switcher — negative control (2)

The same pack change, but promotions explain it.

| Field | Value |
| --- | --- |
| Personas | promotion\_driven\_family\_shopper |
| Foundation segment | Active repeat · promotion-driven · snacks only · can\_email |
| Baseline (Jan–Mar) | Family packs bought only when FAMILY20 runs |
| Window (Apr–Jun) | Format changes track the promotion calendar: sharing and mini packs bought with FAMILY20. No occasion content |
| Must trigger | HS02\_ORD\_FAMILY\_PACK\_DECLINE and HS02\_ORD\_SMALL\_FORMAT\_TRIAL, plus *new* HS02\_COUNTER\_PROMO\_DRIVEN (promotion share of window orders ≥ 0.5) |
| Golden output | hs02 status counter; not in the audience |

## HS03 — A new routine is taking hold

The consumer asks “Is this something I actually do, or only something I am interested in?”. The brief requires repeated behaviour over time, so a single burst never qualifies.

### P11 Routine Builder — positive (4)

Moves from curiosity to a daily skincare routine, exploring several products before settling on any.

| Field | Value |
| --- | --- |
| Personas | digital\_first\_new\_customer (2), socially\_influenced\_prospect, health\_and\_wellness\_seeker |
| Foundation segment | New (first order in April) · digital-first · beauty only · no loyalty · can\_personalize, can\_email |
| Profile (zero-party) | Student or young professional; declared\_preference natural\_ingredients and preferred\_category beauty, both valid\_from April 2026 |
| Baseline (Jan–Mar) | Anonymous: one browser (GA client id) reads self-care routine content in Feb–Mar without logging in |
| Window (Apr–Jun) | Logs in during April, which attaches the earlier anonymous history. Self-care routine content in 3+ separate weeks; question searches (“how to start a skincare routine”); small exploratory orders across sub-brands (Serum Hydra01, then Sunscreen Daily SPF30), with no SKU repeated |
| Must trigger | *new* HS03\_WEB\_REPEATED\_LEARNING (self-care views in 3+ distinct weeks); *new* HS03\_ORD\_EXPLORATORY (2+ sub-brands, no repeated SKU); *new* HS03\_WEB\_QUESTIONS; *new* HS03\_IDENTITY\_PROGRESSION (pre-login history attached through the browser) |
| Must not show | A single burst; repeat buying of one SKU (that is settled loyalty) |
| Golden output | hs03 status supported; audience hs03\_routine\_builders; customer\_type known with browser\_count ≥ 1 |
| Brand Act in practice | Identity Affirmation: reflect who they are becoming and make the next repeatable step feel attainable, not “top serums this month” |

### P12 One-off Browser — negative control (2)

One burst of interest from a social campaign, then nothing.

| Field | Value |
| --- | --- |
| Personas | socially\_influenced\_prospect |
| Foundation segment | New · social traffic · beauty · can\_personalize only |
| Window (Apr–Jun) | Self-care content in a single week from a social link; one Serum Hydra01 order or none; no return |
| Must trigger | Nothing beyond a single week of self-care views |
| Golden output | No HS03 status |

## Wave 2 — HS09, HS10, HS05

Two customers each, enough to prove the rule paths; scale up when these use cases enter validation.

### P13 Undecided Comparer — HS09 positive (2)

A trade-off keeps them from committing: they compare the indulgent and better-for-you versions repeatedly and buy little.

| Field | Value |
| --- | --- |
| Personas | health\_and\_wellness\_seeker, indulgence\_seeker |
| Foundation segment | Active, low conversion · web · snacks · can\_personalize |
| Window (Apr–Jun) | Product views alternating Cookies Indulge and Cookies Wellness in the same sessions; 3+ add-to-cart events without a purchase; question searches (“is wholegrain still a treat”); one small order at most |
| Must trigger | *new* HS09\_WEB\_CART\_NO\_BUY; *new* HS09\_WEB\_ALTERNATING\_VIEWS; *new* HS09\_WEB\_QUESTIONS |
| Must not show | Continued treat purchasing (that points to HS01) |
| Brand Act in practice | Sufficiency Assurance: either choice is good enough as it is |

### P14 Life-Stage Shifter — HS10 positive (2)

A life change (a new baby) changes what the familiar categories are for.

| Field | Value |
| --- | --- |
| Personas | digital\_first\_new\_customer, loyal\_premium\_buyer |
| Foundation segment | Active repeat · app-first · snacks and beauty · can\_email, can\_sms |
| Profile (zero-party) | life\_stage young\_professional → new\_parent; household couple → family\_young\_children; household\_size 2 → 3; all valid\_from May 2026 |
| Baseline (Jan–Mar) | Chocolate Indulge single bars, Serum AgeCare |
| Window (Apr–Jun) | After the profile change: Cookies Wellness family and sharing packs appear, Sunscreen Protection SPF50 replaces the serum; nutrition and portion content rises |
| Must trigger | *new* HS10\_PROFILE\_LIFE\_STAGE\_CHANGE; *new* HS10\_ORD\_BASKET\_SHIFT (category and tier mix changes after the profile change) |
| Must not show | Profile change alone. A single record is not enough under the brief's guardrail; the basket shift must follow it |
| Brand Act in practice | Maturity Reframe: the change is growing, not giving something up |

### P15 Fading Favourite — ambiguous HS05 / HS01 (2)

Still attached to a long-standing favourite, but buying it less. Without balance content it reads as HS05; with it, HS01.

| Field | Value |
| --- | --- |
| Personas | indulgence\_seeker, brand\_advocate |
| Foundation segment | Active, declining · loyal premium (gold) · chocolate-led · can\_email |
| Profile (zero-party) | preferred\_category chocolate (since 2025) |
| Window (Apr–Jun) | Chocolate orders decline but do not stop; indulgence and gifting content continues; little or no balance content |
| Must trigger | *new* HS05\_ORD\_FAVOURITE\_DECLINING; *new* HS05\_WEB\_ATTACHMENT\_KEPT; not HS01\_COUNTER\_CATEGORY\_EXIT |
| Expected reading | HS05 (UN09 Ambivalence Resolution → AU15 Maturity Reframe) at medium confidence; HS01 as the alternative |

## Controls

These profiles must produce no Hidden Signal. They catch false positives from stability, promotions and missing identity.

### P16 Settled Loyalist — control (4)

| Field | Value |
| --- | --- |
| Personas | loyal\_premium\_buyer (2), brand\_advocate (2) |
| Foundation segment | Active repeat · loyal premium (gold) · snacks, or snacks and beauty · can\_email |
| Behaviour | The same SKUs at the same rhythm in baseline and window (e.g. Chocolate Classic Sharing Box monthly, Serum Hydra01 every six weeks); product-page browsing; every indicator stable |
| Must trigger | Nothing; every indicator direction = stable |
| Golden output | Foundation segments only; no audience |

### P17 Promo-Driven Family Shopper — control (4)

| Field | Value |
| --- | --- |
| Personas | promotion\_driven\_family\_shopper (3), at\_risk\_customer |
| Foundation segment | Active, irregular · promotion-driven · snacks only · rewards bronze · can\_email, can\_sms |
| Behaviour | Buying spikes in the months FAMILY20 runs and dips between them, in both baseline and window; family and sharing packs; no change in content interest |
| Must trigger | Only counters (HS02\_COUNTER\_PROMO\_DRIVEN) if any pack or frequency rule fires |
| Golden output | Foundation segment promotion-driven; no need-state audience |

### P18 Anonymous Explorer — identity control (\~10 browsers)

| Field | Value |
| --- | --- |
| Personas | unknown\_or\_anonymous\_visitor |
| Foundation segment | Anonymous browser · not activatable |
| Behaviour | HS01-like content mixes (indulgence, balance, portion) with no login. Three or four of them log in during the window and become P01 or P11 customers, which attaches their earlier history; the rest stay anonymous |
| Must trigger | Nothing at customer level while anonymous; after login, the attached history counts toward that customer's evidence |
| Golden output | customer\_type anonymous; never in an activation audience |

## Realism controls (added after the final regression)

Two controls added when the data gained stock-outs (realism gap G01) and consumer care (Pega). Each looks like a positive on one source and is explained by another, so the model must not flag it.

### P19 Stocked-Out Family Shopper — control (10)

| Field | Value |
| --- | --- |
| Personas | loyal_family_shopper (7), brand_advocate (3) |
| Foundation segment | Active, steady · family households · cookies family pack · rewards silver / gold · can_email |
| Behaviour | The family cookie pack on every order, three orders a month in baseline and window. In the window the pack is out of stock for six weeks (2026-08-10 to 2026-09-20): the warehouse ships two sharing packs instead, or refunds the line. What ships changes; what the customer ordered does not |
| Must trigger | Nothing. Must not: HS02_ORD_FAMILY_PACK_DECLINE, HS05_ORD_FAVOURITE_DECLINING, HS05_COUNTER_CATEGORY_EXIT, HS01 pack mix, co-purchase, theme mix or declared balance |
| Golden output | No use case supported; confidence none or low |

### P20 Service-Hit Shopper — control (10)

| Field | Value |
| --- | --- |
| Personas | indulgence_seeker (5), brand_advocate (5) |
| Foundation segment | Active · chocolate favourite · rewards gold · can_email |
| Behaviour | Looks like P15 on orders and web: chocolate three times a month in the baseline, half as often in the window, while treat and gifting content continues with a little balance. But in the window two or three orders arrive damaged or with an item missing; each is reported to consumer care and refunded. No complaint about the product itself |
| Must trigger | HS05_COUNTER_SERVICE_FAILURE (counter). Must not: HS05_CARE_FAVOURITE_QUALITY |
| Golden output | HS05 not supported (counter); never in hs05_fading_favourites; primary use case not HS05 |

## HS06 and HS07 (added 2026-11-27)

Every use case now has a positive profile: 23 profiles, 230 customers (220 known, 10 anonymous).

### P21 Tradition Keeper — HS07 positive (10)

| Field | Value |
| --- | --- |
| Personas | loyal_premium_buyer (4), brand_advocate (3), promotion_driven_family_shopper (3) |
| Foundation segment | Active · families · rewards gold / silver · can_email |
| Behaviour | Baseline: the classic chocolate sharing box for family gatherings, twice a month, treat content only. Window: the occasion is kept but changes: cookies to bake and share (2–3 packs an order) with a chocolate sharing bar in every order; the classic box all but stops; recipe and gift-idea content, new. No promotion |
| Must trigger | HS07_WEB_TRADITION_CONTENT, HS07_ORD_TRADITION_FORMAT, HS07_ORD_OCCASION_KEPT. Must not: HS07_COUNTER_CATEGORY_EXIT, HS02_COUNTER_PROMO_DRIVEN |
| Golden output | HS07 supported, in hs07_tradition_keepers, primary use case HS07 (high); HS01, HS02, HS04, HS05, HS06 not supported |

### P22 Mainstream Adopter — HS06 positive (10)

| Field | Value |
| --- | --- |
| Personas | socially_influenced_prospect (4), health_and_wellness_seeker (3), brand_advocate (3) |
| Foundation segment | Active · couples and singles · rewards silver · mobile app |
| Behaviour | Baseline: the usual indulgent cookies and chocolate, no content about healthier snacking. Window: arrives from brand and influencer posts on healthier snacking (Sprinklr), reads nutrition content, and buys the Wellness cookies again and again in their own orders, while the treats stay (never paired with them, which would read as HS01) |
| Must trigger | HS06_ORD_NICHE_ADOPTED, HS06_ORD_TREATS_KEPT (and the web link HS06_WEB_NICHE_FROM_SOCIAL). Must not: HS06_COUNTER_RESTRICTION |
| Golden output | HS06 supported, in hs06_niche_adopters, primary use case HS06 (high); HS01, HS02, HS04, HS09 not supported |

### P23 One-time Trier — HS06 negative control (10)

| Field | Value |
| --- | --- |
| Personas | socially_influenced_prospect (5), brand_advocate (3), indulgence_seeker (2) |
| Foundation segment | As P22 |
| Behaviour | Sees the same posts and tries the Wellness cookies once in the window, then goes back to the usual treats |
| Must trigger | HS06_ORD_TREATS_KEPT. Must not: HS06_ORD_NICHE_ADOPTED |
| Golden output | HS06 not supported (5 read partial from the web link alone); never in hs06_niche_adopters |

## Consumer care by profile

Pega cases follow each customer's behaviour and segment. Care evidence is supporting only (plus one counter), so no use case depends on care alone.

| Profile | Care pattern | Evidence |
| --- | --- | --- |
| P04 Values-Led Switcher | A sourcing, certification or recyclability question in the window | HS04_CARE_SOURCING_QUESTIONS (supporting) |
| P09 Ritual Adapter | "The family pack is too big for us now", in the window | HS02_CARE_LARGE_PACK_FIT (supporting) |
| P13 Undecided Comparer | One or two comparison questions and an ingredients question in the window | HS09_CARE_COMPARISON_QUESTIONS (supporting) |
| P14 Life-Stage Shifter | "Is it suitable for a young child?", in the window | HS10_CARE_SUITABILITY_QUESTIONS (supporting) |
| P15 Fading Favourite | A taste complaint about the favourite in the last baseline month, before buying fades | HS05_CARE_FAVOURITE_QUALITY (supporting) |
| P16 Settled Loyalist | A compliment about the favourite in the baseline, sometimes again in the window | None: compliments only feed customer_360 |
| P20 Service-Hit Shopper | Two or three delivery failures in the window, each refunded | HS05_COUNTER_SERVICE_FAILURE (counter) |
| Everyone | A case for every customer-care refund or return; a small chance of a product question (0.8% a month) or a compliment (0.4% a month) | Only through the rules above |

Supporting care evidence can be missed when a consumer gives care an email and phone the CRM does not know (as for one P14 customer). Specs allow this for up to 20% of a profile's users (identity_tolerance), and a test checks each miss against an unresolved case. Details are in [Pega consumer care](../sources/pega_consumer_care.md).

## What the model needs

Most of these profiles fit the current schema. The additions are catalogue rows, two content tags and one seed column; no new source is needed.

| Area | Change | For |
| --- | --- | --- |
| Content topic catalogue | Give sourcing and sustainability the signal theme `values` | P03, P04, P05 |
| Content tagging | Add a content level (beginner, how\_to, advanced) to self-care and nutrition pages | P06, P11 |
| Indicator catalogue | New indicators: family\_pack\_orders, small\_format\_first\_purchase, occasion\_view\_share, values\_theme\_views, order\_gap\_months, reentry\_basket\_ratio, distinct\_sub\_brands, repeated\_sku\_share, cart\_adds\_without\_purchase, alternating\_product\_views, favourite\_category\_orders, promotion\_order\_share | HS02, HS03, HS04, HS05, HS08, HS09 |
| Evidence catalogue | Rules for HS02, HS03, HS04, HS05, HS08, HS09 and HS10 (the *new* codes above), each with a counter rule | All new use cases |
| Profile attributes | Already time-stamped (valid\_from); life-stage and household changes need a second row per change | P14 |
| Golden | Generalize the hs01\_\* columns in customer\_360 to one status per use case (or a customer\_need\_state table); one audience per positive profile | All |
| Seed manifest | Add profile\_id (P01–P18) so each seeded customer traces to its profile; seed\_role values stay positive / negative\_control / ambiguous / none | Data generation |

Volume (decided 2026-11-24): 10 users per profile, wave 2 included, so 170 known customers plus 10 anonymous browsers. The per-profile counts in the headings above are the original allocation.

## As built (final regression, 2026-11-24)

All 23 profiles are generated from specs and verified raw → harmonized → curated → golden (P19 added 2026-11-25, P20 2026-11-26, P21–P23 2026-11-27). Each positive profile fills exactly its own audience (10 audiences × 10 customers, one per Hidden Signal); controls and negative controls are in none. Real customers of each profile, with their behaviour and evidence, are in the Use-case scenarios tab ([use_case_scenarios_summary.md](../use_cases/use_case_scenarios_summary.md)).

| Profile | Reading in golden |
| --- | --- |
| P01, P04, P09, P13, P21, P22 | Their use case supported, high confidence |
| P06, P14 | Supported; high, or medium where content also supports an alternative (HS03 for P06, HS01 for P14) |
| P11 | HS03 supported, medium confidence (beginner routine content also reads as HS08) |
| P15 | HS05 supported, medium confidence, HS01 the alternative (as designed) |
| P03 | HS01 and HS04 both supported: ambiguous, low confidence, no audience |
| P02, P10, P20 | Counter-evidence: HS01 counter (P02), HS02 counter (P10), HS05 counter from service failures (P20) |
| P05, P08, P23 | Partial only, low confidence (P23: half read partial from the social web visit alone) |
| P07, P12, P16, P17, P19 | None or low; never supported |
| P18 | Anonymous customers; never supported, never activatable |

Where the build differs from the profile cards above:

- Every profile has 10 users (cards show the original 2–5).
- Dates follow the extract (data through 2026-11-23): baseline May–Jul 2026, window Aug–Oct 2026, current Nov 2026, not Jan–Jun.
- P06 returns with Serum Hydra01 rather than sunscreen (an October sunscreen purchase would break the summer-seasonality realism check).
- P07: golden has no lifecycle column yet; the test checks no HS08 reading and an order stop, and the Contact's loyalty status is lapsed.
- P09 orders Thursday or Friday in the baseline; HS02 uses occasion-ideas views rising (count), not the share.
- P11 registers in August after anonymous reading in June–July; P12 reads in a single September visit.
- P13 has no HS09 order evidence of its own beyond hesitation (orders falling while the cart fills).
- P14 records the life-stage change on the Contact (snapshot shows the new values, dated by Life\_Stage\_Updated\_Date\_\_c).
- P18 browsers never log in; customers who log in after anonymous browsing are covered by P11.
- P19's stock-out substitutions keep the ordered product (Substituted_For__c), so pack and favourite rules read what was ordered.
- Consumer care: each positive with a care pattern gains one supporting item; P20 is counter for HS05. One P14 customer's suitability question cannot be tied to them (another email, no phone); HS10 stays supported.
- Activation: an audience member with an open care complaint stays in the audience but is not activatable (suppression_reason open_care_complaint): one HS02 member today.
