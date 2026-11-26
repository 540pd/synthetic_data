# Pega consumer care

> Snapshot of the "Pega consumer care" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Pega service requests are now a source (branch source/pega, decision OD18). Every case comes from a customer's own behaviour or segment, so consumer care strengthens HS05, HS02 and HS09 and adds counter-evidence for HS05 without changing any audience.

## How cases are generated

The extract holds 162 service requests (164 rows, including the export's two duplicate copies) in the client's Pega export format, plus status, resolved date, resolution type, order reference, product SKU and consumer country. Cases are generated inside each customer's own draw (datagen/care.py), so cases, orders and refunds always agree.

| Kind | Who | Rule |
| --- | --- | --- |
| Credit cases | Any customer | Every credit raised by customer care (damaged, missing, wrong item, melted, stale) has its case, a few minutes to two hours before the refund, on the same order and product |
| Return requests | Beauty buyers | A beauty return handled by customer care starts as a return request |
| Segment patterns | From the profile spec | P15 Fading Favourite: a taste complaint about the favourite in the last baseline month. P09 Ritual Adapter: the family pack is too big, in the window. P13 Undecided Comparer: two or three comparison and ingredient questions in the window. P20 Service-Hit Shopper (new control): two or three delivery failures in the window, each with its refund |
| Background questions | Any customer | A small monthly chance (0.8%) of a product or price question |
| Not in the CRM | 12 retail consumers | Cases from people with no Contact; they stay unresolved |

Realism: 6.6% of online sales lead to a care contact (benchmark R19, 1–10%), and 100% of customer-care credits have their case (R20).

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

To make this work, the Contact's primary phone is now an identifier (it was mobile only), and a case's email and phone link to each other in both directions. 145 of 162 cases resolve: 92 by email with a phone, 30 by email alone, 17 by phone alone, 6 through the phone with a different email. 17 stay unresolved: the 12 consumers not in the CRM and 5 with a different email and no phone. No case resolves to the wrong customer.

**Service failures count once per order.** A failure is a fact about the order, known from the care case, the refund, or both. It is counted once, in the month first seen, so a P20 customer whose case could not be tied to them still shows the failure through their refund.

**Plausibility rules for the feed:**

| Rule | Level | Check | Checked | Result |
| --- | --- | --- | --- | --- |
| PL21 | error | A case is resolved after it was opened | 160 | pass |
| PL22 | error | A resolved case has a resolved date and a resolution; an open case has neither | 162 | pass |
| PL23 | error | The order reference is an existing Salesforce order | 85 | pass |
| PL24 | error | The product SKU exists in the catalogue | 162 | pass |
| PL25 | warning | A case about an order is opened after the order | 85 | pass |
| PL26 | warning | Every customer-care credit follows a complaint case on its original order | 79 | pass |

No audience membership or use-case status changed.

## Through the layers

| Layer | Table | Notes |
| --- | --- | --- |
| Raw | pega_data_<yymmdd>_1.csv (contract pega_service_request, 27 columns) | Contract-checked |
| Harmonized | pega_service_request (35 columns, 162 rows; 2 duplicates quarantined) | Channel, case type, reason category, reason, status and resolution mapped with value maps that have no defaults; phone converted with the consumer's own country |
| Identity | identity_link sightings | Email and phone matched to the CRM Contact, each linked through the other on the same case. 145 of 162 cases resolve; the 12 consumers not in the CRM and 5 with an unknown email and no phone stay unresolved |
| Curated | engagement.service_case (27 columns) | customer_id and identity_match_rule stamped from the identity stage; product_sku joins product, order_number_ref joins sales_order |
| Signals | customer_service_monthly (129 customer-months) | Cases, complaints by reason, service failures, product questions, favourite quality complaints and failures, large-pack complaints, open cases; four care indicators |
| Golden | customer_360 | care_cases_window, care_complaints_window, open_care_cases, last_care_contact_at |

Checks: plausibility rules PL21–PL26 check the feed itself. The lineage audits trace every service_case column and row to raw, and recompute customer_service_monthly from service_case and the credit orders with 0 mismatches. Tests check each segment's pattern and the callers' realism in the raw extract. All five Glue notebooks include Pega and match the reference build. 675 tests pass.
