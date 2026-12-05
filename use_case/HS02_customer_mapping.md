# HS02 — how a customer is mapped to "A familiar ritual no longer fits"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Data: main layers (`data/curated`). Same method as HS01 (`use_case/HS01_customer_mapping.md`): a definition card of
must-haves, disqualifiers and context, in `hs_evidence_catalog.csv` + `use_case_definition.json`.
Target agreed for every use case: about **20 strong customers** (10–30 is fine), from realistic profiles.

## 1. What the brief asks for

- **Question:** where are established routines weakening even though the meaning consumers associate with them remains valuable?
- **Consumer question:** "How do I keep what this ritual gives me when the old version no longer fits my day?" Need UN08 Renewal & Reignition; brand act AU13 Ritual Refresh.
- **CQ 2 answer rule:** engagement with **lifestyle, benefit and brand** stays the same or grows, while **purchase of the established SKU** falls.
- **Evidence by source:**
  - Orders: lower frequency in the traditional format, but continued category purchasing or trial of adjacent formats.
  - Web: engagement migrates from core product pages to usage ideas, alternate occasions or simplified routines.
  - Pega: service language about a changed use context, not simple dissatisfaction.
  - Trends and Sprinklr (context): faster, smaller, portable or alternate-occasion interest; nostalgia alongside "no time".
- **Keep out:** "customers prefer a smaller package" must not be the answer; pack preference is evidence of a ritual adapting.

## 2. How HS02 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P09 Ritual Adapter only |
| Good | 1 | P26 (HS01 family rebalancer, boundary) |
| Possible | 29 | P02 8, P01 8 and others: noise |

| Rule | Fires for | Discriminates? |
|---|---|---|
| ORD_FAMILY_PACK_DECLINE (core) | 51: P09, P10, P01 8, P02 8, … | No: also HS01 (smaller packs) and P02 (stops buying treats) |
| ORD_SMALL_FORMAT_TRIAL | 106, 15+ profiles | No |
| ORD_CATEGORY_KEPT | 100 | No on its own (the "ritual continues" half) |
| WEB_OCCASION_SHIFT (core) | 13: P09 10, P26 3 | Yes |
| CARE_LARGE_PACK_FIT | 12: P09 10, P25 2 | Yes |
| COUNTER_PROMO_DRIVEN | 13: P10, P17 | Yes |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | The decline is not tied to the ritual continuing: a family-pack decline counts even when the customer stops buying treats (P02) | Noise candidates |
| G2 | No **brand** signal: CQ 2 says brand engagement holds. The real catalogue now has brands (Oreo, belVita, Cadbury, CLIF), so "the same brand, bought in another format" can be measured at SKU level | The "meaning remains" half is missing |
| G3 | **Lifestyle** is not defined (CQ 2 open item) | "Stable lifestyle engagement" can't be computed |
| G4 | No separator from HS01: smaller packs with balance evidence is HS01, not HS02 | P01 reads as an HS02 candidate |
| G5 | No category-exit disqualifier | P02 reads as an HS02 candidate |
| G6 | Only one positive profile (P09, one ritual: Oreo family movie night) | 10 strong; brief wants 15–25 positives across varied rituals |
| G7 | No market context for HS02: Trends and Sprinklr have no portable / on-the-go / nostalgia theme | Context column would be empty |

## 4. Proposed definition card

A customer is an **HS02 member** when all three must-haves hold and no disqualifier does.

**Must-haves (personal evidence only)**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Established format declines | purchase → SKU | Family-pack (established format) orders: baseline ≥ 2, window ≤ 50% of baseline |
| M2 Ritual brand kept | brand | The brand of the baseline family pack is still bought in another format: its window units ≥ 50% of baseline |
| M3 Meaning still valued | lifestyle | Occasion engagement holds or grows: occasion-ideas content ≥ 2 views in the window and not declining, **or** a care case about a changed use context (pack too large, not resealable) |

