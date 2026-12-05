# HS04 — how a customer is mapped to "Values are entering everyday choice"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS03. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary and CQ 4 slide):** where are people trying to make routine purchases more consistent with what matters to them? Need UN06 Values Alignment; brand act AU07 Values Activation. The brief has no detailed §4 scenario for HS04; the deck's CQ 4 slide gives the answer rule.
- **CQ 4 answer rule:** "Symmetric increase in Category, Lifestyle, Product, Product Type with **Benefit** engagement."
- **CQ 4 ontology (slide 4):** consumer behaviour determines five responses, each quantified by engagement: product type response, category response, benefit response, product response and lifestyle response. Benefit qualifies category and product, and is qualified by lifestyle.
- **Reading:** the value (a benefit: responsibly sourced) rises **together** in what is bought in the routine's own category and products, and in lifestyle engagement (what the customer reads, asks and declares). One alone is not enough: reading about sourcing without buying differently is interest; buying a claim product without any values engagement is incidental.
- In the data the values benefit is the `values` benefit of the benefit layer: today the `responsibly_sourced_cocoa` claim (Cadbury Roast Almond) and sourcing / sustainability content.

## 2. How HS04 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P04 Values-Led Switcher |
| Good | 10 | P03 Treat & Values Juggler (HS01 / HS04 ambiguous by design) |
| Possible | 27 | P05 10 (negative control), P16 7, P19 6, P20 2, P15 2: noise |

| Rule | Fires for | Discriminates? |
|---|---|---|
| ORD_CLAIM_SHIFT (core; claim units rising or new) | 37: P03, P04, P16 7, P19 6, P20, P15 | Partly: anyone who happens to buy Roast Almond more |
| WEB_VALUES_CONTENT (core) | 30: P03, P04, P05 | Yes (P05 reads but does not buy) |
| ORD_SPEND_HELD | 144 | No |
| PROFILE_DECLARED_VALUES | 36: P03, P04, P11 10, P31 6 | No: `natural_ingredients` catches the beauty beginners |
| CARE_SOURCING_QUESTIONS | 10: P04 | Yes |
| WEB_FROM_VALUES_POST | 10: P05 | Interest only |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | The claim shift counts units, not the claim's share of the routine: buying a little more of one product reads as a shift | P16, P19 noise |
| G2 | No requirement that the purchase shift and the values engagement happen **together** (the "symmetric" of CQ 4) | Incidental shifts (P20, P15) and pure interest (P05) read as candidates |
| G3 | "Spend held" fires for everyone | Inflates scores |
| G4 | `natural_ingredients` counted as a sourcing value | Beauty customers read as HS04 |
| G5 | Only one positive profile | 10 strong |
| G6 | No HS04 market context in Trends (no values keywords); Sprinklr has a values theme but it is not read for HS04 | Context column empty |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Benefit in the basket | product / product type response with the values benefit | Share of units carrying the values claim rises by ≥ +0.20 (excess change), with ≥ 2 claim units in the window |
| M2 Routine kept | category response | Orders in the window ≥ 75% of baseline and spend stable or rising: the routine continues, the change is not price-led |
| M3 Values engagement | lifestyle / benefit response | Sourcing or sustainability content ≥ 2 views in the window, **or** a sourcing question to care, **or** `sustainability` declared in the window |

**Candidate (strict, HS04-specific):** M1 **and** M3 (the value in the basket and in engagement) but not M2. Basket shift alone (P20, P15) or reading alone (P05) is not a candidate.

**Strengtheners:** arrival from values posts. **Disqualifiers:** promotion-driven switch (≥ 50% promotion orders with the shift), category exit (orders stopped).

**Separators:** HS01 (the shift is to balance or portion: both reported when both are supported, P03); HS06 (a wellness niche normalising); HS09 (repeated comparison of the value against price without buying).

**Context only:** Sprinklr values talk rising in the customer's category; Trends values searches (new keywords) rising.

## 5. Decisions needed

1. **"Symmetric" = M1 and M3 together**, with the claim's share (not units) for M1. Recommended.
2. **Candidate = M1 + M3** for HS04 (a per-use-case candidate rule in `use_case_definition.json`; the default stays "M1 plus one other"). Recommended: keeps both pure interest and incidental buying out.
3. **Declared values = `sustainability` only** (`natural_ingredients` is an ingredient preference, used by beauty customers). Recommended.
4. **New positive profiles to reach ~20 strong:**
   - **P32 Ethical Gifter** (5): gives chocolate often; the gift 6-packs move from Cadbury Fruit & Nut to the responsibly sourced Roast Almond 6-pack; reads cocoa sourcing; arrives from #FairTrade posts; declares sustainability.
   - **P33 Household Values Shopper** (5): the weekly family basket keeps Oreo but the sharing chocolate moves to Roast Almond; reads our-packaging and cocoa-sourcing pages; asks care how the cocoa is certified.
5. **Market context:** add values keywords to Trends (fair trade chocolate, sustainably sourced cocoa, ethical snacks, recyclable snack packaging; theme `values`) and read Sprinklr values talk. Context only. Recommended.

