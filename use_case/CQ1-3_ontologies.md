# CQ 1–3: questions, ontologies and how CDF data answers them

Sources:
- `use_case/CDF-CQ-Workshop-1December2026.pptx`, slides 1–3: question, answer rule, ontology diagram.
- The photos of the later version of the same slides: `use_case/HS01.jpeg`, `HS02.jpeg`, `HS03.jpeg`.
- `use_case/CPG Golden Signal Brief v6.docx`, sections 4.1–4.3.

CQ *n* is the brief's HS0*n*: the questions are word for word the same.

## How the photos compare with the deck

| CQ | Diagram: photo vs deck | Delivery date in the deck (1 Dec) | Delivery date in the photo |
|---|---|---|---|
| CQ 1 / HS01 | same nodes and edges | Paul to decide | Paul to decide (`HS01.jpeg`, taken earlier) |
| CQ 2 / HS02 | same nodes and edges | Paul to decide | **Tranche 1; mid-7th December week demo** |
| CQ 3 / HS03 | same nodes and edges | Paul to decide | **Tranche 1; mid-7th December week demo** |

The ontologies are unchanged; only the dates moved. CQ 2 and CQ 3 are in **Tranche 1**, demoed in the week of 7 December. Two things follow:
- `HS02.jpeg` and `HS03.jpeg` are from a newer deck than the 1 December file in this folder.
- CQ 1's date may also have been set in that newer version: `HS01.jpeg` was photographed earlier.

## How to read the diagrams

Node colours mark the kind of thing:
- **pink**: the consumer side (consumer, consumer behaviour, lifestyle, lifestyle response);
- **purple**: engagement and purchase;
- **orange**: the product side (category, benefit, brand, product, SKU), and the responses about them;
- **green**: content.

Every diagram shares the same left half:
- **consumer** —qualifies→ **consumer behaviour**;
- **engagement** is a *subclass of* consumer behaviour;
- consumer behaviour *determines* one or more **responses**, which engagement *quantifies*;
- each response is *about* one thing on the product side.

The right half says what the response is about, and how those things relate to each other. Two-headed "qualifies" edges go both ways.

---

## CQ 1 — HS01 "Indulgence is being renegotiated"

**Question:** How are consumers reconciling enjoyment with changing expectations of wellness?
**Answer from:** stable or changing **Category** (or Product in Category) engagement × changing **Benefit** engagement.
**Brief:** HS01, unresolved tension. Need UN06 Values Alignment; brand act AU02 Permission Granting.
**Picture:** `HS01.jpeg` (slide 1).

### Ontology

| From | Relation | To |
|---|---|---|
| consumer | qualifies | consumer behaviour |
| engagement | subclass of | consumer behaviour |
| consumer behaviour | determines | category response, benefit response |
| engagement | quantifies | category response, benefit response |
| category response | about | category |
| benefit response | about | benefit |
| category ↔ benefit | qualifies (both ways) | |
| category | categorises | product |
| benefit ↔ product | qualifies (both ways) | |

**Reading:** the answer is the gap between two responses. The **category response** stays (the consumer keeps buying treats), while the **benefit response** moves (from pleasure towards portion control and balance).

### In CDF data (`data/curated_modified`, 31 HS01 customers)

| Node | Tables / columns | Status |
|---|---|---|
| consumer | `customer/individual`, `customer_registry` | exists |
| consumer behaviour | `customer/profile_attribute` (declared `treats` + `balanced_lifestyle`) | exists |
| engagement | `commerce/sales_order(_line)`, `engagement/digital_session`, `digital_event`, `service_case` | exists |
| category | `commerce/product.category` (cookies, chocolate) | exists |
| product | `commerce/product` | exists |
| benefit | `commerce/product_claim.benefit_code` + `reference/benefit_lookup`: pleasure, balance, portion_control, sharing | added for HS01 (variant layer) |
| category response | treat units per category per month (`signals/customer_purchase_mix_monthly`) | derived |
| benefit response | units and content views per benefit, baseline vs window | derived |

**Status: aligned.** `scripts/check_hs01_alignment.py` checks every node and edge, plus the brief's five sources:
- all 31 customers keep buying the category;
- the benefit mix shifts for all 31;
- the evidence covers Trends, Sprinklr, web, orders and Pega.

---

## CQ 2 — HS02 "A familiar ritual no longer fits"

