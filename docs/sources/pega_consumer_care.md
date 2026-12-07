# Pega consumer care

> Snapshot of the "Pega consumer care" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Pega service requests are now a source (branch source/pega, decision OD18). Every case comes from a customer's own behaviour or segment, so consumer care strengthens HS05, HS02 and HS09 and adds counter-evidence for HS05 without changing any audience.

## How cases are generated

The extract holds 215 service requests (217 rows, including the export's two duplicate copies) in the client's Pega export format, plus status, resolved date, reopen count, first resolved and last reopened dates, resolution type, parent request, order reference, product SKU and consumer country. Cases are generated inside each customer's own draw (datagen/care.py), so cases, orders and refunds always agree.

| Kind | Who | Rule |
| --- | --- | --- |
| Credit cases | Any customer | Every credit raised by customer care (damaged, missing, wrong item, melted, stale) has its case, a few minutes to two hours before the refund, on the same order and product |
| Return requests | Beauty buyers | A beauty return handled by customer care starts as a return request |
| Segment patterns | From the profile spec | P15 Fading Favourite: a taste complaint about the favourite in the last baseline month. P09 Ritual Adapter: the family pack is too big, in the window. P13 Undecided Comparer: two or three comparison and ingredient questions in the window. P20 Service-Hit Shopper (new control): two or three delivery failures in the window, on different orders, each with its refund; the refund for the missing item never arrives, so that case is reopened |
| Background questions | Any customer | A small monthly chance (0.8%) of a product or price question |
| Not in the CRM | 12 retail consumers | Cases from people with no Contact; they stay unresolved |

Realism: 9.0% of online sales lead to a care contact, follow-ups included (benchmark R19, 1–10%), and 100% of customer-care credits have their case (R20).

## Use cases

Care adds four evidence rules (evidence source care) and keeps product disappointment apart from service failures: a taste change or white bloom is about the product; damaged, missing, wrong, melted or stale is about the order's journey.

| Rule | Use case | Strength | Fires when | Result |
| --- | --- | --- | --- | --- |
| HS05_CARE_FAVOURITE_QUALITY | HS05 An old favourite reconsidered | supporting | a taste or bloom complaint about the favourite category in baseline or window | P15: all 10 fire; HS05 stays supported with 3 supporting items (was 2) |
| HS02_CARE_LARGE_PACK_FIT | HS02 A familiar ritual no longer fits | supporting | a packaging complaint about a family or sharing pack | P09: all 10 fire; HS02 stays supported with 5 items (was 4) |
| HS09_CARE_COMPARISON_QUESTIONS | HS09 A trade-off preventing commitment | supporting | two or more product or price questions in the window | P13: all 10 fire; HS09 stays supported with 5 items (was 4) |
| HS05_COUNTER_SERVICE_FAILURE | HS05 (counter) | core | two or more service failures on the favourite category in the window | P20: all 10 fire; HS05 is counter, none joins the HS05 audience |

One rule was dropped while building: a service-failure counter for HS02 vetoed two genuine ritual adapters. HS02 is a change of format (family to small packs), which delivery problems do not explain, so only HS05, which is about buying less, has the counter.

No audience changed. A few low-confidence partial readings moved for other profiles, because the 10 new P20 customers shift the seasonal medians of four indicators.

## Feed checks and identity realism

Added 2026-11-26 so the feed behaves like a real Pega delivery.

**How consumers present themselves.** Care agents capture what the consumer gives, not the CRM record:

| Case | Rate | How it resolves |
| --- | --- | --- |
| Phone call, no email captured | 40% of calls | By phone alone (exact_phone) |
| A personal email that is not the CRM one | 8% | Through the phone on the same case (via_linked_record); the new email is learned. Without a phone it stays unresolved |
| Email typed with capitals | 6% | Lower-cased in harmonized (exact_email) |
| Email, chat, web or social contact with no phone | 30% of those | By email |
| The same request id twice, with another consumer's details | 2 rows | Export defect seen in the client's first sample: declared in the contract, quarantined at harmonize, reported |

To make this work, the Contact's primary phone is now an identifier (it was mobile only), and a case's email and phone link to each other in both directions. 197 of 215 cases resolve: 126 by email with a phone, 40 by email alone, 28 by phone alone, 3 through the phone with a different email. 18 stay unresolved: the 12 consumers not in the CRM and 6 with a different email and no phone. No case resolves to the wrong customer.

**Service failures count once per order.** A failure is a fact about the order, known from the care case, the refund, or both. It is counted once, in the month first seen, so a P20 customer whose case could not be tied to them still shows the failure through their refund.

**Plausibility rules for the feed:**

| Rule | Level | Check | Checked | Result |
| --- | --- | --- | --- | --- |
| PL21 | error | A case is closed after it was opened | 213 | pass |
| PL22 | error | A closed case (resolved or withdrawn) has a closed date and a resolution, No Action when withdrawn; an open or pending case has neither | 215 | pass |
| PL23 | error | The order reference is an existing Salesforce order | 94 | pass |
| PL24 | error | The product SKU exists in the catalogue | 215 | pass |
| PL25 | warning | A case about an order is opened after the order | 94 | pass |
| PL26 | warning | Every customer-care credit follows a complaint case on its original order | 76 | pass |
| PL27 | error | A follow-up names an existing parent request opened before it | 20 | pass |

No audience membership or use-case status changed.

## Lifecycle, more use cases and the activation guard

Added 2026-11-26.

**Case lifecycle.** Each case carries the Pega standard status it has on the extract date. Lifecycle draws use their own random stream, so orders and refunds did not move.

| Behaviour | Rule | In the extract |
| --- | --- | --- |
| Quality investigation | Taste and bloom complaints go to quality assurance with the lot: Pending-Investigation for 5–18 days | 12 investigated, closed after 5–18 days |
| Waiting on the consumer | 30% of return requests and packaging complaints: Pending-Customer for 1–4 extra days | Visible in longer resolution times |
| No reply | 10% of questions and packaging complaints: Resolved-Withdrawn after 7 days, resolution No Action | 6 cases |
| Replacement | Bloom is resolved by sending a replacement product | 1 case |
| Follow-ups | A complaint still open after 2 days is chased 35% of the time: a new request naming its parent (parent_service_request_id; curated service_case.parent_case_id; rule PL27) | 20 follow-ups |
| Compliments | Unprompted praise for the favourite (0.4% a month) plus P16's pattern; resolution No Action | 18 compliments |

A reopened case is now on the case itself (see Reopened cases below). The full history of status changes needs daily change-only extracts (realism gap G16), left for the incremental layer.

**More use cases from care.** Two supporting rules, from patterns in the segment specs:

| Rule | Use case | Fires when | Result |
| --- | --- | --- | --- |
| HS04_CARE_SOURCING_QUESTIONS | HS04 values-led switching | a sourcing, certification or recyclability question in the window | P04: all 10 fire |
| HS10_CARE_SUITABILITY_QUESTIONS | HS10 life transition | a question whether a product suits a young child, allergens or sensitive skin, in the window | P14: 9 of 10 fire; one asked from a personal email with no phone, so the case cannot be tied to them. HS10 stays supported for all 10 |

Compliments feed customer_360 (care_compliments_window) only: no use case reads praise, so they add no evidence. Supporting care evidence can be lost when identity fails, as in a real feed. Each spec now states how many users may lose it (identity_tolerance, 20%), and a test checks that every miss is explained by an unresolved case.

**Activation guard.** customer_360 now has has_open_complaint (a complaint open or pending), care_follow_ups_window and care_compliments_window. An audience member with an open complaint stays in the audience, because the reading is still valid, but is not activatable until the case closes. customer_audience.suppression_reason says why (anonymous, no_consented_channel or open_care_complaint). Today this holds back 1 of the 80 members (an HS02 ritual adapter).

**Verbatims.** Two to four sentences per reason, often naming the order number, with greetings and sign-offs that fit the kind of contact. 80% or more of the verbatims are distinct.

No audience membership or use-case status changed.

## Reopened cases

Added 2026-11-26. The extract stays one full load. Pega keeps the reopen on the case itself, so no change-only files are needed to see it.

**In raw.** Three new columns: service_request_reopen_count, service_request_first_resolved_on and service_request_last_reopened_on. A reopened case keeps its id; its status goes back to Open and, once fixed, to Resolved-Completed with the later resolved date.

| Behaviour | Rule | In the extract |
| --- | --- | --- |
| Background reopen | 6% of resolved complaints settled by a refund or replacement come back 3–10 days later (the fix never arrived) and are resolved again 1–3 days after | 3 cases (P05 melted, P14 and P15 stale) |
| P20 refund fails | The refund for the missing item never arrives: the consumer comes back and the case is reopened in the window (spec: reopened: true; constraints window.care_reopened_cases ≥ 1 and two delivery failures on different orders) | 14 cases (12 item missing, 2 damaged) |

All 17 were resolved again by the extract date. A reopened case that is still open shows status Open and is covered by has_open_complaint.

**Downstream.** Curated service_case has reopen_count, first_resolved_at and last_reopened_at. customer_service_monthly counts reopened_cases, and a reopened service failure counts once more, in the month it was reopened (the first fix failed), which adds to HS05_COUNTER_SERVICE_FAILURE. customer_360 has care_reopened_cases_window (11 customers: 10 P20, 1 P05).

| Rule | Level | Check | Checked | Result |
| --- | --- | --- | --- | --- |
| PL28 | error | A reopened case was first resolved after it was opened, reopened after that, and is resolved again after the reopen or open again | 17 | pass |
| PL29 | error | A case never reopened has no reopen dates; only a complaint is reopened | 215 | pass |

No audience changed, and HS05 stays counter for all 10 P20 customers. P20 was regenerated to meet the new constraints, which moved the seasonal medians: 6 low-confidence HS04 readings outside P20 went from partial to none (P16 4, P19 1, P15 1).

Limit: a case reopened twice shows its first resolve and last reopen only, not each step between. Daily change-only deliveries (G16) stay for the incremental layer.

## Through the layers

| Layer | Table | Notes |
| --- | --- | --- |
| Raw | pega_data_<yymmdd>_1.csv (contract pega_service_request, 31 columns) | Contract-checked |
| Harmonized | pega_service_request (39 columns, 215 rows; 2 duplicates quarantined) | Channel, case type, reason category, reason, status and resolution mapped with value maps that have no defaults; phone converted with the consumer's own country |
| Identity | identity_link sightings | Email and phone matched to the CRM Contact, each linked through the other on the same case. 197 of 215 cases resolve; the 12 consumers not in the CRM and 6 with an unknown email and no phone stay unresolved |
| Curated | engagement.service_case (31 columns, including parent_case_id, reopen_count, first_resolved_at and last_reopened_at) | customer_id and identity_match_rule stamped from the identity stage; product_sku joins product, order_number_ref joins sales_order |
| Signals | customer_service_monthly (167 customer-months) | Cases, complaints by reason, service failures (once per order, from the case or its refund), product, sourcing and suitability questions, compliments, follow-ups, reopened cases, open or pending cases; six care indicators |
| Golden | customer_360 | customer_360: care_cases_window, care_complaints_window, care_follow_ups_window, care_compliments_window, care_reopened_cases_window, open_care_cases, has_open_complaint, last_care_contact_at. customer_audience: suppression_reason and is_activatable (open care complaint holds activation) |

Checks: plausibility rules PL21–PL29 check the feed itself. The lineage audits trace every service_case column and row to raw, and independently recompute customer_service_monthly, the golden care columns and every audience row's suppression, with 0 mismatches. Tests check each segment's pattern, the lifecycle, follow-ups, reopened cases, the callers' realism and the verbatims in the raw extract. All five Glue notebooks include Pega and match the reference build. 688 tests pass.
