# HS07 — how a customer is mapped to "Tradition is adapting"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS06. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 7 slide):** where are new circumstances changing how people preserve a meaningful ritual? Need UN07 Legacy & Continuity; brand act AU08 Legacy Elevation. The brief has no detailed §4 scenario for HS07.
- **CQ 7 answer rule:** "In a **Category**, how **Lifestyle** shifts correlate to increased or decreased **Benefit claim** consumption related to **Convenience** or claim about **Compatibility**; **Price**."
- **CQ 7 ontology (slide 7):** lifestyle response and benefit response, quantified by engagement; claims are about products and benefits, with *convenience* and *compatibility* as claim subclasses; *price* is about the SKU.
- **Reading:** the ritual (a family gathering, holiday baking, a birthday) is kept in its category, but a new circumstance changes which claims its products carry: more convenient formats, products compatible with someone new at the table (nut-free, gluten-free), or a different price point. Engagement with the occasion (recipes, gifting) rises with it. The meaning is preserved; the form adapts.

## 2. How HS07 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P21 Tradition Keeper (orders + web) |
| Possible | 21 | P20 8, P15 4, P35 2, P19 2, P16 2 and others: noise |

| Rule | Fires for | Discriminates? |
|---|---|---|
| WEB_TRADITION_CONTENT (core: recipes / gifting new or rising, ≥ 3) | 24: P21 10, P20 7, P15 3 | Mostly |
| ORD_TRADITION_FORMAT (core: classic units down, cookie units up) | 17: P21 10 + scattered | Only P21's exact story (classic chocolate → cookies) |
| ORD_OCCASION_KEPT | 188 | No |
| COUNTER_CATEGORY_EXIT | 14 | Yes |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | The format rule is one hard-coded story (classic → cookies); CQ 7's claims (convenience, compatibility, price) are not read | Other adaptations can't be found |
| G2 | No link between the lifestyle shift and the claim shift (CQ 7's "correlate") | A content change and a basket change are counted separately |
| G3 | Two personal sources only (web, orders) | Under the definition method no one can reach strong |
| G4 | "Occasion kept" fires for 188 | Inflates scores |
| G5 | One positive profile | 10 strong |
| G6 | No HS07 market context | Context column empty |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 The occasion gets new attention | lifestyle response | Recipe and gifting content new or rising, ≥ 3 views (existing rule) |
| M2 The ritual's claims change | benefit response: convenience / compatibility / price | In the ritual's products, **one of**: share of units free of "contains" ingredient claims (nuts, raisins) up ≥ 0.20; share of convenience units (snack packs, single or mini packs) up or down ≥ 0.20; average price per unit moves ≥ 25% |
| M3 The ritual is kept in its category | category | Treat orders (indulgent and classic) in the window ≥ 75% of the baseline |

**Candidate (HS07-specific):** M1 **and** M2 (CQ 7: the lifestyle shift and the claim shift together).

**Strengtheners:** a question to care about suitability or allergens, or about price (compatibility / price asked about); household details updated in the window (a new circumstance, without a life-stage change).

**Disqualifiers:** category exit (existing); the change is promotion-led (≥ 50% of window orders with a promotion).

**Separators:** HS02 (the established family pack declines and the brand is kept in another format: the ritual itself no longer fits); HS10 (a recorded life-stage change); HS05 (the favourite itself is reconsidered); HS09 (the alternatives are compared without settling).

**Context only:** Trends interest in occasion adaptation (new keywords, theme `tradition`: nut free baking, holiday baking ideas, budget birthday treats) rising.

## 5. Decisions needed

1. **Claims for M2:** compatibility = free of "contains" ingredient claims (nuts, raisins; and gluten-free where carried); convenience = snack packs, single and mini packs; price = average price per unit. Read from `product_claim` and `product`. Recommended: CQ 7's three claim kinds, from the real catalogue.
2. **Candidate = M1 + M2**, M3 completes membership. Recommended.
3. **A third personal source:** care suitability / price questions and household updates as strengtheners; P21 gains an allergen question to care for some users (a nut-free table). Recommended.
4. **New positive profiles to reach ~20 strong:**
   - **P38 Nut-Free Gathering** (5): Sunday family visits always had Cadbury Fruit & Nut and Roast Almond; a grandchild has a nut allergy, so the gathering moves to Oreo party packs; reads gathering and gifting ideas; asks care whether Oreo is nut-free.
   - **P39 Budget Birthday Baker** (5): the family birthday tradition is kept, but the gift chocolate boxes give way to Oreo family packs to bake a birthday cake (lower price per unit); reads birthday recipes; asks care about price.
5. **Market context:** Trends theme `tradition` keywords, context only. Recommended.

**Expected result:** P21 ~10, P38 5, P39 5, about 20 strong. P20 (service failures), P15 / P35 (HS05), P28 / P29 (HS02), P14 (HS10) out by disqualifiers, the candidate rule or separators.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_purchase_monthly`: `treat_orders`, `food_units`, `food_spend`, `contains_free_units` (cookie / chocolate units with no `contains_*` claim), `convenience_units` (snack_packs claim or single / mini pack). Indicators `treat_orders`, `food_units`, `contains_free_share`, `convenience_share`, `food_unit_price` |
| Rules | M1 `HS07_WEB_TRADITION_CONTENT` (unchanged). M2 new `HS07_ORD_COMPATIBILITY_SHIFT` (contains-free share +0.20), `HS07_ORD_CONVENIENCE_SHIFT` (convenience share ±0.20), `HS07_ORD_PRICE_SHIFT` (price per unit ±25%). M3 new `HS07_ORD_RITUAL_KEPT` (treat orders ≥ 75% of baseline). Strengtheners `HS07_CARE_FIT_QUESTIONS` (suitability or product / price question), `HS07_PROFILE_HOUSEHOLD_UPDATED`. Disqualifiers category exit, new `HS07_COUNTER_PROMO_LED`. Context `HS07_MARKET_TRADITION`. Retired: `HS07_ORD_TRADITION_FORMAT` (P21's single story), `HS07_ORD_OCCASION_KEPT` (fired for 188) |
| Candidate / separators | Candidate = M1 + M2. Neighbours HS02, HS10, HS05, HS09; **HS07 added as a neighbour of HS01 and HS05** (P38's allergen question met HS01's care must-have; P38 / P39 moved away from a favourite) |
| Profile rule form | `profile_attribute <name> has any value with valid_from in the window` |
| Generator | Profile option `household_updated` (household re-captured without a life-stage change, own random stream); care product kind `window` (the most bought SKU of the window) |
| Context | Trends theme `tradition` (nut free baking, holiday baking ideas, budget birthday treats, nut free chocolate for kids), rising in the US |
| Profiles | P21 Tradition Keeper: an allergen question to care for some users. P38 Nut-Free Gathering (5: Fruit & Nut / Roast Almond → Oreo party and family packs for a grandchild with a nut allergy; household updated; asks care). P39 Budget Birthday Baker (5: Cadbury gift boxes → Oreo family packs and Thins, price per pack down; asks care about price) |

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **14** | P38 5, P39 5, P21 4 (web, orders, care) |
| Member, good | 8 | P21 6 (no care question: web and orders only), P03 1, P24 1 |
| Candidate | 3 | P20 (treat orders fell with the service failures: M3 missing) |
| Excluded | 34 | P07 10, P13 3, P02 1 (exit), P10 10, P17 10 (promotion-led) |

Was 10 strong, 21 possible. 22 members in all; strong is within the agreed range (10–30). Context fires for all 22.
Other use cases unchanged. Pandas ranker: 100% agreement (3,080 rows). Tests: 1,039 pass.

## 7. Every fit level filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS07 had no customer at level 4, one at 5 and two at 6. Three
profiles (15 customers) fill them.

| Profile | Story | Must-haves | HS07 level |
|---|---|---|---|
| P73 Quiet Nut-Free Host | a grandchild with a nut allergy joins the Sunday visit: Roast Almond 2-packs give way to Oreo party packs at the same price; gathering recipes read; nothing asked, household not re-captured | M1 M2 (compatibility only) M3, web and orders | **4** (58.7) |
| P74 Budget Baker, Fewer Treats | P39's switch (Oreo family packs to bake, Thins for party bags, recipes, a price question to care) but treats ordered less often (6 → 4) | M1 M2, no M3 | **5** (66–76) |
| P75 Recipe Baker, Fewer Orders | regular Oreo gives way to party packs for baking cakes, recipes read; fewer orders, nothing asked | M1 M2 (price only), no M3 | **6** (51.1) |

**Result:** level 1: 12 · 2: 6 · 3: 4 · 4: 5 · 5: 6 · 6: 7 · 7: 159 · 8: 91 · 9: 5 · X: 34.

**Profile details, found on the way:**
- One claim change at a time needs the price band to hold: Cadbury 6-packs (16.49) against Oreo party packs (5.98)
  are a price change as well as a nut-free one. P73 swaps the Roast Almond 2-pack (5.69) for the Oreo party pack (5.98).
- Seasonal extras (Memorial Day, July 4 Cadbury 6-packs; Halloween minis) shift pack price and format, so they are off
  for P73 and P75.
- The Oreo family pack is out of stock from mid-August to mid-September and substituted with two regular packs, which
  hid P75's price change and gave one P73 customer a price change; both use the party pack.
- P75 reads no treat content before the window: a baseline of treat reading plus fewer orders made four of them HS05
  members ("attachment kept, favourite bought less"), which then explained their HS07 candidacy away.

**Side effects:** the new customers read as HS05 / HS09 exclusions (the favourite category changes; treat buying
continues). Population effects: four HS04 customers move within levels 7–10. Pandas ranker: 100% agreement (4,890 rows).
