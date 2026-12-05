# HS03 — how a customer is mapped to "A new routine is taking hold"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01 and HS02 (definition card in `hs_evidence_catalog.csv` + `use_case_definition.json`).
Target: about 20 strong customers (10–30), from realistic profiles; new customers may be added.

## 1. What the brief asks for

- **Question:** which weak, repeated behaviours indicate that consumers are privately trying on a new routine or identity?
- **Consumer question:** "Is this something I actually do, or only something I am interested in?" Need UN01 Identity Confirmation; brand act AU01 Identity Affirmation.
- **Expected finding:** a cohort moving from curiosity toward self-recognition, not yet committed to the products or brands of the routine.
- **CQ 3 answer rule:** **lifestyle response** grows (content qualifies the lifestyle), while the product side (benefit, brand, category, product) is still open. Lifecycle is associated with it.
- **Evidence by source:**
  - Web: repeated educational-content sequences, saved content, comparison and return visits without purchase.
  - Orders: sparse or exploratory purchases across several brands or formats, not established loyalty.
  - Salesforce: a valid customer link lets the system observe progression over time, not infer identity from one session.
  - Trends and Sprinklr (context): sustained beginner / starter / routine searches; first-person "trying, starting, consistency", "for people like me".
- **Keep out:** "high-protein snacks are trending". Require **repeated behaviour and self-identification** before inferring an emerging identity.

## 2. How HS03 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | **0** | — |
| Good | 10 | P11 Routine Builder (all medium confidence) |
| Possible | 5 | P02 3, P06 2: noise |

Why no strong case: strong needs three personal sources, and HS03 evidence comes from web and orders only. The
Salesforce link (anonymous → known) is labelled as web evidence, and nothing reads self-identification.

| Rule | Fires for | Discriminates? |
|---|---|---|
| WEB_REPEATED_LEARNING (core) | 12: P11 10, P06 2 | Yes (P06 is the HS08 restarter) |
| ORD_EXPLORATORY (core) | 13: P11 10, P02 3 | Mostly |
| WEB_QUESTIONS | 10: P11 | Yes |
| IDENTITY_PROGRESSION | 10: P11 | Yes |
| WEB_FROM_SELF_CARE_POST | 21: P12 10, P11 9 | No: the one-off browser arrives from posts too |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | **Self-identification** (brief keep-out) is not read: no declared routine, no evidence of "this is me" | The keep-out can't be enforced; repeated reading alone could qualify |
| G2 | The Salesforce link counts as web | At most two sources: no strong case possible |
| G3 | Only one positive profile (P11 skincare starter) | 10 customers, all good |
| G4 | No separator from HS08 (restart after a lapse): a routine that existed before is not new | P06 reads as an HS03 candidate |
| G5 | Lifecycle (CQ 3) is not linked | Life stage exists in the profile but is not shown with the routine |
| G6 | No HS03 market context: no beginner / starter keywords in Trends; Sprinklr has self-care talk but no "starting" language | Context column empty |
| G7 | Benefit for beauty (CQ 3 benefit edge): the beauty claims already map to `self_care` in the benefit lookup | Covered since HS01; shown, not counted |

## 4. Proposed definition card

A customer is an **HS03 member** when all three must-haves hold and no disqualifier does.

**Must-haves**

| Code | Ontology | Rule (window, Aug–Oct) |
|---|---|---|
| M1 Repeated learning | lifestyle response, content | Routine content in ≥ 3 distinct weeks of the window (repeated, not one burst) |
| M2 Product side open | brand / product not settled | Exploratory purchases: ≥ 2 new sub-brands or formats and no repeat SKU |
| M3 Self-identification | consumer (identity) | Declares the routine in the preference centre in the window (new zero-party value `skincare_routine`), **or** an anonymous interest became a known customer (Salesforce link), **or** first-person how-to questions |

**Strengtheners:** beginner / how-to content levels; arrival from self-care posts; questions.

**Disqualifiers**

| Code | Rule | Points to |
|---|---|---|
| X1 Settled repeat | ≥ 3 repeat-SKU lines in the window | Loyalty, not a forming routine |
| X2 Trials returned | ≥ 2 units returned as not suiting | Exploration that is not becoming a routine |
| X3 Routine already established | routine content in ≥ 3 weeks of the baseline too, with routine purchases | HS08 (restart) or settled |

