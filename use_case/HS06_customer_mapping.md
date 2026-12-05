# HS06 — how a customer is mapped to "A niche behaviour is becoming normal"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS05. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 6 slide):** what behaviours are being explored but still require social validation? Need UN10 Belonging & Norm Validation; brand act AU09 Empathy & Mirroring. The brief has no detailed §4 scenario for HS06.
- **CQ 6 answer rule:** "Increase in **campaign content** consumption / interaction associated with a particular Benefit, Brand, Category, Product **without significant increase in social activity**."
- **CQ 6 ontology (slide 6):** consumer behaviour determines effectiveness responses for content, campaign, product, category and benefit (quantified by engagement); separately, the consumer as a social user publishes, likes, replies to and follows posts about products and brands.
- **Reading:** the customer takes in brand and influencer content about a niche (healthier, lower-sugar, higher-protein snacking), and starts taking the behaviour up, but privately: they read, try and ask, rather than post about it. "Still requires social validation" = they look for reassurance (questions, "is this for me") before it is normal for them. Social activity is not linked to individual customers in the data (Sprinklr is market-level), so "without significant increase in social activity" is read as: the evidence is consumption and private reassurance-seeking, not public advocacy; the market conversation is shown as context.

## 2. How HS06 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P22 Mainstream Adopter (orders + web) |
| Possible | 7 | P23 One-time Trier 5 (negative control), P26 1, P27 1 |

| Rule | Fires for | Discriminates? |
|---|---|---|
| WEB_NICHE_FROM_SOCIAL (core: social-post arrival + wellness reading) | 17: P22 10, P23 5 | Partly: social posts only, not newsletter / other campaigns |
| ORD_NICHE_ADOPTED (core: new, ≥ 2 orders, not paired with treats) | 10: P22 | Yes |
| ORD_TREATS_KEPT | 178 | No |
| MARKET / SOCIAL context | ~230 | Context only |
| COUNTER_RESTRICTION | 10: P02 | Yes |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | Campaign content means social posts only; the newsletter and influencer campaigns (`digital_session.campaign`) are not read | CQ 6's "campaign content" half is narrow |
| G2 | "Still requires social validation" is not read: nothing captures private reassurance-seeking | Adoption alone qualifies |
| G3 | Only two personal sources (web, orders) | Under the definition method no customer can reach strong |
| G4 | One positive profile (P22, Wellness cookies) | 10 strong |
| G5 | "Treats kept" fires for 178 | Inflates scores |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Campaign content about the niche | content / campaign effectiveness | ≥ 1 session from a campaign (brand or influencer post, newsletter) with wellness content in the window, and ≥ 2 wellness content views |
| M2 The niche is taken up | product / category effectiveness | Better-for-you products new against the baseline and bought in ≥ 2 window orders, in their own orders (not paired with treats: HS01) — existing rule |
| M3 Seeking validation, privately | consumer (not a social user) | A first-person question search in the window, **or** a question to care about a better-for-you product, **or** `low_sugar` / `high_protein` declared in the window |

**Candidate (HS06-specific):** M1 **and** M2 (CQ 6: campaign content and the behaviour together). A trial with content (P23) is not a candidate.

**Strengtheners:** treats kept (the behaviour joins the routine rather than replacing it).

**Disqualifiers:** restriction (cutting back, existing); niche bought on promotion (≥ 50% of window orders with a promotion).

**Separators:** HS01 (better-for-you paired with treats in the same orders); HS03 (a self-declared routine); HS04 (a value such as sourcing).

**Context only:** Trends wellness interest rising (existing); Sprinklr wellness talk (existing). Shown, never counted.

## 5. Decisions needed

1. **Campaign content = any campaign session** (brand or influencer social post, monthly newsletter) with wellness content. Recommended: it is CQ 6's campaign effectiveness, using `digital_session.campaign`.
2. **"Requires social validation" = private reassurance-seeking (M3)**: question searches, a question to care about the niche product, or a newly declared low-sugar / high-protein preference. Recommended: the consumer's own social activity is not linked to customers.
3. **Adoption kept for M2** (≥ 2 orders), so a single trial (P23) stays out; **candidate = M1 + M2**. Recommended.
4. **Profiles to reach ~20 strong:**
   - **P22 Mainstream Adopter** gains a third source: `low_sugar` declared in the window.
   - **P36 Protein Snack Curious** (5): after influencer posts on protein snacking, reads nutrition content, buys CLIF Builders bars in their own orders again and again, searches "is a protein bar a good snack", asks care about the protein content.
   - **P37 Newsletter Zero-Sugar Trier** (5): the monthly newsletter features Oreo Zero Sugar; they read about it, buy the Zero Sugar snack packs in separate orders, and declare `low_sugar`.
5. **Context unchanged** (Trends and Sprinklr wellness, context only). Recommended.

