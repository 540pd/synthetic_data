# Harmonized layer: entity relationships

One clean table per source object, with snake_case keys. Replaces the earlier hand-drawn harmonized ERD,
which predated the curated and golden layers.

```mermaid
erDiagram
    clickstream_events {
        string event_id PK
        string event_order_product_key FK
        string login_user_id FK
        string column_count "81 columns"
    }
    contact {
        string contact_id PK
        string column_count "66 columns"
    }
    google_trends {
        string keyword PK
        string market_code PK
        date month PK
        string column_count "10 columns"
    }
    pega_service_request {
        string service_request_id PK
        string column_count "39 columns"
    }
    salesforce_order {
        string order_id PK
        string bill_to_contact_id FK
        string order_reference_number FK
        string column_count "35 columns"
    }
    salesforce_order_item {
        string order_item_id PK
        string order_id FK
        string product_id FK
        string column_count "15 columns"
    }
    salesforce_product {
        string product_id PK
        string column_count "25 columns"
    }
    salesforce_user {
        string user_id PK
        string contact_id FK
        string column_count "14 columns"
    }
    social_interactions {
        string social_post_id PK
        string column_count "41 columns"
    }
    salesforce_order }o--o| contact : "bill_to_contact_id"
    salesforce_order ||..o| clickstream_events : "order_reference_number"
    salesforce_order_item }o--|| salesforce_order : "order_id"
    salesforce_order_item }o--|| salesforce_product : "product_id"
    salesforce_user |o--o| contact : "contact_id"
    clickstream_events }o--o| salesforce_user : "login_user_id"
    clickstream_events }o..o{ salesforce_product : "event_order_product_key"
```

Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a
dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's
full column count (all columns: workbook sheet Column Dictionary).
