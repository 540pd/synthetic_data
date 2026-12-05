# HS09 — how a customer is mapped to "A trade-off is preventing commitment"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS08. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 9 slide):** what unresolved priorities keep people from settling on a choice? Need UN09 Ambivalence Resolution; brand act AU04 Sufficiency Assurance. The brief has no detailed §4 scenario for HS09.
- **CQ 9 answer rule:** "**Product Type** and **Category** engagement remain stable while **Purchase** and **Lifestyle** engagement decrease."
- **CQ 9 ontology (slide 9):** engagement quantifies product, brand and campaign effectiveness; it is determined by consumer behaviour and seasonal timing; products have SKUs with a price, and offers (with promotions, deployed on channels) carry a price too.
- **Reading:** the customer keeps looking at the products — viewing them, comparing them, putting them in the cart — but stops buying, and reads less of the lifestyle content around them. Something unresolved (indulgence or better-for-you, premium or value) keeps them from settling. Sufficiency assurance = help them decide that one option is enough.

## 2. How HS09 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P13 Undecided Comparer (web, orders, care) |
| Possible / weak | 32 weak | P01 7, P24 5, P25 5, P26 4 and others: comparisons or questions alone |

| Rule | Fires for | Discriminates? |
|---|---|---|
| WEB_CART_NO_BUY (core: abandoned cart adds ≥ 3) | 10: P13 | Yes |
| ORD_HESITATION (core: orders declining and cart adds ≥ 3) | 10: P13 | Yes, but tied to the cart |
| WEB_ALTERNATING_VIEWS (indulgent vs better-for-you in one visit) | 38 | Partly: HS01 balance-seekers compare too |
| WEB_QUESTIONS, CARE_COMPARISON_QUESTIONS | 29, 11 | Partly |
| COUNTER_TREATS_CONTINUE | 0 | — |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | No definition card: no must-have groups, no candidate rule | P13 is the only route to HS09 |
| G2 | "Product engagement stable" is read only as the cart; product views are not read | A customer who keeps viewing but no longer adds to cart is missed |
| G3 | A trade-off means indulgent vs better-for-you only; a value trade-off (premium gift box vs everyday treat) is not read | CQ 9's price / offer side is missing |
| G4 | CQ 9's "lifestyle engagement decreases" is not read | Nothing separates HS09 (lifestyle falls) from HS08 (lifestyle holds while buying lapses) |
| G5 | One positive profile | 10 strong |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Product engagement holds | product / product type / category effectiveness | Product views in the window ≥ 3 and ≥ 75% of the baseline, **or** choices left in the cart (abandoned cart adds ≥ 3, existing) |
| M2 Purchase falls | purchase | Window orders at most half of a baseline of ≥ 2 |
| M3 The trade-off is unresolved | consumer behaviour (weighing) | Visits comparing two or more products without buying (≥ 2; any pair, not only indulgent vs better-for-you), **or** trade-off searches (existing), **or** comparison, price or ingredient questions to care (≥ 2, existing) |

**Candidate (HS09-specific):** M1 **and** M2 (CQ 9: product engagement stable while purchase falls).