**Expected result:** P22 10, P36 5, P37 5, about 20 strong. P23 weak (one trial), P02 excluded (restriction), P01 / P26 / P27 → HS01 (paired with treats).

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_web_activity_monthly.campaign_wellness_sessions` (sessions with a campaign or social post reference and wellness content); `customer_service_monthly.niche_questions` (product questions about a better-for-you product). Indicators `campaign_wellness_sessions`, `care_niche_questions` |
| Rules | M1 `HS06_WEB_NICHE_FROM_SOCIAL` (code kept; now any campaign: `window(campaign_wellness_sessions) >= 1 AND window(theme_views_wellness) >= 2`). M2 `HS06_ORD_NICHE_ADOPTED` (unchanged). M3 new `HS06_WEB_QUESTIONS`, `HS06_CARE_NICHE_QUESTIONS`, `HS06_PROFILE_DECLARED_NICHE` (low_sugar or high_protein in the window). Strengthener treats kept. Disqualifiers restriction, new `HS06_COUNTER_PROMO_NICHE`. Context Trends and Sprinklr wellness (unchanged). Candidate = M1 + M2. Separators HS01, HS03, HS04 |
| Generator | Search set `niche` (protein / zero-sugar questions); care product kind `niche` (the most bought better-for-you SKU of the window) |
| Profiles | P22 Mainstream Adopter: `low_sugar` declared in the window (third source). P36 Protein Snack Curious (5: influencer posts, CLIF Builders in own orders, protein questions searched and asked to care). P37 Newsletter Zero-Sugar Trier (5: newsletter clicks, Oreo Zero Sugar in own orders, low sugar declared) |
| Golden | Field descriptions copied from neighbouring indicators corrected for campaign_wellness_sessions, care_niche_questions and the HS05 favourite_questions / favourite_unbought_views triples |

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **20** | P22 10 (web, orders, profile), P36 5 (web, orders, care), P37 5 (web, orders, profile) |
| Candidate | 0 | — (was 7) |
| Excluded | 15 | P02 10 (restriction), P17 5 (promotion) |
| Weak | rest | P23 One-time Trier (campaign content and a single trial: not taken up), P26, P27 |

Context: the Trends wellness rule fires for all 20 members; the Sprinklr wellness-talk rule fires for none (the consumer
wellness share is not rising in a category these members buy), which matches CQ 6's "without significant increase in
social activity".

**Side effects:** HS02 +1 possible (a P37 customer whose Oreo family packs gave way to Zero Sugar snack packs: family-pack
decline with the brand kept). Other use cases unchanged. Pandas ranker: 100% agreement (2,980 rows). Tests: 1,007 pass.

## 7. Every fit level filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS06 had customers at level 2 (P22, P36, P37), 5 (P49) and
7–9 only. Five profiles (25 customers) fill levels 1, 3, 4 and 6 and give level 7 a story of its own.

| Profile | Story | Must-haves | HS06 level |
|---|---|---|---|
| P59 Protein Convert | P36's story (influencer posts, nutrition reading, CLIF bars in their own orders, treats kept, questions searched and asked of care) **and** "high protein" declared: 6/6 signals, 4 sources | M1 M2 M3 | **1** (93.4) |
| P60 Quiet Protein Adopter | the same, without care or a declaration: web and orders | M1 M2 M3 | **3** (61.9) |
| P61 Protein Swapper | the bars replace the cookies; web and orders, treats not kept | M1 M2 M3 | **4** (58.6) |
| P62 Zero-Sugar Switcher | newsletter → Zero Sugar replaces the regular packs; no question, no declaration | M1 M2 | **6** (52.3) |
| P63 Influenced, Not Buying | influencer content again and again, a question search, "high protein" declared — but only the usual Oreo bought | M1 M3 | **7** |

**Result:** level 1: 5 · 2: 20 · 3: 5 · 4: 5 · 5: 5 · 6: 5 · 7: 12 · 8: 36 · 9: 52 · X: 15.

**One rule change, found on the way:** `HS06_ORD_NICHE_ADOPTED` required `window(indulgent_with_bfy_share) <= 0`
("bought in its own orders, not paired with treats"). The share needs at least 3 indulgent orders to have a value,
and a missing value makes a rule unknown, so anyone who bought fewer than 3 treats in the window — including someone
who swapped treats for the niche entirely — could never adopt the niche. A new count indicator
`indulgent_with_bfy_orders` (orders with both an indulgent and a better-for-you product; 0 when there are no treats)
replaces it in the rule; for customers with 3+ treat orders the reading is unchanged. Golden `customer_features`
gains its baseline / window / direction columns.

**HS10 added as a neighbour of HS06** ("a recorded life event drives the change in what is bought"): with the rule
fixed, P14 (better-for-you cookies after the baby) read as an HS06 candidate; HS10 explains it, so it is level 7.

**Generator detail:** P61 and P62 have no occasion treats in the window (back to school, Labor Day, Halloween), since
their treats are gone.

**Side effects:** HS04 −2 members (P03: spend down 13–16% in the window now reads as declining against the population's
seasonal baseline, so "routine kept" no longer holds; level 2 → 7). HS01 +1 candidate (a P51 customer's pack mix).
The new customers read as category exit (X) for HS01 / HS02 / HS05 where the treats go (P61, P62). Pandas ranker:
100% agreement (4,290 rows).
