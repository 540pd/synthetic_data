# HS01 — how a customer is mapped to "Indulgence is being renegotiated"

Status: **implemented in the main layers** (2026-12-05); decisions in §5 approved, result in §6.
Data: main layers (`data/curated`, 230 customers). `data/curated_modified` is not touched.

Sources: `CPG Golden Signal Brief v6.docx` §4.1 and §5; `HS01.jpeg` / `CQ1-3_ontologies.md` (CQ 1);
`data_model/signal_model/hs_evidence_catalog.csv` (current rules); `data/curated/use_case/customer_use_case_map.csv`.

## 1. What the brief asks for

- **Question:** how are consumers reconciling enjoyment with changing expectations of wellness?
- **Consumer question:** "Can enjoyment still belong in the way I want to live?" Need UN06 Values Alignment; brand act AU02 Permission Granting.
- **CQ 1 answer rule:** the **category response** is stable or changing (the customer keeps buying treats), while the **benefit response** changes (from pleasure towards balance or portion control).
- **Evidence by source:**
  - Orders: continued treat buying with changing frequency, pack mix or co-purchase, not a simple category exit.
  - Web: repeated movement between indulgence, serving/occasion and nutrition content; return visits without a settled path.
  - Pega: portion or suitability questions (only with other evidence).
  - Trends and Sprinklr: market context, "not proof that a known individual holds a belief".
- **Keep out:** "consumers want lower-sugar cookies" must not be the answer.
- **Validation (§5):**
  - at least 2 corroborating sources per inference;
  - 15–25 positive customers, 10–15 partial-pattern negatives, 5–10 ambiguous cases;
  - an evidence threshold fixed before tuning.

## 2. How HS01 is mapped today

The fit score blends 11 yes/no rules (3 core, 6 supporting, 2 counter). Strong or good = member; possible = candidate.

| Result | Customers | Profiles |
|---|---|---|
| Member | 20 | P01 Mindful Treater (10, strong), P03 Treat & Values Juggler (10, good; HS01/HS04 ambiguous by design) |
| Candidate | 53 | P09 Ritual Adapter (HS02) 10, P15 Fading Favourite (HS05) 10, P10 Promo Pack Switcher 8, P20 Service-Hit 8, P18 Anonymous Explorer 8, P14 4, P17 3, P16 2 |
| Out | — | P02 Cutting Back (negative control): category exit, as intended |

The members are right. The 53 candidates are mostly noise: none of them is an HS01 customer.

How often each rule fires, out of 230 customers:

| Rule | Fires for | Discriminates? |
|---|---|---|
| MARKET_BALANCE_RISING (Trends) | 178 customers, 18 profiles | No: fires for everyone in the market |
| SOCIAL_BALANCE_TALK (Sprinklr) | 166, 18 profiles | No: market-level |
| WEB_UNSETTLED_RETURNS | 165, 19 profiles | No: 3 return visits with ≤ 50% conversion is common behaviour |
| ORD_CONTINUED_TREATS | 149, 15 profiles | No on its own; it is the category-response half of the answer |
| ORD_PACK_MIX (core) | 40, 6 profiles | Partly: P09 (HS02) and P10 (promotions) also rise 8–10/10 |
| WEB_THEME_MIX (core) | 49, 7 profiles | Yes, mostly |
| ORD_CO_PURCHASE (core) | 18, 6 profiles | Yes |
| PROFILE_DECLARED_BALANCE | 10, P01 only | Yes, but zero-party and weak |
| WEB_QUESTIONS | 37, 5 profiles | Partly |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | Trends and Sprinklr count as personal evidence (a source in convergence) | Inflates candidates; breaks the brief's "context, not proof" rule |
| G2 | Unsettled returns and continued treats fire for most customers, but add to the score | Inflate candidates |
| G3 | No promotion disqualifier | P10's promotion-driven small packs read as a pack-mix shift |
| G4 | No separator from HS02: pack mix rises for HS02's P09 too | HS01 and HS02 settled by score order (P26 in curated_modified showed it) |
| G5 | No substitution disqualifier: a customer who *replaces* treats with zero-sugar or better-for-you products can still qualify through co-purchase | Risks the brief's keep-out ("lower-sugar cookies") |
| G6 | Pega portion and suitability questions are not an HS01 rule in the main layer (only in curated_modified) | Brief's Pega evidence is missing |
| G7 | "Changing frequency" from the brief is not used | Partial coverage of the orders evidence |
| G8 | The **benefit response** of the CQ 1 ontology is not measured in the main layer. Benefits (balance, portion control, pleasure) exist only in curated_modified; the real claims (zero_sugar, wholegrain, high_protein, …) now in main are not mapped to benefits | The answer rule can't be shown directly |
| G9 | Yes/no rules: the size of the shift (`customer_signal_change.excess_change`) is ignored | Can't rank or explain strength |
| G10 | Thresholds are generic, not fixed from the brief before tuning | Fails §5 "evidence threshold recorded before tuning" |

