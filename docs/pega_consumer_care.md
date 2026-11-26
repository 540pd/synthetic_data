# Pega consumer care

> Snapshot of the "Pega consumer care" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Pega service requests are now a source (branch source/pega, decision OD18). Every case comes from a customer's own behaviour or segment, so consumer care strengthens HS05, HS02 and HS09 and adds counter-evidence for HS05 without changing any audience.

## How cases are generated

The extract holds 87 service requests in the client's Pega export format, plus status, resolved date, resolution type, order reference, product SKU and consumer country. Cases are generated inside each customer's own draw (datagen/care.py), so cases, orders and refunds always agree.

| Kind | Who | Rule |
| --- | --- | --- |
| Credit cases | Any customer | Every credit raised by customer care (damaged, missing, wrong item, melted, stale) has its case, a few minutes to two hours before the refund, on the same order and product |
| Return requests | Beauty buyers | A beauty return handled by customer care starts as a return request |
| Segment patterns | From the profile spec | P15 Fading Favourite: a taste complaint about the favourite in the last baseline month. P09 Ritual Adapter: the family pack is too big, in the window. P13 Undecided Comparer: two or three comparison and ingredient questions in the window. P20 Service-Hit Shopper (new control): two or three delivery failures in the window, each with its refund |
| Background questions | Any customer | A small monthly chance (0.8%) of a product or price question |
| Not in the CRM | 12 retail consumers | Cases from people with no Contact; they stay unresolved |

Realism: 8.1% of online sales lead to a care contact (benchmark R19, 1–10%), and 100% of customer-care credits have their case (R20).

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

## Through the layers

| Layer | Table | Notes |
| --- | --- | --- |
| Raw | pega_data_<yymmdd>_1.csv (contract pega_service_request, 27 columns) | Contract-checked |
| Harmonized | pega_service_request (35 columns, 87 rows) | Channel, case type, reason category, reason, status and resolution mapped with value maps that have no defaults; phone converted with the consumer's own country |
| Identity | identity_link sightings | Email matched exactly to the CRM Contact; phone linked through the case's email. 75 of 87 cases resolve; the 12 consumers not in the CRM stay unresolved |
| Curated | engagement.service_case (27 columns) | customer_id and identity_match_rule stamped from the identity stage; product_sku joins product, order_number_ref joins sales_order |
| Signals | customer_service_monthly (132 customer-months) | Cases, complaints by reason, service failures, product questions, favourite quality complaints and failures, large-pack complaints, open cases; four care indicators |
| Golden | customer_360 | care_cases_window, care_complaints_window, open_care_cases, last_care_contact_at |

Checks: the lineage audits trace every service_case column and row to raw, and recompute customer_service_monthly from service_case with 0 mismatches. Tests check each segment's pattern in the raw extract. All five Glue notebooks include Pega and match the reference build. 674 tests pass.
