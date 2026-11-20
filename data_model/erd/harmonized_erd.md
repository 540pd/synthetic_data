# Harmonized layer – Entity Relationship Diagram

Source: `data/harmonized/*.csv`, schemas in `data_model/data_schema/harmonized/`.
Diagrams are Mermaid `erDiagram` (render in VS Code with a Mermaid extension, GitHub, or mermaid.live).

Notation: solid line = physical key join; dotted line = *conformed attribute* join (no physical table / key).
Only keys and the main analytical attributes are shown; full column lists are in the schema files.

---

## 1. Current state

```mermaid
erDiagram
    CONTACT ||--o| SALESFORCE_USER : "customer_id (1:0..1)"
    CONTACT ||--o{ SALESFORCE_ORDER : "customer_id (resolved 47%)"
    CONTACT ||--o{ PEGA_DATA : "customer_id (resolved 79%)"
    CONTACT ||--o{ CLICKSTREAM_EVENTS : "customer_id (100%)"
    SOCIAL_INTERACTIONS |o..o{ CLICKSTREAM_EVENTS : "social_post_id (64% of events carry it)"

    PRODUCT_IMPLIED ||..o{ SALESFORCE_ORDER : "product_key / sub_brand"
    PRODUCT_IMPLIED ||..o{ PEGA_DATA : "product_key / sub_brand"
    PRODUCT_IMPLIED ||..o{ CLICKSTREAM_EVENTS : "product_key / sub_brand"
    PRODUCT_IMPLIED ||..o{ SOCIAL_INTERACTIONS : "sub_brand"
    PRODUCT_IMPLIED }o..o{ GOOGLE_TRENDS : "NO KEY: category vs sector (4/10 overlap)"

    CONTACT {
        string customer_id PK "Salesforce User Id (OwnerId)"
        string first_name
        string last_name
        string email
        string phone
        date birthdate
        string gender
        string lead_source
        string mailing_city
        string mailing_state
        string mailing_country "USA / Canada"
        boolean has_opted_out_of_email
        boolean do_not_call
        datetime created_date
        date last_activity_date
    }
    SALESFORCE_USER {
        string customer_id PK,FK
        string email
        string state
        string user_type
        boolean is_active
        datetime created_date
        datetime last_login_date
    }
    SALESFORCE_ORDER {
        int order_number PK
        string customer_id FK "via customerauthorizedbyid -> contact"
        string product_key
        string sub_brand
        string order_type "New / Upgrade / Renewal"
        string status
        number total_amount
        date created_date
        date effective_date
        date end_date
        string shipping_state
    }
    PEGA_DATA {
        string service_request_id PK
        string consumer_email PK
        string customer_id FK "via consumer_email match"
        date created_date
        string contact_channel
        string product_key
        string sub_brand
        string sector
        string reason_type
        string reason_category
        string reason_code
        string verbatim
        string consumer_state
    }
    CLICKSTREAM_EVENTS {
        string event_id PK
        string visit_id "session (implied entity)"
        string customer_id FK
        string social_post_id FK
        datetime event_ts
        string event_name
        string traffic_source
        string traffic_medium
        string product_key
        string sub_brand
        string search_term
        number price
        string user_engagement_level
        string user_age_group
        string geo_region
        string geo_country "United States"
    }
    SOCIAL_INTERACTIONS {
        string social_post_id PK
        string sub_brand
        string platform
        string perspective "Consumer / Brand / Influencer"
        string sentiment_label
        number sentiment_score
        string message
        datetime created_at
        int reach
        string state
        string country "United States"
    }
    GOOGLE_TRENDS {
        string keyword PK
        string market_code PK "US / IN / GB / FR"
        date month PK
        string category
        int search_volume_index
        int magnitude
    }
    PRODUCT_IMPLIED {
        string product_key "NOT A TABLE - attribute repeated in 4 tables"
        string brand
        string sub_brand
    }
```

### Relationship notes (sample-based)

| Relationship | Cardinality | Coverage in sample | Observation |
|---|---|---|---|
| CONTACT → SALESFORCE_USER | 1 : 0..1 | 50 of 100 contacts have a user row | **Contact is the identity hub**; user is a digital-profile extension. |
| CONTACT → SALESFORCE_ORDER | 1 : 0..N | 47% of orders resolved; up to 5 orders/customer | Resolution depends on malformed `customerauthorizedbyid` (`CN35` vs `C035`). Only 21 of 47 resolved orders have a user row. |
| CONTACT → PEGA_DATA | 1 : 0..N | 79% of cases resolved | Email match only – Pega carries no CRM id. |
| CONTACT → CLICKSTREAM_EVENTS | 1 : 0..N | 100% resolved; 1 visit per customer, ≤4 events | Visit is an implied entity inside the table. |
| SOCIAL → CLICKSTREAM | 0..1 : 0..N | 64 events carry a post id; 6 match posts in the sample | Only bridge from market-level conversation to an individual journey. |
| PRODUCT (implied) → 4 tables | 1 : 0..N | 10 sub-brands; Pega has 6, social 8 | Conformed attribute only – no product attributes exist anywhere. |
| PRODUCT ↔ GOOGLE_TRENDS | none | `category` overlaps Pega `sector` on 4 of 10 values | No usable key; markets IN/GB/FR not present in any other source. |
| Geography | – | `USA` / `United States` / `US`; state in contact, order, pega, click, social; none in trends | Not conformed. |
| Time | – | Orders, Pega, click, social: Jan–Jun 2026; Trends sample: Feb–Dec 2025 | No overlapping window with Trends. |