## 4. Proposed definition card

A customer is an **HS01 member** when all three must-haves hold and no disqualifier does.

**Must-haves (personal evidence only)**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Category kept | category response | Treat (indulgent) units in the window ≥ 50% of baseline, and ≥ 2 treat orders in the window |
| M2 Benefit shift | benefit response | Portion-control share of treat units rises (small-pack share, excess change ≥ +0.20) **or** balance share rises (treats bought with a balance-benefit product, excess change ≥ +0.20) |
| M3 Corroboration | engagement | At least one non-order personal source: web theme mix (indulgence + balance/nutrition/portion content, ≥ 2 mixed sessions), **or** a portion/suitability care case, **or** declared balance with treats |

**Strengtheners** (raise confidence, never qualify): natural-language questions about treats or portions; return visits without a settled path; declared balance; a care case alongside web evidence.

**Disqualifiers**

| Code | Rule | Points to |
|---|---|---|
| X1 Category exit | treat orders stopped | — (P02) |
| X2 Restriction-led | restriction content > balance content and rising | — (P02) |
| X3 Substitution | treat units < 50% of baseline while better-for-you units rise | HS06 / cutting back; protects the keep-out |
| X4 Promotion-driven | ≥ 50% of window orders on promotion | HS02 decoy (P10) |

**Separators (when another use case also qualifies)**

| Neighbour | HS01 wins when | The other wins when |
|---|---|---|
| HS02 ritual no longer fits | balance shift or balance content present | family-pack decline + occasion content, no balance evidence |
| HS04 values entering choice | benefit shift is balance or portion | the shift is to sourcing claims (P03 stays ambiguous by design: both reported) |
| HS09 trade-off | purchases settled in the new mix | repeated cart adds without buying, alternating comparisons |

**Context only (shown, never counted):** Trends balance language rising and Sprinklr balance talk in the customer's market and category.

**Outputs per customer**

| Output | Definition |
|---|---|
| `qualifies` | true / false from M1–M3 and X1–X4 |
| `strength` | 0–1: mean of the M2 excess changes, capped at 1 |
| `confidence` | high = 3+ personal sources (orders, web, care, profile); medium = 2; low = 1 |
| `evidence` / `missing` | the must-haves met and not met, each with its brief requirement |
| `context` | the market signals for the customer's market and category |

**Expected result on today's data:**
- P01: 10 members.
- P03: 10 members, also HS04 (ambiguous).
- P02: excluded by X1 or X2.
- P09: excluded by the HS02 separator.
- P10: excluded by X4.
- P15, P20, P18 and the others: fail M2 or M3.

This gives 20 positives, 10 negatives and 10 ambiguous, matching the brief's §5 composition.

## 5. Decisions needed

1. **Benefit layer in main curated (G8):** map product claims and pack formats to benefits, like curated_modified:
   - zero_sugar, wholegrain, high_protein, slow_release_carbs, low_glycemic → balance;
   - single, mini → portion_control;
   - indulgent tier → pleasure.

   This makes the CQ 1 "benefit response" measurable. Recommended.
2. **Pega portion and suitability evidence (G6):** add the rule in main. The main P01 spec has no care cases today, so P01 would need some, as in curated_modified.
3. **Thresholds:** +0.20 excess change for M2; 50% for M1 and X3; 50% promotion share for X4. Fixed now, before tuning.
4. **Candidates:** keep a `candidate` level (must-haves partly met, no disqualifier), or show members only.

