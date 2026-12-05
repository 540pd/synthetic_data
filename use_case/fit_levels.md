# Fit levels 1–10 — how a customer is placed for a use case

Status: **implemented** (2026-12-05). Replaces strong / good / possible as the primary classification; the tier is kept
as a summary of the level. Code: `scripts/use_case_levels.py`; weights and thresholds:
`data_model/signal_model/use_case_levels.json`.

## 1. The rule

The use case's definition card decides the **band**; the **evidence score** places the customer within it.

| Level | Band | Within the band |
|---|---|---|
| **1** | Qualifies: every must-have group met, no disqualifier | evidence score ≥ 80 |
| **2** | Qualifies | 70–80 |
| **3** | Qualifies | 60–70 |
| **4** | Qualifies | < 60 |
| **5** | Candidate: the use case's core must-have groups met | ≥ 55 |
| **6** | Candidate | < 55 |
| **7** | Partial: two must-have groups, not the core pair (or a candidate explained by a neighbour use case) | — |
| **8** | Partial: one must-have group | ≥ 35 |
| **9** | Partial: one must-have group | < 35 |
| **10** | No must-have group met (supporting evidence at most) | — |
| **X** | Excluded: a disqualifier fired — another explanation; shown with the reason, not ranked | — |

**Evidence score (0–100)**

