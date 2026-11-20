"""Build data_model/use_case_mapping/use_case_variable_map.csv (HS01 granular attribute map).

Usage: python scripts/build_use_case_map.py
"""
import csv, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "data_model" / "use_case_mapping"
OUT.mkdir(parents=True, exist_ok=True)

EV = {
    "Google Trends": "Growth in 'balance', 'mindful indulgence' and less restrictive wellness language alongside stable interest in treat occasions.",
    "Sprinklr": "Conversation combining enjoyment, guilt, balance, 'treat', restriction fatigue and self-permission.",
    "Web / App": "Repeated movement between indulgence content, serving/occasion content and nutrition information; return visits without a settled path.",
    "Orders": "Continued treat-category purchasing with changing frequency, pack mix or co-purchase patterns rather than simple category exit.",
    "Pega": "Questions or complaints may reveal confusion about portion, suitability or changing expectations (use with other sources).",
    "Salesforce": "Identity and linkage layer; cohort context (who the consumers are).",
    "Synthetic test design": "Negative controls and ambiguous cases so confidence and explanation can be tested.",
}
H, C = "harmonized", "curated"
# (source, layer, table, column, attribute_type, role, status, notes)
R = [
    # ---------------- Google Trends
    ("Google Trends", H, "google_trends", "keyword", "granular", "context", "update_sample_values", "Sample must contain the keyword_theme_map keywords (e.g. mindful indulgence, treat yourself, guilt free treats)"),
    ("Google Trends", H, "google_trends", "market_code", "granular", "context", "exists", "US = HS01 pattern; GB = negative control"),
    ("Google Trends", H, "google_trends", "month", "granular", "signal", "update_sample_values", "Window 2025-10..2026-06 to overlap other sources (sample today: 2025-02..2025-12)"),
    ("Google Trends", H, "google_trends", "search_volume_index", "granular", "signal", "update_sample_values", "Seed: balance / mindful_indulgence / self_permission rising; treat_occasion stable; restriction flat or declining"),
    ("Google Trends", H, "google_trends", "trend_score", "granular", "context", "exists", "Source metric kept as delivered"),
    ("Google Trends", H, "google_trends", "magnitude", "granular", "context", "exists", "Source metric kept as delivered"),
    ("Google Trends", H, "google_trends", "is_partial", "granular", "confidence", "add_to_sample", "true for an incomplete latest month"),
    ("Google Trends", H, "google_trends", "_seed_scenario", "granular", "ground_truth", "add_to_sample", "HS01_positive (US) | HS01_negative_control (GB); validation only, never a model input"),
    ("Google Trends", H, "keyword_theme_map", "primary_theme", "mapping", "signal", "exists", "balance | mindful_indulgence | restriction | self_permission | treat_occasion | wellness | self_care"),
    ("Google Trends", H, "keyword_theme_map", "secondary_theme", "mapping", "context", "exists", ""),
    ("Google Trends", H, "keyword_theme_map", "product_category", "mapping", "context", "exists", "Scope to cookies / chocolate"),
    ("Google Trends", H, "keyword_theme_map", "persona_relevance", "mapping", "context", "exists", "Assumed relevance only"),
    ("Google Trends", C, "search_interest_monthly", "change_3m_pts", "derived", "signal", "exists", "Growth measure (index points)"),
    ("Google Trends", C, "search_interest_monthly", "trend_direction", "derived", "signal", "exists", "rising | stable | declining | insufficient_history"),
    ("Google Trends", C, "search_interest_monthly", "volatility_6m", "derived", "signal", "exists", "Tests 'stable interest in treat occasions'"),
    ("Google Trends", C, "search_interest_monthly", "months_of_history", "derived", "confidence", "exists", ""),
    ("Google Trends", C, "search_interest_theme_monthly", "theme_direction", "derived", "signal", "exists", "Theme-level read for the golden query"),
    ("Google Trends", C, "search_interest_theme_monthly", "theme_direction", "derived", "negative_control", "exists", "GB: restriction rising + treat_occasion declining"),
    # ---------------- Sprinklr
    ("Sprinklr", H, "social_interactions", "social_post_id", "granular", "provenance", "exists", "Evidence record key"),
    ("Sprinklr", H, "social_interactions", "created_at", "granular", "signal", "exists", "Time; window Jan-Jun 2026 already overlaps"),
    ("Sprinklr", H, "social_interactions", "message", "granular", "signal", "update_sample_values", "Seed enjoyment + guilt, balance, restriction fatigue, self-permission language; today mostly product-review text"),
    ("Sprinklr", H, "social_interactions", "hashtags", "granular", "signal", "update_sample_values", "e.g. TreatYourself | Balance | MindfulIndulgence | NoGuilt"),
    ("Sprinklr", H, "social_interactions", "title", "granular", "context", "exists", ""),
    ("Sprinklr", H, "social_interactions", "sub_brand", "granular", "context", "exists", "Indulge vs Wellness sub-brands"),
    ("Sprinklr", H, "social_interactions", "perspective", "granular", "confidence", "exists", "Consumer posts = evidence; Brand posts excluded or down-weighted"),
    ("Sprinklr", H, "social_interactions", "sentiment_label", "granular", "signal", "exists", "Tension posts are often mixed / neutral, not purely positive"),
    ("Sprinklr", H, "social_interactions", "sentiment_score", "granular", "signal", "exists", ""),
    ("Sprinklr", H, "social_interactions", "reach", "granular", "confidence", "exists", "Weights cohort-level prevalence"),
    ("Sprinklr", H, "social_interactions", "state", "granular", "context", "exists", "Geo cohort alignment with contact.mailing_state"),
    ("Sprinklr", H, "social_interactions", "theme", "granular", "signal", "add_to_sample", "Sprinklr theme tag (multi-value): enjoyment | guilt | balance | restriction_fatigue | self_permission | treat_occasion"),
    ("Sprinklr", H, "social_interactions", "emotion", "granular", "signal", "add_to_sample", "joy | guilt | frustration | relief"),
    ("Sprinklr", H, "social_interactions", "occasion", "granular", "context", "add_to_sample", "coffee_break | after_dinner | tv_evening | sharing | gifting"),
    ("Sprinklr", H, "social_interactions", "_seed_scenario", "granular", "ground_truth", "add_to_sample", "HS01_positive | HS01_negative_control | HS01_ambiguous | none"),
    # ---------------- Web / App
    ("Web / App", H, "clickstream_events", "customer_id", "granular", "linkage", "exists", "100% linked"),
    ("Web / App", H, "clickstream_events", "event_id", "granular", "provenance", "exists", ""),
    ("Web / App", H, "clickstream_events", "visit_id", "granular", "signal", "update_sample_values", "Need 3+ visits per HS01 customer for 'return visits' (today 1 visit each)"),
    ("Web / App", H, "clickstream_events", "event_ts", "granular", "signal", "exists", "Sequence / recurrence"),
    ("Web / App", H, "clickstream_events", "event_name", "granular", "signal", "update_sample_values", "Add purchase; 'no settled path' = repeated views without purchase"),
    ("Web / App", H, "clickstream_events", "page_path", "granular", "context", "update_sample_values", "Add content pages e.g. /inspiration/after-dinner-treats, /nutrition/cookies"),
    ("Web / App", H, "clickstream_events", "page_content_type", "granular", "context", "exists", "content | product"),
    ("Web / App", H, "clickstream_events", "search_term", "granular", "signal", "update_sample_values", "Natural-language searches e.g. 'is a daily treat ok', 'snacks for movie night'"),
    ("Web / App", H, "clickstream_events", "sub_brand", "granular", "context", "exists", ""),
    ("Web / App", H, "clickstream_events", "social_post_id", "granular", "linkage", "exists", "Bridge from social conversation to the individual journey"),
    ("Web / App", H, "clickstream_events", "content_topic", "granular", "signal", "add_to_sample", "indulgence | occasion_serving | nutrition | recipe"),
    ("Web / App", H, "clickstream_events", "session_number", "granular", "signal", "add_to_sample", "GA-style session count per user"),
    ("Web / App", H, "clickstream_events", "engagement_time_sec", "granular", "confidence", "add_to_sample", "Distinguishes reading from bouncing"),
    # ---------------- Orders
    ("Orders", H, "salesforce_order", "customer_id", "granular", "linkage", "update_sample_values", "Seed valid contact ids (47% resolved today)"),
    ("Orders", H, "salesforce_order", "order_number", "granular", "provenance", "exists", ""),
    ("Orders", H, "salesforce_order", "created_date", "granular", "signal", "exists", "Purchase frequency over time"),
    ("Orders", H, "salesforce_order", "sub_brand", "granular", "signal", "exists", "Indulge / Classic / Wellness mix over time"),
    ("Orders", H, "salesforce_order", "order_type", "granular", "context", "exists", ""),
    ("Orders", H, "order_item", "product_key", "granular", "signal", "add_to_sample", "NEW table: co-purchase within an order"),
    ("Orders", H, "order_item", "quantity", "granular", "signal", "add_to_sample", "NEW table"),
    ("Orders", H, "order_item", "pack_size", "granular", "signal", "add_to_sample", "single | mini | sharing | family (portion / pack mix)"),
    ("Orders", H, "order_item", "unit_price", "granular", "context", "add_to_sample", "NEW table"),
    ("Orders", H, "product", "indulgence_tier", "mapping", "signal", "add_to_sample", "NEW table: indulgent | classic | better_for_you (taxonomy mapping on sub_brand)"),
    ("Orders", H, "product", "category", "mapping", "context", "add_to_sample", "cookies | chocolate | beauty"),
    ("Orders", H, "product", "nutrition_claims", "mapping", "context", "add_to_sample", "Product hypothesis only - guardrail: 'low sugar' is not the answer"),
    # ---------------- Pega
    ("Pega", H, "pega_data", "service_request_id", "granular", "provenance", "exists", ""),
    ("Pega", H, "pega_data", "customer_id", "granular", "linkage", "update_sample_values", "Seed native customer id (79% via email today)"),
    ("Pega", H, "pega_data", "created_date", "granular", "signal", "exists", ""),
    ("Pega", H, "pega_data", "verbatim", "granular", "signal", "update_sample_values", "Seed portion / suitability / expectation text e.g. 'is one bar a reasonable daily treat?'"),
    ("Pega", H, "pega_data", "reason_type", "granular", "context", "exists", "Inquiry vs Complaint"),
    ("Pega", H, "pega_data", "reason_code", "granular", "context", "update_sample_values", "Add codes e.g. Portion / Serving Question, Suitability / Ingredients"),
    ("Pega", H, "pega_data", "sub_brand", "granular", "context", "exists", ""),
    ("Pega", H, "pega_data", "inquiry_topic", "granular", "signal", "add_to_sample", "portion | suitability | nutrition | expectation_change"),
    # ---------------- Salesforce
    ("Salesforce", H, "contact", "customer_id", "granular", "linkage", "exists", "Identity hub"),
    ("Salesforce", H, "contact", "birthdate", "granular", "context", "exists", "Age cohort"),
    ("Salesforce", H, "contact", "mailing_state", "granular", "context", "exists", "Geo cohort (aligns with social state)"),
    ("Salesforce", H, "contact", "mailing_country", "granular", "context", "update_sample_values", "Conform to ISO-2 (USA vs United States vs US)"),
    ("Salesforce", H, "contact", "has_opted_out_of_email", "granular", "context", "exists", "Activation eligibility for the Brand Act"),
    ("Salesforce", H, "contact", "declared_preferences", "granular", "context", "add_to_sample", "e.g. balanced_lifestyle | treats | low_sugar (zero-party)"),
    ("Salesforce", H, "salesforce_user", "last_login_date", "granular", "context", "exists", ""),
    # ---------------- Ground truth
    ("Synthetic test design", H, "contact", "_seed_persona", "granular", "ground_truth", "add_to_sample", "One of the 10 personas; validation only"),
    ("Synthetic test design", H, "contact", "_seed_scenario", "granular", "ground_truth", "add_to_sample", "HS01_positive | HS01_negative_control | HS01_ambiguous | none; drives seeding of web, orders, Pega"),
]
cols = ["use_case", "source_platform", "brief_evidence", "layer", "table", "column",
        "attribute_type", "role", "status", "notes"]
with (OUT / "use_case_variable_map.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for src, layer, table, col, atype, role, status, notes in R:
        w.writerow(["HS01", src, EV[src], layer, table, col, atype, role, status, notes])
print(len(R), "rows")
from collections import Counter
print(Counter(r[6] for r in R))
print(Counter((r[0], r[6]) for r in R))