**Decided (2026-12-05):** all four as recommended. Candidates are kept but strict: M1 plus one other must-have, no disqualifier.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Benefit layer | `data_model/signal_model/benefit_lookup.csv` → `scripts/build_curated_benefit.py` writes `curated/reference/benefit_lookup`, `curated/commerce/product_benefit` (70 rows: claim, tier, pack → benefit) and `curated/signals/customer_benefit_monthly` |
| Rules | `hs_evidence_catalog.csv` has `definition_role` (must_have / strengthener / disqualifier / context) and `definition_group` (M1–M3). New rules: `HS01_ORD_CATEGORY_KEPT` (M1), `HS01_CARE_PORTION_QUESTIONS` (M3), `HS01_COUNTER_SUBSTITUTION` (X3), `HS01_COUNTER_PROMO` (X4). Pack mix and co-purchase now use `change(x)` ≥ +0.20 (excess change) |
| Care | New `customer_service_monthly.balance_questions` (enquiries comparing a treat with its lighter version, or about ingredients/nutrition; **not price**). Large-pack complaints are left to HS02 |
| Definition | `scripts/use_case_definition.py` + `data_model/signal_model/use_case_definition.json` (groups, strength scales, neighbours). Golden status, fit and the curated map read it; other use cases keep the generic score |
| Separators | A candidate whose neighbour use case (HS02, HS04, HS09, HS06) is supported reads `weak`, "explained by …"; a member that also fits a neighbour stays a member, overlap reported. Need state: on equal scores the use case whose required guardrail evidence fired (HS10's life event) ranks first |
| Profiles (from curated_modified, realistic counts) | P01 Mindful Treater (8: care comparison questions, abandoned carts, social visits, some small and better-for-you packs in baseline), P24 Chocolate Mindful Treater (5), P25 Gradual Rebalancer (5), P26 Family Rebalancer (4, HS02 boundary), P27 Wavering Treater (3, **now a partial-pattern negative**: treats fall below half while better-for-you rises = substitution) |
| Map columns | `customer_use_case_map` adds `qualifies`, `strength`, `evidence_confidence`, `must_haves_met`, `must_haves_missing`, `context_evidence` |

**Result (233 customers scored for HS01)**

| Level | Customers | Profiles |
|---|---|---|
| Member | 33 (18 strong, 15 good) | P01 8, P24 5, P25 5, P26 4 (positives, 22); P03 10 (also HS04: ambiguous by design); P14 1 (new parent also HS10, which stays primary) |
| Candidate | 15 | P15 5 and P20 5 (still buy treats + theme mix), P16 2, P19 2, P23 1 |
| Excluded | 60 | P02 10 (category exit / restriction), P10 10 and P17 10 (promotion-driven), P27 3 (substitution), P13 10, P14 9, P07 8 |
| Weak / none | 125 | everyone else, P09 (HS02) included: "explained by HS02" |

Was 20 members and 53 candidates; the 53 were mostly noise. Against §5: 22 positives (15–25), 10 + 1 ambiguous, and 33 partial-pattern negatives (P10, P09, P27).

**Notes**
- Context: market and social rules fire for all 33 members and are shown in `context_evidence`, never counted.
- Strength saturates (1.0) for most members at the 0.6 scale; P25 (gradual) reads 0.7. Re-scale only after review, not to fit the data.
- Other use cases: unchanged except side effects of HS01 no longer competing (HS10 P14 10/10 strong; HS05 P15 3 strong; one P26 user also HS02).
- Tests: 844 pass.

## 7. Fit levels filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS01's one empty level was 5: its candidates (category kept
plus one more group) were all thin, at level 6. One profile (5 customers) fills it.

| Profile | Story | Must-haves | HS01 level |
|---|---|---|---|
| P84 Balance in Mind, Same Basket | updates their preferences to "a balanced lifestyle, with treats" and asks care what is in their Oreo family pack, but the basket does not move: the same family pack twice a month in the app, before and after | M1 (category kept) M3 (care question, declared balance), no M2; profile, care and orders | **5** (66.2–66.9) |

**Result:** level 1: 7 · 2: 11 · 3: 8 · 4: 7 · 5: 5 · 6: 32 · 7: 43 · 8: 160 · 9: 8 · X: 96. Every HS01 level now has
customers.

**Why it lands at 5:** the intention is declared and voiced through three high-quality sources (profile, care,
orders), so the evidence score is well above the candidate line, but without a portion or better-for-you shift in
the basket (M2) it cannot be a member.

**Side effects:** P84 reads weakly elsewhere (levels 7–8) and is an HS09 exclusion (treat buying continues). It buys
steadily, so the population's seasonal baselines do not move; one borderline P03 customer flips in HS04 (2 → 7), as it
has with other rebuilds. Pandas ranker: 100% agreement (5,490 rows).
