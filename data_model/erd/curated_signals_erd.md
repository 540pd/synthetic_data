# Curated signals: entity relationships

Per-customer monthly facts, indicator changes and Hidden Signal evidence, all keyed by customer_id.

```mermaid
erDiagram
    customer_benefit_monthly {
        string customer_id FK
        string column_count "0 columns"
    }
    customer_content_theme_monthly {
        string customer_id PK,FK
        string month PK
        string signal_theme PK
        string column_count "9 columns"
    }
    customer_purchase_mix_monthly {
        string customer_id PK,FK
        string month PK
        string category PK
        string brand PK
        string indulgence_tier PK
        string pack_size PK
        string column_count "10 columns"
    }
    customer_purchase_monthly {
        string customer_id PK,FK
        string month PK
        string column_count "35 columns"
    }
    customer_recent_content {
        string customer_id PK,FK
        string occurrence_type PK
        string measure PK
        string column_count "18 columns"
    }
    customer_recent_timing {
        string customer_id PK,FK
        string occurrence_type PK
        string behaviour PK
        string column_count "18 columns"
    }
    customer_registry {
        string customer_id PK
        string column_count "9 columns"
    }
    customer_service_monthly {
        string customer_id PK,FK
        string month PK
        string column_count "22 columns"
    }
    customer_signal_change {
        string customer_id PK,FK
        string indicator_code PK,FK
        string column_count "14 columns"
    }
    customer_web_activity_monthly {
        string customer_id PK,FK
        string month PK
        string column_count "31 columns"
    }
    hs_customer_evidence {
        string customer_id PK,FK
        string use_case PK
        string evidence_code PK,FK
        string column_count "12 columns"
    }
    hs_evidence_catalog {
        string reference "catalogue in data_model"
    }
    indicator_catalog {
        string reference "catalogue in data_model"
    }
    customer_benefit_monthly }o--|| customer_registry : "customer_id"
    customer_content_theme_monthly }o--|| customer_registry : "customer_id"
    customer_purchase_mix_monthly }o--|| customer_registry : "customer_id"
    customer_purchase_monthly }o--|| customer_registry : "customer_id"
    customer_recent_content }o--|| customer_registry : "customer_id"
    customer_recent_timing }o--|| customer_registry : "customer_id"
    customer_service_monthly }o--|| customer_registry : "customer_id"
    customer_signal_change }o--|| customer_registry : "customer_id"
    customer_web_activity_monthly }o--|| customer_registry : "customer_id"
    hs_customer_evidence }o--|| customer_registry : "customer_id"
    customer_signal_change }o..|| indicator_catalog : "indicator_code"
    hs_customer_evidence }o..|| hs_evidence_catalog : "evidence_code"
```

Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a
dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's
full column count (all columns: workbook sheet Column Dictionary).
