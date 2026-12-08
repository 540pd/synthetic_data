# Sprinklr

> Snapshot of the "Sprinklr" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-27.

Sprinklr is now a source (decision OD21), so nothing is parked any more. Posts are market context: their authors are never resolved to customers. The one personal link is the web: a social visit names the brand or influencer post it came from. All Sprinklr evidence is supporting, so no use-case status or audience changed.

## Through the layers

| Layer | Table | Rows | Notes |
| --- | --- | --- | --- |
| Raw | social_interactions_<yyyymmdd>_1.csv (contract social_interactions, 39 columns) | 637 posts | The client's export format; engagement of 1000 and more carries a thousands separator ("1,247") |
| Raw | clickstream: eventProperties{social_post_id, social_message_id, social_platform} | 769 events, 194 visits | Every event of a social visit names its post; the session source is the platform (instagram, facebook, t.co, youtube) |
| Harmonized | social_interactions (41 columns) | 637 | Post and message ids renamed; earned_engagement a number; hashtags lower-cased; country as ISO code; author fields kept for later (never resolved) |
| Catalogue | social_topic_map (data_model/signal_model) | 24 hashtags | Hashtag → theme (treat_occasion, balance, restriction, values, self_care, wellness) and category, or a brand tag |
| Curated | social_post | 637 | One row per post: platform, perspective, published_at, theme, category, sentiment, reach |
| Curated | social_theme_monthly | 130 | Theme × category × market × month: the theme's share of consumer mentions over 3 months, its change against the 3 before, direction |
| Curated | digital_session.social_post_ref | 194 visits | The post the visit came from |
| Signals | customer_web_activity_monthly | — | social_values_post_sessions, social_self_care_post_sessions, and two indicators |

## The generated export

Nov 2025 to Nov 2026, every month: 6 brand posts (rotating values, self-care, treats and balance), 4 influencer posts and 40 consumer mentions, on Instagram, Facebook, X and YouTube. Each post has a theme hashtag and a brand hashtag from the catalogue. Consumer talk ramps from Apr to Oct 2026: balance from 10% to 27% of mentions, restriction from 16% to 7%, treats steady at 34%. Sentiment depends on the theme (restriction talk is the most negative). The posts have their own random stream; in the clickstream only the social visits changed (their source, referrer and post fields).

## Evidence

| Rule | Use case | Source | Strength | Fires when | Result |
| --- | --- | --- | --- | --- | --- |
| HS01_SOCIAL_BALANCE_TALK | HS01 | market (Sprinklr) | supporting | in a category the customer bought, in the last window month: balance talk rising, treat talk not declining, restriction talk not rising | 135 supporting (cookies buyers: balance +15 points); chocolate balance +4 points, below the threshold; 52 no; 13 unknown |
| HS04_WEB_FROM_VALUES_POST | HS04 | web | supporting | a window visit came from a post about sourcing or sustainability | P05: all 10 (they stay HS04 partial, the control) |
| HS03_WEB_FROM_SELF_CARE_POST | HS03 | web | supporting | a window visit came from a post about self-care routines | P11 9 of 10, P12 10, P05 2 |

Results: no status and no audience membership changed. Need-state scores moved for 52 customers; one P05 customer's primary reading moved from HS02 to HS04 (a tie broken by the values-post visits; still partial, low confidence). Spec expectations: P01 must have the social balance talk, P05 the values-post visits, and P11 (beauty only) must not have the snack conversation.

## Checks

| Rule | Level | Check | Checked | Result |
| --- | --- | --- | --- | --- |
| PL34 | error | A post id is unique, and a post is ingested after it was published | 637 | pass |
| PL35 | error | A web visit from social names an existing Sprinklr post, on the same platform, published before the visit | 769 | pass |
| PL36 | warning | Owned content is written by the brand and earned mentions by consumers or influencers | 637 | pass |

The downstream lineage audit traces both curated social tables to raw and recomputes social_theme_monthly and every social evidence row (0 mismatches). Tests in datagen/tests/test_social_raw.py check the format, the hashtags, the shift in consumer talk and the web link. The raw-to-harmonized notebook harmonizes the export; the curated-to-signals notebook builds social_post and social_theme_monthly before the signals. All four notebooks match the reference build; 707 tests pass.

## Not yet

- HS06 ("a niche behaviour is becoming normal"): needs a profile and a control, with Trends and Sprinklr together.
- Reading the post text (themes come from hashtags only).