**Strengtheners:** lifestyle engagement falls (content views in the window below 75% of a baseline of ≥ 2: CQ 9's second half); indulgent vs better-for-you alternation (existing).

**Disqualifiers:** treat buying continues (existing: the tension is resolved by buying, HS01).

**Separators:** HS01 (treats bought alongside the alternative); HS05 (the attachment to a favourite holds in content); HS08 (lifestyle engagement holds while buying lapses: restart, not a trade-off).

**Context only:** none new.

## 5. Decisions needed

1. **M1 = product views held or choices left in the cart.** New signal: product views (already in `customer_web_activity_monthly`; needs an indicator). Recommended: CQ 9's "product type and category engagement stable".
2. **M3 widened to any comparison** (new signal `comparison_sessions`: visits viewing two or more products with no purchase), so a value trade-off counts as well as a health one. Recommended.
3. **Lifestyle decrease as a strengthener**, and HS08 as a separator, rather than a must-have. Recommended: keeps the HS08 / HS09 line clear without making HS09 depend on content reading.
4. **New positive profiles to reach ~20 strong:**
   - **P42 Gift Box or Everyday Treat** (5): bought the Cadbury Fruit & Nut 6-pack every month; money is tighter, so they compare it with Oreo family packs and Cadbury singles, leave them in the cart, ask care about the price twice, and buy one single bar; they stop reading gift ideas.
   - **P43 Protein Bar or Treat** (5): Oreo Thins twice a month; now torn between them and CLIF Builders bars: compare both, search "is a protein bar a treat", ask care about ingredients and compare, buy once in three months.
5. **ORD_HESITATION rewritten** as M2 (orders at most half the baseline, raw counts), no longer tied to the cart. Recommended.

**Expected result:** P13 10, P42 5, P43 5, about 20 strong. P01 / P24 / P26 (HS01: treats continue), P15 / P34 (HS05), P06 / P40 / P41 (HS08) out by disqualifiers, the candidate rule or separators.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_web_activity_monthly.comparison_sessions` (visits viewing two or more products with no purchase). Indicators `comparison_sessions`, `web_product_views` (product views were already counted, now an indicator) |
| Rules | M1 new `HS09_WEB_PRODUCT_VIEWS_HELD` (≥ 3 and ≥ 75% of baseline), `HS09_WEB_CART_NO_BUY` (existing). M2 `HS09_ORD_HESITATION` rewritten: orders at most half of a baseline of ≥ 2 (no longer tied to the cart). M3 new `HS09_WEB_COMPARING` (≥ 2 comparison visits), `HS09_WEB_QUESTIONS` (now with any comparison), `HS09_CARE_COMPARISON_QUESTIONS` (existing). Strengtheners `HS09_WEB_ALTERNATING_VIEWS` (indulgent vs better-for-you), new `HS09_WEB_LIFESTYLE_FALLS`. Disqualifiers `HS09_COUNTER_TREATS_CONTINUE` (now ≥ 3 indulgent orders in the window, without the cart condition), new `HS09_COUNTER_RESTRICTION` |
| Candidate / separators | Candidate = M1 + M2. Neighbours HS01, HS05, HS08. **HS08 added as a neighbour of HS02** (P40, a restarter, read as an HS02 candidate after the population's seasonal baseline moved) |
| Profiles | P42 Gift Box or Everyday Treat (5: Cadbury 6-pack monthly; compares it with an Oreo family pack and the Roast Almond 2-pack, leaves them in the cart, two price / comparison questions to care, one single bar; gift-idea reading stops). P43 Protein Bar or Treat (5: Oreo Thins vs CLIF Builders compared again and again, trade-off searches, ingredient and comparison questions to care, one order; recipe reading stops) |

**One change from §4, made while implementing:** a cutting-back disqualifier (`HS09_COUNTER_RESTRICTION`, restriction content ≥ 2). Without it P02's diet read as 4 HS09 candidates (product views held, buying down).

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **20** | P13 10, P42 5, P43 5 (web, orders, care) |
| Candidate | 2 | P17 (product views held, buying down, no trade-off voiced) |
| Excluded | 189 | treat buying continues (179, including the HS01 comparers P01 / P24 / P25 / P26: the tension is resolved by buying), restriction 10 (P02) |
| Weak / none | rest | e.g. P07 abandonment and the HS08 lapses (buying falls, product engagement does not hold) |

Was 10 strong. The lifestyle-falls strengthener fires for P42 and P43 (and 6 others); P13's baseline had no content reading.

**Side effects:** HS05 good 8 → 5 (three P40 restarters no longer read as an HS05 alternative: population seasonal baseline). Other use cases unchanged. Pandas ranker: 100% agreement (3,280 rows). Tests: 1,101 pass (P43 no longer forbids the HS01 continued-treats strengthener: its one Thins order is part of the story).

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS09 had no customer at levels 4 and 5. Two profiles (10
customers) fill them.

| Profile | Story | Must-haves | HS09 level |
|---|---|---|---|
| P82 Two-Visit Weigher | the monthly Cadbury 6-pack becomes a single bar in October; they keep looking at the 6-pack, and twice set it beside the Oreo family pack and leave without choosing; no reading, no searches, nothing asked | M1 (views held) M2 (hesitation) M3 (comparing), one signal each, orders and web | **4** (53.9) |
| P83 Cart and Leave | gift ideas stop being read; the 6-pack becomes a single bar; they keep putting the 6-pack in the cart and leaving, but never set it beside anything else | M1 (views held, cart left) M2, lifestyle falls, no M3 | **5** (55.3) |

**Result:** level 1: 15 · 2: 5 · 3: 5 · 4: 5 · 5: 5 · 6: 7 · 7: 6 · 8: 26 · 9: 90 · X: 274.

**Profile details:**
- A comparison visit in the generator ends with the cart: P82 has exactly two (two carts left behind, one short of
  "choices left in the cart"). P83's visits look at the 6-pack alone, so they are carts left behind, not comparisons.
- P83 sits just above the candidate line (55.3 against 55): its four signals are three web and one orders, and web
  evidence counts for less than orders.

**Population:** P82 / P83 are ten more customers buying their favourite category less, and they tipped the seasonal
baseline for favourite-category orders from 0 to −1 again (HS05 lost its level 3 and 6 customers). The steady control
P81 is now 20 customers (was 10); the median is back at 0 and no story customer moves. Two P81 customers are HS05 /
HS08 exclusions from routine delivery failures (the realism layer).

**Side effects:** P82 / P83 read weakly in HS05 and HS08 (level 7) and are HS02 exclusions. Pandas ranker: 100%
agreement (5,440 rows).
