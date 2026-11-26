# Golden layer: entity relationships

The consumption layer: one row per customer per as_of_date, plus audience membership.

```mermaid
erDiagram
    customer_360 {
        string customer_id PK
        date as_of_date PK
        string column_count "91 columns"
    }
    customer_audience {
        string audience_id PK,FK
        string customer_id PK,FK
        date as_of_date PK,FK
        string column_count "12 columns"
    }
    customer_features {
        string customer_id PK,FK
        date as_of_date PK,FK
        string column_count "133 columns"
    }
    customer_need_state {
        string customer_id PK,FK
        date as_of_date PK,FK
        string alternative_use_case FK
        string primary_use_case FK
        string column_count "13 columns"
    }
    audiences_catalogue {
        string reference "catalogue in data_model"
    }
    use_case_catalog {
        string reference "catalogue in data_model"
    }
    customer_audience }o--|| customer_360 : "customer_id, as_of_date"
    customer_features ||--|| customer_360 : "customer_id, as_of_date"
    customer_need_state ||--|| customer_360 : "customer_id, as_of_date"
    customer_need_state }o..o| use_case_catalog : "primary_use_case / alternative_use_case"
    customer_audience }o..|| audiences_catalogue : "audience_id"
```

Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a
dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's
full column count (all columns: workbook sheet Column Dictionary).
