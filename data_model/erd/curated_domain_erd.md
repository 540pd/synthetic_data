# Curated domain: entity relationships

Source-agnostic customer, commerce and engagement entities plus identity resolution. Behaviour tables hold
identity references (dotted), never customer_id; customer_id comes only from customer_identity_map.

```mermaid
erDiagram
    consent {
        string consent_id PK
        string individual_id FK
        string column_count "15 columns"
    }
    contact_point {
        string contact_point_id PK
        string individual_id FK
        string column_count "24 columns"
    }
    customer_identity_map {
        string id_namespace PK
        string id_value PK
        string customer_id FK
        string column_count "13 columns"
    }
    customer_registry {
        string customer_id PK
        string column_count "9 columns"
    }
    digital_event {
        string event_id PK
        string browser_ref FK
        string content_topic FK
        string login_ref FK
        string session_id FK
        string column_count "35 columns"
    }
    digital_session {
        string session_id PK
        string browser_ref FK
        string device_ref FK
        string login_ref FK
        string column_count "27 columns"
    }
    identity_link {
        string id_namespace PK,FK
        string id_value PK,FK
        string source_system PK
        string source_object PK
        string column_count "14 columns"
    }
    individual {
        string individual_id PK
        string column_count "21 columns"
    }
    login {
        string login_id PK
        string linked_record_ref FK
        string column_count "17 columns"
    }
    loyalty_membership {
        string membership_id PK
        datetime valid_from PK
        string individual_id FK
        string column_count "17 columns"
    }
    product {
        string product_id PK
        string column_count "20 columns"
    }
    product_claim {
        string product_id PK,FK
        string claim_type PK
        string claim PK
        string column_count "7 columns"
    }
    profile_attribute {
        string individual_id PK,FK
        string attribute_name PK
        string attribute_value PK
        datetime valid_from PK
        string column_count "13 columns"
    }
    sales_order {
        string order_id PK
        string buyer_ref FK
        string channel_order_ref FK
        string column_count "24 columns"
    }
    sales_order_line {
        string order_line_id PK
        string order_id FK
        string product_id FK
        string column_count "17 columns"
    }
    service_case {
        string case_id PK
        string column_count "31 columns"
    }
    content_topic_catalog {
        string reference "catalogue in data_model"
    }
    sales_order_line }o--|| sales_order : "order_id"
    sales_order_line }o--|| product : "product_id"
    product_claim }o--|| product : "product_id"
    contact_point }o--|| individual : "individual_id"
    consent }o--o| individual : "individual_id"
    profile_attribute }o--|| individual : "individual_id"
    loyalty_membership }o--|| individual : "individual_id"
    login }o..o| customer_identity_map : "linked_record_ref"
    digital_event }o--|| digital_session : "session_id"
    sales_order }o..o| customer_identity_map : "buyer_ref"
    sales_order ||..o| digital_event : "channel_order_ref"
    digital_session }o..o| customer_identity_map : "browser_ref / login_ref / device_ref"
    digital_event }o..o| customer_identity_map : "browser_ref / login_ref"
    identity_link }o--|| customer_identity_map : "id_namespace, id_value"
    customer_identity_map }o--|| customer_registry : "customer_id"
    digital_event }o..o| content_topic_catalog : "content_topic"
```

Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a
dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's
full column count (all columns: workbook sheet Column Dictionary).