**Expected result:** P04 10, P32 5, P33 5 strong (about 20); P03 10 HS01/HS04 ambiguous (good or strong, overlap reported); P05, P16, P19, P20, P15 not candidates.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Indicator | `sourcing_claim_share = sum(sourcing_claim_units) / sum(units)` (customer_purchase_monthly) |
| Rules | M1 `HS04_ORD_CLAIM_SHIFT`: `change(sourcing_claim_share) >= 0.2 AND window(sourcing_claim_units) >= 2`. M2 new `HS04_ORD_ROUTINE_KEPT`: window orders ≥ 75% of baseline and spend stable / rising / new (replaces `HS04_ORD_SPEND_HELD`). M3 `HS04_WEB_VALUES_CONTENT`, `HS04_CARE_SOURCING_QUESTIONS`, `HS04_PROFILE_DECLARED_VALUES` (now `sustainability` only). Strengthener values-post arrivals. Disqualifiers promotion switch (now on the share change) and category exit. Separators HS01, HS06, HS09 |
| Candidate rule | New `candidate_groups` in `use_case_definition.json`: HS04 candidate = M1 **and** M3 (CQ 4 "symmetric"). Other use cases keep "M1 plus one other". Same rule in the pandas ranker |
| Context | Trends theme `values` (fair trade chocolate, sustainably sourced cocoa, ethical snacks, recyclable snack packaging), rising in the US. Sprinklr: consumer values talk on its own random stream (`values_posts`, ids from 950000), like the HS02 ritual stream: 28 posts added, no existing post changed. Rules `HS04_MARKET_VALUES_SEARCH`, `HS04_SOCIAL_VALUES_TALK`: shown, never counted |
| Profiles | P32 Ethical Gifter (5: Fruit & Nut gift packs → Roast Almond 6- and 2-packs; sourcing reading from social; declares sustainability). P33 Household Values Shopper (5: family basket keeps Oreo, chocolate → Roast Almond; sourcing and packaging pages; asks care how the cocoa is certified) |

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **24** | P04 10, P32 5, P33 5, P03 4 (HS04 primary; HS01 overlap reported) |
| Member, good | 2 | P03 (HS01 primary, HS04 alternative) |
| Candidate | 0 | — (was 27, all noise) |
| Excluded | 14 | P07 10, P13 3, P02 1 (category exit) |
| Weak | rest | P05 (reads, does not buy), P16, P19, P20, P15 (claim units without values engagement), P11 / P31 (natural_ingredients no longer counts) |

Context fires for all 26 members.

**P03 (designed HS01 / HS04 ambiguous):** 6 of 10 are members of both. The other 4 also moved to smaller packs, so their
spend fell and M2 (routine kept, spend not falling) fails: they read HS01 with HS04 as a partial alternative, are no longer
ambiguous, and may enter the HS01 audience. The rule was kept as approved; P03's test expectations were widened to match.

**Side effects:** HS05 +2 possible (P33, generic HS05 rules; goes with HS05's definition card). Other use cases unchanged.
Pandas ranker: 100% agreement (2,780 rows). Tests: 944 pass.

**Curated table map:** `data_model/use_case_mapping/curated_table_use_case_map.csv` (and the matrix) is generated again, by
`scripts/build_curated_table_use_case_map.py` from the evidence and downstream lineage (run after `audit_lineage.py` and
`audit_downstream_lineage.py`). It now covers every rule, with `definition_role` and `definition_group`; HS06's social-talk rule
now points at `social_theme_monthly` (was the Trends table). Customer stories regenerated.

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS04 had customers at levels 1–3 and 6–8 (two at 6). Three
profiles (15 customers) fill levels 5, 6 and 9.

| Profile | Story | Must-haves | HS04 level |
|---|---|---|---|
| P68 Values Switcher, Buying Less | social posts on cocoa farming move the gift packs to sourced Roast Almond; reads, asks care, declares sustainability — but orders fall from 6 to 4 (below 75%: routine not kept; above half: not a hesitation) | M1 M3, no M2 | **5** (86) |
| P69 Values Reader, Fewer Orders | the same switch and reading from search and the newsletter; never asks or declares; orders 6 → 4 | M1 M3 (web), no M2 | **6** (52) |
| P70 Values Article Reader | a newsletter member reads about cocoa sourcing; never bought online | M3 only (web) | **9** (33.7) |

**Result:** level 1: 10 · 2: 16 · 3: 3 · 4: 0 · 5: 5 · 6: 7 · 7: 17 · 8: 173 · 9: 5 · X: 14.

**Level 4 cannot be reached for HS04.** Qualifying needs two order signals (claim shift, routine kept) and one more
source; the thinnest case — orders plus values reading on the web, no strengthener — scores about 60.2 (orders are
always linked by the Salesforce contact, web at best by login or cookie, 0.90–0.95), just inside level 3.

**Side effects:** small and within the weak levels (HS01 P16 2 and P39 1 customer 6/7 → 8; HS04 four customers
10 → 8, one 8 → 7). The new customers read as category exit (X) for HS02 where the Fruit & Nut family of gift packs
stops. Pandas ranker: 100% agreement (4,640 rows).
