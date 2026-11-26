# Realism gaps

> Snapshot of the "Realism gaps" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26. Status and priority are tracked in the live doc.

The synthetic data is cleaner than real CPG data in 19 ways. The riskiest are those that fake a Hidden Signal, such as an out-of-stock substitution that looks like a format switch. Returns, refunds and cancellations were the first gap closed (commit 08b28ba, 2026-11-25), then G01 stock-outs; consumer care (Pega) was built with its realism from the start (2026-11-26).

## Backlog

Priority 1 gaps are the ones most likely to fake a Hidden Signal or break identity. Each closes model first, then data, with a control profile proving no false trigger.

**Realism per profile (2026-11-25, branch realism/gaps).** Every profile now shows each realism case its volume and segment rates make likely (expected count of 0.5 or more), within about one standard deviation of that expectation. The cases are cancellations, snack credits, beauty returns, web refunds, substitutions, out-of-stock refunds and cart removals. Specs set segment rates where behaviour differs: P17 promotion shoppers cancel 3% of orders, P13 comparers remove items in 35% of buying visits, and P11 beauty triers return 10% of lines, with a guard of at most one trial unit returned. The build re-rolls only the realism random stream until a profile qualifies, and prints the counts per profile.

**G01 closed.** Supply episodes put a SKU out of stock for a period. The warehouse substitutes (OrderItem.Substituted_For__c) or refunds the line (Credit Order, reason out_of_stock). Curated keeps ordered_product_id, so signals measure what the customer chose. Control P19 (Stocked-Out Family Shopper) shows the trap: shipped family packs fall in the window while ordered packs do not, and no Hidden Signal fires. The work also found that one cancelled order read as a family-pack decline, so the family_pack_orders threshold is now 2 orders.

**Consumer care realism (Pega, 2026-11-26, branch source/pega).** Care cases are generated from each customer's own orders and segment, so care, refunds and orders always agree: every customer-care refund has its case first (benchmark R20: 100%), and 9.0% of online sales lead to a care contact, follow-ups included (R19, 1–10%). The feed behaves like a real delivery:

- Consumers give what they give: no email on 40% of calls, another email (8%), capitals (6%), no phone on 30% of digital contacts. 18 of 215 cases stay unresolved (12 consumers not in the CRM, 6 with an unknown email and no phone).
- The export defect from the client's sample (one request id, two consumers) is declared in the contract and quarantined.
- Pega standard statuses on the extract date: Pending-Investigation for quality complaints, Pending-Customer, Resolved-Withdrawn with No Action, Replacement, and follow-ups that name their parent request.
- Plausibility rules PL21–PL29 check dates, statuses, order and product references, follow-up parents, reopen dates and that care refunds follow a case.
- Control P20 (Service-Hit Shopper) shows the trap: buying less after delivery failures must not read as a fading favourite.

Reopened cases come in the full load: Pega's reopen count, first resolved and last reopened dates are on the case (17 reopened). Still open for Pega: the full status history needs daily deltas (G16), left for the incremental layer.

