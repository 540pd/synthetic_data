# HS10 — how a customer is mapped to "A life transition changes category expectations"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS09. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 10 slide):** where is a change in responsibilities or self-perception changing the role of a familiar category? Need UN03 Timing & Readiness; brand act AU15 Maturity Reframe. The brief has no detailed §4 scenario for HS10.
- **CQ 10 answer rule:** "Given a **Category : Lifestyle : Affinity** triple, changes in engagement across **Channel** or **Campaign** (times of day, week, season, with different promotions and offers)."
- **CQ 10 ontology (slide 10):** engagement is about a date and seasonal timing, quantified by affinity, and determines lifestyle and campaign responses; campaigns (with promotions and offers) are about a category, qualified by lifestyle, and deployed on channels.
- **Reading:** a life transition (a baby, the children leaving home, retiring) changes the customer's responsibilities. The familiar category stays — the affinity holds — but *when* and *how* they engage with it changes: different days and hours, a different channel, a different response to campaigns and offers. Its role in their life changes; it is not dropped.

## 2. How HS10 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P14 Life-Stage Shifter (profile, orders, web, care) |
| Weak | ~230 | almost everyone: the basket-mix rule fires for 185 |

| Rule | Fires for | Discriminates? |
|---|---|---|
| PROFILE_LIFE_STAGE_CHANGE (core) | 10: P14 | Yes |
| ORD_BASKET_SHIFT (core: basket mix moved ≥ 0.5) | 185 | No |
| WEB_CONTENT_SHIFT (core: content mix moved ≥ 0.5) | 35 | Partly |
| CARE_SUITABILITY_QUESTIONS | 19 | Partly (P38's allergy too) |
| COUNTER_CATEGORY_EXIT | 14 | Yes |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | No definition card | Only P14's exact story qualifies; everyone else is weak noise |
| G2 | CQ 10's core — engagement changing across **channel and time** (day, hour) — is not read at all | The answer rule has no signal |
| G3 | "The familiar category stays" (affinity) is not read; basket shift fires for anyone | No line between a role change and a drift or exit |
| G4 | A transition is a life-stage change only; a household change without a new life stage is not read | Fewer routes to the evidence |
| G5 | One positive profile | 10 strong |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 A change in responsibilities | consumer / lifestyle | Life stage changed in the window (existing), **or** household details updated in the window (HS07's form), **or** a suitability question to care (existing: is it right for a young child, for us now) |
| M2 The familiar category stays | category affinity | Orders in the baseline favourite category: baseline ≥ 2 and window ≥ 50% of the baseline |
| M3 Engagement moves across time or channel | channel / date / seasonal timing | Window orders ≥ 2 and **one of**: share of orders placed late (local 21:00–05:59) moves ≥ 0.3; share of weekend orders moves ≥ 0.3; share of app orders moves ≥ 0.3 |

**Candidate (HS10-specific):** M1 **and** M3 (the transition and the change in how the category is engaged with).

**Strengtheners:** basket mix shift (existing); content mix shift (existing); campaign response changes (visits from the brand's own campaigns new or stopped).

**Disqualifiers:** category exit (existing); the timing change is promotion-led (≥ 50% of window orders on promotion).

**Separators:** HS07 (a ritual adapts to a new circumstance, claims change, the occasion is the focus); HS02 (pack format change with the brand kept, no transition); HS08 (lapse and restart).

**Context only:** none new.

## 5. Decisions needed

1. **M3 = order timing and channel**: three new signals on `customer_purchase_monthly` — `late_orders` (local 21:00–05:59, from `login.time_zone`), `weekend_orders`, and app orders (existing column) — with share indicators. Recommended: CQ 10's "channel … times of day, week".
2. **M2 = the favourite category kept** (orders in the baseline favourite category ≥ 50%). Recommended: CQ 10's affinity, and it separates HS10 from exit.
3. **Candidate = M1 + M3**; basket and content shift become strengtheners (they fire for most customers). Recommended.
4. **Profiles to reach ~20 strong** (one generator option: `order_hours`, the local hours a phase's orders are placed in):
   - **P14 Life-Stage Shifter**: after the baby, orders move to the app late at night (night feeds); otherwise unchanged.
   - **P44 Empty Nest** (5): the youngest child leaves home; chocolate stays, but the weekend family shop on the app gives way to weekday-evening web orders for two; household updated; asks care whether the 2-pack keeps as long.
   - **P45 Newly Retired** (5): retires; cookies stay, but weekend and late orders give way to weekday-morning web orders; the brand newsletter is opened for the first time (coffee-break and treat ideas); asks care whether there are smaller packs for two.
5. **Promotion-led timing as a disqualifier**, so deal-chasing (P10, P17) is not read as a transition. Recommended.

**Expected result:** P14 10, P44 5, P45 5, about 20 strong. P38 (HS07: allergy, ritual kept) by the separator; P10 / P17 excluded (promotion); P07 / P13 excluded (exit); everyone else weak.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_purchase_monthly.late_orders` (placed 21:00–05:59 in the customer's own time zone, from `login.time_zone`), `weekend_orders`. Indicators `late_order_share`, `weekend_order_share`, `app_order_share` |
| Rules | M1 `HS10_PROFILE_LIFE_STAGE_CHANGE` (existing), new `HS10_PROFILE_HOUSEHOLD_UPDATED`, `HS10_CARE_SUITABILITY_QUESTIONS` (existing). M2 new `HS10_ORD_CATEGORY_KEPT` (favourite-category orders ≥ 50% of a baseline of ≥ 2). M3 new `HS10_ORD_HOUR_SHIFT`, `HS10_ORD_WEEKDAY_SHIFT`, `HS10_ORD_CHANNEL_SHIFT` (share moves ≥ 0.3, window orders ≥ 2). Strengtheners `HS10_ORD_BASKET_SHIFT`, `HS10_WEB_CONTENT_SHIFT` (both were core), new `HS10_WEB_CAMPAIGN_RESPONSE_SHIFT`, `HS10_CARE_FIT_QUESTIONS`. Disqualifiers category exit, new `HS10_COUNTER_PROMO_LED` |
| Candidate / separators | Candidate = M1 + M3. Neighbours HS07, HS02, HS08. **HS10 added as a neighbour of HS01 and HS07** |
| Generator | Phase option `order_hours` (the local hours orders are placed in); constraint metrics `late_orders`, `weekend_orders`, `app_orders` |
| Profiles | P14 Life-Stage Shifter: after the baby, orders in the app late at night, and chocolate stays as a Roast Almond 2-pack shared at home. P44 Empty Nest (5: weekend family shop in the app with two Cadbury 6-packs → a 2-pack on the website on weekday evenings; life stage → empty nester; asks care about value for two). P45 Newly Retired (5: weekend / late app orders of Oreo family packs → weekday-morning web orders of a regular pack; newsletter opened; asks care about smaller packs) |

**Two changes from §4, made while implementing**

1. **P14 keeps chocolate in the window.** Its window basket had been better-for-you cookies only: under M2 that read as leaving chocolate, not a change of role. Chocolate now stays as a Roast Almond 2-pack (classic tier, so not an indulgent + better-for-you co-purchase for HS01).
2. **HS10 as a separator for HS01 and HS07**, and two profile details: P44's care question is about value (a comparison question read as HS01's balance question), and P45 reads coffee-break and treat ideas rather than recipes (recipes are HS07's occasion content).

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **20** | P14 10, P44 5, P45 5 (profile, orders, care, web) |
| Member, good | 2 | P21 (an allergen question to care and a timing change: HS07 is the primary reading) |
| Candidate | 0 | — |
| Excluded | 34 | P07 10, P13 3, P02 1 (exit), P10 10, P17 10 (promotion-led) |

Was 10 strong, ~230 weak. The basket-shift rule (now a strengthener) still fires for 194; it no longer makes anyone a candidate.

**Side effects:** HS02 +3 good (P45: the family pack gives way to a regular pack with the brand kept; an alternative reading, HS10 primary). HS01 −1 good (a P14 customer, whose chocolate is now a classic 2-pack). HS05 +3 good (P40 restarters again: population seasonal baseline). Pandas ranker: 100% agreement (3,380 rows). Tests: 1,133 pass.

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS10 had customers at levels 1, 2, 4, 5, 7, 8 and X. Two
profiles (10 customers) fill levels 3 and 6.

| Profile | Story | Must-haves | HS10 level |
|---|---|---|---|
| P71 Quiet Empty Nester | the youngest leaves home (life stage and household updated); the weekend family shop in the app becomes late weekday-evening orders, still in the app, still Cadbury; nothing to care, no website visits | M1 M2 M3, profile and orders only | **3** (64.5–65.6) |
| P72 New Grandparent | asks care whether the snacks suit a toddler; weekday chocolate orders become weekend Oreo orders for the grandchild's visits; no life stage recorded | M1 (care) M3, no M2 | **6** (49.5–50.4) |

**Result:** level 1: 18 · 2: 2 · 3: 5 · 4: 2 · 5: 5 · 6: 5 · 7: 136 · 8: 141 · 9: 0 · X: 34.

**Level 9 cannot be reached for HS10.** Every HS10 must-have comes from a high-quality source — the declared profile,
care or orders, never the web — so one group alone scores about 36–42 (level 8): one signal of nine (4.4), one
source (7.5) and quality 0.8–1.0 (24–30).

**Profile details:** P71 and P72 order only in the app: an occasional web order took its traffic source from the
phase default (sometimes the newsletter), which read as a change in campaign response (a web strengthener) and lifted
some to level 2 or 5. P72's order hours are held, so only the day moves.

**Side effects:** P72 reads as an HS01 candidate (level 6); P71 / P72 as HS09 exclusions (treat buying continues)
and P72 as HS05 category exit (the chocolate stops). Population effects: HS01 P16 2 customers 8 → 6, P39 1 → 7.
Pandas ranker: 100% agreement (4,740 rows).