---

## 2. Target state (proposed for Hidden Signals)

New tables and attributes are marked `NEW`. Existing attributes not repeated unless needed for keys.

```mermaid
erDiagram
    CONTACT ||--o| SALESFORCE_USER : "customer_id"
    CONTACT ||--o{ SALESFORCE_ORDER : "customer_id"
    CONTACT ||--o{ PEGA_DATA : "customer_id (NEW: native CRM id)"
    CONTACT ||--o{ CLICKSTREAM_EVENTS : "customer_id"
    SALESFORCE_ORDER ||--|{ ORDER_ITEM : "order_number"
    PRODUCT ||--o{ ORDER_ITEM : "product_key"
    PRODUCT ||--o{ PEGA_DATA : "product_key"
    PRODUCT ||--o{ CLICKSTREAM_EVENTS : "product_key"
    PRODUCT ||--o{ SOCIAL_INTERACTIONS : "product_key (NEW)"
    PRODUCT_CATEGORY ||--o{ PRODUCT : "category"
    PRODUCT_CATEGORY ||--o{ TRENDS_KEYWORD_MAP : "category"
    TRENDS_KEYWORD_MAP ||--o{ GOOGLE_TRENDS : "keyword"
    SOCIAL_INTERACTIONS |o--o{ CLICKSTREAM_EVENTS : "social_post_id"
    SOCIAL_INTERACTIONS |o--o{ SOCIAL_INTERACTIONS : "parent_post_id (NEW)"

    CONTACT {
        string customer_id PK
        string country_code "NEW conformed ISO-2"
        int household_size "NEW"
        boolean has_children "NEW"
        int youngest_child_age "NEW"
        string life_event_type "NEW"
        date life_event_date "NEW"
        date customer_since "NEW"
        string loyalty_tier "NEW"
        string declared_preferences "NEW dietary / values"
        date address_changed_date "NEW"
    }
    SALESFORCE_USER {
        string customer_id PK,FK
        datetime last_login_date
    }
    SALESFORCE_ORDER {
        int order_number PK
        string customer_id FK
        date created_date
        string channel "NEW online / retail"
        boolean is_subscription "NEW"
        string subscription_status "NEW"
        date paused_date "NEW"
        string cancel_reason "NEW"
    }
    ORDER_ITEM {
        string order_item_id PK "NEW TABLE"
        int order_number FK
        string product_key FK
        int quantity
        number unit_price
        string pack_size
        boolean promo_flag
        boolean gift_flag
    }
    PRODUCT {
        string product_key PK "NEW TABLE"
        string brand
        string sub_brand
        string category FK
        string format "trial / mini / regular / family"
        string pack_size
        string price_tier
        string nutrition_claims "low_sugar, high_protein"
        string sustainability_claims
        string certifications
        date launch_date
    }
    PRODUCT_CATEGORY {
        string category PK "NEW TABLE"
        string sector
    }
    TRENDS_KEYWORD_MAP {
        string keyword PK "NEW TABLE"
        string category FK
        string theme
    }
    PEGA_DATA {
        string service_request_id PK
        string customer_id FK
        string product_key FK
        string case_status "NEW"
        string case_outcome "NEW"
        date resolution_date "NEW"
        int csat_score "NEW"
        string inquiry_topic "NEW"
        string interaction_type "NEW"
        string repurchase_intent "NEW"
    }
    CLICKSTREAM_EVENTS {
        string event_id PK
        string customer_id FK
        string product_key FK
        string social_post_id FK
        int session_number "NEW"
        int engagement_time_sec "NEW"
        int scroll_depth "NEW"
        string content_topic "NEW"
        string filter_name "NEW"
        string filter_value "NEW"
        string item_variant "NEW"
        string transaction_id "NEW + purchase event"
    }
    SOCIAL_INTERACTIONS {
        string social_post_id PK
        string product_key FK "NEW"
        string parent_post_id FK "NEW"
        string theme "NEW"
        string occasion "NEW"
        string emotion "NEW"
        string intent "NEW"
        string author_age_range "NEW"
        string language "NEW"
    }
    GOOGLE_TRENDS {
        string keyword PK
        string market_code PK
        date week_start PK "NEW (replaces month grain)"
        string sub_region "NEW"
        boolean rising_flag "NEW"
        string related_queries "NEW"
    }
```

### What the target model enables

* **Customer evidence spine** – CONTACT → (CLICKSTREAM, PEGA, ORDER → ORDER_ITEM) on one `customer_id` with native ids (no email/format-repair matching).
* **Product meaning** – PRODUCT claims/format/pack size let behaviour be read as *need* (indulgence vs wellness, trial vs commitment, family size) rather than SKU.
* **Context bridge** – PRODUCT_CATEGORY + TRENDS_KEYWORD_MAP join market search context to the same categories customers act on; SOCIAL joins via `product_key` and to individuals via clickstream `social_post_id`.
* **Conformed geography & time** – ISO country code + state across all tables, weekly trend grain, and overlapping date windows.