**Strengtheners:** first mini or single packs (adjacent-format trial); category kept; social visits from ritual posts.

**Disqualifiers**

| Code | Rule | Points to |
|---|---|---|
| X1 Category exit | treat orders stopped, or window treat units < 50% of baseline | P02 |
| X2 Promotion-driven | ≥ 50% of window orders on promotion, with the format change | P10 decoy, P17 |
| X3 Stock-out | the ordered format did not change (only shipped substitutes) | P19 control (already handled: signals read the ordered product) |

**Separators**

| Neighbour | HS02 wins when | The other wins when |
|---|---|---|
| HS01 indulgence renegotiated | no balance evidence; the brand is kept in a new format | balance content / co-purchase drives the smaller packs (P01, P26 stays ambiguous) |
| HS10 life transition | no recorded life event | a life event in the window explains the change (P14) |
| HS05 favourite reconsidered | the brand is kept | the favourite itself is bought less |

**Context only:** Trends interest in portable / on-the-go / alternate-occasion snacking, and Sprinklr ritual-nostalgia or "no time" talk, in the customer's market and category.

**Outputs:** as HS01: `qualifies`, `strength` (size of the format decline and brand-kept share), `confidence` (personal sources), must-haves met / missing, context.

## 5. Decisions needed

1. **Lifestyle = occasion.** Occasion content views (`occasion_ideas`) and the occasion on web events (`coffee_break`, `after_dinner`, `sharing`, `tv_evening`), plus care use-context cases. Recommended: it is what the data has and what the ritual is. (Alternatives: life stage / household, which overlaps HS10.)
2. **Brand-kept signal (G2):** add an indicator for the baseline family-pack brand still bought in another format. Recommended: it is CQ 2's purchase → SKU → brand path, and it separates HS02 from category exit.
3. **New realistic positive profiles to reach ~20 strong (G6):**
   - **P28 Breakfast on the Go** (6): the weekend family breakfast with belVita 12-packs gives way to belVita singles on weekday commutes; reads coffee-break and morning ideas. Shows HS02 is not about indulgence.
   - **P29 Smaller Gatherings Host** (5): the Oreo Party pack for hosting gives way to regular Oreo sharing packs for smaller get-togethers; reads sharing and occasion ideas; some complain the party pack is not resealable.
   - Not every user strong: some lack the care or web source (good, not strong), as in real data.
4. **Market context (G7):** add a portable / on-the-go theme to Trends keywords and a ritual-nostalgia theme to Sprinklr in the main layers (curated_modified untouched). Recommended, context only.
5. **Thresholds:** 50% for M1, M2 and X1; ≥ 2 occasion views for M3; 50% promotion share for X2. Fixed now, before tuning.

