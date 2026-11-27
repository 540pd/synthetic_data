# Raw layer: entity relationships

Source extracts as delivered (Salesforce and web analytics). Joins use source keys; Salesforce ids are 18 characters
and match on their first 15. Raw clickstream join fields are nested paths, so they appear on the relationship labels only.

```mermaid
erDiagram
    clickstream_events {
        string eventId PK
        string column_count "79 columns"
    }
    contact {
        string Id PK
        string column_count "71 columns"
    }
    google_trends {
        string keyword PK
        string market_code PK
        string date PK
        string column_count "9 columns"
    }
    pega_service_request {
        string service_request_id PK
        string column_count "31 columns"
    }
    salesforce_order {
        string Id PK
        string column_count "39 columns"
    }
    salesforce_order_item {
        string Id PK
        string column_count "18 columns"
    }
    salesforce_product {
        string Id PK
        string column_count "28 columns"
    }
    salesforce_user {
        string Id PK
        string contactid FK
        string column_count "165 columns"
    }
    social_interactions {
        string post_id PK
        string column_count "39 columns"
    }
    salesforce_order }o--o| contact : "BillToContactId"
    salesforce_order }o--o| contact : "ShipToContactId"
    salesforce_order ||..o| clickstream_events : "OrderReferenceNumber"
    salesforce_order_item }o--|| salesforce_order : "OrderId"
    salesforce_order_item }o--|| salesforce_product : "Product2Id"
    salesforce_user |o--o| contact : "ContactId / contactid"
    clickstream_events }o--o| salesforce_user : "userProperties{userid}"
    clickstream_events }o..o{ salesforce_product : "eventProperties{order_product_key}"
```

Notation: `||` exactly one, `|o` zero or one, `}o` / `o{` zero or many. A solid line is a physical key; a
dotted line is a business key, identity reference, conformed attribute or catalogue reference. `column_count` gives the table's
full column count (all columns: workbook sheet Column Dictionary).
