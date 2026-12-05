# HS08 — how a customer is mapped to "An aspiration is hard to sustain"

Status: **implemented in the main layers** (2026-12-05); all five decisions in §5 approved, result in §6.
Same method as HS01–HS07. Target: about 20 strong customers (10–30), from realistic profiles.

## 1. What the brief and the deck ask for

- **Question (brief summary, CQ 8 slide):** where does disengagement reflect a need to restart rather than abandonment? Need UN08 Renewal & Reignition; brand act AU06 Recommitment / Restart. The brief has no detailed §4 scenario for HS08.
- **CQ 8 answer rule:** "Stability or increase in **Brand** or **Lifestyle** engagement with decreased **Purchase** plus **Category** or **Product** engagement."
- **CQ 8 ontology (slide 8):** engagement quantifies product, category, product type, brand, lifestyle and campaign responses; purchase is a subclass of engagement; campaigns and content are qualified by lifestyle.
- **Reading:** buying (and looking at the products) falls away — a lapse — while the customer keeps engaging with the brand or the lifestyle behind it (routine content, the brand's emails and campaigns). The aspiration is still there; what is missing is a way back. Abandonment is the opposite: purchase and every kind of engagement fall together.

## 2. How HS08 is mapped today

| Result | Customers | Profiles |
|---|---|---|
| Strong | 10 | P06 Restarter (orders + web) |
| Possible | 39 | P11 10, P08 10, P30 6, P31 6, P12 3, P02 2, P13 2: noise |

| Rule | Fires for | Discriminates? |
|---|---|---|
| ORD_GAP_AND_RETURN (core: 2+ empty months, then an order) | 24: P06, P08 10 (seasonal), P02, P13 | Partly: summer replenishment looks the same |
| WEB_RETURN_TO_BASICS (core: beginner content ≥ 2) | 35: P06, P11, P30, P31 (HS03 beginners), P12 | No: first-time beginners read it too |
| ORD_SIMPLER_REENTRY | 14 | Mostly |
| COUNTER_DISCOUNT_RETURN | 0 | — |

## 3. Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | CQ 8's "brand or lifestyle engagement holds while purchase falls" is not read; the rules only see a gap and a return | Seasonal top-ups (P08) and first-time beginners (HS03) read as candidates |
| G2 | No separation from HS03 (new routine) | 22 HS03 customers are HS08 candidates |
| G3 | A lapse without a return yet (the moment a restart is needed) is not read | Misses customers before they come back |
| G4 | Two personal sources (web, orders) | No strong case possible under the definition method |
| G5 | One positive profile (P06, beauty) | 10 strong |

## 4. Proposed definition card

**Must-haves**

| Code | Ontology | Rule (baseline vs window) |
|---|---|---|
| M1 Purchase falls away | purchase / product response | A lapse: 2+ empty months then a return (existing), **or** window orders ≤ 50% of a baseline of ≥ 2 |
| M2 Brand or lifestyle engagement holds | lifestyle / brand / campaign response | Content views (routine, recipes, nutrition, sourcing…) in the window ≥ 2 and ≥ 75% of the baseline, **or** brand campaign visits (newsletter, brand posts) in the window ≥ 2 and ≥ 75% of the baseline |
| M3 Restart, not abandonment | consumer renewal | Return-to-basics content (beginner ≥ 2, existing), **or** a simpler / smaller re-entry purchase after the lapse (existing), **or** a question to care about getting back to the product |

**Candidate (HS08-specific):** M1 **and** M2 (CQ 8: purchase falls while brand / lifestyle engagement holds).

**Disqualifiers:** the return is bought with a discount (existing); seasonal replenishment: the same SKU again after the gap with no content in the window (P08).

**Separators:** HS03 (no prior routine: a first-time beginner, not a restart); HS05 (the favourite is still bought, only less, and the attachment is to it); HS10 (a recorded life event explains the lapse).

**Context only:** none new (the routine / category Trends themes already present are shown).

## 5. Decisions needed

1. **M2 = content or brand-campaign engagement holding** (raw window vs baseline, 75%, as HS04 / HS05). Recommended: CQ 8's "brand or lifestyle engagement stable or increasing".
2. **M1 includes a lapse without a return yet** (orders ≤ 50%), so the restart need is found before the customer comes back. Recommended.
3. **Third source: a question to care** about restarting as an M3 alternative; P06 gains it for some users. Recommended.
4. **New positive profiles to reach ~20 strong:**
   - **P40 Gym Restarter** (5): CLIF Builders every month for training; an injury stops it for two months, but they keep opening the brand newsletter and reading nutrition content; they come back with the 6-pack instead of the 12-pack and ask care which bar suits getting back into training.
   - **P41 Weekend Baker on a Break** (5): Oreo for weekend baking every month; a busy spell stops the orders (no return yet) while they keep reading recipes and opening the newsletter, and save a beginner baking guide.
5. **P08 Seasonal Pauser becomes a negative control** through the seasonal-replenishment disqualifier. Recommended.

**Expected result:** P06 ~10, P40 5, P41 5, about 20 strong. P07 (real abandonment) none; P08 excluded (seasonal); P11 / P30 / P31 → HS03; P15 / P34 / P35 → HS05.

## 6. Implemented — result on the main data

**What changed**

| Area | Change |
|---|---|
| Signals | `customer_web_activity_monthly.brand_campaign_sessions` (visits from the brand's own campaigns: monthly newsletter, brand social posts). Indicators `brand_campaign_sessions`, `web_content_views` |
| Rules | M1 `HS08_ORD_GAP_AND_RETURN` (unchanged), new `HS08_ORD_LAPSED` (orders at most a third of a baseline of ≥ 2, no return yet). M2 new `HS08_WEB_LIFESTYLE_HELD` (content views ≥ 2 and ≥ 75% of baseline), `HS08_WEB_BRAND_HELD` (brand campaign visits, same test). M3 `HS08_WEB_RETURN_TO_BASICS`, `HS08_ORD_SIMPLER_REENTRY` (both existing), new `HS08_CARE_RESTART_QUESTION` (a product question to care). Disqualifiers discount return (existing), new `HS08_COUNTER_SEASONAL` (same SKU again after the gap, no content), `HS08_COUNTER_RESTRICTION` (cutting-back content ≥ 2), `HS08_COUNTER_SERVICE_FAILURE` (≥ 2 service failures on the favourite) |
| Candidate / separators | Candidate = M1 + M2. Neighbours HS03, HS05, HS10 |
| Generator | Phase option `order_months` (orders only in these months; visits go on: a lapse); a beginner baking page (`/recipes/baking-basics-for-beginners`, drawn only by phases that ask for beginner content); constraint metric `content_views` |
| Profiles | P06 Restarter: a care question for some users; its routine reading holds through the lapse (constraint). P08 Seasonal Pauser: now a negative control (seasonal disqualifier). P40 Gym Restarter (5: CLIF 12-packs monthly; injured two months, still reading and opening the newsletter; back with the 6-pack; asks care). P41 Weekend Baker on a Break (5: Oreo family packs for baking; one order in three months; still reading recipes, now beginner baking basics; asks care) |

**Three changes from §4, made while implementing**

1. **Lapse = at most a third of the baseline, not half.** At half, HS05's favourites bought less but kept (P15, P34: 0.44 of baseline) read as HS08 lapses and golden named HS08 as their primary reading. Real lapses sit at 0.17–0.25.
2. **Two more disqualifiers:** cutting back (P02 restriction: the lapse is a diet, not a pause) and repeated service failures (P20: the service explains the lapse). Without them they were 9 noise candidates.
3. **Golden:** P08's expectation is now `hs08_status: counter` (it was the ambiguous partial case).

**Result**

| Level | Customers | Profiles |
|---|---|---|
| Member, strong | **14** | P40 5, P41 5, P06 4 (web, orders, care) |
| Member, good | 6 | P06 (no care question: web and orders only) |
| Candidate | 1 | P27 |
| Excluded | 32 | P08 10 (seasonal), P02 10 (restriction), P20 10 (service failures), P01 1, P28 1 |
| Weak | rest | P07 Drifting Away (lapse with no engagement held: abandonment), P11 / P30 / P31 (HS03 beginners: no lapse) |

Was 10 strong, 39 possible. 20 members in all.

**Side effects:** HS05 +8 good and HS02 +1 good are P40 / P41 customers who also read as those use cases (alternative readings; their primary is HS08). HS04 +2 strong (P03): their orders are unchanged, but `direction(spend_total)` is seasonally adjusted across the whole population and the ten new lapsing customers moved it. Other use cases unchanged. Pandas ranker: 100% agreement (3,180 rows). Tests: 1,069 pass.

## 7. Every fit level filled (2026-12-05)

Under the 1–10 fit levels (`use_case/fit_levels.md`), HS08 had no customer at levels 4 and 5, and one at 6. Three
profiles (15 customers) fill them.

| Profile | Story | Must-haves | HS08 level |
|---|---|---|---|
| P76 Quiet Restarter | the monthly CLIF 12-pack stops in August and September; coffee-break ideas still read (from search, not the newsletter); back in October with the smaller 6-pack, twice; nothing asked | M1 (gap and return) M2 (lifestyle held) M3 (simpler re-entry), one signal each, orders and web | **4** (55.8) |
| P77 Brand Fan, Back Again | the same lapse, the same reading and newsletter visits, but back in October with the same 12-pack: nothing marks a restart | M1 M2, no M3 | **5** (55.8–60.6) |
| P78 Lapsed Newsletter Clicker | the 12-pack stops altogether; they still click through from the newsletter without reading anything | M1 (lapsed) M2 (brand held), one each | **6** (49.2) |

**Result:** level 1: 5 · 2: 9 · 3: 6 · 4: 5 · 5: 5 · 6: 6 · 7: 73 · 8: 64 · 9: 182 · X: 39.

**Profile details, found on the way:**
- A gap needs two empty months before the return, so P76 comes back with two orders in October: one order would
  also be "lapsed to a third" (3 → 1), a second M1 signal that lifts the customer to level 3.
- A web order's traffic source is the phase default, so baseline web orders from the newsletter count as brand
  campaign visits: P78 clicks through twice a month in the window to hold that count.
- All food content is a treat / occasion theme, so a lapse with reading held is also HS05's "favourite bought less,
  attachment kept". P77 is kept out of HS05 membership by no care contact and few looks at the favourite without
  buying (CLIF is in the chocolate category); it stays an HS05 candidate (level 6), which does not demote HS08.

**Side effects:** P76 reads as an HS02 member (level 3: the 12-pack gives way to a 6-pack, brand kept; an
alternative reading, as for P40); P77 as HS02 / HS05 candidates; P78 is excluded from HS04, HS05, HS07 and HS10
(category exit). Population effects: five HS04 customers move (P03 7 → 2, P14 8 → 7, P23 / P45 / P66 10 → 8).
Pandas ranker: 100% agreement (5,040 rows).