**CRM realism on the Contact (2026-11-26).** Fields the generator used to leave empty are now filled for some customers, on their own random stream: 8 bounced emails (3%; email is then not a usable channel, so 5 audience members lose email and keep SMS and web), 24 home and 11 work phones (identifiers of the same customer), 21 second addresses, and 3 older duplicate Contacts merged into a customer (IsDeleted, MasterRecordId: identity links them to the survivor, golden uses the survivor's records only). No audience membership or use-case status changed.

| ID | Gap | Area | In our data today | Risk to Hidden Signals | Plan | Priority | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G01 | Out of stock, substitutions, backorders | Commerce | Every line fulfilled as ordered | A forced switch looks like a format or brand change (HS02, HS05) | Partial fulfilment and substitute lines; a control profile must not trigger HS02 or HS05 | 1 - next | Done |
| G02 | Price rises, pack-size changes, launches, discontinuations | Product | 16 products, one list price each, none inactive | Fewer units or a new SKU may just be the catalogue changing (HS04, HS05) | Dated price history, one resized SKU, one launch, one discontinued SKU (IsActive false); control profile | 1 - next | Not started |
| G03 | Cookie churn (Safari, ad-blockers) | Identity | At most 2 browser ids per user, mean 1.26 | Anonymous history splits; the HS03 anonymous-to-known path weakens | 3–10 browser ids per user; identity resolution must still stitch on login | 1 - next | Not started |
| G04 | Duplicate contacts and merges | Identity | 3 merged duplicates (IsDeleted, MasterRecordId) resolve to their survivor; no unmerged duplicates yet (two Contacts for one person) | Two half-customers, each below the thresholds | Duplicates with a second email; some merged (MasterRecordId, loser deleted) | 1 - next | In progress |
| G05 | Purchase events lost to ad-blockers or consent denial | Web | Every web order has its purchase event; PL04 is an error | Real data fails the gate; web evidence undercounts | Drop 5–15% of purchase events; PL04 becomes a warning with a tolerance | 2 - soon | Not started |
| G06 | Bots, crawlers, internal and QA traffic | Web | None | Inflated content-theme views (HS01, HS03 web evidence) | Bot and internal visits plus a filter rule | 2 - soon | Not started |
| G07 | Subscriptions with skips, pauses and cancels | Commerce | None | A skipped delivery reads as a lapse (HS08, replenishment rhythm) | Subscription orders on a cadence; control: a skipper is not a restarter | 2 - soon | Not started |
| G08 | Gifting and ship-to another person | Commerce | Bill-to always equals ship-to, same address | Holiday gifts inflate treat and occasion signals; household inference | Gift orders to another address around holidays | 2 - soon | Not started |
| G09 | Erasure and consent withdrawn mid-period | Identity, consent | No deleted contacts; no consent on web events | Signals kept and audiences built for people who opted out | An erasure request and a mid-window opt-out; audiences must drop them | 2 - soon | Not started |
| G10 | Stock-up and bulk buyers | Commerce | At most 4 units on a line | One large order swings every monthly measure | Occasional 20–40 unit orders; signals must stay robust | 3 - later | Not started |
| G11 | Shared devices, email and address changes | Identity | None | Two people's behaviour on one profile | One shared browser, an email change, a house move | 3 - later | Not started |
| G12 | Guest orders later linked to a new account | Identity | Anonymous browsers, but no guest orders backfilled | Early purchase history lost for the customer | Guest web orders, then an account with the same email | 3 - later | Not started |
| G13 | Bounce visits | Web | No single-event visits | Visit counts and engagement overstated | 30–50% single-page visits | 3 - later | Not started |
| G14 | Paid traffic and UTM campaigns | Web | Only organic, direct, email and social | No attribution; promotion-led behaviour (HS02) unexplained | Paid search and display mediums with UTM tags | 3 - later | Not started |
| G15 | Late, duplicate and out-of-order events; midnight and DST edges | Web | None; no receive-time lag | De-duplication and session logic untested | Duplicate event ids, late events, sessions over midnight and a DST change | 3 - later | Not started |
| G16 | Daily change-only deliveries | Delivery | One snapshot extract per source. Pega reopened cases are carried on the case (reopen count, first resolved and last reopened dates), but no source has a status history | Restatements and late records untested | Daily deltas (placed, then fulfilled) and a re-sent day; ties to history and SCD | 3 - later | Not started |
| G17 | Unannounced values and dirty formats | Delivery | Clean picklists and formats, except Pega: emails typed with capitals and the export's duplicate request rows (quarantined) | Quarantine and value-map defaults untested | New picklist values, mixed-case emails, odd phones, accented names, test records | 3 - later | Not started |
| G18 | Shipping, tax and gift-with-purchase lines | Commerce | Product lines only; a $0 line would fail PL09 | Spend misstated; free gifts look like purchases | Shipping and tax amounts; a $0 gift line and a rule that allows it | 3 - later | Not started |
| G19 | Same-day second order (forgot an item) | Commerce | Orders at least 4 days apart (min_days_between_orders) | Order frequency rules untested on close orders | An occasional second order within hours | 3 - later | Not started |

## Order of work

The recommended sequence is G01 and G02 first, because they are the likeliest source of false Hidden Signal triggers.

1. Catalogue and fulfilment realism: G01 out of stock and substitutions, G02 price and pack changes. Control profiles must not trigger HS02, HS04 or HS05.
2. Identity stress: G03 cookie churn, G04 duplicate contacts and merges. Identity resolution must still produce one customer per person.
3. Tracking loss and bots: G05, G06. PL04 becomes a warning with a tolerance, and bot traffic is filtered before signals.
4. Commerce patterns: G07 subscriptions, G08 gifting. Control: a skipper is not a restarter, and a gifter is not a treat-seeker.
5. Consent and compliance: G09 erasure and opt-outs. Audiences must exclude these customers.
6. Delivery realism: G16 daily deltas and G17 dirty formats, together with the history and SCD work.
7. The rest (G10–G15, G18, G19) as the data matures.

Each gap follows the returns pattern: model first (contracts, curated fields, signals), then data at a benchmarked rate, then a realism benchmark, a plausibility rule where one applies, and a control profile. Existing profiles must keep passing.

## Proposed model change: identity (discussed 2026-11-26; built on branch identity/customer-id)

**Status 2026-11-26: built on branch identity/customer-id (commit b9b3956), not yet merged.** Identity is now its own stage right after harmonize: scripts/build_identity.py collects identifiers from the harmonized tables (identity mappings in data_model/mappings/cpg_demo/identity/) and writes identity_link, customer_identity_map and customer_registry. The curated domain then stamps customer_id and identity_match_rule on individual, contact_point, consent, profile_attribute, login, loyalty_membership, sales_order, sales_order_line, digital_session and digital_event. Every row has a customer_id except the 4 internal staff logins. Signals and golden read it directly and their output is byte-identical. Recorded as decision OD17. Still open from this proposal: renaming identity_link to identifier_sighting, persistent ids across runs with a customer_id history, and the standard UUID format.

The proposal is to split identity_link into input and output, and to stamp the resolved customer_id on every curated behaviour table. It was discussed and agreed in principle, but parked: it reverses an earlier decision, so it needs its own decision-log entry before any build.

**Today.** identity_link is in the curated customer domain: 3,009 rows on main, one per sighting of an identifier (Contact, email, phone, User, web user id, GA client id, device, transaction id). It also carries the resolution result (customer_id, is_anchor, match_rule, match_confidence). Behaviour tables (orders, sessions, events, consent, loyalty) keep identity references only, and signals and golden resolve customer_id through customer_identity_map.

**Suggestion raised.** Move identity_link to harmonized, and map contact_id onto each curated table.

**Position.**

- Keep it out of harmonized. Harmonized is one clean table per source object; identity_link unions Contact, User, Order and web events, and resolution needs all sources at once. The identifiers are already in harmonized as columns of each source table.
- Split it in curated instead: identifier_sighting (input, no customer_id) and customer_identity_map (output: customer_id, match rule, confidence), which already exists.
- Stamp customer_id, not contact_id. Anonymous browsers and guest orders have no Contact; Salesforce merges change contact ids (G04); and customer_id is stable and not tied to Salesforce.
- Add customer_id and identity_match_rule to sales_order, sales_order_line, digital_session, digital_event, consent, loyalty_membership, contact_point, profile_attribute, individual and login, next to the source identity reference.
- Recompute them every run. Once loads are incremental (G16), restate the affected rows whenever the identity map changes, for example a guest who logs in, a merge or an erasure.
- Signals and golden then read customer_id directly, which removes about a dozen identity-map lookups. Their output must stay byte-identical.

**When it is picked up.** Record the decision, which reverses "behaviour tables hold identity references, never customer_id". Then change the schemas, mappings, the curated domain build, signals and golden, the workbook, diagrams and Glue notebooks, and prove signals and golden unchanged. Natural timing: with G03 cookie churn and G04 duplicate contacts, which stress the same resolution.

## Proposed model change: client_id (discussed 2026-11-26)

CDF runs in one client environment, so a client_id on every row adds nothing. It is being removed on a separate branch, simple/no-client-id; realism/gaps keeps it until the decision is final.

**Today.** Every harmonized, curated domain and golden table has client_id = cpg_demo, and it is part of the identity keys (identity_link, customer_identity_map). Curated signals has none.

**Why it can go.** It exists for several clients on one platform: tenant separation, ids that might collide across clients, and filtering rows by client. Here there is one client per environment, and the client name is the S3 folder (s3://<bucket>/cpg_demo/raw, harmonized, curated, golden), so everything under it belongs to that client.

**What stays.**

- The client name as one run setting (--client, or read from the S3 prefix), which picks the client's contracts, mappings and value maps.
- The per-client configuration folders: source_contracts/.../clients/cpg_demo/ and mappings/cpg_demo/.
- The client name as a constant inside the customer_id formula, so existing customer ids do not change.
- Lineage: source_system, source_object, source_record_id and as_of_date on every row.

**Watch.** If two client environments ever share one AWS account, name the Athena databases per client. Files that leave S3, such as audience exports, carry the client in the file name or manifest, not on every row.