**Separators:** HS08 wins when the routine existed before and lapsed (gap then return); HS06 wins when the behaviour is led by social validation of a niche (wellness market rising) rather than self-identification; HS10 wins when a recorded life event drives it.

**Context only:** Trends beginner / starter routine searches rising; Sprinklr self-care talk in the customer's market. **Lifecycle** (life stage) is shown with each member.

**Sources counted:** web, orders, care, profile and **identity** (the Salesforce link). Confidence high = 3+ of them.

## 5. Decisions needed

1. **Self-identification as a must-have (G1):** add a zero-party preference value `skincare_routine` ("I'm building a routine") to the preference centre, and accept the anonymous → known link or first-person questions as alternatives. Recommended: it is the brief's keep-out.
2. **Salesforce identity as its own source (G2):** relabel identity progression from web to `identity`. Recommended: the brief lists Salesforce separately for HS03.
3. **Scope stays beauty, plus new profiles (G3):** HS03 stays a beauty routine (skincare, sun care), as generated; the deck's food-or-beauty question stays open. New positives:
   - **P30 Sun-Care Starter** (6): starts a daily SPF habit: weekly sun-care reading, tries Clear Face SPF 30 then Ultra Sheer SPF 55, declares the routine, arrives from #SunCare posts.
   - **P31 Serum Beginner** (6): an existing customer (known, no anonymous history) learning to layer a serum: how-to content over many weeks, tries Hydro Boost then Rapid Wrinkle Repair, asks how-to questions, declares the routine.
   - A partial-pattern negative from P12 (one-off browser) and P06 (restarter) already exists.
4. **HS08 separator and X3 (G4).** Recommended.
5. **Market context (G6):** add beginner / starter routine keywords to Trends (theme `routine_start`), context only. Recommended.

**Expected result:** P11 10 (now strong: web, orders, identity), P30 ~6 and P31 ~6 members, about 18–22 strong. P12 none (one burst), P06 → HS08, P02 none.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Self-identification | New zero-party value `skincare_routine` on `Contact.Declared_Preferences__c` (contract, raw schema, profile attribute catalogue). M3 = declared routine in the window (`HS03_PROFILE_DECLARED_ROUTINE`) **or** anonymous → known (`HS03_IDENTITY_PROGRESSION`) **or** first-person how-to questions (`HS03_WEB_QUESTIONS`) |
| Identity as a source | `HS03_IDENTITY_PROGRESSION` has `evidence_source = identity` (the Salesforce link). `use_case_definition.json` lists the personal sources: orders, web, care, profile, identity |
| Rules | M1 `HS03_WEB_REPEATED_LEARNING` (routine content in ≥ 3 weeks); M2 `HS03_ORD_EXPLORATORY`; strengtheners self-care post arrivals and beginner content (new `HS03_WEB_BEGINNER_CONTENT`); disqualifiers settled repeat, trials returned and new `HS03_COUNTER_ESTABLISHED` (routine content in ≥ 3 baseline weeks and ≥ 2 beauty units: not new); separators HS08, HS06, HS10 |
| Indicator | `beauty_units` (purchase mix, category = beauty) |
| Context | Trends theme `routine_start` (skincare routine for beginners, how to start a skincare routine, daily sunscreen habit, serum for beginners), rising in the US; rule `HS03_MARKET_ROUTINE_START`, shown, never counted. Sprinklr beauty talk is all self-care (no change to read), so there is no social context rule |
| Profiles | P30 Sun-Care Starter (6: a snack customer starting a daily SPF habit, two sunscreens tried, routine declared). P31 Serum Beginner (6: one sunscreen before, then routine and serum how-to, questions, serums tried, routine declared) |

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **22** | P11 Routine Builder 10 (web, orders, identity), P30 6 and P31 6 (web, orders, profile) |
| Excluded | 7 | P06 5 (routine already established: HS08 restarter), P14 2 |
| Weak / none | everyone else | P12 One-off Browser (no repeated learning), P06 others |

Was 0 strong and 10 good. Context fires for all 22 members.

**Side effects:** HS08 gains 2 strong (P06 is no longer pulled towards HS03) and 12 possible (P30 and P31: beginner content
matches HS08's generic rules). These go when HS08 gets its definition card. All other use cases are unchanged.

**Independent check:** `scripts/rank_use_case_customers_pandas.py` re-derives every tier, score and rank from the curated
layer in pandas: 100% agreement (2,680 rows); `datagen/tests/test_rank_pandas.py` keeps it that way. Tests: 914 pass.
