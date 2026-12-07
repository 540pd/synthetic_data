# Data lineage

How data moves through the layers, from the tables' upstream lists (workbook sheet Table Usage). Each arrow is labelled
with the stage that does the work; the Glue job of each stage is in the last section.

## Layer overview

```mermaid
flowchart LR
    SRC["Sources<br/>Salesforce Contact, User, Product2, Order, OrderItem<br/>web analytics clickstream"]
    RAW["Raw<br/>CSV / JSON / NDJSON as delivered"]
    HARM["Harmonized<br/>one clean table per source object"]
    DOM["Curated domain<br/>customer, commerce, engagement<br/>+ identity resolution"]
    SIG["Curated signals<br/>monthly facts, indicator changes,<br/>Hidden Signal evidence"]
    GOLD["Golden<br/>customer_360, need state,<br/>audiences, features"]
    USE["Athena views, activation"]
    SRC -->|daily extract| RAW
    RAW -->|harmonize + plausibility| HARM
    HARM -->|curated mappings + identity| DOM
    DOM -->|signal catalogues| SIG
    DOM --> GOLD
    SIG -->|evidence, need state| GOLD
    GOLD --> USE
```

## Table lineage

```mermaid
flowchart LR
    subgraph Raw["Raw"]
        r_clickstream_events["clickstream_events"]
        r_contact["contact"]
        r_google_trends["google_trends"]
        r_pega_service_request["pega_service_request"]
        r_salesforce_order["salesforce_order"]
        r_salesforce_order_item["salesforce_order_item"]
        r_salesforce_product["salesforce_product"]
        r_salesforce_user["salesforce_user"]
        r_social_interactions["social_interactions"]
    end
    subgraph Harmonized["Harmonized"]
        h_clickstream_events["clickstream_events"]
        h_contact["contact"]
        h_google_trends["google_trends"]
        h_pega_service_request["pega_service_request"]
        h_salesforce_order["salesforce_order"]
        h_salesforce_order_item["salesforce_order_item"]
        h_salesforce_product["salesforce_product"]
        h_salesforce_user["salesforce_user"]
        h_social_interactions["social_interactions"]
    end
    subgraph Curated_domain["Curated domain"]
        c_benefit_lookup["benefit_lookup"]
        c_consent["consent"]
        c_contact_point["contact_point"]
        c_customer_identity_map["customer_identity_map"]
        c_customer_registry["customer_registry"]
        c_customer_use_case_map["customer_use_case_map"]
        c_digital_event["digital_event"]
        c_digital_session["digital_session"]
        c_identity_link["identity_link"]
        c_individual["individual"]
        c_login["login"]
        c_loyalty_membership["loyalty_membership"]
        c_product["product"]
        c_product_benefit["product_benefit"]
        c_product_claim["product_claim"]
        c_profile_attribute["profile_attribute"]
        c_sales_order["sales_order"]
        c_sales_order_line["sales_order_line"]
        c_service_case["service_case"]
    end
    subgraph Curated_signals["Curated signals"]
        c_customer_benefit_monthly["customer_benefit_monthly"]
        c_customer_content_theme_monthly["customer_content_theme_monthly"]
        c_customer_purchase_mix_monthly["customer_purchase_mix_monthly"]
        c_customer_purchase_monthly["customer_purchase_monthly"]
        c_customer_recent_content["customer_recent_content"]
        c_customer_recent_timing["customer_recent_timing"]
        c_customer_service_monthly["customer_service_monthly"]
        c_customer_signal_change["customer_signal_change"]
        c_customer_web_activity_monthly["customer_web_activity_monthly"]
        c_hs_customer_evidence["hs_customer_evidence"]
    end
    subgraph Golden["Golden"]
        g_customer_360["customer_360"]
        g_customer_audience["customer_audience"]
        g_customer_features["customer_features"]
        g_customer_hidden_signal["customer_hidden_signal"]
        g_customer_need_state["customer_need_state"]
    end
    c_consent --> g_customer_360
    c_contact_point --> g_customer_360
    c_customer_content_theme_monthly --> c_customer_signal_change
    c_customer_content_theme_monthly --> g_customer_360
    c_customer_identity_map --> c_customer_content_theme_monthly
    c_customer_identity_map --> c_customer_purchase_mix_monthly
    c_customer_identity_map --> c_customer_purchase_monthly
    c_customer_identity_map --> c_customer_registry
    c_customer_identity_map --> c_customer_web_activity_monthly
    c_customer_identity_map --> g_customer_hidden_signal
    c_customer_purchase_mix_monthly --> c_customer_service_monthly
    c_customer_purchase_mix_monthly --> c_customer_signal_change
    c_customer_purchase_mix_monthly --> c_hs_customer_evidence
    c_customer_purchase_mix_monthly --> g_customer_360
    c_customer_purchase_monthly --> c_customer_signal_change
    c_customer_purchase_monthly --> g_customer_360
    c_customer_registry --> g_customer_360
    c_customer_signal_change --> c_hs_customer_evidence
    c_customer_signal_change --> g_customer_360
    c_customer_signal_change --> g_customer_features
    c_customer_signal_change --> g_customer_hidden_signal
    c_customer_web_activity_monthly --> c_customer_signal_change
    c_customer_web_activity_monthly --> g_customer_360
    c_digital_event --> c_customer_content_theme_monthly
    c_digital_event --> c_customer_recent_content
    c_digital_event --> c_customer_recent_timing
    c_digital_event --> c_customer_web_activity_monthly
    c_digital_event --> g_customer_360
    c_digital_session --> c_customer_web_activity_monthly
    c_digital_session --> g_customer_360
    c_hs_customer_evidence --> g_customer_360
    c_hs_customer_evidence --> g_customer_audience
    c_hs_customer_evidence --> g_customer_hidden_signal
    c_hs_customer_evidence --> g_customer_need_state
    c_identity_link --> c_customer_identity_map
    c_individual --> g_customer_360
    c_login --> g_customer_360
    c_loyalty_membership --> g_customer_360
    c_product --> c_customer_purchase_mix_monthly
    c_product --> c_customer_purchase_monthly
    c_product --> c_customer_recent_content
    c_product --> c_customer_recent_timing
    c_product --> c_customer_service_monthly
    c_product_claim --> c_customer_purchase_monthly
    c_profile_attribute --> c_hs_customer_evidence
    c_sales_order --> c_customer_purchase_mix_monthly
    c_sales_order --> c_customer_purchase_monthly
    c_sales_order --> c_customer_recent_content
    c_sales_order --> c_customer_recent_timing
    c_sales_order --> g_customer_360
    c_sales_order_line --> c_customer_purchase_mix_monthly
    c_sales_order_line --> c_customer_purchase_monthly
    c_sales_order_line --> c_customer_recent_content
    c_sales_order_line --> c_customer_recent_timing
    c_service_case --> c_customer_recent_content
    c_service_case --> c_customer_recent_timing
    c_service_case --> c_customer_service_monthly
    g_customer_360 --> g_customer_audience
    g_customer_360 --> g_customer_hidden_signal
    g_customer_360 --> g_customer_need_state
    g_customer_audience --> g_customer_hidden_signal
    g_customer_need_state --> g_customer_audience
    g_customer_need_state --> g_customer_hidden_signal
    h_clickstream_events --> c_consent
    h_clickstream_events --> c_digital_event
    h_clickstream_events --> c_digital_session
    h_clickstream_events --> c_identity_link
    h_contact --> c_consent
    h_contact --> c_contact_point
    h_contact --> c_identity_link
    h_contact --> c_individual
    h_contact --> c_loyalty_membership
    h_contact --> c_profile_attribute
    h_pega_service_request --> c_identity_link
    h_pega_service_request --> c_service_case
    h_salesforce_order --> c_identity_link
    h_salesforce_order --> c_sales_order
    h_salesforce_order_item --> c_sales_order_line
    h_salesforce_product --> c_product
    h_salesforce_user --> c_identity_link
    h_salesforce_user --> c_login
    r_clickstream_events --> h_clickstream_events
    r_contact --> h_contact
    r_google_trends --> h_google_trends
    r_pega_service_request --> h_pega_service_request
    r_salesforce_order --> h_salesforce_order
    r_salesforce_order_item --> h_salesforce_order_item
    r_salesforce_product --> h_salesforce_product
    r_salesforce_user --> h_salesforce_user
    r_social_interactions --> h_social_interactions
```

