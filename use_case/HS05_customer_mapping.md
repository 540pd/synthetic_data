# HS05 — how a customer is mapped to "An old favourite is being reconsidered"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS04. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 5 slide):** why does emotional attachment remain while behaviour around the category changes? Need UN09 Ambivalence Resolution; brand act AU15 Maturity Reframe. The brief has no detailed §4 scenario for HS05.
- **CQ 5 answer rule:** "Change in **Category**, stable **Benefit** and **Lifestyle** engagement."
- **CQ 5 ontology (slide 5):** consumer behaviour determines three responses quantified by engagement: category response (about category), benefit response (about benefit) and lifestyle response (about lifestyle); benefit qualifies category and is qualified by lifestyle.
- **Reading:** the long-standing favourite category is bought less (but not dropped), while what it gives the customer (the pleasure benefit: treat content) and the moments it belongs to (lifestyle = occasion, as agreed for HS02: gifting, coffee break, after dinner) stay engaged. Ambivalence, not exit: something is making the customer reconsider a favourite they still feel for.

## 2. How HS05 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | **3** | P15 Fading Favourite |
| Good | 7 | P15 (medium confidence: HS01 is a credible alternative) |
| Possible | 36 | P13 7, P10 6, P14 5, P02 4, P27 3 and 8 more profiles: noise |

| Rule | Fires for | Discriminates? |
|---|---|---|
| ORD_FAVOURITE_DECLINING (core) | 56, 12 profiles | No: anyone buying their top category less (promotion, life event, balance, values switch) |
| WEB_ATTACHMENT_KEPT (core) | 20: P15, P20 | Yes, but tied to the order decline inside the same rule |
| CARE_FAVOURITE_QUALITY | 10: P15 | Yes |
| COUNTER_SERVICE_FAILURE | 12: P20 10 | Yes (P20 control) |
| COUNTER_CATEGORY_EXIT | 23 | Yes |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | A falling favourite on its own makes a candidate | 36 noise candidates |
| G2 | Lifestyle (occasion) engagement is not read; attachment is treat content only | CQ 5's "stable lifestyle" half is missing |
| G3 | Nothing says the attachment is still **declared**: the profile's preferred category is never read | Weak "emotional attachment" evidence |
| G4 | Strong needs the HS05 reading to be primary with high confidence; HS01 alternatives cap P15 at medium | 3 strong |
| G5 | One positive profile, one reason (a taste complaint) | 10 customers at most |
| G6 | No HS05 market context | Context column empty |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Favourite bought less, still bought | category response | A clear favourite (≥ 60% of baseline units); its orders declining, window ≥ 1 (existing rule) |
| M2 Benefit and lifestyle engagement hold | benefit + lifestyle response | Treat (pleasure) or occasion content in the window ≥ 2 views and not declining against the baseline (baseline ≥ 1) |
| M3 Reconsidering, not leaving | consumer voice | A quality complaint about the favourite to care (taste changed, bloom, stale), **or** a question to care about the favourite, **or** repeated views of the favourite's products without buying them (≥ 3 product views in the window) |

**Strengtheners:** the favourite is still the declared preferred category in the profile (new rule form: current value, not only changes in the window).

**Disqualifiers:** category exit (orders stopped); repeated service failures on the favourite (P20: service explains the drop); promotion-driven baseline (≥ 50% of baseline favourite orders on promotion: the habit was the deal).

**Separators:** HS01 (balance content or co-purchase explains buying less; P15 keeps HS01 as "also fits"); HS02 (the format changes, the brand is kept); HS09 (the favourite is compared with an alternative without settling); HS10 (a recorded life event).

**Context only:** Trends treat-occasion interest stable in the customer's market and category; Sprinklr treat-occasion talk stable (both exist already: the category's emotional pull holds in the market).

## 5. Decisions needed

1. **Lifestyle = occasion and benefit = pleasure for M2**, read together (treat or occasion content holding). Recommended: consistent with HS02 and the benefit layer.
2. **M3 "reconsidering"**: a care complaint or question about the favourite, or repeated product views without buying. Recommended: it is the ambivalence of UN09 and separates HS05 from a plain decline.
3. **Declared favourite as a strengthener** (profile `preferred_category` still the favourite): a new profile rule form reading the current value. Recommended: the "emotional attachment" half, and a fourth personal source.
4. **New positive profiles to reach ~20 strong:**
   - **P34 Recipe Doubter** (5): a long-time Oreo Original buyer complains the taste has changed, buys Oreo half as often but still reads coffee-break treats and occasion ideas; cookies declared as preferred.
   - **P35 Disappointed Gifter** (5): Cadbury Dairy Milk gift packs for years; a bar arrives with a white bloom layer, they complain, buy less and keep looking at the gift packs without buying; still reads gift ideas; chocolate declared as preferred.
   - Some users without a care case (product views only) read good rather than strong, as in real data.
5. **Market context**: Trends and Sprinklr treat-occasion stable, context only, no data change. Recommended.