| Part | Points | Measure |
|---|---|---|
| Hidden signals (depth) | 40 | The use case's must-have and strengthener rules that fired (must-have 1, strengthener 0.5), as a share of the use case's own |
| Sources (breadth) | 30 | Distinct personal sources of those signals (web, orders, care, profile, identity), capped at 4 |
| Signal quality | 30 | Mean over the fired signals of: kind (declared profile 1.0 > care 0.9 > orders 0.85 > web 0.7) × identity link (best `match_confidence` of the customer's ids observed in that source system) × rule strength (core 1.0, supporting 0.8) |

Market context and disqualifiers are not personal evidence and do not count. The weights are judgement calls, kept in
config to tune against real data and campaign response.

**Tier (summary, for existing users):** 1–2 strong, 3–4 good, 5–6 possible, 7–9 weak, 10 and X not_a_fit.
**Rank within a use case:** level, then evidence score, then customer_id.

## 2. Where it shows

| Output | Columns |
|---|---|
| `data/use_case/use_case_customer_fit.csv` | `fit_level`, `fit_level_reason`, `fit_score` (= evidence score), `evidence_score`, `score_depth`, `score_breadth`, `score_quality`, `signals_fired`, `fit_tier` |
| `data/use_case/customer_fit_matrix.csv` | `best_fit_level`, `second_fit_level`, `use_cases_qualifying`, `HSxx_level` |
| `data/use_case/use_case_fit_summary.csv` | `level_1` … `level_10`, `level_X` |
| `data/use_case/use_case_customer_fit.xlsx` | Fit level column (coloured), score parts; Summary counts per level |
| `data/curated/use_case/customer_use_case_map.csv` | `fit_level` (members and candidates: 1–6) |
| `scripts/rank_use_case_customers_pandas.py` | Independent pandas implementation; 100% agreement on level, tier, score and rank |

## 3. Thin-evidence customers added

Every positive profile was built to fire almost all of its signals, so levels 3–6 were nearly empty. Six profiles
(31 customers) show the same patterns with fewer traces, as real customers do:

| Profile | From | What is missing | Lands at |
|---|---|---|---|
| P46 Quiet Pack Downsizer | P29 (HS02) | no care complaint | HS02 level 3 |
| P47 Private Routine Builder | P30 (HS03) | never declares the routine; searches questions instead | HS03 level 3–4 |
| P48 Quiet Values Switcher | P32 (HS04) | values never declared | HS04 level 3; 2 users level 6 (spend fell: routine not kept) |
| P49 Unsure Zero-Sugar Trier | P37 (HS06) | no declaration, no questions | HS06 level 5 |
| P50 Silent Weigher | P42 (HS09) | no question to care | HS09 level 3 |
| P51 Empty Nest, New Treat | P44 (HS10) | no care, and chocolate gives way to Oreo (category not kept) | HS10 level 5 |

**HS03: every level filled.** Seven more profiles (P52–P58, 35 customers) place HS03 customers at every level 1–9
and on both of its untested disqualifiers; see `use_case/HS03_customer_mapping.md` §7.

**HS06: every level filled.** Five more profiles (P59–P63, 25 customers) fill levels 1, 3, 4 and 6; see
`use_case/HS06_customer_mapping.md` §7.

**HS02: levels filled.** Four more profiles (P64–P67, 20 customers) fill levels 2, 5, 6 and 9. Level 4 cannot be
reached for HS02: four must-haves over three sources put anyone who qualifies at about 62 or more (level 3); see
`use_case/HS02_customer_mapping.md` §7.

**HS04: levels filled.** Three more profiles (P68–P70, 15 customers) fill levels 5, 6 and 9. Level 4 cannot be
reached for HS04 either: the thinnest qualifying case (two order signals and web) scores about 60.2; see
`use_case/HS04_customer_mapping.md` §7.

**HS10: levels filled.** Two more profiles (P71–P72, 10 customers) fill levels 3 and 6. Level 9 cannot be reached for
HS10: its must-haves come only from high-quality sources (profile, care, orders), so one group alone scores about 36
or more (level 8); see `use_case/HS10_customer_mapping.md` §7.

**HS07: every level filled.** Three more profiles (P73–P75, 15 customers) fill level 4 and thicken 5 and 6; see
`use_case/HS07_customer_mapping.md` §7.

**HS08: every level filled.** Three more profiles (P76–P78, 15 customers) fill levels 4 and 5 and thicken 6; see
`use_case/HS08_customer_mapping.md` §7.

**HS05: levels 1–6 filled.** Two profiles (P79–P80, 10 customers) fill levels 4 and 5; a control group of ten
steady buyers (P81) keeps the seasonal baseline for favourite-category orders at 0, which the new decliners had tipped;
see `use_case/HS05_customer_mapping.md` §7.

**HS09: levels 1–6 filled.** Two profiles (P82–P83, 10 customers) fill levels 4 and 5; the steady control P81 grows
to 20 to hold the seasonal baseline; see `use_case/HS09_customer_mapping.md` §7.

**HS01: every level filled.** One profile (P84, 5 customers) fills level 5; see `use_case/HS01_customer_mapping.md` §7.
Every use case now has customers at every level it can reach. Three levels cannot be reached by construction: level 4
for HS02 and HS04 (a member's minimum evidence is above 60) and level 9 for HS10 (its must-haves never come from the web).

## 4. Result (549 customers)

| Use case | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | X |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HS01 Indulgence is being renegotiated | 7 | 11 | 8 | 7 | 5 | 32 | 43 | 160 | 8 | 172 | 96 |
| HS02 A familiar ritual no longer fits | 19 | 5 | 18 | 0 | 5 | 11 | 18 | 31 | 5 | 297 | 140 |
| HS03 A new routine is taking hold | 5 | 22 | 5 | 1 | 5 | 5 | 5 | 5 | 5 | 475 | 16 |
| HS04 Values are entering everyday choice | 10 | 16 | 3 | 0 | 5 | 7 | 22 | 204 | 5 | 258 | 19 |
| HS05 An old favourite is being reconsidered | 19 | 5 | 3 | 5 | 6 | 5 | 67 | 117 | 4 | 220 | 98 |
| HS06 A niche behaviour is becoming normal | 5 | 20 | 5 | 5 | 5 | 5 | 12 | 37 | 52 | 388 | 15 |
| HS07 Tradition is adapting | 12 | 6 | 4 | 5 | 8 | 7 | 165 | 119 | 6 | 178 | 39 |
| HS08 An aspiration is hard to sustain | 5 | 9 | 6 | 5 | 5 | 6 | 84 | 73 | 187 | 128 | 41 |
| HS09 A trade-off is preventing commitment | 15 | 5 | 5 | 5 | 5 | 7 | 6 | 26 | 90 | 106 | 279 |
| HS10 A life transition changes category expectations | 18 | 2 | 5 | 2 | 5 | 5 | 154 | 176 | 0 | 143 | 39 |
| **All** | **115** | **101** | **62** | **35** | **54** | **90** | **576** | **948** | **362** | **2365** | **782** |

Use cases whose evidence is mostly what people browsed (HS03, HS06) top out at level 2: the scale shows how much each
use case's evidence can be trusted, not only how much of it there is.

## 5. Next (second pass)

- **Margin:** how far above its threshold a signal is (3 care questions vs exactly 1).
- **Persistence:** a signal seen in all three window months vs once.
