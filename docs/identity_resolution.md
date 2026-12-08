# Identity resolution: who is who

Every source knows a person by its own ids: Salesforce by Contact id, the website by a cookie, Pega by whatever email or
phone the consumer gave. Identity resolution ties those ids together into one **`customer_id`**, so every curated and
golden table can say which customer a row belongs to.

It runs as its own stage, right after harmonize and before the curated domain:

```
harmonized tables ──▶ scripts/build_identity.py ──▶ customer_identity_map, customer_registry ──▶ curated domain stamps customer_id on every row
```

## The ids it uses

| Namespace | Example | Seen in | Role |
| --- | --- | --- | --- |
| `salesforce.contact_id` | `00380000P01U001` | Contact, Order (buyer) | **Anchor** for a known customer: one customer per Contact |
| `web.ga_client_id` | `1347085784.1760207767` | web events | **Anchor** for an anonymous visitor, if it never links to a Contact |
| `email` | `rebecca.brown.p0101@example.com` | Contact, Pega | Linked by exact match |
| `phone` | `+16025555101` | Contact, Pega | Linked by exact match |
| `salesforce.user_id`, `salesforce.username` | `00580000P01U001` | User | Linked through the Contact the User belongs to |
| `web.user_id`, `web.device_id` | `WEB-20008`, `RD-21340` | web events | Linked through the login or the browser |
| `web.transaction_id` | `WEBORD-0100001` | Order, web events | Links a web order to its browser and its buyer |

Session and visit ids are not identities and are not used. Sprinklr authors are **never** resolved to a customer
(policy: social posts are market context, not proof about a known person); no identity mapping reads them, and the
code would mark any `social.*` id `blocked_by_policy`.

## How it works, in six rules

1. **Anchor known customers.** Each Contact that isn't deleted anchors one customer.
2. **Same id, another source.** The Contact id on an Order resolves to that Contact (`exact_key`, confidence 1.0).
3. **Exact email or phone.** An email or phone seen on a Contact resolves to it (`exact_email` / `exact_phone`, confidence 1.0).
   This is how most Pega cases find their customer.
4. **Follow links.** Other ids follow the record they were seen on until they reach an anchor, for example
   web user → Salesforce User → Contact (`via_linked_record`). Confidence drops by 5% per hop: 0.95, 0.9025 …, never below 0.8.
5. **Anonymous visitors.** A browser whose links never reach a Contact anchors an **anonymous** customer.
6. **Everything else stays unresolved**, for example an email given to customer care that the CRM doesn't know.

The `customer_id` is calculated from the anchor (`cus_` + a UUIDv5 of client, namespace and value), so the same data
always gives the same ids, on every run.

## What it writes

| Table | One row per | In this build |
| --- | --- | --- |
| `data/curated/customer/customer_registry.csv` | customer | 549: 539 known, 10 anonymous |
| `data/curated/customer/customer_identity_map.csv` | identifier | 7,893: 7,840 resolved, 43 unresolved, 10 anonymous anchors |
| `data/curated/_identity/identity_link.csv` | identifier × the source that saw it | 11,598 (working data, for audit) |

Key columns in the identity map: `customer_id`, `resolution_status`, `match_rule`, `match_confidence`, and
`resolution_path` (the chain of links it followed).

The 43 unresolved ids are deliberate realism: 23 emails and 12 phones that consumers gave to customer care but the CRM
doesn't hold, plus the user id and username of 4 internal staff users.

## How sure is each web visit?

Web visits and events also carry an **identity level**: how strongly they are tied to their customer. It's set by the
curated domain stage, using the first level that applies:

| Level | Meaning | Visits in this build |
| --- | --- | --- |
| `authenticated` | Logged in during the visit | 6,745 |
| `cookie_stitched` | Not logged in, but the browser logged in on another visit | 60 |
| `device_stitched` | No login and no cookie link, but the device is known | 0 |
| `anonymous` | Belongs to an anonymous customer | 146 |
| `unresolved` | No customer at all | 0 |

`identity_basis` says which id made the link; `identity_confidence` is that id's confidence from the identity map.

## Example: P01 user 1

One Contact ends up as one customer, `cus_d5f7aa057e9254babaf518d16f7cb761`, with these ids:

| Id | Rule |
| --- | --- |
| `salesforce.contact_id` 00380000P01U001 | anchor |
| email, two phones | exact_email, exact_phone |
| Salesforce User id and username | via_linked_record |
| browser, device, web transaction ids | via_linked_record |

To see it yourself, run the walkthrough notebook ([walkthrough.ipynb](walkthrough.ipynb), step 4), or in pandas:

```python
import pandas as pd
identity_map = pd.read_csv("data/curated/customer/customer_identity_map.csv", dtype=str)
identity_map[identity_map["customer_id"] == "cus_d5f7aa057e9254babaf518d16f7cb761"]
```

## Where it is defined

| What | Where |
| --- | --- |
| The code | `scripts/build_identity.py` (resolution), `scripts/build_curated_domain.py` (stamping and identity level) |
| Which columns are ids, per source | `data_model/mappings/cpg_demo/identity/` |
| The rules as written policy | `data_model/domain_model/customer/entities.json` (`resolution_rules`, `resolution_policy`) |
| Namespaces and steps as tables | `data_model/data_model_csv/08_identity_namespaces.csv`, `09_identity_resolution_steps.csv` |