**Expected result:** P15 10, P34 5, P35 5, about 20 strong. P20 excluded (service), P13 / P14 / P02 / P07 excluded or weak (exit, life event), P10 / P17 excluded (promotion), P04 / P33 / P26 / P27 weak (no attachment or reconsidering).

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_web_activity_monthly.favourite_unbought_views` (views of the favourite category's products in visits with no purchase); `customer_service_monthly.favourite_questions` (product questions about the favourite). Indicators `favourite_unbought_views`, `care_favourite_questions` |
| Rules | M1 `HS05_ORD_FAVOURITE_DECLINING` (unchanged). M2 `HS05_WEB_ATTACHMENT_KEPT`: treat / occasion content baseline ≥ 1, window ≥ 2 and ≥ 75% of baseline. M3 `HS05_CARE_FAVOURITE_QUALITY`, new `HS05_CARE_FAVOURITE_QUESTIONS`, new `HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS` (≥ 3). Strengthener `HS05_PROFILE_FAVOURITE_DECLARED`. Disqualifiers category exit, service failure, new `HS05_COUNTER_PROMO_HABIT` (≥ 50% of baseline orders on promotion). Separators HS01, HS02, HS09, HS10 |
| Profile rule form | `profile_attribute <name> has the favourite category`: the current declared value includes the customer's favourite, whenever declared |
| Context | `HS05_MARKET_TREAT_OCCASION_HOLDS` (Trends) and `HS05_SOCIAL_TREAT_TALK_HOLDS` (Sprinklr): treat-occasion interest stable or rising. Existing data, no change |
| Generator | Phase option `browse_skus` (browse visits view chosen SKUs; others draw as before); constraint metric `unbought_views.<category>` |
| Profiles | P34 Recipe Doubter (5: Oreo Original, taste-changed complaint, bought half as often, treat and occasion reading continues). P35 Disappointed Gifter (5: Fruit & Nut gift packs, bloom complaint, keeps viewing the gift packs without buying) |

**Two changes from §4, made while implementing**

1. **M2 compares raw views, not the seasonally adjusted direction.** Treat and occasion content rises by about 4 views
   from Aug to Oct for everyone (the gifting season), so a customer whose reading holds flat reads as "declining" after
   seasonal adjustment. §4 says "not declining against the baseline": window ≥ 75% of baseline (as HS04 M2).
2. **Candidate = M1 and M2** (`candidate_groups`), CQ 5's two parts: the category changes while benefit and lifestyle
   hold. With the default (M1 plus any other), P13 (HS09's torn chooser: product questions and views without buying)
   became an HS05 candidate, the golden need state named HS05 as its alternative, and HS09 fell from 10 to 3 strong.

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **19** | P15 Fading Favourite 10, P35 5, P34 4 |
| Candidate | 1 | P34 (the taste complaint not tied to the customer by care: no M3) |
| Excluded | 47 | P20 10 (service failures), P07 8, P30 6, P14 5, P13 3 (category exit), P10 6, P17 2 (promotion habit), others |
| Weak | rest | P13 (HS09), P27, P33, P04 and others: no attachment held |

Was 3 strong, 7 good, 36 possible. Context fires for all 19 members (Sprinklr for 17).
P15 (designed HS05 / HS01 ambiguous) are all HS05 strong now; HS01 is reported as "also fits" where it holds.

**Side effects:** HS01 +1 possible and HS07 +2 possible (P35, generic rules there). Other use cases unchanged.
Pandas ranker: 100% agreement (2,880 rows). Curated table map regenerated (now includes the new rules). Tests: 976 pass.

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS05 had no customer at level 4, one at level 5, and P77
(HS08's "Brand Fan, Back Again") at level 6. Two profiles (10 customers) fill levels 4 and 5, and a control group
holds the population's seasonal baseline steady.

| Profile | Story | Must-haves | HS05 level |
|---|---|---|---|
| P79 Window-Shopping Fan | Cadbury three times a month becomes once or twice; the treat and gifting reading carries on; they keep opening the Cadbury boxes' pages without buying; nothing to care, chocolate never declared a favourite | M1 M2 M3 (unbought views), orders and web only | **4** (58.6) |
| P80 Declared Fan, Buying Less | declares chocolate the favourite category, reads the same treat ideas, buys Cadbury half as often, with nothing to say they are reconsidering it | M1 M2 and the declared favourite, no M3 | **5** (63.8) |
| P81 Steady Regular (control) | a Roast Almond 2-pack twice a month in the app, every month | — | 10 (one at 8: a chance price question) |

**Result:** level 1: 19 · 2: 5 · 3: 3 · 4: 5 · 5: 6 · 6: 5 · 7: 57 · 8: 113 · 9: 4 · X: 96.

**Why a control group:** "declining" is judged against the seasonal baseline, the median change of all customers
who bought in both periods. For favourite-category orders, that median sat on the boundary: 163 of 335 customers at
−1 or below. Ten more decliners tipped it to −1, so every other customer needed a steeper drop to read as declining
(P40 fell from level 3 to 7, P77 from 6 to 9, and about 40 customers moved in all). A population made only of story
customers is mostly changing; P81 adds ten steady buyers (as P16 does), the median is back at 0 and no other customer
moves.

**Profile details:** care cases that HS05 reads are held at zero (quality complaints; product-information and price
questions both count as questions about the favourite when the product is in the favourite category); other routine
care cases (snack credits, out-of-stock refunds) stay, as the realism check needs them.

**Side effects:** P79 / P80 are HS09 exclusions (treat buying continues); two P80 customers read as HS07 candidates
(level 5). P81 reads weakly in HS04 / HS07 / HS10 (levels 7–8). Pandas ranker: 100% agreement (5,240 rows).