**Expected result:** P09 10, P28 ~6 and P29 ~5 members, about 15–20 strong. P10 and P17 excluded (promotion), P02 excluded (exit), P01 → HS01 by the separator, P26 ambiguous HS01/HS02, P14 → HS10, P19 none.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Lifestyle = occasion | M3 reads occasion-ideas content (holds or grows, ≥ 2 views) or a care case about a changed use context (pack too large, not resealable). Two new occasion pages: breakfast on the go (coffee_break), smaller get-togethers (sharing). Specs can pin explore pages to occasions (`occasions:` on a phase) |
| Brand kept | `customer_purchase_mix_monthly` now has `brand` in its key. New indicator `ritual_brand_units = ritual_brand(brand, pack_size = family, units)`: the brands bought in family packs in the baseline; baseline units in any format, window units in other formats. Rule `HS02_ORD_RITUAL_BRAND_KEPT` (M2): window ≥ 50% of baseline |
| Rules | M1 `HS02_ORD_FAMILY_PACK_DECLINE` (baseline ≥ 2, window ≤ 50%); M3 `HS02_WEB_OCCASION_SHIFT`, `HS02_CARE_LARGE_PACK_FIT`; strengtheners small-format trial and category kept; disqualifiers `HS02_COUNTER_CATEGORY_EXIT` (new; treat units < 50%) and `HS02_COUNTER_PROMO_DRIVEN`; separators HS01, HS10, HS05 |
| Context | Trends: theme `on_the_go` (snacks on the go, breakfast on the go, single serve chocolate, quick snack ideas), rising in the US. Sprinklr: theme `ritual` (#BusyWeeknights, #LikeItUsedToBe, #OnTheGoSnacks), drawn on its own random stream so the rest of the conversation is unchanged. Rules `HS02_MARKET_ON_THE_GO`, `HS02_SOCIAL_RITUAL_TALK`: shown, never counted |
| Profiles | P28 Breakfast on the Go (6: belVita 12-pack at the weekend → singles on the commute; some say the 12-pack goes stale). P29 Smaller Gatherings Host (5: Oreo Party pack → regular sharing packs; the party pack does not reseal) |

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | 19 | P09 Ritual Adapter 10, P29 5, P28 4 |
| Member, good | 4 | P28 2 (no care case: orders + web only); P25 1 and P26 1 (also HS01: reported as overlap) |
| Candidate | 0 | — (was 29, mostly noise) |
| Excluded | 65 | P02 (category exit), P10 and P17 (promotion), P27, P14, P13 and others whose treat buying fell below half |
| Weak / none | everyone else | P01 (missing M3: no occasion engagement; HS01 explains its smaller packs), P19 (stock-out control) |

Against §5: 21 positives (P09, P28, P29), 2 ambiguous HS01/HS02 (P25, P26), negatives P10, P17, P02, P01. Context fires for all 23 members.
Other use cases: unchanged (HS07 one more possible). Tests: 877 pass.

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS02 had customers at levels 1, 3, 6 (one), 7, 8 and X. Four
profiles (20 customers) fill levels 2, 5, 6 and 9.

| Profile | Story | Must-haves | HS02 level |
|---|---|---|---|
| P64 Pack Fit Complainer | the family pack goes stale, they tell care; now two regular Oreo packs once a month, and ideas for smaller get-togethers discovered; no minis, fewer orders | M1 M2 M3, no strengthener | **2** (78–79) |
| P65 Brand-Switching Downsizer | the family Oreo pack is too big (care, occasion ideas) — but the smaller treat is a Cadbury single, not an Oreo format | M1 M3, no M2 | **5** (77) |
| P66 Silent Pack Switcher | family Oreo → regular Oreo, as often as before; nothing said, nothing read | M1 M2 (orders only) | **6** (49–51) |
| P67 Party Ideas Reader | a newsletter member reads get-together ideas; never bought online | M3 only (web) | **9** (34.5) |

**Result:** level 1: 19 · 2: 5 · 3: 13 · 4: 0 · 5: 5 · 6: 6 · 7: 18 · 8: 25 · 9: 5 · X: 119.

**Level 4 cannot be reached for HS02.** HS02 has four must-have rules over three personal sources (orders, web,
care), and its three groups need orders twice. Anyone who qualifies has at least three must-haves (24 of 40), two
sources (15 of 30) and order-heavy signal quality (about 23 of 30): about 62 at the least, which is level 3. Reaching
level 4 would take weakly linked orders, which the synthetic data has no story for.

**One profile detail:** HS05's "favourite declining" counts orders, so P64 (the same packs in fewer, bigger orders)
read as an HS05 member once its baseline included treat-occasion reading (HS05's "attachment kept"). P64 now
discovers the get-together ideas in the window: no baseline reading, so HS05 stays at 7–8 and HS02's occasion signal
reads as new.

**Side effects:** P65 reads as an HS01 candidate (level 6: singles are small packs, so the pack mix shifts) and as
HS05 category exit (X: the Oreo stops). Population effects: HS01 P16 2 customers 8 → 6, P39 1 → 7, P05 1 → 8.
Pandas ranker: 100% agreement (4,490 rows).