**Question:** Where are established routines losing relevance while their emotional role remains valuable?
**Answer from:** increase in, or stable, engagement in **Lifestyle, Benefit, Brand**, with **decreased purchasing**.
**Delivery:** Tranche 1; mid-7th December week demo.
**Brief:** HS02, routine or occasion shift. Need UN08 Renewal & Reignition; brand act AU13 Ritual Refresh.
**Picture:** `HS02.jpeg` (slide 2).

### Ontology

| From | Relation | To |
|---|---|---|
| consumer | qualifies | consumer behaviour |
| engagement | subclass of | consumer behaviour |
| **purchase** | subclass of (dashed) | engagement |
| consumer behaviour | determines | **lifestyle response**, benefit response |
| engagement | quantifies | lifestyle response, benefit response |
| lifestyle response | about | **lifestyle** |
| benefit response | about | benefit |
| purchase | has part | **SKU** |
| SKU | has part (arrowhead at product) | product |
| **brand** | about | SKU, product |
| lifestyle ↔ brand | qualifies (both ways) | |
| lifestyle ↔ benefit | qualified by (both ways) | |
| brand ↔ benefit | qualifies (both ways) | |
| benefit ↔ product | qualifies (both ways) | |

**What changes from CQ 1:**
- **Category is gone.** The responses are about lifestyle and benefit instead.
- **Purchase is a separate kind of engagement**, reaching down to SKU, so the drop in purchasing can be measured at SKU level against stable engagement elsewhere.
- **Brand** joins, tied to lifestyle and benefit.

**Reading:** the ritual's meaning holds; its form doesn't. Lifestyle, benefit and brand engagement stay the same or grow, while purchase of the established SKU falls.

### In CDF data (main world, `data/curated`; HS02 profile P09 Ritual Adapter, with P10 Promo Pack Switcher as the negative control)

| Node | Tables / columns | Status |
|---|---|---|
| purchase | `commerce/sales_order`, `sales_order_line` | exists |
| SKU | `commerce/product.sku` (e.g. CKI-IND-FAM-600) | exists |
| brand | `commerce/product.brand`, `sub_brand` | exists, but thin: one brand per category |
| lifestyle | no lifestyle entity. Nearest: the occasion on content (`digital_event.occasion`: after_dinner, coffee_break, tv_evening, sharing), `profile_attribute` household / life_stage, and content signal themes | **gap: not modelled as a node** |
| lifestyle response | occasion-content views (`customer_web_activity_monthly.occasion_content_views`) | derived, as a proxy |
| benefit / benefit response | the benefit layer exists only in `curated_modified` (HS01) | **gap in the main world** |
| decreased purchasing | `HS02_ORD_FAMILY_PACK_DECLINE` (the large-pack SKU bought less) | exists |

**HS02 evidence in the data:**
- family-pack decline;
- web occasion shift;
- small-format trial;
- category kept;
- large-pack-fit care complaints;
- counter-evidence: promotion-driven change.

Fit: **10 strong**, 24 possible and 83 weak customers in the main world.

**How CQ 2 compares with HS02:**
- **Decreased purchasing, and lifestyle engagement (as occasions): covered.** The family-pack decline, alongside stable or rising occasion content, is the CQ 2 pattern.
- **Benefit engagement: not covered.** HS02 doesn't read benefit at all, and the benefit layer exists only in the HS01 variant.
- **Brand engagement: not covered.** There is no brand-level signal, and with one brand per category, brand ≈ category.
- **The SKU path matches.** HS02 measures the decline on the established SKU (the family pack), as the diagram's purchase → SKU → product edges describe.
- **Lifestyle needs a definition** before the demo. Either occasion/ritual (what HS02 uses today), or life stage / household. Without one, "stable lifestyle engagement" can't be computed as drawn.

---

## CQ 3 — HS03 "A new routine is taking hold"

**Question:** What behaviours suggest an emerging routine before brands and products are settled?
**Answer from:** increase in **Lifestyle response** where **Lifecycle** is associated with a particular Benefit, Brand, Category, Lifestyle, Product or Content.
**Delivery:** Tranche 1; mid-7th December week demo.
**Brief:** HS03, emerging identity or aspiration.
**Picture:** `HS03.jpeg` (slide 3).

### Ontology