## Stages and Glue jobs

| Layer | Table | Written by | Glue job | Read by |
| --- | --- | --- | --- | --- |
| Raw | clickstream_events | source extract (datagen in test) | (source) | harmonize.py |
| Raw | contact | source extract (datagen in test) | (source) | harmonize.py |
| Raw | google_trends | source extract (datagen in test) | (source) | harmonize.py |
| Raw | pega_service_request | source extract (datagen in test) | (source) | harmonize.py |
| Raw | salesforce_order | source extract (datagen in test) | (source) | harmonize.py |
| Raw | salesforce_order_item | source extract (datagen in test) | (source) | harmonize.py |
| Raw | salesforce_product | source extract (datagen in test) | (source) | harmonize.py |
| Raw | salesforce_user | source extract (datagen in test) | (source) | harmonize.py |
| Raw | social_interactions | source extract (datagen in test) | (source) | harmonize.py |
| Harmonized | clickstream_events | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | contact | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | google_trends | harmonize.py | cdf-harmonize | build_curated_market.py; check_plausibility.py |
| Harmonized | pega_service_request | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | salesforce_order | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | salesforce_order_item | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | salesforce_product | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | salesforce_user | harmonize.py | cdf-harmonize | build_curated_domain.py; check_plausibility.py |
| Harmonized | social_interactions | harmonize.py | cdf-harmonize | build_curated_market.py; check_plausibility.py |
| Curated | benefit_lookup | build_curated_domain.py | cdf-curated_domain | (none: terminal or reference) |
| Curated | consent | build_curated_domain.py | cdf-curated_domain | build_golden.py |
| Curated | contact_point | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py; build_golden.py |
| Curated | customer_benefit_monthly | build_curated_signals.py | cdf-curated_signals | (none: terminal or reference) |
| Curated | customer_content_theme_monthly | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | customer_identity_map | build_identity.py | cdf-identity | build_curated_signals.py; build_golden.py; identity resolution (build_identity.py) |
| Curated | customer_purchase_mix_monthly | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | customer_purchase_monthly | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | customer_recent_content | build_curated_signals.py | cdf-curated_signals | (none: terminal or reference) |
| Curated | customer_recent_timing | build_curated_signals.py | cdf-curated_signals | (none: terminal or reference) |
| Curated | customer_registry | build_identity.py | cdf-identity | build_golden.py; identity resolution (build_identity.py) |
| Curated | customer_service_monthly | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | customer_signal_change | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | customer_use_case_map | build_curated_domain.py | cdf-curated_domain | (none: terminal or reference) |
| Curated | customer_web_activity_monthly | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | digital_event | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py |
| Curated | digital_session | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py; build_golden.py |
| Curated | hs_customer_evidence | build_curated_signals.py | cdf-curated_signals | build_golden.py |
| Curated | identity_link | build_identity.py | cdf-identity | identity resolution (build_identity.py) |
| Curated | individual | build_curated_domain.py | cdf-curated_domain | build_golden.py |
| Curated | login | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py; build_golden.py |
| Curated | loyalty_membership | build_curated_domain.py | cdf-curated_domain | build_golden.py |
| Curated | product | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py |
| Curated | product_benefit | build_curated_domain.py | cdf-curated_domain | (none: terminal or reference) |
| Curated | product_claim | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py |
| Curated | profile_attribute | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py |
| Curated | sales_order | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py; build_golden.py |
| Curated | sales_order_line | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py |
| Curated | service_case | build_curated_domain.py | cdf-curated_domain | build_curated_signals.py; build_golden.py |
| Golden | customer_360 | build_golden.py | cdf-golden | Athena (cdf_golden.v_customer_360) |
| Golden | customer_audience | build_golden.py | cdf-golden | Athena (cdf_golden.v_customer_audience) |
| Golden | customer_features | build_golden.py | cdf-golden | Athena (cdf_golden.v_customer_features) |
| Golden | customer_hidden_signal | build_golden.py | cdf-golden | Athena (cdf_golden.v_customer_hidden_signal) |
| Golden | customer_need_state | build_golden.py | cdf-golden | Athena (cdf_golden.v_customer_need_state) |