| From | Relation | To |
|---|---|---|
| consumer | qualifies | consumer behaviour |
| engagement | subclass of (dashed) | consumer behaviour |
| consumer behaviour | determines | lifestyle response |
| engagement | quantifies | lifestyle response |
| lifestyle response | about | lifestyle |
| lifestyle | qualified by | **content** |
| lifestyle ↔ benefit | qualified by (both ways) | |
| category ↔ benefit | qualifies (both ways) | |
| category | categorises | product |
| benefit ↔ product | qualifies (both ways) | |
| benefit ↔ brand | qualifies (both ways) | |
| brand | about | product |

**What changes from CQ 2:**
- **One response only: lifestyle.** There is no benefit or category response.
- **Content** (green) is new; it qualifies the lifestyle.
- **The product side hangs off lifestyle through benefit:** category, product and brand.
- **No purchase or SKU node.** The routine is read from lifestyle engagement before purchases settle.

**Reading:** lifestyle engagement grows (repeated content, learning) while the product side is still open: several brands or products tried, none settled.

### In CDF data (main world, `data/curated`; HS03 profile P11 Routine Builder, with P12 One-off Browser as the negative control)

| Node | Tables / columns | Status |
|---|---|---|
| lifestyle response | repeated learning content (`customer_web_activity_monthly.self_care_weeks`, `beginner_content_views`, content sessions) | exists |
| lifestyle | the self-care routine (content theme `self_care`) | exists as a theme, not as an entity |
| content | `engagement/digital_event` content_topic / content_level, catalogued in `content_topic_catalog` | exists |
| brand / product / category | `commerce/product` (beauty: Serum, Sunscreen sub-brands) | exists |
| "before brands are settled" | `HS03_ORD_EXPLORATORY` (small purchases across sub-brands) and `HS03_COUNTER_SETTLED_REPEAT` | exists |
| benefit | no benefit codes for beauty products | **gap** |
| lifecycle | `profile_attribute.life_stage` exists (its catalogue lists HS03 among its users), but no HS03 evidence reads it | **gap: not linked** |

**HS03 evidence in the data:**
- repeated learning;
- exploratory purchases;
- questions about how to do it;
- arrivals from self-care social posts;
- identity progression (anonymous → known);
- counter-evidence: settled repeat buying; trials returned.

Fit: **10 good** and 3 possible customers in the main world.

**How CQ 3 compares with HS03:**
- **Lifestyle response, content, and "brands and products not settled": covered.** These are what the HS03 evidence measures.
- **Lifecycle → lifestyle: not covered.** "Where Lifecycle is associated with…" needs life stage tied to the emerging routine. Life stage is in the profile, but HS03 doesn't use it.
- **Benefit: not covered for beauty.** The benefit edges in the diagram have no data.
- **Product scope:** HS03 is generated on **beauty** (skincare and sun-care routines). The deck's scoping slide still asks whether December is **food or beauty**. If food, HS03 needs a food routine.

---

## Across the three

| | CQ 1 / HS01 | CQ 2 / HS02 | CQ 3 / HS03 |
|---|---|---|---|
| Responses | category + benefit | lifestyle + benefit | lifestyle |
| Product-side nodes | category, benefit, product | lifestyle, benefit, brand, product, SKU | lifestyle, content, benefit, category, brand, product |
| Purchase as its own node | no | **yes** (→ SKU) | no |
| Delivery | Paul to decide (as of the photo) | Tranche 1, week of 7 Dec | Tranche 1, week of 7 Dec |
| Category in data | food (cookies, chocolate) | food (cookies) | **beauty** |
| Data status | aligned (`curated_modified`, 31 customers) | partly: purchase/SKU and occasion yes; benefit, brand, lifestyle-as-entity no | partly: lifestyle, content, exploration yes; lifecycle link and beauty benefits no |

**Open for Tranche 1 (CQ 2 and CQ 3, demo in the week of 7 December):**
1. **Define *lifestyle*** as a node: occasion/ritual, life stage / household, declared preference, or content theme. Both CQ 2 and CQ 3 hinge on it.
2. **Benefit outside HS01:** extend the benefit layer (`product_claim.benefit_code`) to the main world, and to beauty if HS03 stays on beauty.
3. **Brand:** with one brand per category, brand engagement can't be told apart from category engagement. Either add sub-brand-level engagement or accept brand = sub_brand.
4. **Lifecycle for CQ 3:** add HS03 evidence that reads `profile_attribute.life_stage` (or a life-stage change).
5. **Scoping (deck slide 11):** curated vs raw; food or beauty for December; question dates.
