# Use-case scenarios in the data

Generated from the reference build (as of 2026-11-23) by `scripts/build_use_case_scenarios.py`; regenerate after every build. Each Hidden Signal is shown with a real customer of the data: what they did in the baseline (May–Jul 2026) and the window (Aug–Oct 2026), the evidence the pipeline found, and the status, need state and audience it concluded. A look-alike follows: a customer whose data resembles the signal but should not, or only weakly, read as it. Customer ids are the golden `customer_id`; the source id is the Salesforce Contact (or the browser id of an anonymous visitor).

Status rules: **supported** needs core web and core order evidence and no counter evidence; **partial** has some core evidence; **counter** means counter evidence fired; supporting evidence (including market and social context) adds confidence but never qualifies. Audiences take supported customers whose primary need state is the use case with high or medium confidence.

## Summary

| Use case | Name | Positive profile | Look-alikes | Supported / partial / counter (positive profile) | Audience members |
| --- | --- | --- | --- | --- | --- |
| HS01 | Indulgence is being renegotiated | P01 Mindful Treater, P24 Chocolate Mindful Treater, P25 Gradual Rebalancer, P26 Family Rebalancer | P02 Cutting Back, P03 Treat & Values Juggler, P27 Wavering Treater, P84 Balance in Mind, Same Basket, P16 Settled Loyalist, P17 Promo-Driven Family Shopper, P18 Anonymous Explorer, P19 Stocked-Out Family Shopper | 22 / 0 / 0 | 24 |
| HS02 | A familiar ritual no longer fits | P09 Ritual Adapter, P28 Breakfast on the Go, P29 Smaller Gatherings Host, P46 Quiet Pack Downsizer, P64 Pack Fit Complainer | P10 Promo Pack Switcher, P65 Brand-Switching Downsizer, P66 Silent Pack Switcher, P67 Party Ideas Reader, P17 Promo-Driven Family Shopper, P19 Stocked-Out Family Shopper | 31 / 0 / 0 | 31 |
| HS03 | A new routine is taking hold | P11 Routine Builder, P30 Sun-Care Starter, P31 Serum Beginner, P47 Private Routine Builder, P52 Committed Routine Starter | P12 One-off Browser, P53 Routine Reader, Not Yet Buying, P54 Shy Routine Reader, P55 Starter Kit Buyer, P56 Trial Returner, P57 Serum Loyalist Reading Up, P58 Routine Window Shopper, P18 Anonymous Explorer | 33 / 0 / 0 | 33 |
| HS04 | Values are entering everyday choice | P04 Values-Led Switcher, P32 Ethical Gifter, P33 Household Values Shopper, P48 Quiet Values Switcher | P05 Claim-Curious Browser, P68 Values Switcher, Buying Less, P69 Values Reader, Fewer Orders, P70 Values Article Reader, P18 Anonymous Explorer | 23 / 2 / 0 | 23 |
| HS05 | An old favourite is being reconsidered | P34 Recipe Doubter, P35 Disappointed Gifter, P79 Window-Shopping Fan | P15 Fading Favourite, P80 Declared Fan, Buying Less, P19 Stocked-Out Family Shopper, P20 Service-Hit Shopper, P81 Steady Regular | 14 / 1 / 0 | 24 |
| HS06 | A niche behaviour is becoming normal | P22 Mainstream Adopter, P36 Protein Snack Curious, P37 Newsletter Zero-Sugar Trier, P49 Unsure Zero-Sugar Trier, P59 Protein Convert, P60 Quiet Protein Adopter, P61 Protein Swapper | P23 One-time Trier, P62 Zero-Sugar Switcher, P63 Influenced, Not Buying | 35 / 5 / 0 | 35 |
| HS07 | Tradition is adapting | P21 Tradition Keeper, P38 Nut-Free Gathering, P39 Budget Birthday Baker, P73 Quiet Nut-Free Host | P74 Budget Baker, Fewer Treats, P75 Recipe Baker, Fewer Orders | 25 / 0 / 0 | 25 |
| HS08 | An aspiration is hard to sustain | P06 Restarter, P40 Gym Restarter, P41 Weekend Baker on a Break, P76 Quiet Restarter | P07 Drifting Away, P08 Seasonal Pauser, P77 Brand Fan, Back Again, P78 Lapsed Newsletter Clicker, P81 Steady Regular | 25 / 0 / 0 | 11 |
| HS09 | A trade-off is preventing commitment | P13 Undecided Comparer, P42 Gift Box or Everyday Treat, P43 Protein Bar or Treat, P50 Silent Weigher, P82 Two-Visit Weigher | P83 Cart and Leave | 30 / 0 / 0 | 30 |
| HS10 | A life transition changes category expectations | P14 Life-Stage Shifter, P44 Empty Nest, P45 Newly Retired, P51 Empty Nest, New Treat, P71 Quiet Empty Nester | P72 New Grandparent, P81 Steady Regular | 25 / 5 / 0 | 22 |

## HS01 — Indulgence is being renegotiated

*Unresolved tension.* Understanding need UN06 Values Alignment; brand act AU02 Permission Granting.

**Story (P01 Mindful Treater):** Keeps buying treats, but in smaller packs and alongside better-for-you products, while reading balance and portion content.

#### Example: P01 Mindful Treater (positive), user 1

- **Customer:** `cus_d5f7aa057e9254babaf518d16f7cb761` (source 00380000P01U001; persona health and wellness seeker; known customer, market US, top category cookies, 6 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 11 | 12 | stable |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 6 | stable |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0.0909 | 1 | rising |
| Share of indulgent orders that also contain better-for-you (`indulgent_with_bfy_share`) | 0 | 0.6667 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 6 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 6 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 3 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Visits by a returning browser (`web_returning_sessions`) | 7 | 7 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.5 | 0.1429 | declining |
| Better-for-you units (`better_for_you_units`) | 0 | 4 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=11.0; window(indulgent_orders)=6.0; window(indulgent_units)=12.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.6934 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.6667 | **yes** |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=6.0; window(theme_views_balance)=6.0; window(theme_views_wellness)=0; wi... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=balanced_lifestyle;treats | **yes** |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=2.0 | **yes** |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=7.0; window(web_conversion_share)=0.1429 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=stable | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=6.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=11.0; window(indulgent_units)=12.0; window(better_for_you_units)=4.0; baseline(be... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Changing co-purchase pattern: treats bought alongside balance products; Repeated movement between indulgence; occasion and nutrition content; Declared balance alongside treats (zero-party; weak on its own); Natural-language questions about treats and portions; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **supported**; need state HS01 (supported, confidence high); member of **Balance-seeking treaters** (`hs01_balance_treaters`), activatable, channels sms; web.
- **Across the profile's 8 customers:** supported 8.

**Story (P24 Chocolate Mindful Treater):** A chocolate lover: keeps the chocolate, moves from sharing bars to minis and single bars, and adds the better-for-you dark chocolate (Chocolate SB Balance) to the same baskets; reads the chocolate portion guide and balance content.

#### Example: P24 Chocolate Mindful Treater (positive), user 1

- **Customer:** `cus_bec1beb92e64596d83ae1b40a0b3bf40` (source 00380000P24U001; persona indulgence seeker; known customer, market US, top category chocolate, 7 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 16 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 7 | rising |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0 | 0.9375 | rising |
| Share of indulgent orders that also contain better-for-you (`indulgent_with_bfy_share`) | 0 | 0.8571 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 9 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 3 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 3 | new |
| Questions to care comparing a treat with a lighter version, or about ingredients and nutrition (`care_balance_questions`) | 0 | 1 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Visits by a returning browser (`web_returning_sessions`) | 7 | 8 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.375 | 0.25 | stable |
| Better-for-you units (`better_for_you_units`) | 0 | 6 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=5.0; window(indulgent_orders)=7.0; window(indulgent_units)=16.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.7218 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.8571 | **yes** |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=9.0; window(theme_views_balance)=3.0; window(theme_views_wellness)=0; wi... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=1.0; window(care_suitability_questions)=0.0 | **yes** |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=balanced_lifestyle;treats | **yes** |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=2.0 | **yes** |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=8.0; window(web_conversion_share)=0.25 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=7.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=rising | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=3.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=16.0; window(better_for_you_units)=6.0; baseline(bet... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Changing co-purchase pattern: treats bought alongside balance products; Repeated movement between indulgence; occasion and nutrition content; Questions comparing a treat with its lighter version, about its nutrition, or whether it suits the household (price questions and large-pack complaints are not HS01); Declared balance alongside treats (zero-party; weak on its own); Natural-language questions about treats and portions; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **supported**; need state HS01 (supported, confidence high); member of **Balance-seeking treaters** (`hs01_balance_treaters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P25 Gradual Rebalancer):** Already buys some small packs; the rebalancing is gradual: large packs do not disappear, better-for-you cookies join about half the baskets. Never fills in a preference: the change shows in behaviour only.

#### Example: P25 Gradual Rebalancer (positive), user 1

- **Customer:** `cus_fe5ec722b21c537d9992e3d49e007ca0` (source 00380000P25U001; persona health and wellness seeker; known customer, market US, top category chocolate, 7 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 10 | 11 | stable |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 7 | rising |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0.3 | 0.9091 | rising |
| Share of indulgent orders that also contain better-for-you (`indulgent_with_bfy_share`) | 0.3333 | 0.7143 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 5 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 1 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 1 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 2 | new |
| Visits by a returning browser (`web_returning_sessions`) | 6 | 5 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.375 | 0.2 | stable |
| Better-for-you units (`better_for_you_units`) | 2 | 5 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=10.0; window(indulgent_orders)=7.0; window(indulgent_units)=11.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.3934 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.381 | **yes** |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=5.0; window(theme_views_balance)=1.0; window(theme_views_wellness)=1.0; ... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0.0; window(care_suitability_questions)=0.0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)= | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=5.0; window(web_conversion_share)=0.2 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=7.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=rising | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=1.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=10.0; window(indulgent_units)=11.0; window(better_for_you_units)=5.0; baseline(be... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Changing co-purchase pattern: treats bought alongside balance products; Repeated movement between indulgence; occasion and nutrition content; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **supported**; need state HS01 (supported, confidence high); member of **Balance-seeking treaters** (`hs01_balance_treaters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P26 Family Rebalancer):** A family household: the family packs stay for the household, but better-for-you family and sharing cookies join them, and a parent adds single treats for themself. Reads occasion and nutrition content; declares balance early.

#### Example: P26 Family Rebalancer (positive), user 1

- **Customer:** `cus_220ae4a0d5f553d9a06f1327082611a7` (source 00380000P26U001; persona health and wellness seeker; known customer, market US, top category cookies, 7 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 16 | 25 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 7 | 7 | stable |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0 | 0.68 | rising |
| Share of indulgent orders that also contain better-for-you (`indulgent_with_bfy_share`) | 0 | 1 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 6 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 2 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 4 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Visits by a returning browser (`web_returning_sessions`) | 6 | 6 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.4286 | 0.1667 | declining |
| Better-for-you units (`better_for_you_units`) | 0 | 8 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=16.0; window(indulgent_orders)=7.0; window(indulgent_units)=25.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.4643 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=1.0 | **yes** |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=6.0; window(theme_views_balance)=2.0; window(theme_views_wellness)=4.0; ... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0.0; window(care_suitability_questions)=0.0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=balanced_lifestyle;treats | **yes** |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=2.0 | **yes** |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.1667 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=7.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=stable | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=2.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=16.0; window(indulgent_units)=25.0; window(better_for_you_units)=8.0; baseline(be... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Changing co-purchase pattern: treats bought alongside balance products; Repeated movement between indulgence; occasion and nutrition content; Declared balance alongside treats (zero-party; weak on its own); Natural-language questions about treats and portions; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **supported**; need state HS01 (supported, confidence high); member of **Balance-seeking treaters** (`hs01_balance_treaters`), activatable, channels email; sms; web.
- **Across the profile's 4 customers:** supported 4.

**Story (P02 Cutting Back):** Looks like HS01 at first (nutrition interest, fewer treats) but is leaving the category in a restriction-led way.

#### Look-alike: P02 Cutting Back (negative control), user 1

- **Customer:** `cus_4c722a8d05425718a0bef2d1526eef3e` (source 00380000P02U001; persona health and wellness seeker; known customer, market US, top category cookies, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 12 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 0 | stopped |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0.25 | - | insufficient_data |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 1 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 3 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 3 | new |
| Visits by a returning browser (`web_returning_sessions`) | 4 | 4 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.4 | 0 | declining |
| Restriction content views (`theme_views_restriction`) | 0 | 5 | new |
| Better-for-you units (`better_for_you_units`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=12.0; window(indulgent_orders)=0.0; window(indulgent_units)=0.0 | no |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=None | unknown |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=None | unknown |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=1.0; window(theme_views_balance)=0; window(theme_views_wellness)=3.0; wi... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=low_sugar | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=4.0; window(web_conversion_share)=0.0 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=0.0 | no |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=stopped | **yes** |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=5.0; window(theme_views_balance)=0; direction(theme_views_restriction)=new | **yes** |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=12.0; window(indulgent_units)=0.0; window(better_for_you_units)=1.0; baseline(bet... | **yes** |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=None | unknown |

- **What looks like the signal:** Repeated movement between indulgence; occasion and nutrition content; Return visits without a settled path; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Why it reads differently:** Simple category exit (the brief's contrast case); Restriction-led rather than balance-led content; Treats replaced by better-for-you products (keep-out: not 'consumers want lower-sugar cookies') (counter evidence).
- **Result:** HS01 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** counter 10.

**Story (P03 Treat & Values Juggler):** The same change reads as balance (smaller treats) and as values (responsibly sourced chocolate). Both readings are supported, so the need state must report low confidence, name the alternative, and keep the customer out of audiences.

#### Look-alike: P03 Treat & Values Juggler (ambiguous), user 1

- **Customer:** `cus_047295d58a41564797a25fd521395b5c` (source 00380000P03U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 8 | 8 | stable |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 4 | declining |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0 | 1 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 1 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 4 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 2 | new |
| Visits by a returning browser (`web_returning_sessions`) | 3 | 6 | rising |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.4 | 0.3333 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=8.0; window(indulgent_orders)=4.0; window(indulgent_units)=8.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.7843 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.0 | no |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=1.0; window(theme_views_balance)=4.0; window(theme_views_wellness)=0; wi... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=sustainability;treats | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.3333 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=4.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=declining | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=4.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=8.0; window(indulgent_units)=8.0; window(better_for_you_units)=0.0; baseline(bett... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Repeated movement between indulgence; occasion and nutrition content; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **supported**; need state HS04 (supported, confidence low, alternative HS01); not in the use case's audience.
- **Across the profile's 10 customers:** supported 10.

**Story (P27 Wavering Treater):** Looks like HS01: buys better-for-you alongside the treat and reads balance content. But treat buying falls by more than half while better-for-you rises: the treat is being replaced, not renegotiated. The HS01 definition (fixed before tuning) excludes it as substitution (HS01_COUNTER_SUBSTITUTION), protecting the brief's keep-out.

#### Look-alike: P27 Wavering Treater (negative control), user 1

- **Customer:** `cus_38cab00885cc589b860c07ad6bbf2cca` (source 00380000P27U001; persona indulgence seeker; known customer, market US, top category chocolate, 4 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 17 | 6 | declining |
| Orders containing an indulgent product (`indulgent_orders`) | 8 | 4 | declining |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0.1176 | 0.3333 | stable |
| Share of indulgent orders that also contain better-for-you (`indulgent_with_bfy_share`) | 0 | 1 | rising |
| Treat / occasion content views (`theme_views_treat_occasion`) | 0 | 4 | new |
| Balance / portion content views (`theme_views_balance`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 3 | new |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 0 | 4 | new |
| Visits by a returning browser (`web_returning_sessions`) | 10 | 6 | declining |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.6364 | 0.3333 | declining |
| Restriction content views (`theme_views_restriction`) | 0 | 1 | new |
| Better-for-you units (`better_for_you_units`) | 0 | 9 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=17.0; window(indulgent_orders)=4.0; window(indulgent_units)=6.0 | no |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.0 | no |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=1.0 | **yes** |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=4.0; window(theme_views_balance)=3.0; window(theme_views_wellness)=3.0; ... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0.0; window(care_suitability_questions)=0.0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)= | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.3333 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=4.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=declining | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=1.0; window(theme_views_balance)=3.0; direction(theme_views_restriction)=new | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=17.0; window(indulgent_units)=6.0; window(better_for_you_units)=9.0; baseline(bet... | **yes** |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Changing co-purchase pattern: treats bought alongside balance products; Repeated movement between indulgence; occasion and nutrition content; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Why it reads differently:** Treats replaced by better-for-you products (keep-out: not 'consumers want lower-sugar cookies') (counter evidence).
- **Result:** HS01 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 3 customers:** counter 3.

**Story (P84 Balance in Mind, Same Basket):** They update their preferences to "a balanced lifestyle, with treats" and ask care what is in their Oreo family pack, but the basket does not move: the same family pack twice a month, in the app, before and after. The intention is declared and voiced, the treats are kept, and no portion or better-for-you shift follows yet (M1 + M3, no M2).

#### Look-alike: P84 Balance in Mind, Same Basket (ambiguous), user 1

- **Customer:** `cus_b355e01826c45164b8b7133628fdfb99` (source 00380000P84U001; persona indulgence seeker; known customer, market US, top category cookies, 6 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 8 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 6 | rising |
| Questions to care comparing a treat with a lighter version, or about ingredients and nutrition (`care_balance_questions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=5.0; window(indulgent_orders)=6.0; window(indulgent_units)=8.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=-0.2157 | no |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.0 | no |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=0; window(theme_views_balance)=0; window(theme_views_wellness)=0; window... | unknown |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=1.0; window(care_suitability_questions)=0.0 | **yes** |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)=balanced_lifestyle;treats | **yes** |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0 | unknown |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=0; window(web_conversion_share)=None | unknown |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; cookies=no | no |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=rising | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=0; direction(theme_views_restriction)=no_act... | unknown |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=8.0; window(better_for_you_units)=0.0; baseline(bett... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Continued treat-category purchasing rather than simple category exit; Questions comparing a treat with its lighter version, about its nutrition, or whether it suits the household (price questions and large-pack complaints are not HS01); Declared balance alongside treats (zero-party; weak on its own); Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions.
- **Result:** HS01 status **partial**; need state HS01 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P16 Settled Loyalist):** Same products at the same rhythm in baseline and window; only the US calendar moves their basket (holiday items). Population baseline for the seasonal adjustment of the signal rules (step 4).

#### Look-alike: P16 Settled Loyalist (control), user 1

- **Customer:** `cus_59c040a1fbf457ef8f17f9fa7749d48d` (source 00380000P16U001; persona loyal premium buyer; known customer, market US, top category chocolate, 5 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 7 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 5 | rising |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0 | 0.4286 | stable |
| Visits by a returning browser (`web_returning_sessions`) | 4 | 6 | rising |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.4 | 0.6667 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=5.0; window(indulgent_orders)=5.0; window(indulgent_units)=7.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.2129 | **yes** |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.0 | no |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=0; window(theme_views_balance)=0; window(theme_views_wellness)=0; window... | no |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0.0; window(care_suitability_questions)=0.0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)= | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.6667 | no |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=5.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; beauty=no; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; beauty=no; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=rising | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=0; direction(theme_views_restriction)=no_act... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=7.0; window(better_for_you_units)=0.0; baseline(bett... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Continued treat-category purchasing rather than simple category exit; Changing pack mix: portion control gains share of treat buying; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **partial**; need state HS01 (partial, confidence low); not in the use case's audience.
- **Across the profile's 10 customers:** none 6, partial 4.

**Story (P17 Promo-Driven Family Shopper):** Buys family and sharing packs when FAMILY20 runs (holiday promotions), little in between, in both periods. Population baseline for the seasonal adjustment; the contrast case for promotion-explained change (HS02 later).

#### Look-alike: P17 Promo-Driven Family Shopper (control), user 1

- **Customer:** `cus_a5558161e6a35f69a71feb9bf9ff5ceb` (source 00380000P17U001; persona promotion driven family shopper; known customer, market US, top category cookies, 3 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 3 | 10 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 2 | 3 | rising |
| Visits by a returning browser (`web_returning_sessions`) | 6 | 6 | stable |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.1429 | 0.1667 | stable |
| Better-for-you units (`better_for_you_units`) | 3 | 0 | stopped |
| Share of orders with a promotion code (`promotion_order_share`) | 1 | 0.6667 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=3.0; window(indulgent_orders)=3.0; window(indulgent_units)=10.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=-0.2157 | no |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=None | unknown |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=0; window(theme_views_balance)=0; window(theme_views_wellness)=0; window... | no |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)= | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.1667 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=3.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=rising | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=0; direction(theme_views_restriction)=no_act... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=3.0; window(indulgent_units)=10.0; window(better_for_you_units)=0.0; baseline(bet... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.6667 | **yes** |

- **What looks like the signal:** Continued treat-category purchasing rather than simple category exit; Return visits without a settled path; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Why it reads differently:** The shift is explained by promotions (counter evidence).
- **Result:** HS01 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** counter 10.

**Story (P18 Anonymous Explorer):** Browsers that read HS01-like content mixes (indulgence, balance, portions) and never log in. They resolve to anonymous customers anchored on their GA client id: web evidence can accumulate, but with no orders they never reach "supported", and as anonymous customers they are never activatable. (Browsers that later log in are P11.)

#### Look-alike: P18 Anonymous Explorer (control), user 1

- **Customer:** `cus_c5a06c67c6fb56e0bf2980a2f9290f78` (source 786305578.1744229583; persona unknown or anonymous visitor; anonymous customer, market US, top category -, 0 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Treat / occasion content views (`theme_views_treat_occasion`) | 8 | 3 | declining |
| Balance / portion content views (`theme_views_balance`) | 6 | 7 | stable |
| Visits moving between signal themes (`web_multi_theme_sessions`) | 5 | 2 | declining |
| Visits by a returning browser (`web_returning_sessions`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=0; window(indulgent_orders)=0; window(indulgent_units)=0 | unknown |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=None | unknown |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=None | unknown |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=3.0; window(theme_views_balance)=7.0; window(theme_views_wellness)=0; wi... | **yes** |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | no contact (anonymous customer) | unknown |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=6.0; window(web_conversion_share)=0.0 | **yes** |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=0 | unknown |
| HS01_MARKET_BALANCE_RISING | market | supporting | no market data for unknown market | unknown |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | no market data for unknown market | unknown |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=no_activity | unknown |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=7.0; direction(theme_views_restriction)=no_a... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=0; window(indulgent_units)=0; window(better_for_you_units)=0; baseline(better_for... | unknown |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=None | unknown |

- **What looks like the signal:** Repeated movement between indulgence; occasion and nutrition content; Return visits without a settled path.
- **Result:** HS01 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P19 Stocked-Out Family Shopper):** Buys the family cookie pack every order in both periods. In the window the pack is out of stock for six weeks (config stockouts, 2026-08-10..2026-09-20): the warehouse ships two sharing packs instead, or refunds the line. Shipped products show the family pack falling; what the customer ordered does not change. No Hidden Signal may fire.

#### Look-alike: P19 Stocked-Out Family Shopper (control), user 1

- **Customer:** `cus_50ba019d3a7f595c9c66994cd6cdeb0e` (source 00380000P19U001; persona loyal family shopper; known customer, market US, top category cookies, 9 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Indulgent (treat) units bought (`indulgent_units`) | 12 | 21 | rising |
| Orders containing an indulgent product (`indulgent_orders`) | 9 | 9 | stable |
| Share of indulgent units bought in mini / single packs (`indulgent_small_pack_share`) | 0 | 0.3333 | stable |
| Visits by a returning browser (`web_returning_sessions`) | 6 | 4 | declining |
| Share of visits ending in a purchase (settled path) (`web_conversion_share`) | 0.7143 | 0.75 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS01_ORD_CATEGORY_KEPT | orders | core | baseline(indulgent_units)=12.0; window(indulgent_orders)=9.0; window(indulgent_units)=21.0 | **yes** |
| HS01_ORD_PACK_MIX | orders | core | change(indulgent_small_pack_share)=0.1176 | no |
| HS01_ORD_CO_PURCHASE | orders | core | change(indulgent_with_bfy_share)=0.0 | no |
| HS01_WEB_THEME_MIX | web | core | window(theme_views_treat_occasion)=0; window(theme_views_balance)=0; window(theme_views_wellness)=0; window... | no |
| HS01_CARE_PORTION_QUESTIONS | care | core | window(care_balance_questions)=0; window(care_suitability_questions)=0 | no |
| HS01_PROFILE_DECLARED_BALANCE | profile | core | declared_preference(window)= | no |
| HS01_WEB_QUESTIONS | web | supporting | window(web_natural_language_searches)=0.0 | no |
| HS01_WEB_UNSETTLED_RETURNS | web | supporting | window(web_returning_sessions)=4.0; window(web_conversion_share)=0.75 | no |
| HS01_ORD_CONTINUED_TREATS | orders | supporting | window(indulgent_orders)=9.0 | **yes** |
| HS01_MARKET_BALANCE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS01_SOCIAL_BALANCE_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS01_COUNTER_CATEGORY_EXIT | orders | counter | direction(indulgent_orders)=stable | no |
| HS01_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0; window(theme_views_balance)=0; direction(theme_views_restriction)=no_act... | no |
| HS01_COUNTER_SUBSTITUTION | orders | counter | baseline(indulgent_units)=12.0; window(indulgent_units)=21.0; window(better_for_you_units)=0.0; baseline(be... | no |
| HS01_COUNTER_PROMO | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Continued treat-category purchasing rather than simple category exit; Continued treat-category purchasing; Growth in balance / mindful indulgence language with stable interest in treat occasions; Conversation combining enjoyment and balance rather than restriction.
- **Result:** HS01 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 8, partial 2.


## HS02 — A familiar ritual no longer fits

*Routine or occasion shift.* Understanding need UN08 Renewal & Reignition; brand act AU13 Ritual Refresh.

**Story (P09 Ritual Adapter):** The Friday family movie night keeps its meaning, but the big-pack version stops fitting a busier week: family packs give way to mini packs on varied weekdays, and attention moves to occasion ideas. No promotion behind it.

#### Example: P09 Ritual Adapter (positive), user 1

- **Customer:** `cus_9c958797a809508195f26f14a79ecb46` (source 00380000P09U001; persona promotion driven family shopper; known customer, market US, top category cookies, 8 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 5 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 7 | 10 | rising |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 6 | new |
| Packaging complaints about large packs (`care_large_pack_complaints`) | 0 | 1 | new |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 8 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 8 | rising |
| Indulgent (treat) units bought (`indulgent_units`) | 7 | 20 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=5.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=7.0; window(ritual_brand_units)=10.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=6.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=1.0 | **yes** |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=rising | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=7.0; window(indulgent_units)=20.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **Hidden signal in the data:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; Service language about a changed use context (the pack is too big, does not reseal), not simple dissatisfaction; First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **supported**; need state HS02 (supported, confidence high); member of **Ritual adapters** (`hs02_ritual_adapters`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P28 Breakfast on the Go):** The weekend family breakfast with a belVita 12-pack on the table was the ritual. Weekdays got busier: the 12-pack goes stale before it is finished, and belVita is now eaten as single packs on the commute. Attention moves to breakfast-on-the-go ideas. Same brand, same meaning (a proper start to the day), a new form. Not indulgence: HS02 is about the ritual, not about treats. No promotion behind it.

#### Example: P28 Breakfast on the Go (positive), user 1

- **Customer:** `cus_3fa25a06d43154588ed3138757349db4` (source 00380000P28U001; persona loyal premium buyer; known customer, market US, top category cookies, 7 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 6 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 6 | 24 | rising |
| Occasion-ideas content views (`occasion_content_views`) | 1 | 8 | rising |
| Packaging complaints about large packs (`care_large_pack_complaints`) | 0 | 1 | new |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 7 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 0 | 1 | new |
| Indulgent (treat) units bought (`indulgent_units`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=6.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=6.0; window(ritual_brand_units)=24.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=8.0; direction(occasion_content_views)=rising | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=1.0 | **yes** |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=new | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=0.0; window(indulgent_units)=1.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **Hidden signal in the data:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; Service language about a changed use context (the pack is too big, does not reseal), not simple dissatisfaction; First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **supported**; need state HS02 (supported, confidence high); member of **Ritual adapters** (`hs02_ritual_adapters`), activatable, channels email; sms; web.
- **Across the profile's 6 customers:** supported 6.

**Story (P29 Smaller Gatherings Host):** Hosting was the ritual: an Oreo Party pack for the weekend get-together. The gatherings are smaller and more often now, so the party pack is too much and does not keep once opened; regular Oreo sharing packs replace it, and attention moves to ideas for smaller get-togethers. Same brand, same reason (having people over), a new form.

#### Example: P29 Smaller Gatherings Host (positive), user 1

- **Customer:** `cus_759f935dfba55b158e1e136aa7de19d2` (source 00380000P29U001; persona brand advocate; known customer, market US, top category cookies, 7 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 5 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 8 | 11 | rising |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 3 | new |
| Packaging complaints about large packs (`care_large_pack_complaints`) | 0 | 1 | new |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 1 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 7 | rising |
| Indulgent (treat) units bought (`indulgent_units`) | 8 | 14 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=5.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=8.0; window(ritual_brand_units)=11.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=3.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=1.0 | **yes** |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=rising | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=8.0; window(indulgent_units)=14.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **Hidden signal in the data:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; Service language about a changed use context (the pack is too big, does not reseal), not simple dissatisfaction; First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **supported**; need state HS02 (supported, confidence high); member of **Ritual adapters** (`hs02_ritual_adapters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P46 Quiet Pack Downsizer):** The Smaller Gatherings Host's story (family packs give way, the brand and the occasion kept) without a word to care: orders and web only, so they qualify on two sources (level 3-4).

#### Example: P46 Quiet Pack Downsizer (positive), user 1

- **Customer:** `cus_fa2f525824ca5a828a72a360f9c7bb41` (source 00380000P46U001; persona brand advocate; known customer, market US, top category cookies, 6 orders and 10 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 3 | 1 | stable |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 3 | 10 | rising |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 6 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 6 | rising |
| Indulgent (treat) units bought (`indulgent_units`) | 4 | 12 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=3.0; window(family_pack_orders)=1.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=3.0; window(ritual_brand_units)=10.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=6.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=no_activity | no |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=rising | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=4.0; window(indulgent_units)=12.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stable | no |

- **Hidden signal in the data:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **supported**; need state HS02 (supported, confidence high); member of **Ritual adapters** (`hs02_ritual_adapters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P64 Pack Fit Complainer):** The Thursday family-pack night gives way: the pack goes stale before it is finished, they tell care so, and now buy two regular Oreo packs once a month instead of a family pack every fortnight - and read ideas for smaller get-togethers. No minis and fewer orders: the ritual changes form, not the treat.

#### Example: P64 Pack Fit Complainer (positive), user 1

- **Customer:** `cus_7ea4840cb30a589987b55273255d49ec` (source 00380000P64U001; persona indulgence seeker; known customer, market US, top category cookies, 3 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 5 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 5 | 6 | rising |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 4 | new |
| Packaging complaints about large packs (`care_large_pack_complaints`) | 0 | 1 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 3 | declining |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=5.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=5.0; window(ritual_brand_units)=6.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=4.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=1.0 | **yes** |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=no_activity | no |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=declining | no |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=6.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **Hidden signal in the data:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; Service language about a changed use context (the pack is too big, does not reseal), not simple dissatisfaction; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **supported**; need state HS02 (supported, confidence high); member of **Ritual adapters** (`hs02_ritual_adapters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P10 Promo Pack Switcher):** The same pack change as P09, but the promotion calendar explains it: family packs on the summer FAMILY20 weekends, sharing and mini packs on the autumn ones. No occasion content.

#### Look-alike: P10 Promo Pack Switcher (negative control), user 1

- **Customer:** `cus_1aceec7398c6578889a79e3c0fb85321` (source 00380000P10U001; persona promotion driven family shopper; known customer, market US, top category cookies, 4 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 4 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 6 | 9 | rising |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 3 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 4 | 4 | stable |
| Indulgent (treat) units bought (`indulgent_units`) | 6 | 8 | rising |
| Share of orders with a promotion code (`promotion_order_share`) | 1 | 1 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=4.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=6.0; window(ritual_brand_units)=9.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=0.0; direction(occasion_content_views)=no_activity | no |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=stable | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=6.0; window(indulgent_units)=8.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=1.0; direction(family_pack_orders)=stopped | **yes** |

- **What looks like the signal:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Why it reads differently:** The format change follows the promotion calendar (counter evidence).
- **Result:** HS02 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** counter 10.

**Story (P65 Brand-Switching Downsizer):** The family Oreo pack is too big now - they say so to care and read ideas for quick shared treats - but the smaller treat they settle on is a Cadbury single bar, not an Oreo format: the ritual's format changes, and its brand does not stay (M1 + M3, no M2).

#### Look-alike: P65 Brand-Switching Downsizer (ambiguous), user 1

- **Customer:** `cus_60b9568d4414518db6142573e900373b` (source 00380000P65U001; persona indulgence seeker; known customer, market US, top category chocolate, 7 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 5 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 4 | 0 | stopped |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 5 | new |
| Packaging complaints about large packs (`care_large_pack_complaints`) | 0 | 1 | new |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 7 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 7 | rising |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 9 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=5.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=4.0; window(ritual_brand_units)=0 | no |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=5.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=1.0 | **yes** |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=rising | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=9.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **What looks like the signal:** The established format (the family pack) is bought less: lower frequency in the traditional format; Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions; Service language about a changed use context (the pack is too big, does not reseal), not simple dissatisfaction; First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **partial**; need state HS02 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P66 Silent Pack Switcher):** The family Oreo pack gives way to the regular pack, as often as before - nothing said to care, nothing read: the format changes and the brand stays, with no word on why (M1 + M2 from orders alone).

#### Look-alike: P66 Silent Pack Switcher (ambiguous), user 1

- **Customer:** `cus_ad42a5c2a1105e0cb3f8f3c15836fa9c` (source 00380000P66U001; persona indulgence seeker; known customer, market US, top category cookies, 4 orders and 3 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 5 | 0 | stopped |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 5 | 4 | declining |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 4 | declining |
| Indulgent (treat) units bought (`indulgent_units`) | 5 | 4 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=5.0; window(family_pack_orders)=0.0 | **yes** |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=5.0; window(ritual_brand_units)=4.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=0.0; direction(occasion_content_views)=no_activity | no |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=no_activity | no |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=declining | no |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=5.0; window(indulgent_units)=4.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stopped | no |

- **What looks like the signal:** The established format (the family pack) is bought less: lower frequency in the traditional format; The ritual's brand is still bought, in another format: the meaning stays while the form changes; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **partial**; need state HS02 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P67 Party Ideas Reader):** A newsletter member reads ideas for get-togethers and shared treats now and then, but has never bought online: occasion content alone, from the web only (M3 only) - the meaning without any ritual to adapt.

#### Look-alike: P67 Party Ideas Reader (negative control), user 1

- **Customer:** `cus_5fe1acf85d245784921a51d86acc3604` (source 00380000P67U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 3 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Occasion-ideas content views (`occasion_content_views`) | 0 | 5 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=0; window(family_pack_orders)=0 | unknown |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=0; window(ritual_brand_units)=0 | unknown |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=5.0; direction(occasion_content_views)=new | **yes** |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=no_activity | unknown |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=no_activity | unknown |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=0; window(indulgent_units)=0 | unknown |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=None; direction(family_pack_orders)=no_activity | unknown |

- **What looks like the signal:** Engagement with the occasion (lifestyle) holds or grows: usage ideas and alternate occasions.
- **Result:** HS02 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** none 5.

**Story (P17 Promo-Driven Family Shopper):** Buys family and sharing packs when FAMILY20 runs (holiday promotions), little in between, in both periods. Population baseline for the seasonal adjustment; the contrast case for promotion-explained change (HS02 later).

#### Look-alike: P17 Promo-Driven Family Shopper (control), user 1

- **Customer:** `cus_a5558161e6a35f69a71feb9bf9ff5ceb` (source 00380000P17U001; persona promotion driven family shopper; known customer, market US, top category cookies, 3 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 3 | 3 | stable |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 6 | 4 | declining |
| Orders containing an indulgent product (`indulgent_orders`) | 2 | 3 | rising |
| Indulgent (treat) units bought (`indulgent_units`) | 3 | 10 | rising |
| Share of orders with a promotion code (`promotion_order_share`) | 1 | 0.6667 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=3.0; window(family_pack_orders)=3.0 | no |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=6.0; window(ritual_brand_units)=4.0 | **yes** |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=0.0; direction(occasion_content_views)=no_activity | no |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=no_activity | no |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=rising | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=3.0; window(indulgent_units)=10.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.6667; direction(family_pack_orders)=stable | no |

- **What looks like the signal:** The ritual's brand is still bought, in another format: the meaning stays while the form changes; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 8, counter 2.

**Story (P19 Stocked-Out Family Shopper):** Buys the family cookie pack every order in both periods. In the window the pack is out of stock for six weeks (config stockouts, 2026-08-10..2026-09-20): the warehouse ships two sharing packs instead, or refunds the line. Shipped products show the family pack falling; what the customer ordered does not change. No Hidden Signal may fire.

#### Look-alike: P19 Stocked-Out Family Shopper (control), user 1

- **Customer:** `cus_50ba019d3a7f595c9c66994cd6cdeb0e` (source 00380000P19U001; persona loyal family shopper; known customer, market US, top category cookies, 9 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders with a family pack (threshold 2: one cancelled or missed order is noise, not a decline) (`family_pack_orders`) | 9 | 9 | stable |
| Units of the brands bought in family packs in the baseline: baseline in any format, window in other formats (the ritual kept in a new form) (`ritual_brand_units`) | 11 | 5 | declining |
| Orders with a mini or single snack pack (`small_format_snack_orders`) | 0 | 3 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 9 | 9 | stable |
| Indulgent (treat) units bought (`indulgent_units`) | 12 | 21 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS02_ORD_FAMILY_PACK_DECLINE | orders | core | baseline(family_pack_orders)=9.0; window(family_pack_orders)=9.0 | no |
| HS02_ORD_RITUAL_BRAND_KEPT | orders | core | baseline(ritual_brand_units)=11.0; window(ritual_brand_units)=5.0 | no |
| HS02_WEB_OCCASION_SHIFT | web | core | window(occasion_content_views)=0.0; direction(occasion_content_views)=no_activity | no |
| HS02_CARE_LARGE_PACK_FIT | care | core | window(care_large_pack_complaints)=0 | no |
| HS02_ORD_SMALL_FORMAT_TRIAL | orders | supporting | direction(small_format_snack_orders)=new | **yes** |
| HS02_ORD_CATEGORY_KEPT | orders | supporting | direction(indulgent_orders)=stable | **yes** |
| HS02_MARKET_ON_THE_GO | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_SOCIAL_RITUAL_TALK | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS02_COUNTER_CATEGORY_EXIT | orders | counter | baseline(indulgent_units)=12.0; window(indulgent_units)=21.0 | no |
| HS02_COUNTER_PROMO_DRIVEN | orders | counter | window(promotion_order_share)=0.0; direction(family_pack_orders)=stable | no |

- **What looks like the signal:** First mini or single snack packs; The category stays: the ritual adapts rather than ends; A stable category with rising interest in faster, smaller, portable or alternate-occasion expressions (Trends); Language of nostalgia or ritual alongside 'no time' or 'not like it used to be' (Sprinklr).
- **Result:** HS02 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.


## HS03 — A new routine is taking hold

*Emerging identity or aspiration.* Understanding need UN01 Identity Confirmation; brand act AU01 Identity Affirmation.

**Story (P11 Routine Builder):** Reads beginner skincare content anonymously in June-July, registers in August (the browser's earlier visits attach to the new customer), then learns over many weeks, asks how-to questions and tries one product per sub-brand.

#### Example: P11 Routine Builder (positive), user 1

- **Customer:** `cus_78bf41028b545d5180bdcc1117e6126a` (source 00380000P11U001; persona digital first new customer; known customer, market US, top category beauty, 3 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 4 | 5 | stable |
| Sub-brands tried for the first time (`new_sub_brands`) | 0 | 3 | new |
| Share of visits made before logging in (attached through the browser) (`anonymous_session_share`) | 1 | 0 | declining |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 1 | 2 | rising |
| Beginner-level content views (`beginner_content_views`) | 8 | 4 | declining |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=5.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=3.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=natural_ingredients | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=1.0; window(anonymous_session_share)=0.0 | **yes** |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0; window(self_care_weeks)=5.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=2.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=4.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=5.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=4.0; baseline(beauty_units)=0 | no |

- **Hidden signal in the data:** Repeated learning over time, not one burst; Sparse or exploratory purchases across several products or formats, not established loyalty; Salesforce link: an interest that started anonymously became a known customer, so progression is observed over time; First-person how-to questions about the routine (is this for me, how do I start); Arrives from social content about self-care routines; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **supported**; need state HS03 (supported, confidence high); member of **Routine builders** (`hs03_routine_builders`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P30 Sun-Care Starter):** An existing snack customer starts a daily sunscreen habit. Through the window they read sun-care content week after week (daily sun care, how to reapply), try two sunscreens rather than settling on one, arrive now and then from #SunCare posts, and tick "I'm building a skincare routine" in the preference centre: interest is becoming self-recognition, but the products are not settled.

#### Example: P30 Sun-Care Starter (positive), user 1

- **Customer:** `cus_72ff5baf51875c19ab0be1a7c6849de4` (source 00380000P30U001; persona health and wellness seeker; known customer, market US, top category beauty, 3 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 5 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 2 | 3 | rising |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 1 | 0 | stopped |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 0 | 3 | new |
| Beginner-level content views (`beginner_content_views`) | 0 | 2 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=5.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=3.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=5.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=3.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=2.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes; cookies=no | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=5.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | no |

- **Hidden signal in the data:** Repeated learning over time, not one burst; Sparse or exploratory purchases across several products or formats, not established loyalty; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); Arrives from social content about self-care routines; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **supported**; need state HS03 (supported, confidence high); member of **Routine builders** (`hs03_routine_builders`), activatable, channels email; sms; web.
- **Across the profile's 6 customers:** supported 6.

**Story (P31 Serum Beginner):** A customer who bought a sunscreen once starts learning a proper skincare routine: how-to content over many weeks (routine basics, how to layer a serum), first-person questions ("what serum should I use first"), a serum tried from each line instead of one settled favourite, and "I'm building a skincare routine" ticked in the preference centre. Curiosity is turning into self-recognition; the routine's products are still open.

#### Example: P31 Serum Beginner (positive), user 1

- **Customer:** `cus_174dd7fba6d657ac923365add1607793` (source 00380000P31U001; persona digital first new customer; known customer, market US, top category beauty, 3 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 1 | 5 | rising |
| Sub-brands tried for the first time (`new_sub_brands`) | 1 | 3 | rising |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Beginner-level content views (`beginner_content_views`) | 1 | 4 | rising |
| Units returned because the product did not fit the person (`preference_returned_units`) | 1 | 0 | stopped |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=5.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=3.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=natural_ingredients;skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=None; window(anonymous_session_share)=0.0 | unknown |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0; window(self_care_weeks)=5.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=4.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=5.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=1.0; baseline(beauty_units)=0.0 | no |

- **Hidden signal in the data:** Repeated learning over time, not one burst; Sparse or exploratory purchases across several products or formats, not established loyalty; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); First-person how-to questions about the routine (is this for me, how do I start); Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **supported**; need state HS03 (supported, confidence high); member of **Routine builders** (`hs03_routine_builders`), activatable, channels email; sms; web.
- **Across the profile's 6 customers:** supported 6.

**Story (P47 Private Routine Builder):** The Sun-Care Starter's new routine, never declared in the profile: they search their questions instead (web and orders only, level 3-4).

#### Example: P47 Private Routine Builder (positive), user 1

- **Customer:** `cus_362b3ad482d35a598d449b6c01d29593` (source 00380000P47U001; persona health and wellness seeker; known customer, market US, top category beauty, 3 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 4 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 1 | 3 | rising |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 0 | stopped |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 0 | 2 | new |
| Beginner-level content views (`beginner_content_views`) | 0 | 2 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=4.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=3.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)= | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0; window(self_care_weeks)=4.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=2.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=2.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes; cookies=no | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=4.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | no |

- **Hidden signal in the data:** Repeated learning over time, not one burst; Sparse or exploratory purchases across several products or formats, not established loyalty; First-person how-to questions about the routine (is this for me, how do I start); Arrives from social content about self-care routines; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **supported**; need state HS03 (supported, confidence high); member of **Routine builders** (`hs03_routine_builders`), activatable, channels email; sms; web.
- **Across the profile's 6 customers:** supported 6.

**Story (P52 Committed Routine Starter):** The Routine Builder's path - anonymous beginner reading, registers in August, learns week after week, asks how-to questions, tries one product per sub-brand - and also ticks "I'm building a skincare routine" in the preference centre: all three must-haves from four personal sources (web, orders, identity, profile).

#### Example: P52 Committed Routine Starter (positive), user 1

- **Customer:** `cus_236c8fa06b5859b3a3c23eeabfbd4342` (source 00380000P52U001; persona digital first new customer; known customer, market US, top category beauty, 2 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 3 | 5 | rising |
| Sub-brands tried for the first time (`new_sub_brands`) | 0 | 2 | new |
| Share of visits made before logging in (attached through the browser) (`anonymous_session_share`) | 1 | 0 | declining |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 0 | 4 | new |
| Beginner-level content views (`beginner_content_views`) | 6 | 3 | declining |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 2 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=5.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=2.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=1.0; window(anonymous_session_share)=0.0 | **yes** |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0; window(self_care_weeks)=5.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=4.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=3.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=5.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=3.0; baseline(beauty_units)=0 | no |

- **Hidden signal in the data:** Repeated learning over time, not one burst; Sparse or exploratory purchases across several products or formats, not established loyalty; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); Salesforce link: an interest that started anonymously became a known customer, so progression is observed over time; First-person how-to questions about the routine (is this for me, how do I start); Arrives from social content about self-care routines; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **supported**; need state HS03 (supported, confidence high); member of **Routine builders** (`hs03_routine_builders`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P12 One-off Browser):** One burst of interest from a social campaign: self-care content in a single visit, one serum or nothing, no return.

#### Look-alike: P12 One-off Browser (negative control), user 1

- **Customer:** `cus_843c508acd315cf389992093493637db` (source 00380000P12U001; persona socially influenced prospect; known customer, market US, top category beauty, 1 orders and 2 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 1 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 0 | 1 | new |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 0 | 2 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=1.0 | no |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=1.0; window(repeat_sku_lines)=0.0 | no |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)= | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=None; window(anonymous_session_share)=None | unknown |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=1.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=2.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=0.0 | no |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=1.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0; baseline(beauty_units)=0 | no |

- **What looks like the signal:** Arrives from social content about self-care routines; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P53 Routine Reader, Not Yet Buying):** A newsletter member who has never bought online starts reading skincare-routine content week after week, asks how to start, and ticks "I'm building a skincare routine" - but has not tried a product yet: the routine is forming, the product side has not opened (M1 + M3, no M2).

#### Look-alike: P53 Routine Reader, Not Yet Buying (ambiguous), user 1

- **Customer:** `cus_1907d5cb0d9e53009e1efd36a440209f` (source 00380000P53U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Beginner-level content views (`beginner_content_views`) | 0 | 5 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=4.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=0; window(repeat_sku_lines)=0 | unknown |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0; window(self_care_weeks)=4.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=5.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0; window(self_care_weeks)=4.0 | unknown |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0 | unknown |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | unknown |

- **What looks like the signal:** Repeated learning over time, not one burst; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); First-person how-to questions about the routine (is this for me, how do I start); Beginner and how-to content: learning the routine.
- **Result:** HS03 status **partial**; need state HS03 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P54 Shy Routine Reader):** Like the Routine Reader, reads routine content week after week and searches how to start - but never says so in the preference centre and buys nothing: web evidence only (M1 + M3 by questions).

#### Look-alike: P54 Shy Routine Reader (ambiguous), user 1

- **Customer:** `cus_92e10da486f15a37af197e5445e0cebc` (source 00380000P54U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Beginner-level content views (`beginner_content_views`) | 0 | 2 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=4.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=0; window(repeat_sku_lines)=0 | unknown |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)= | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0; window(self_care_weeks)=4.0 | **yes** |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=2.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0; window(self_care_weeks)=4.0 | unknown |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0 | unknown |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | unknown |

- **What looks like the signal:** Repeated learning over time, not one burst; First-person how-to questions about the routine (is this for me, how do I start); Beginner and how-to content: learning the routine.
- **Result:** HS03 status **partial**; need state HS03 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P55 Starter Kit Buyer):** Declares "I'm building a skincare routine" and buys both serums to try, but reads about it in only a week or two: the product side is open and the intent declared, without the repeated learning that shows the routine taking hold (M2 + M3, no M1).

#### Look-alike: P55 Starter Kit Buyer (ambiguous), user 1

- **Customer:** `cus_bba161c47a5b546ebab2716617264e1c` (source 00380000P55U001; persona health and wellness seeker; known customer, market US, top category beauty, 2 orders and 2 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 1 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 2 | 2 | stable |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 1 | 0 | stopped |
| Beginner-level content views (`beginner_content_views`) | 0 | 1 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 2 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=1.0 | no |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=2.0; window(repeat_sku_lines)=0.0 | **yes** |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=None | unknown |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=1.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=1.0 | no |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes; cookies=no | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0.0; window(self_care_weeks)=1.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | no |

- **What looks like the signal:** Sparse or exploratory purchases across several products or formats, not established loyalty; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Result:** HS03 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** none 5.

**Story (P56 Trial Returner):** Starts like the Sun-Care Starter - weekly reading, the routine declared, both serums tried - but sends the trials back because they did not suit or irritated the skin: exploration that is not becoming a routine.

#### Look-alike: P56 Trial Returner (negative control), user 1

- **Customer:** `cus_eed096b2572a5c34bafca3f4c4f1d4d2` (source 00380000P56U001; persona health and wellness seeker; known customer, market US, top category beauty, 3 orders and 10 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 4 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 1 | 2 | rising |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 1 | declining |
| Visits from a self-care post (Sprinklr) (`web_social_self_care_post_sessions`) | 0 | 4 | new |
| Beginner-level content views (`beginner_content_views`) | 0 | 2 | new |
| Units returned because the product did not fit the person (`preference_returned_units`) | 0 | 2 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=4.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=2.0; window(repeat_sku_lines)=1.0 | no |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)=skincare_routine | **yes** |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=4.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=4.0 | **yes** |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=2.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes; cookies=no | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=1.0; window(self_care_weeks)=4.0 | no |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=2.0 | **yes** |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | no |

- **What looks like the signal:** Repeated learning over time, not one burst; Self-identification: declares the routine in the preference centre ('I'm building a skincare routine'); Arrives from social content about self-care routines; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Why it reads differently:** Trial purchases sent back because they did not suit: exploration that is not becoming a routine (counter evidence).
- **Result:** HS03 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** counter 5.

**Story (P57 Serum Loyalist Reading Up):** Has bought the same Hydro Boost and Rapid Wrinkle Repair serums every month for a while; this autumn reads routine articles too. Interest on top of settled loyalty is not a new routine forming.

#### Look-alike: P57 Serum Loyalist Reading Up (negative control), user 1

- **Customer:** `cus_e0d7982d49555ec19017160aaeefaee6` (source 00380000P57U001; persona health and wellness seeker; known customer, market US, top category beauty, 3 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 4 | new |
| Sub-brands tried for the first time (`new_sub_brands`) | 2 | 0 | stopped |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 4 | 6 | rising |
| Beginner-level content views (`beginner_content_views`) | 0 | 4 | new |
| Beauty (skincare and sun-care) units (`beauty_units`) | 5 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=4.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=0.0; window(repeat_sku_lines)=6.0 | no |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)= | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=4.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=4.0 | **yes** |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; beauty=yes | **yes** |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=6.0; window(self_care_weeks)=4.0 | **yes** |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0.0 | no |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=5.0 | no |

- **What looks like the signal:** Repeated learning over time, not one burst; Beginner and how-to content: learning the routine; Sustained growth in beginner, starter and routine-oriented searches (Trends).
- **Why it reads differently:** Self-care interest while repeat-buying the same SKUs is settled loyalty, not a routine forming (counter evidence).
- **Result:** HS03 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** counter 5.

**Story (P58 Routine Window Shopper):** Reads how-to skincare articles in several weeks of the window, from search and the newsletter, but asks nothing, declares nothing and buys nothing: repeated interest alone (M1 only, web only) - interested, not yet doing.

#### Look-alike: P58 Routine Window Shopper (negative control), user 1

- **Customer:** `cus_ef165a4e76de54a09d14be370aa6b45f` (source 00380000P58U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 3 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Weeks with self-care content (`self_care_weeks`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=3.0 | **yes** |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=0; window(repeat_sku_lines)=0 | unknown |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | declared_preference(window)= | no |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=0.0; window(anonymous_session_share)=0.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=3.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=0.0 | no |
| HS03_MARKET_ROUTINE_START | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0; window(self_care_weeks)=3.0 | unknown |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0 | unknown |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | unknown |

- **What looks like the signal:** Repeated learning over time, not one burst.
- **Result:** HS03 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** none 5.

**Story (P18 Anonymous Explorer):** Browsers that read HS01-like content mixes (indulgence, balance, portions) and never log in. They resolve to anonymous customers anchored on their GA client id: web evidence can accumulate, but with no orders they never reach "supported", and as anonymous customers they are never activatable. (Browsers that later log in are P11.)

#### Look-alike: P18 Anonymous Explorer (control), user 1

- **Customer:** `cus_c5a06c67c6fb56e0bf2980a2f9290f78` (source 786305578.1744229583; persona unknown or anonymous visitor; anonymous customer, market US, top category -, 0 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of visits made before logging in (attached through the browser) (`anonymous_session_share`) | 1 | 1 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS03_WEB_REPEATED_LEARNING | web | core | window(self_care_weeks)=0.0 | no |
| HS03_ORD_EXPLORATORY | orders | core | window(new_sub_brands)=0; window(repeat_sku_lines)=0 | unknown |
| HS03_PROFILE_DECLARED_ROUTINE | profile | core | no contact (anonymous customer) | unknown |
| HS03_IDENTITY_PROGRESSION | identity | core | baseline(anonymous_session_share)=1.0; window(anonymous_session_share)=1.0 | no |
| HS03_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(self_care_weeks)=0.0 | no |
| HS03_WEB_FROM_SELF_CARE_POST | web | supporting | window(web_social_self_care_post_sessions)=0.0 | no |
| HS03_WEB_BEGINNER_CONTENT | web | supporting | window(beginner_content_views)=0.0 | no |
| HS03_MARKET_ROUTINE_START | market | supporting | no market data for unknown market | unknown |
| HS03_COUNTER_SETTLED_REPEAT | orders | counter | window(repeat_sku_lines)=0; window(self_care_weeks)=0.0 | unknown |
| HS03_COUNTER_TRIAL_RETURNED | orders | counter | window(preference_returned_units)=0 | unknown |
| HS03_COUNTER_ESTABLISHED | orders | counter | baseline(self_care_weeks)=0.0; baseline(beauty_units)=0 | unknown |

- **What looks like the signal:** none of the evidence fired.
- **Result:** HS03 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.


## HS04 — Values are entering everyday choice

*Changing priority.* Understanding need UN06 Values Alignment; brand act AU07 Values Activation.

**Story (P04 Values-Led Switcher):** Keeps the category and the spend, but moves to products whose claims match a value they have started to act on.

#### Example: P04 Values-Led Switcher (positive), user 1

- **Customer:** `cus_95e375752cdb530a9270419d8d5d6ab9` (source 00380000P04U001; persona brand advocate; known customer, market US, top category chocolate, 6 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 0.6923 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 9 | new |
| Orders (`orders_total`) | 6 | 6 | stable |
| Spend (order currency) (`spend_total`) | 98.29 | 110.19 | rising |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 6 | new |
| Sourcing and sustainability questions to care (`care_sourcing_questions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.6923; window(sourcing_claim_units)=9.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=6.0; window(orders_total)=6.0; direction(spend_total)=rising | **yes** |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=6.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=1.0 | **yes** |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)=natural_ingredients;sustainability | **yes** |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=0.0 | no |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.6923 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |

- **Hidden signal in the data:** The value enters the basket: the share of routine units carrying the sourcing claim rises; The routine continues (category response): orders hold and spend is not falling, so the change is not price-led; Repeated engagement with sourcing and sustainability content; Questions to care about where ingredients come from or how products are certified: the value is being acted on; Declares sustainability in the preference centre (zero-party); Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **supported**; need state HS04 (supported, confidence high); member of **Values-led switchers** (`hs04_values_led`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P32 Ethical Gifter):** Gives chocolate often (hosts, birthdays, thank-yous). Through the window the gift 6-packs move from Cadbury Fruit & Nut to the responsibly sourced Roast Almond, alongside reading about where the cocoa comes from, often arriving from FairTrade posts, and ticking sustainability in the preference centre. Same routine, same spend: the value has entered an everyday choice.

#### Example: P32 Ethical Gifter (positive), user 1

- **Customer:** `cus_20f1e05253875c7fb67e3ba8708b61b7` (source 00380000P32U001; persona brand advocate; known customer, market US, top category chocolate, 5 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 0.875 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 7 | new |
| Orders (`orders_total`) | 6 | 5 | declining |
| Spend (order currency) (`spend_total`) | 68.28 | 87 | rising |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 7 | new |
| Visits from a values post (Sprinklr) (`web_social_values_post_sessions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.875; window(sourcing_claim_units)=7.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=6.0; window(orders_total)=5.0; direction(spend_total)=rising | **yes** |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=7.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)=sustainability | **yes** |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=1.0 | **yes** |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.875 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |

- **Hidden signal in the data:** The value enters the basket: the share of routine units carrying the sourcing claim rises; The routine continues (category response): orders hold and spend is not falling, so the change is not price-led; Repeated engagement with sourcing and sustainability content; Declares sustainability in the preference centre (zero-party); Arrives from social content about sourcing and sustainability; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **supported**; need state HS04 (supported, confidence high); member of **Values-led switchers** (`hs04_values_led`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P33 Household Values Shopper):** Does the family's weekly treat shop. Oreo stays in the basket, but the sharing chocolate moves from Fruit & Nut to the responsibly sourced Roast Almond, after reading about cocoa sourcing and packaging; some ask customer care how the cocoa is certified. Same routine, spend held.

#### Example: P33 Household Values Shopper (positive), user 1

- **Customer:** `cus_ec5c063a224a5b82a2db7f2bfa7470fc` (source 00380000P33U001; persona health and wellness seeker; known customer, market US, top category chocolate, 6 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 0.5714 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 8 | new |
| Orders (`orders_total`) | 6 | 6 | stable |
| Spend (order currency) (`spend_total`) | 106.86 | 141.19 | rising |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 7 | new |
| Sourcing and sustainability questions to care (`care_sourcing_questions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.5714; window(sourcing_claim_units)=8.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=6.0; window(orders_total)=6.0; direction(spend_total)=rising | **yes** |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=7.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=1.0 | **yes** |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)= | no |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=0.0 | no |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.5714 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |

- **Hidden signal in the data:** The value enters the basket: the share of routine units carrying the sourcing claim rises; The routine continues (category response): orders hold and spend is not falling, so the change is not price-led; Repeated engagement with sourcing and sustainability content; Questions to care about where ingredients come from or how products are certified: the value is being acted on; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **supported**; need state HS04 (supported, confidence high); member of **Values-led switchers** (`hs04_values_led`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P48 Quiet Values Switcher):** The Ethical Gifter's switch to sourced chocolate with values reading, never declared in the profile (orders and web only, level 3-4).

#### Example: P48 Quiet Values Switcher (positive), user 1

- **Customer:** `cus_159a91ce3a075246a8efc76003e18a6d` (source 00380000P48U001; persona brand advocate; known customer, market US, top category chocolate, 5 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 0.7143 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 5 | new |
| Orders (`orders_total`) | 5 | 5 | stable |
| Spend (order currency) (`spend_total`) | 115.77 | 56.99 | declining |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 7 | new |
| Visits from a values post (Sprinklr) (`web_social_values_post_sessions`) | 0 | 4 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.7143; window(sourcing_claim_units)=5.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=5.0; window(orders_total)=5.0; direction(spend_total)=declining | no |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=7.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)= | no |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=4.0 | **yes** |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.7143 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |

- **Hidden signal in the data:** The value enters the basket: the share of routine units carrying the sourcing claim rises; Repeated engagement with sourcing and sustainability content; Arrives from social content about sourcing and sustainability; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **partial**; need state HS04 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** supported 3, partial 2.

**Story (P05 Claim-Curious Browser):** Reads about sourcing, often arriving from social, but nothing in the basket changes. One source only: must not converge.

#### Look-alike: P05 Claim-Curious Browser (negative control), user 1

- **Customer:** `cus_488095e17b8059cdb603a71d6b35014a` (source 00380000P05U001; persona socially influenced prospect; known customer, market US, top category cookies, 3 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders (`orders_total`) | 3 | 3 | stable |
| Spend (order currency) (`spend_total`) | 18.85 | 21.82 | stable |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 4 | new |
| Visits from a values post (Sprinklr) (`web_social_values_post_sessions`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.0; window(sourcing_claim_units)=0.0 | no |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=3.0; window(orders_total)=3.0; direction(spend_total)=stable | **yes** |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=4.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0.0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)= | no |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=3.0 | **yes** |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.0 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |

- **What looks like the signal:** The routine continues (category response): orders hold and spend is not falling, so the change is not price-led; Repeated engagement with sourcing and sustainability content; Arrives from social content about sourcing and sustainability; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P68 Values Switcher, Buying Less):** Social posts on cocoa farming move the Fruit & Nut gift packs to sourced Roast Almond; they read about sourcing, ask care where the cocoa comes from and tick "sustainability" - but they buy chocolate less often than before: the value enters choice, the routine does not hold (M1 + M3, no M2).

#### Look-alike: P68 Values Switcher, Buying Less (ambiguous), user 1

- **Customer:** `cus_1aa7ff8d9a255ddcafc3a3a7d546157e` (source 00380000P68U001; persona health and wellness seeker; known customer, market US, top category chocolate, 4 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 1 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 7 | new |
| Orders (`orders_total`) | 6 | 4 | declining |
| Spend (order currency) (`spend_total`) | 96.6 | 83.03 | stable |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 8 | new |
| Sourcing and sustainability questions to care (`care_sourcing_questions`) | 0 | 1 | new |
| Visits from a values post (Sprinklr) (`web_social_values_post_sessions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=1.0; window(sourcing_claim_units)=7.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=6.0; window(orders_total)=4.0; direction(spend_total)=stable | no |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=8.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=1.0 | **yes** |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)=sustainability | **yes** |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=1.0 | **yes** |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=1.0 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |

- **What looks like the signal:** The value enters the basket: the share of routine units carrying the sourcing claim rises; Repeated engagement with sourcing and sustainability content; Questions to care about where ingredients come from or how products are certified: the value is being acted on; Declares sustainability in the preference centre (zero-party); Arrives from social content about sourcing and sustainability; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **partial**; need state HS04 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P69 Values Reader, Fewer Orders):** The gift packs move to sourced Roast Almond and they read about cocoa sourcing from search and the newsletter - but they never ask or declare it, and buy less often than before (M1 + M3 by web only, no M2).

#### Look-alike: P69 Values Reader, Fewer Orders (ambiguous), user 1

- **Customer:** `cus_aa75fffa27e35d0d9e4abcdac47c9dfd` (source 00380000P69U001; persona health and wellness seeker; known customer, market US, top category chocolate, 4 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Share of units carrying a sourcing claim (`sourcing_claim_share`) | 0 | 0.6 | rising |
| Units with a sourcing claim (`sourcing_claim_units`) | 0 | 6 | new |
| Orders (`orders_total`) | 6 | 4 | declining |
| Spend (order currency) (`spend_total`) | 98.87 | 58.82 | declining |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 5 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=0.6; window(sourcing_claim_units)=6.0 | **yes** |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=6.0; window(orders_total)=4.0; direction(spend_total)=declining | no |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=5.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)= | no |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=0.0 | no |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=0.0; change(sourcing_claim_share)=0.6 | no |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |

- **What looks like the signal:** The value enters the basket: the share of routine units carrying the sourcing claim rises; Repeated engagement with sourcing and sustainability content; Searches for sourced, fair-trade and recyclable products rising (Trends); Consumer talk about sourcing and fair trade rising (Sprinklr).
- **Result:** HS04 status **partial**; need state HS04 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P70 Values Article Reader):** A newsletter member reads about where the cocoa comes from now and then, but has never bought online: values content alone, from the web only (M3 only) - the value is in mind, not yet in choice.

#### Look-alike: P70 Values Article Reader (negative control), user 1

- **Customer:** `cus_c32a2ead7b0952778b6b11930784d142` (source 00380000P70U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 3 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Sourcing / sustainability content views (`theme_views_values`) | 0 | 3 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=None; window(sourcing_claim_units)=0 | unknown |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=0; window(orders_total)=0; direction(spend_total)=no_activity | unknown |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=3.0 | **yes** |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | declared_preference(window)= | no |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=0.0 | no |
| HS04_MARKET_VALUES_SEARCH | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS04_SOCIAL_VALUES_TALK | market | supporting | market=US; no purchases in baseline or window (no category to read the market for) | unknown |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=None; change(sourcing_claim_share)=None | unknown |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=no_activity | unknown |

- **What looks like the signal:** Repeated engagement with sourcing and sustainability content.
- **Result:** HS04 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** none 5.

**Story (P18 Anonymous Explorer):** Browsers that read HS01-like content mixes (indulgence, balance, portions) and never log in. They resolve to anonymous customers anchored on their GA client id: web evidence can accumulate, but with no orders they never reach "supported", and as anonymous customers they are never activatable. (Browsers that later log in are P11.)

#### Look-alike: P18 Anonymous Explorer (control), user 1

- **Customer:** `cus_c5a06c67c6fb56e0bf2980a2f9290f78` (source 786305578.1744229583; persona unknown or anonymous visitor; anonymous customer, market US, top category -, 0 orders and 6 visits in the window)

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS04_ORD_CLAIM_SHIFT | orders | core | change(sourcing_claim_share)=None; window(sourcing_claim_units)=0 | unknown |
| HS04_ORD_ROUTINE_KEPT | orders | core | baseline(orders_total)=0; window(orders_total)=0; direction(spend_total)=no_activity | unknown |
| HS04_WEB_VALUES_CONTENT | web | core | window(theme_views_values)=0 | no |
| HS04_CARE_SOURCING_QUESTIONS | care | core | window(care_sourcing_questions)=0 | no |
| HS04_PROFILE_DECLARED_VALUES | profile | core | no contact (anonymous customer) | unknown |
| HS04_WEB_FROM_VALUES_POST | web | supporting | window(web_social_values_post_sessions)=0.0 | no |
| HS04_MARKET_VALUES_SEARCH | market | supporting | no market data for unknown market | unknown |
| HS04_SOCIAL_VALUES_TALK | market | supporting | no market data for unknown market | unknown |
| HS04_COUNTER_PROMO_SWITCH | orders | counter | window(promotion_order_share)=None; change(sourcing_claim_share)=None | unknown |
| HS04_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=no_activity | unknown |

- **What looks like the signal:** none of the evidence fired.
- **Result:** HS04 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.


## HS05 — An old favourite is being reconsidered

*Changing category relationship.* Understanding need UN09 Ambivalence Resolution; brand act AU15 Maturity Reframe.

**Story (P34 Recipe Doubter):** Has bought Oreo Original for years. Just before the window they tell care the taste has changed; through the window they buy Oreo about half as often, but still read coffee-break treats and occasion ideas, and still list cookies as their favourite in the preference centre. Attached, but reconsidering a favourite they are no longer sure of.

#### Example: P34 Recipe Doubter (positive), user 1

- **Customer:** `cus_30dd5ada17195abfb99d68d3a825c25e` (source 00380000P34U001; persona indulgence seeker; known customer, market US, top category cookies, 4 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 9 | 4 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 5 | 5 | declining |
| Quality complaints about the favourite category (`care_favourite_quality_complaints`) | 1 | 0 | stopped |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 2 | 2 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=4.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=5.0; window(theme_views_treat_occasion)=5.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=1.0; window(care_favourite_quality_complaints)=0 | **yes** |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=2.0 | no |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=cookies; favourite=cookies | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; cookies=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; cookies=no | no |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **Hidden signal in the data:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; A quality disappointment with the favourite, told to care: a reason the favourite is being reconsidered; The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains.
- **Result:** HS05 status **supported**; need state HS05 (supported, confidence high); member of **Fading favourites** (`hs05_fading_favourites`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 4, partial 1.

**Story (P35 Disappointed Gifter):** Gives Cadbury Fruit & Nut for years. Early in the window a bar arrives with a white bloom layer and they complain to care. They buy it less, but keep going back to the gift packs without buying, still read gift ideas, and still list chocolate as their favourite. The attachment holds while the habit is being reconsidered.

#### Example: P35 Disappointed Gifter (positive), user 1

- **Customer:** `cus_ac4459e84fd454c9965f681cb91b80d5` (source 00380000P35U001; persona brand advocate; known customer, market US, top category chocolate, 5 orders and 13 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 8 | 5 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 4 | 7 | stable |
| Quality complaints about the favourite category (`care_favourite_quality_complaints`) | 0 | 1 | new |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 2 | 5 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=5.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=4.0; window(theme_views_treat_occasion)=7.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0; window(care_favourite_quality_complaints)=1.0 | **yes** |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0.0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=5.0 | **yes** |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=chocolate; favourite=chocolate | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0.0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **Hidden signal in the data:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; A quality disappointment with the favourite, told to care: a reason the favourite is being reconsidered; Reconsidering: keeps looking at the favourite's products without buying them; The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **supported**; need state HS05 (supported, confidence medium, alternative HS07); member of **Fading favourites** (`hs05_fading_favourites`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P79 Window-Shopping Fan):** Cadbury three times a month becomes once or twice; the treat and gifting reading carries on, and they keep opening the Cadbury boxes' pages without buying. Nothing to care, and chocolate was never declared a favourite: orders and web only, one signal per must-have.

#### Example: P79 Window-Shopping Fan (positive), user 1

- **Customer:** `cus_0a880e5f2ca55671a50e21ec27ed1825` (source 00380000P79U001; persona indulgence seeker; known customer, market US, top category chocolate, 3 orders and 11 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 9 | 3 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 6 | 15 | rising |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 2 | 7 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=3.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=6.0; window(theme_views_treat_occasion)=15.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0; window(care_favourite_quality_complaints)=0 | no |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=7.0 | **yes** |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=cookies; favourite=chocolate | no |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **Hidden signal in the data:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; Reconsidering: keeps looking at the favourite's products without buying them; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **supported**; need state HS05 (supported, confidence medium, alternative HS07); member of **Fading favourites** (`hs05_fading_favourites`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P15 Fading Favourite):** Still attached to a long-standing favourite (chocolate) in what they read, but buying it less. A little balance content mixed in keeps HS01 as the credible alternative.

#### Look-alike: P15 Fading Favourite (ambiguous), user 1

- **Customer:** `cus_4bc8d32f655d552daeab2d66a907e908` (source 00380000P15U001; persona indulgence seeker; known customer, market US, top category chocolate, 5 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 9 | 5 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 5 | 4 | declining |
| Quality complaints about the favourite category (`care_favourite_quality_complaints`) | 1 | 0 | stopped |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 2 | 1 | stable |
| Service failures on the favourite category reported to care (`care_favourite_service_failures`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=5.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=5.0; window(theme_views_treat_occasion)=4.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=1.0; window(care_favourite_quality_complaints)=0.0 | **yes** |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0.0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=1.0 | no |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=chocolate; favourite=chocolate | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=1.0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **What looks like the signal:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; A quality disappointment with the favourite, told to care: a reason the favourite is being reconsidered; The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **supported**; need state HS05 (supported, confidence medium, alternative HS01); member of **Fading favourites** (`hs05_fading_favourites`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P80 Declared Fan, Buying Less):** Declares chocolate the favourite category and still reads treat and gifting ideas, but Cadbury three times a month becomes once or twice - with nothing to say they are reconsidering it: no care contact, no looks at the boxes without buying (M1 + M2 and the declared favourite, no M3).

#### Look-alike: P80 Declared Fan, Buying Less (ambiguous), user 1

- **Customer:** `cus_916ed0046175519b9904d00fd1351a7c` (source 00380000P80U001; persona indulgence seeker; known customer, market US, top category chocolate, 5 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 9 | 5 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 4 | 7 | stable |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 3 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=5.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=4.0; window(theme_views_treat_occasion)=7.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0; window(care_favourite_quality_complaints)=0 | no |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=1.0 | no |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=chocolate; favourite=chocolate | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **What looks like the signal:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **partial**; need state HS05 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P19 Stocked-Out Family Shopper):** Buys the family cookie pack every order in both periods. In the window the pack is out of stock for six weeks (config stockouts, 2026-08-10..2026-09-20): the warehouse ships two sharing packs instead, or refunds the line. Shipped products show the family pack falling; what the customer ordered does not change. No Hidden Signal may fire.

#### Look-alike: P19 Stocked-Out Family Shopper (control), user 1

- **Customer:** `cus_50ba019d3a7f595c9c66994cd6cdeb0e` (source 00380000P19U001; persona loyal family shopper; known customer, market US, top category cookies, 9 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 9 | 9 | stable |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 0 | 1 | new |
| Service failures on the favourite category reported to care (`care_favourite_service_failures`) | 1 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=stable; window(favourite_category_orders)=9.0 | no |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=0; window(theme_views_treat_occasion)=0 | no |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0.0; window(care_favourite_quality_complaints)=0 | no |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=1.0 | no |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=cookies; favourite=cookies | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes; cookies=no | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=stable | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=stable | no |

- **What looks like the signal:** The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P20 Service-Hit Shopper):** Looks like P15 on orders and web: a chocolate favourite bought less while the content continues. But the window brings repeated delivery failures, each reported to care and refunded. Buying less is explained by the service, not by reconsidering the favourite: the counter evidence must stop HS05.

#### Look-alike: P20 Service-Hit Shopper (control), user 1

- **Customer:** `cus_edb2a6999dd15fdfb81c11beb4acdf93` (source 00380000P20U001; persona indulgence seeker; known customer, market US, top category chocolate, 5 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 8 | 5 | declining |
| Treat / occasion content views (`theme_views_treat_occasion`) | 5 | 11 | rising |
| Views of the favourite's products without buying them (`favourite_unbought_views`) | 2 | 4 | rising |
| Service failures on the favourite category reported to care (`care_favourite_service_failures`) | 0 | 2 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=declining; window(favourite_category_orders)=5.0 | **yes** |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=5.0; window(theme_views_treat_occasion)=11.0 | **yes** |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0; window(care_favourite_quality_complaints)=0.0 | no |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0.0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=4.0 | **yes** |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=chocolate; favourite=chocolate | **yes** |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=declining | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=2.0 | **yes** |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=declining | no |

- **What looks like the signal:** Category response changes: a long-standing favourite (>= 60% of baseline units) bought less, but still bought; Benefit and lifestyle engagement hold: treat and occasion content (pleasure, the favourite's moments) at least 75% of the baseline, in raw views; Reconsidering: keeps looking at the favourite's products without buying them; The attachment is still declared: the favourite is the preferred category in the profile; Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Why it reads differently:** Repeated service failures with the favourite in the window (damaged, missing, melted, stale): buying it less is explained by the service, not by reconsidering it (counter evidence).
- **Result:** HS05 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** counter 10.

**Story (P81 Steady Regular):** A Roast Almond 2-pack twice a month in the app, every month, no holiday extras, no reading: buying at the same rhythm in baseline and window. Like P16, a population baseline for the seasonal adjustment: a population of story customers alone is mostly changing, so the median change drifts with every profile added (HS05's favourite-category orders tipped from 0 to -1 when P79 / P80 were added, and again with P82 / P83: 20 steady buyers since).

#### Look-alike: P81 Steady Regular (control), user 1

- **Customer:** `cus_051683365e6054f7881864b83bdcd6cc` (source 00380000P81U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS05_ORD_FAVOURITE_DECLINING | orders | core | direction(favourite_category_orders)=stable; window(favourite_category_orders)=6.0 | no |
| HS05_WEB_ATTACHMENT_KEPT | web | core | baseline(theme_views_treat_occasion)=0; window(theme_views_treat_occasion)=0 | unknown |
| HS05_CARE_FAVOURITE_QUALITY | care | core | baseline(care_favourite_quality_complaints)=0; window(care_favourite_quality_complaints)=0 | no |
| HS05_CARE_FAVOURITE_QUESTIONS | care | core | window(care_favourite_questions)=0 | no |
| HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS | web | core | window(favourite_unbought_views)=0 | unknown |
| HS05_PROFILE_FAVOURITE_DECLARED | profile | supporting | preferred_category=; favourite=chocolate | no |
| HS05_MARKET_TREAT_OCCASION_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_SOCIAL_TREAT_TALK_HOLDS | market | supporting | market=US; chocolate=yes | **yes** |
| HS05_COUNTER_CATEGORY_EXIT | orders | counter | direction(favourite_category_orders)=stable | no |
| HS05_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |
| HS05_COUNTER_PROMO_HABIT | orders | counter | baseline(promotion_order_share)=0.0; direction(favourite_category_orders)=stable | no |

- **What looks like the signal:** Treat-occasion search interest holds in the customer's market (Trends): the category's emotional pull remains; Treat-occasion talk holds (Sprinklr).
- **Result:** HS05 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 20 customers:** none 18, counter 2.


## HS06 — A niche behaviour is becoming normal

*Social or cultural normalization.* Understanding need UN10 Belonging & Norm Validation; brand act AU09 Empathy & Mirroring.

**Story (P22 Mainstream Adopter):** Healthier, higher-fibre snacking moves from niche to normal: after brand and influencer posts about it, they read about it and start buying the Wellness cookies, again and again, in their own orders. Their usual treats stay: this is a new behaviour joining the routine, not cutting back.

#### Example: P22 Mainstream Adopter (positive), user 1

- **Customer:** `cus_f12aa85455865f798e0a743c08d5c114` (source 00380000P22U001; persona socially influenced prospect; known customer, market US, top category chocolate, 9 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 4 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 7 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 2 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 7 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=4.0; window(theme_views_wellness)=7.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=2.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0 | no |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)=low_sugar | **yes** |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=7.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=2.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: declares low sugar or high protein in the preference centre; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P36 Protein Snack Curious):** After influencer posts on protein snacking, reads nutrition content and starts buying CLIF Builders bars in their own orders, again and again, while the usual treats stay. Not yet sure it is "for people like me": searches whether a protein bar is a good snack and asks care about the protein content, rather than posting about it.

#### Example: P36 Protein Snack Curious (positive), user 1

- **Customer:** `cus_9f8c06cba1455d289901ca3ea68c0e27` (source 00380000P36U001; persona socially influenced prospect; known customer, market US, top category chocolate, 10 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 5 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 5 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Product questions about a better-for-you product (`care_niche_questions`) | 0 | 1 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 5 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=5.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=5.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0 | **yes** |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=1.0 | **yes** |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=5.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=5.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: first-person question searches ('is this for me'); Seeking validation privately: a question to care about a better-for-you product; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P37 Newsletter Zero-Sugar Trier):** The monthly newsletter features Oreo Zero Sugar. They click through, read about lower-sugar snacking, and start buying the Zero Sugar snack packs in their own orders, again and again, alongside regular Oreo. They tick "low sugar" in the preference centre: taking the behaviour up privately, not posting about it.

#### Example: P37 Newsletter Zero-Sugar Trier (positive), user 1

- **Customer:** `cus_d12bf5d83b4e5a8db82232caafc6260b` (source 00380000P37U001; persona loyal premium buyer; known customer, market US, top category cookies, 9 orders and 10 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 2 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 4 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 5 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 4 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=2.0; window(theme_views_wellness)=4.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=5.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0 | no |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)=low_sugar | **yes** |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=4.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=5.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: declares low sugar or high protein in the preference centre; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P49 Unsure Zero-Sugar Trier):** The newsletter brings Oreo Zero Sugar and they take it up, but never declare it, search or ask about it: campaign content and adoption without the reassurance-seeking (a candidate, level 5-6).

#### Example: P49 Unsure Zero-Sugar Trier (positive), user 1

- **Customer:** `cus_766197ab7d1554618f28bc7161eac18d` (source 00380000P49U001; persona loyal premium buyer; known customer, market US, top category cookies, 10 orders and 10 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 5 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 4 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=5.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=4.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0 | no |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=4.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **partial**; need state HS06 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P59 Protein Convert):** The Protein Snack Curious story - influencer posts, nutrition reading, CLIF bars in their own orders, treats kept, questions searched and asked of care - and they also tick "high protein" in the preference centre: four sources.

#### Example: P59 Protein Convert (positive), user 1

- **Customer:** `cus_84147d152c7950a090219c2fba9b73f4` (source 00380000P59U001; persona socially influenced prospect; known customer, market US, top category chocolate, 10 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 2 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 5 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Product questions about a better-for-you product (`care_niche_questions`) | 0 | 1 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=2.0; window(theme_views_wellness)=5.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=4.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0 | **yes** |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=1.0 | **yes** |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)=high_protein | **yes** |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=4.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: first-person question searches ('is this for me'); Seeking validation privately: a question to care about a better-for-you product; Seeking validation privately: declares low sugar or high protein in the preference centre; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P60 Quiet Protein Adopter):** Influencer posts, nutrition reading, CLIF bars in their own orders and the usual treats kept; they search whether a protein bar is a good snack, but never ask care or declare it: web and orders only.

#### Example: P60 Quiet Protein Adopter (positive), user 1

- **Customer:** `cus_ed58a384633f5a3b8c9afb475cfe0599` (source 00380000P60U001; persona socially influenced prospect; known customer, market US, top category chocolate, 9 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 5 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 5 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=5.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=4.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0 | **yes** |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=5.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=4.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: first-person question searches ('is this for me'); Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P61 Protein Swapper):** After influencer posts on protein snacking the CLIF bars replace the Oreo in their orders; they read nutrition content and search whether a bar is a good snack, but never ask care or declare it, and the treats do not stay.

#### Example: P61 Protein Swapper (positive), user 1

- **Customer:** `cus_ae6e31dcd4bf5f8f8c142e93cc0a12f2` (source 00380000P61U001; persona socially influenced prospect; known customer, market US, top category chocolate, 11 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 7 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 11 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=7.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=11.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0 | **yes** |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=0.0 | no |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=11.0 | no |

- **Hidden signal in the data:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Seeking validation privately: first-person question searches ('is this for me'); Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **supported**; need state HS06 (supported, confidence high); member of **Niche adopters** (`hs06_niche_adopters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P23 One-time Trier):** Sees the same healthier-snacking posts and tries the Wellness cookies once, then goes back to the usual treats. A trial is not adoption: HS06 must not reach supported.

#### Look-alike: P23 One-time Trier (negative control), user 1

- **Customer:** `cus_0cf1d73a03da508180d2d3847ec4763c` (source 00380000P23U001; persona socially influenced prospect; known customer, market US, top category chocolate, 6 orders and 4 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 1 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 2 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 1 | new |
| Orders with both an indulgent and a better-for-you product (a count: 0 also when there are no indulgent orders) (`indulgent_with_bfy_orders`) | 0 | 1 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=1.0; window(theme_views_wellness)=2.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=1.0; window(indulgent_with_bfy_orders)=1.0 | no |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0 | no |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0.0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; chocolate=no; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=1.0 | no |

- **What looks like the signal:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P62 Zero-Sugar Switcher):** Newsletter clicks to lower-sugar content, and Oreo Zero Sugar replaces the regular packs in their orders - but no question, no declaration: campaign content and adoption without the reassurance-seeking, and the treat gone.

#### Look-alike: P62 Zero-Sugar Switcher (ambiguous), user 1

- **Customer:** `cus_df34112943c25783bb6b182b985d30a6` (source 00380000P62U001; persona loyal premium buyer; known customer, market US, top category cookies, 10 orders and 13 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 7 | new |
| Orders with a better-for-you product (`better_for_you_orders`) | 0 | 10 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 5 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=7.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=10.0; window(indulgent_with_bfy_orders)=0.0 | **yes** |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0 | no |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)= | no |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=0.0 | no |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=10.0 | no |

- **What looks like the signal:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; The niche product is adopted: bought for the first time and again in its own orders (not paired with treats as in HS01); Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **partial**; need state HS06 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P63 Influenced, Not Buying):** Influencer posts bring them to protein-snacking content again and again; they search whether a protein bar is a good snack and tick "high protein" - but keep buying only their usual Oreo: the niche is not taken up (M1 + M3).

#### Look-alike: P63 Influenced, Not Buying (ambiguous), user 1

- **Customer:** `cus_c9403ca89ce45003be6077875728adea` (source 00380000P63U001; persona socially influenced prospect; known customer, market US, top category cookies, 6 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Campaign visits with healthier-snacking content (`campaign_wellness_sessions`) | 0 | 3 | new |
| Nutrition / wellness content views (`theme_views_wellness`) | 0 | 7 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS06_WEB_NICHE_FROM_SOCIAL | web | core | window(campaign_wellness_sessions)=3.0; window(theme_views_wellness)=7.0 | **yes** |
| HS06_ORD_NICHE_ADOPTED | orders | core | baseline(better_for_you_orders)=0.0; window(better_for_you_orders)=0.0; window(indulgent_with_bfy_orders)=0.0 | no |
| HS06_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0 | **yes** |
| HS06_CARE_NICHE_QUESTIONS | care | core | window(care_niche_questions)=0 | no |
| HS06_PROFILE_DECLARED_NICHE | profile | core | declared_preference(window)=high_protein | **yes** |
| HS06_ORD_TREATS_KEPT | orders | supporting | window(indulgent_orders)=6.0 | **yes** |
| HS06_MARKET_NICHE_RISING | market | supporting | market=US; cookies=yes | **yes** |
| HS06_SOCIAL_NICHE_TALK | market | supporting | market=US; cookies=no | no |
| HS06_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS06_COUNTER_PROMO_NICHE | orders | counter | window(promotion_order_share)=0.0; window(better_for_you_orders)=0.0 | no |

- **What looks like the signal:** Campaign content about the niche (CQ 6): a campaign visit (brand or influencer post, newsletter) with healthier-snacking content, and repeated reading; Seeking validation privately: first-person question searches ('is this for me'); Seeking validation privately: declares low sugar or high protein in the preference centre; Treats stay: the new behaviour joins the routine rather than replacing it; Search interest in the behaviour is rising in the market.
- **Result:** HS06 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 5 customers:** none 5.


## HS07 — Tradition is adapting

*Routine or occasion shift.* Understanding need UN07 Legacy & Continuity; brand act AU08 Legacy Elevation.

**Story (P21 Tradition Keeper):** The family gathering keeps its treat, but the way it is kept changes: the classic chocolate sharing box that was always on the table gives way to cookies baked and shared together, and attention moves to recipes and gifting ideas. No promotion behind it, and the category stays.

#### Example: P21 Tradition Keeper (positive), user 1

- **Customer:** `cus_3248d27b6adc5bd6acbc782071c58eba` (source 00380000P21U001; persona loyal premium buyer; known customer, market US, top category chocolate, 8 orders and 11 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 0 | 5 | new |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 0 | 0.7188 | rising |
| Cookie and chocolate units (`food_units`) | 9 | 32 | rising |
| Share of cookie / chocolate units in convenience formats (`convenience_share`) | 0 | 0.125 | stable |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 16.49 | 7.0625 | declining |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 8 | rising |
| Suitability questions to care (children, allergens, sensitive skin) (`care_suitability_questions`) | 0 | 1 | new |
| Orders (`orders_total`) | 6 | 8 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=5.0; direction(tradition_content_views)=new | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=32.0; change(contains_free_share)=0.7188 | **yes** |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=32.0; change(convenience_share)=0.125 | no |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=16.49; window(food_units)=32.0; window(food_unit_price)=7.0625 | **yes** |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=8.0 | **yes** |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=1.0; window(care_product_questions)=0.0 | **yes** |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)= | no |
| HS07_MARKET_TRADITION | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=rising | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Claims change for compatibility: the ritual's products move to ones free of 'contains' ingredient claims (nuts, raisins); Price changes: the average price per unit of the ritual's products moves by 25% or more; The ritual is kept in its category: treat orders hold (window >= 75% of the baseline); Compatibility or price asked about: a suitability / allergen or product / price question to care; Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **supported**; need state HS07 (supported, confidence high); member of **Tradition keepers** (`hs07_tradition_keepers`), activatable, channels sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P38 Nut-Free Gathering):** Sunday family visits always had Cadbury Fruit & Nut and Roast Almond on the table. A grandchild now has a nut allergy: the gathering is kept, but its chocolate gives way to Oreo party and family packs, attention moves to gathering recipes and gifting ideas, the household details are updated, and they ask care whether Oreo is nut-free.

#### Example: P38 Nut-Free Gathering (positive), user 1

- **Customer:** `cus_614eb3dc4ed5584d96acaa627d83804b` (source 00380000P38U001; persona loyal premium buyer; known customer, market US, top category cookies, 6 orders and 10 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 0 | 7 | new |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 0 | 1 | rising |
| Cookie and chocolate units (`food_units`) | 6 | 10 | rising |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 16.49 | 4.266 | declining |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 6 | stable |
| Suitability questions to care (children, allergens, sensitive skin) (`care_suitability_questions`) | 0 | 1 | new |
| Orders (`orders_total`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=7.0; direction(tradition_content_views)=new | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=10.0; change(contains_free_share)=1.0 | **yes** |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=10.0; change(convenience_share)=0.0 | no |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=16.49; window(food_units)=10.0; window(food_unit_price)=4.266 | **yes** |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=6.0 | **yes** |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=1.0; window(care_product_questions)=0.0 | **yes** |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)=2 | **yes** |
| HS07_MARKET_TRADITION | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Claims change for compatibility: the ritual's products move to ones free of 'contains' ingredient claims (nuts, raisins); Price changes: the average price per unit of the ritual's products moves by 25% or more; The ritual is kept in its category: treat orders hold (window >= 75% of the baseline); Compatibility or price asked about: a suitability / allergen or product / price question to care; A new circumstance recorded: household details updated in the window (a life-stage change reads as HS10); Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **supported**; need state HS07 (supported, confidence high); member of **Tradition keepers** (`hs07_tradition_keepers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P39 Budget Birthday Baker):** Family birthdays always came with Cadbury gift boxes. Money is tighter this year: the birthdays are kept, but the boxes give way to Oreo family packs for a home-baked birthday cake and Oreo Thins for the party bags - a much lower price per pack. Attention moves to birthday recipes and gifting ideas; they ask care about prices.

#### Example: P39 Budget Birthday Baker (positive), user 1

- **Customer:** `cus_53c0e49136545ee09111f2d478d772fb` (source 00380000P39U001; persona promotion driven family shopper; known customer, market US, top category cookies, 6 orders and 12 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 0 | 8 | new |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 0 | 0.75 | rising |
| Cookie and chocolate units (`food_units`) | 6 | 16 | rising |
| Share of cookie / chocolate units in convenience formats (`convenience_share`) | 0 | 0.5625 | rising |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 16.49 | 3.2931 | declining |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 6 | stable |
| Product and price questions to care (`care_product_questions`) | 0 | 1 | new |
| Orders (`orders_total`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=8.0; direction(tradition_content_views)=new | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=16.0; change(contains_free_share)=0.75 | **yes** |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=16.0; change(convenience_share)=0.5625 | **yes** |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=16.49; window(food_units)=16.0; window(food_unit_price)=3.2931 | **yes** |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=6.0 | **yes** |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=0.0; window(care_product_questions)=1.0 | **yes** |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)= | no |
| HS07_MARKET_TRADITION | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Claims change for compatibility: the ritual's products move to ones free of 'contains' ingredient claims (nuts, raisins); Claims change for convenience: snack packs, single or mini formats rise or fall in the ritual's products; Price changes: the average price per unit of the ritual's products moves by 25% or more; The ritual is kept in its category: treat orders hold (window >= 75% of the baseline); Compatibility or price asked about: a suitability / allergen or product / price question to care; Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **supported**; need state HS07 (supported, confidence high); member of **Tradition keepers** (`hs07_tradition_keepers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P73 Quiet Nut-Free Host):** A grandchild with a nut allergy joins the Sunday visit: the Roast Almond 2-packs give way to Oreo party packs at the same price, and they read gathering recipes and gifting ideas. They never ask care and the household details are not re-captured: web and orders only (M1 + M2 compatibility + M3, no strengthener).

#### Example: P73 Quiet Nut-Free Host (positive), user 1

- **Customer:** `cus_f8c0c47a8be85814b840653a380f66a5` (source 00380000P73U001; persona loyal premium buyer; known customer, market US, top category cookies, 6 orders and 12 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 0 | 7 | new |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 0 | 1 | rising |
| Cookie and chocolate units (`food_units`) | 6 | 6 | stable |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 5.69 | 5.98 | stable |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 6 | stable |
| Orders (`orders_total`) | 6 | 6 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=7.0; direction(tradition_content_views)=new | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=6.0; change(contains_free_share)=1.0 | **yes** |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=6.0; change(convenience_share)=0.0 | no |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=5.69; window(food_units)=6.0; window(food_unit_price)=5.98 | no |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=6.0 | **yes** |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=0; window(care_product_questions)=0 | no |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)= | no |
| HS07_MARKET_TRADITION | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Claims change for compatibility: the ritual's products move to ones free of 'contains' ingredient claims (nuts, raisins); The ritual is kept in its category: treat orders hold (window >= 75% of the baseline); Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **supported**; need state HS07 (supported, confidence high); member of **Tradition keepers** (`hs07_tradition_keepers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P74 Budget Baker, Fewer Treats):** The Budget Birthday Baker's switch - Oreo family packs to bake the cake, Thins for party bags, recipes read, care asked about a cheaper way to buy - but treats are ordered less often than before: the claims change, the ritual is not kept in its category (M1 + M2, no M3).

#### Look-alike: P74 Budget Baker, Fewer Treats (ambiguous), user 1

- **Customer:** `cus_55ac1f7185915ee6960a78cf7c33688d` (source 00380000P74U001; persona loyal premium buyer; known customer, market US, top category cookies, 4 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 1 | 8 | rising |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 0 | 1 | rising |
| Cookie and chocolate units (`food_units`) | 6 | 4 | declining |
| Share of cookie / chocolate units in convenience formats (`convenience_share`) | 0 | 0.25 | rising |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 16.49 | 4.9225 | declining |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 4 | declining |
| Orders (`orders_total`) | 6 | 4 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=8.0; direction(tradition_content_views)=rising | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=4.0; change(contains_free_share)=1.0 | **yes** |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=4.0; change(convenience_share)=0.25 | **yes** |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=16.49; window(food_units)=4.0; window(food_unit_price)=4.9225 | **yes** |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=4.0 | no |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=0; window(care_product_questions)=0 | no |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)= | no |
| HS07_MARKET_TRADITION | market | supporting | market=US; chocolate=yes; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Claims change for compatibility: the ritual's products move to ones free of 'contains' ingredient claims (nuts, raisins); Claims change for convenience: snack packs, single or mini formats rise or fall in the ritual's products; Price changes: the average price per unit of the ritual's products moves by 25% or more; Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **partial**; need state HS07 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P75 Recipe Baker, Fewer Orders):** Regular Oreo packs give way to party packs for baking birthday cakes, with recipes read - but treats are ordered less often, and nothing is asked: one claim shift (price per pack) and the content, no ritual kept.

#### Look-alike: P75 Recipe Baker, Fewer Orders (ambiguous), user 1

- **Customer:** `cus_9ff59d0461015b49959e0ac7a4ebf3ac` (source 00380000P75U001; persona loyal premium buyer; known customer, market US, top category cookies, 4 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Recipe and gifting content views (`tradition_content_views`) | 0 | 4 | new |
| Share of cookie / chocolate units free of contains ingredient claims (compatibility) (`contains_free_share`) | 1 | 1 | stable |
| Cookie and chocolate units (`food_units`) | 6 | 4 | declining |
| Average price per cookie / chocolate unit (order currency) (`food_unit_price`) | 3.96 | 5.98 | rising |
| Orders with a treat (indulgent or classic) product (`treat_orders`) | 6 | 4 | declining |
| Orders (`orders_total`) | 6 | 4 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS07_WEB_TRADITION_CONTENT | web | core | window(tradition_content_views)=4.0; direction(tradition_content_views)=new | **yes** |
| HS07_ORD_COMPATIBILITY_SHIFT | orders | core | window(food_units)=4.0; change(contains_free_share)=0.0 | no |
| HS07_ORD_CONVENIENCE_SHIFT | orders | core | window(food_units)=4.0; change(convenience_share)=0.0 | no |
| HS07_ORD_PRICE_SHIFT | orders | core | baseline(food_unit_price)=3.96; window(food_units)=4.0; window(food_unit_price)=5.98 | **yes** |
| HS07_ORD_RITUAL_KEPT | orders | core | baseline(treat_orders)=6.0; window(treat_orders)=4.0 | no |
| HS07_CARE_FIT_QUESTIONS | care | supporting | window(care_suitability_questions)=0; window(care_product_questions)=0 | no |
| HS07_PROFILE_HOUSEHOLD_UPDATED | profile | supporting | household_size(window)= | no |
| HS07_MARKET_TRADITION | market | supporting | market=US; cookies=yes | **yes** |
| HS07_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |
| HS07_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Lifestyle shift around the ritual: new attention to recipes and gifting for the occasion; Price changes: the average price per unit of the ritual's products moves by 25% or more; Search interest in adapting occasions (nut free baking, holiday baking ideas, budget birthday treats) rising (Trends).
- **Result:** HS07 status **partial**; need state HS07 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.


## HS08 — An aspiration is hard to sustain

*Emerging identity or aspiration.* Understanding need UN08 Renewal & Reignition; brand act AU06 Recommitment / Restart.

**Story (P06 Restarter):** Built a serum routine, fell off it for two months, and comes back through beginner routine content with a smaller, simpler serum - at full price.

#### Example: P06 Restarter (positive), user 1

- **Customer:** `cus_261aa7c9e4855b589d395eb6d4f45940` (source 00380000P06U001; persona lapsed customer; known customer, market US, top category beauty, 2 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 2 | 2 | stable |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 5 | 4 | stable |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 1 | 3 | rising |
| Beginner-level content views (`beginner_content_views`) | 0 | 4 | new |
| Average order value (`avg_order_value`) | 44.47 | 28.28 | declining |
| Product and price questions to care (`care_product_questions`) | 1 | 0 | stopped |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=2.0; window(orders_total)=2.0 | no |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=5.0; window(web_content_views)=4.0 | **yes** |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=1.0; window(brand_campaign_sessions)=3.0 | **yes** |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=4.0 | **yes** |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=28.28; baseline(avg_order_value)=44.47 | **yes** |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=1.0; window(web_content_views)=4.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **Hidden signal in the data:** Stop-start purchasing: a lapse followed by a return, not abandonment; Lifestyle engagement holds: content pages viewed in the window at least 75% of a baseline of at least 1 (nothing read before is not held); Brand engagement holds: visits from the brand's own campaigns (newsletter, brand posts) at least 75% of a baseline of at least 1; Repeated beginner content despite prior activity; Smaller re-entry purchases or simpler formats.
- **Result:** HS08 status **supported**; need state HS08 (supported, confidence high); member of **Restarters** (`hs08_restarters`), activatable, channels sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P40 Gym Restarter):** CLIF Builders 12-packs every month to fuel training. An injury stops the gym, and the orders with it, for two months - but they keep opening the brand newsletter and reading breakfast-on-the-go ideas. In October they come back with the smaller 6-pack and ask care which bar suits getting back into training: a restart, not abandonment.

#### Example: P40 Gym Restarter (positive), user 1

- **Customer:** `cus_9e29461c25245af5b6d228ae4d8e761c` (source 00380000P40U001; persona health and wellness seeker; known customer, market US, top category chocolate, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 5 | 4 | stable |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 6 | 4 | declining |
| Average order value (`avg_order_value`) | 16.8133 | 9.98 | declining |
| Product and price questions to care (`care_product_questions`) | 0 | 1 | new |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=5.0; window(web_content_views)=4.0 | **yes** |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=6.0; window(brand_campaign_sessions)=4.0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0.0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=9.98; baseline(avg_order_value)=16.8133 | **yes** |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=1.0 | **yes** |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=0.0; window(web_content_views)=4.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0.0 | no |

- **Hidden signal in the data:** Stop-start purchasing: a lapse followed by a return, not abandonment; Purchase falls away, no return yet: window orders at most a third of the baseline (bought less but kept = HS05); Lifestyle engagement holds: content pages viewed in the window at least 75% of a baseline of at least 1 (nothing read before is not held); Smaller re-entry purchases or simpler formats; Restart intent: a product question to care in the window (how to get back to it).
- **Result:** HS08 status **supported**; need state HS08 (supported, confidence high); member of **Restarters** (`hs08_restarters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P41 Weekend Baker on a Break):** Oreo family packs for weekend baking, twice a month. A busy autumn stops the baking: one order in three months, but they keep opening the newsletter, keep reading recipes, save a beginner baking guide to start again, and ask care which Oreo works best in a no-bake recipe. The aspiration holds; the habit needs a restart.

#### Example: P41 Weekend Baker on a Break (positive), user 1

- **Customer:** `cus_5ddba9e00e8354e290a1b4e62aaea23e` (source 00380000P41U001; persona brand advocate; known customer, market US, top category cookies, 1 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 6 | 1 | declining |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 5 | 5 | stable |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 6 | 4 | declining |
| Beginner-level content views (`beginner_content_views`) | 0 | 3 | new |
| Average order value (`avg_order_value`) | 6.1133 | 7.93 | stable |
| Product and price questions to care (`care_product_questions`) | 0 | 1 | new |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 5 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=6.0; window(orders_total)=1.0 | **yes** |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=5.0; window(web_content_views)=5.0 | **yes** |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=6.0; window(brand_campaign_sessions)=4.0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=3.0 | **yes** |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=7.93; baseline(avg_order_value)=6.1133 | no |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=1.0 | **yes** |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=0.0; window(web_content_views)=5.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0.0 | no |

- **Hidden signal in the data:** Stop-start purchasing: a lapse followed by a return, not abandonment; Purchase falls away, no return yet: window orders at most a third of the baseline (bought less but kept = HS05); Lifestyle engagement holds: content pages viewed in the window at least 75% of a baseline of at least 1 (nothing read before is not held); Repeated beginner content despite prior activity; Restart intent: a product question to care in the window (how to get back to it).
- **Result:** HS08 status **supported**; need state HS08 (supported, confidence low, alternative HS05); not in the use case's audience.
- **Across the profile's 5 customers:** supported 5.

**Story (P76 Quiet Restarter):** The monthly CLIF 12-pack stops in August and September; they keep reading coffee-break ideas from search, and in October come back with the smaller 6-pack, twice. No newsletter clicks, no question to care: one signal per must-have (gap and return, lifestyle held, a simpler re-entry).

#### Example: P76 Quiet Restarter (positive), user 1

- **Customer:** `cus_d007bf676ddc50fe9829f211ec993b94` (source 00380000P76U001; persona health and wellness seeker; known customer, market US, top category chocolate, 2 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 3 | 2 | declining |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 4 | 5 | stable |
| Average order value (`avg_order_value`) | 19.98 | 9.98 | declining |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=3.0; window(orders_total)=2.0 | no |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=4.0; window(web_content_views)=5.0 | **yes** |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=0.0; window(brand_campaign_sessions)=0.0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0.0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=9.98; baseline(avg_order_value)=19.98 | **yes** |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=1.0; window(web_content_views)=5.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **Hidden signal in the data:** Stop-start purchasing: a lapse followed by a return, not abandonment; Lifestyle engagement holds: content pages viewed in the window at least 75% of a baseline of at least 1 (nothing read before is not held); Smaller re-entry purchases or simpler formats.
- **Result:** HS08 status **supported**; need state HS02 (supported, confidence low, alternative HS08); not in the use case's audience.
- **Across the profile's 5 customers:** supported 5.

**Story (P07 Drifting Away):** A real lapse: regular orders in May-Jun, nothing after; at most one shallow email-click visit in the window.

#### Look-alike: P07 Drifting Away (negative control), user 1

- **Customer:** `cus_83810d9030105b9a9d672fde8f3c9970` (source 00380000P07U001; persona at risk customer; known customer, market US, top category -, 0 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders (`orders_total`) | 3 | 0 | stopped |
| Average order value (`avg_order_value`) | 24.35 | - | insufficient_data |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 1 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=0 | no |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=3.0; window(orders_total)=0 | **yes** |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=0.0; window(web_content_views)=0 | no |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=0.0; window(brand_campaign_sessions)=0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=0; window(avg_order_value)=None; baseline(avg_order_value)=24.35 | unknown |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=0; window(promotion_orders)=0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=0; window(repeat_sku_lines)=0; window(web_content_views)=0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **What looks like the signal:** Purchase falls away, no return yet: window orders at most a third of the baseline (bought less but kept = HS05).
- **Result:** HS08 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** none 10.

**Story (P08 Seasonal Pauser):** Sunscreen SPF50 in May, nothing in June-July, the same SKU again in August: a gap and return that summer replenishment explains just as well. Straight to the product page; no beginner content; same basket.

#### Look-alike: P08 Seasonal Pauser (negative control), user 1

- **Customer:** `cus_0f6723ce0166530cbea5a52ccb9637d2` (source 00380000P08U001; persona loyal premium buyer; known customer, market US, top category beauty, 1 orders and 1 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 1 | 1 | stable |
| Average order value (`avg_order_value`) | 8.4 | 8.4 | stable |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=1.0; window(orders_total)=1.0 | no |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=0.0; window(web_content_views)=0.0 | no |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=0.0; window(brand_campaign_sessions)=0.0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0.0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=8.4; baseline(avg_order_value)=8.4 | no |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=1.0; window(web_content_views)=0.0 | **yes** |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **What looks like the signal:** Stop-start purchasing: a lapse followed by a return, not abandonment.
- **Why it reads differently:** Seasonal replenishment: the same product again after the gap, with no content in the window (counter evidence).
- **Result:** HS08 status **counter**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 10 customers:** counter 10.

**Story (P77 Brand Fan, Back Again):** No CLIF orders in August and September, back in October with the same 12-pack; all along they open the brand's newsletter and read coffee-break ideas. Purchase fell away while engagement held - but nothing marks a restart: no simpler re-entry, no beginner reading, no question (M1 + M2, no M3).

#### Look-alike: P77 Brand Fan, Back Again (ambiguous), user 1

- **Customer:** `cus_24907ee0d84b52eaa58aaa75fe760941` (source 00380000P77U001; persona health and wellness seeker; known customer, market US, top category chocolate, 1 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders before, 2+ empty months, then an order in the window (1 = yes) (`order_gap_return`) | 0 | 1 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 6 | 6 | stable |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 7 | 5 | declining |
| Average order value (`avg_order_value`) | 19.98 | 19.98 | stable |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=1 | **yes** |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=6.0; window(web_content_views)=6.0 | **yes** |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=7.0; window(brand_campaign_sessions)=5.0 | no |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0.0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=1; window(avg_order_value)=19.98; baseline(avg_order_value)=19.98 | no |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=1; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=1; window(repeat_sku_lines)=1.0; window(web_content_views)=6.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **What looks like the signal:** Stop-start purchasing: a lapse followed by a return, not abandonment; Purchase falls away, no return yet: window orders at most a third of the baseline (bought less but kept = HS05); Lifestyle engagement holds: content pages viewed in the window at least 75% of a baseline of at least 1 (nothing read before is not held).
- **Result:** HS08 status **partial**; need state HS08 (partial, confidence low, alternative HS02); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P78 Lapsed Newsletter Clicker):** The monthly CLIF 12-pack stops in the window; they still click through from the brand's newsletter now and then, without reading the content: purchase falls away, brand engagement holds, nothing more (M1 + M2, one each).

#### Look-alike: P78 Lapsed Newsletter Clicker (ambiguous), user 1

- **Customer:** `cus_badf3bfa517f5dbe918037419d647979` (source 00380000P78U001; persona health and wellness seeker; known customer, market US, top category -, 0 orders and 6 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders (`orders_total`) | 3 | 0 | stopped |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 5 | 6 | rising |
| Average order value (`avg_order_value`) | 13.32 | - | insufficient_data |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 2 | 0 | stopped |
| Service failures on the favourite category reported to care (`care_favourite_service_failures`) | 1 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=0 | no |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=3.0; window(orders_total)=0 | **yes** |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=0.0; window(web_content_views)=0.0 | no |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=5.0; window(brand_campaign_sessions)=6.0 | **yes** |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0.0 | no |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=0; window(avg_order_value)=None; baseline(avg_order_value)=13.32 | unknown |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=0; window(promotion_orders)=0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=0; window(repeat_sku_lines)=0; window(web_content_views)=0.0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **What looks like the signal:** Purchase falls away, no return yet: window orders at most a third of the baseline (bought less but kept = HS05); Brand engagement holds: visits from the brand's own campaigns (newsletter, brand posts) at least 75% of a baseline of at least 1.
- **Result:** HS08 status **partial**; need state HS08 (partial, confidence low, alternative HS09); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P81 Steady Regular):** A Roast Almond 2-pack twice a month in the app, every month, no holiday extras, no reading: buying at the same rhythm in baseline and window. Like P16, a population baseline for the seasonal adjustment: a population of story customers alone is mostly changing, so the median change drifts with every profile added (HS05's favourite-category orders tipped from 0 to -1 when P79 / P80 were added, and again with P82 / P83: 20 steady buyers since).

#### Look-alike: P81 Steady Regular (control), user 1

- **Customer:** `cus_051683365e6054f7881864b83bdcd6cc` (source 00380000P81U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders (`orders_total`) | 6 | 6 | stable |
| Average order value (`avg_order_value`) | 5.69 | 5.69 | stable |
| Order lines repeating an earlier SKU (`repeat_sku_lines`) | 5 | 6 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS08_ORD_GAP_AND_RETURN | orders | core | window(order_gap_return)=0 | no |
| HS08_ORD_LAPSED | orders | core | baseline(orders_total)=6.0; window(orders_total)=6.0 | no |
| HS08_WEB_LIFESTYLE_HELD | web | core | baseline(web_content_views)=0; window(web_content_views)=0 | unknown |
| HS08_WEB_BRAND_HELD | web | core | baseline(brand_campaign_sessions)=0; window(brand_campaign_sessions)=0 | unknown |
| HS08_WEB_RETURN_TO_BASICS | web | core | window(beginner_content_views)=0 | unknown |
| HS08_ORD_SIMPLER_REENTRY | orders | core | window(order_gap_return)=0; window(avg_order_value)=5.69; baseline(avg_order_value)=5.69 | no |
| HS08_CARE_RESTART_QUESTION | care | core | window(care_product_questions)=0 | no |
| HS08_COUNTER_DISCOUNT_RETURN | orders | counter | window(order_gap_return)=0; window(promotion_orders)=0.0 | no |
| HS08_COUNTER_SEASONAL | orders | counter | window(order_gap_return)=0; window(repeat_sku_lines)=6.0; window(web_content_views)=0 | no |
| HS08_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | unknown |
| HS08_COUNTER_SERVICE_FAILURE | care | counter | window(care_favourite_service_failures)=0 | no |

- **What looks like the signal:** none of the evidence fired.
- **Result:** HS08 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 20 customers:** none 18, counter 2.


## HS09 — A trade-off is preventing commitment

*Unresolved tension.* Understanding need UN09 Ambivalence Resolution; brand act AU04 Sufficiency Assurance.

**Story (P13 Undecided Comparer):** A trade-off keeps them from committing: they compare the indulgent and better-for-you versions in the same visits, leave choices in the cart, ask about the trade-off and buy much less than before.

#### Example: P13 Undecided Comparer (positive), user 1

- **Customer:** `cus_f464f13ba52752a9ae473faa89359b14` (source 00380000P13U001; persona health and wellness seeker; known customer, market US, top category cookies, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 6 | 12 | rising |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 4 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Visits comparing two or more products without buying (`comparison_sessions`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 2 | new |
| Product and price questions to care (`care_product_questions`) | 0 | 3 | new |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 0 | 4 | new |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 0 | stopped |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=12.0; baseline(web_product_views)=6.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=4.0 | **yes** |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=4.0 | **yes** |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=2.0; window(comparison_sessions)=4.0 | **yes** |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=3.0 | **yes** |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=4.0 | **yes** |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=0.0; window(web_content_views)=0.0 | no |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=0.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **Hidden signal in the data:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Choices carried to the cart and left there; Purchase falls: window orders at most half of the baseline; Weighing options: two or more visits comparing products without buying (any pair: health, value, format); Questions about the trade-off; Repeated questions to care comparing products, ingredients or value: weighing a trade-off before committing; Going back and forth between the indulgent and the better-for-you version.
- **Result:** HS09 status **supported**; need state HS09 (supported, confidence high); member of **Undecided comparers** (`hs09_undecided_comparers`), activatable, channels web.
- **Across the profile's 10 customers:** supported 10.

**Story (P42 Gift Box or Everyday Treat):** A Cadbury Fruit & Nut 6-pack every month, and gift ideas read around it. Money is tighter: they keep looking at the 6-pack, comparing it with an Oreo family pack and the smaller Roast Almond 2-pack, leave them in the cart, ask care about the price twice, and buy a single bar once in three months. They stop reading gift ideas.

#### Example: P42 Gift Box or Everyday Treat (positive), user 1

- **Customer:** `cus_91527aeacd0c59d0b332af272fa182b1` (source 00380000P42U001; persona loyal premium buyer; known customer, market US, top category chocolate, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 12 | 11 | stable |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 4 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Visits comparing two or more products without buying (`comparison_sessions`) | 0 | 4 | new |
| Product and price questions to care (`care_product_questions`) | 0 | 2 | new |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 1 | 0 | stopped |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 4 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=11.0; baseline(web_product_views)=12.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=4.0 | **yes** |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=4.0 | **yes** |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(comparison_sessions)=4.0 | no |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=2.0 | **yes** |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=0.0 | no |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=4.0; window(web_content_views)=0.0 | **yes** |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=1.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **Hidden signal in the data:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Choices carried to the cart and left there; Purchase falls: window orders at most half of the baseline; Weighing options: two or more visits comparing products without buying (any pair: health, value, format); Repeated questions to care comparing products, ingredients or value: weighing a trade-off before committing; Lifestyle engagement falls: content views in the window below 75% of the baseline.
- **Result:** HS09 status **supported**; need state HS09 (supported, confidence high); member of **Undecided comparers** (`hs09_undecided_comparers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P43 Protein Bar or Treat):** Oreo Thins twice a month and recipe ideas read around them. Now torn between the Thins and CLIF Builders protein bars: they compare the two again and again, search whether a protein bar can be a treat, ask care about the ingredients and which to choose, and buy once in three months. Recipe reading falls away.

#### Example: P43 Protein Bar or Treat (positive), user 1

- **Customer:** `cus_5ebfbc8ecb1e5a9696c8d8bde62b72f4` (source 00380000P43U001; persona health and wellness seeker; known customer, market US, top category cookies, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 9 | 11 | rising |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 4 | new |
| Orders (`orders_total`) | 6 | 1 | declining |
| Visits comparing two or more products without buying (`comparison_sessions`) | 0 | 4 | new |
| Question-like searches (`web_natural_language_searches`) | 0 | 1 | new |
| Product and price questions to care (`care_product_questions`) | 0 | 2 | new |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 0 | 4 | new |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 5 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 6 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=11.0; baseline(web_product_views)=9.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=4.0 | **yes** |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=6.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=4.0 | **yes** |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=1.0; window(comparison_sessions)=4.0 | **yes** |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=2.0 | **yes** |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=4.0 | **yes** |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=5.0; window(web_content_views)=0.0 | **yes** |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=1.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **Hidden signal in the data:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Choices carried to the cart and left there; Purchase falls: window orders at most half of the baseline; Weighing options: two or more visits comparing products without buying (any pair: health, value, format); Questions about the trade-off; Repeated questions to care comparing products, ingredients or value: weighing a trade-off before committing; Going back and forth between the indulgent and the better-for-you version; Lifestyle engagement falls: content views in the window below 75% of the baseline.
- **Result:** HS09 status **supported**; need state HS09 (supported, confidence high); member of **Undecided comparers** (`hs09_undecided_comparers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P50 Silent Weigher):** The Gift Box or Everyday Treat trade-off, weighed only on the website: no question to care (web and orders, level 3-4).

#### Example: P50 Silent Weigher (positive), user 1

- **Customer:** `cus_73b6715c9ec05b209a0bd9cb7fb705b5` (source 00380000P50U001; persona loyal premium buyer; known customer, market US, top category cookies, 1 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 10 | 12 | rising |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 4 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Visits comparing two or more products without buying (`comparison_sessions`) | 0 | 4 | new |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 1 | 0 | stopped |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 4 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=12.0; baseline(web_product_views)=10.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=4.0 | **yes** |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=4.0 | **yes** |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(comparison_sessions)=4.0 | no |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=0 | no |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=0.0 | no |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=4.0; window(web_content_views)=0.0 | **yes** |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=1.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **Hidden signal in the data:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Choices carried to the cart and left there; Purchase falls: window orders at most half of the baseline; Weighing options: two or more visits comparing products without buying (any pair: health, value, format); Lifestyle engagement falls: content views in the window below 75% of the baseline.
- **Result:** HS09 status **supported**; need state HS09 (supported, confidence high); member of **Undecided comparers** (`hs09_undecided_comparers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P82 Two-Visit Weigher):** The monthly Cadbury 6-pack becomes a single bar in October. They keep looking at the 6-pack, and twice they set it beside the Oreo family pack and leave without choosing. No carts left behind, no reading, nothing asked: one signal per must-have (product views held, hesitation, comparing).

#### Example: P82 Two-Visit Weigher (positive), user 1

- **Customer:** `cus_67a9e3e3cee054068939d00155576163` (source 00380000P82U001; persona loyal premium buyer; known customer, market US, top category chocolate, 1 orders and 9 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 12 | 12 | stable |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 2 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Visits comparing two or more products without buying (`comparison_sessions`) | 0 | 2 | new |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 1 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=12.0; baseline(web_product_views)=12.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=2.0 | no |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=2.0 | **yes** |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(comparison_sessions)=2.0 | no |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=0 | no |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=0.0 | no |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=0.0; window(web_content_views)=0.0 | no |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=1.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **Hidden signal in the data:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Purchase falls: window orders at most half of the baseline; Weighing options: two or more visits comparing products without buying (any pair: health, value, format).
- **Result:** HS09 status **supported**; need state HS09 (supported, confidence high); member of **Undecided comparers** (`hs09_undecided_comparers`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P83 Cart and Leave):** Gift ideas stop being read and the monthly Cadbury 6-pack becomes a single bar in October; they keep opening the 6-pack, putting it in the cart and leaving - but never set it beside anything else, search or ask: engagement holds and buying falls, with no sign of an open trade-off (M1 + M2, no M3).

#### Look-alike: P83 Cart and Leave (ambiguous), user 1

- **Customer:** `cus_9549c7418f325904a6abbe8175d8c4aa` (source 00380000P83U001; persona loyal premium buyer; known customer, market US, top category chocolate, 1 orders and 8 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Product pages viewed (`web_product_views`) | 12 | 14 | rising |
| Cart adds left without buying (`abandoned_cart_adds`) | 0 | 4 | new |
| Orders (`orders_total`) | 3 | 1 | declining |
| Visits comparing indulgent and better-for-you products (`tier_comparison_sessions`) | 0 | 1 | new |
| Content pages viewed (lifestyle engagement) (`web_content_views`) | 6 | 0 | stopped |
| Orders containing an indulgent product (`indulgent_orders`) | 3 | 1 | declining |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS09_WEB_PRODUCT_VIEWS_HELD | web | core | window(web_product_views)=14.0; baseline(web_product_views)=12.0 | **yes** |
| HS09_WEB_CART_NO_BUY | web | core | window(abandoned_cart_adds)=4.0 | **yes** |
| HS09_ORD_HESITATION | orders | core | baseline(orders_total)=3.0; window(orders_total)=1.0 | **yes** |
| HS09_WEB_COMPARING | web | core | window(comparison_sessions)=0.0 | no |
| HS09_WEB_QUESTIONS | web | core | window(web_natural_language_searches)=0.0; window(comparison_sessions)=0.0 | no |
| HS09_CARE_COMPARISON_QUESTIONS | care | core | window(care_product_questions)=0 | no |
| HS09_WEB_ALTERNATING_VIEWS | web | supporting | window(tier_comparison_sessions)=1.0 | no |
| HS09_WEB_LIFESTYLE_FALLS | web | supporting | baseline(web_content_views)=6.0; window(web_content_views)=0.0 | **yes** |
| HS09_COUNTER_TREATS_CONTINUE | orders | counter | window(indulgent_orders)=1.0 | no |
| HS09_COUNTER_RESTRICTION | web | counter | window(theme_views_restriction)=0 | no |

- **What looks like the signal:** Product and category engagement holds: product pages viewed in the window at least 75% of the baseline; Choices carried to the cart and left there; Purchase falls: window orders at most half of the baseline; Lifestyle engagement falls: content views in the window below 75% of the baseline.
- **Result:** HS09 status **partial**; need state HS09 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.


## HS10 — A life transition changes category expectations

*Changing priority.* Understanding need UN03 Timing & Readiness; brand act AU15 Maturity Reframe.

**Story (P14 Life-Stage Shifter):** A new baby (young professional couple -> new-parent family of three, recorded in August) changes what the familiar categories are for: single indulgent bars and age-care serum give way to wellness family packs and SPF50, and the content they read moves to nutrition and portions.

#### Example: P14 Life-Stage Shifter (positive), user 1

- **Customer:** `cus_608208e6979150d3bf79cd7eb25fde6d` (source 00380000P14U001; persona digital first new customer; known customer, market US, top category cookies, 7 orders and 5 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Suitability questions to care (children, allergens, sensitive skin) (`care_suitability_questions`) | 0 | 1 | new |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 5 | stable |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.1667 | 1 | rising |
| Orders (`orders_total`) | 6 | 7 | rising |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 0.5 | 0.4286 | stable |
| Share of orders placed in the app (`app_order_share`) | 0.8333 | 1 | stable |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 0.8889 | rising |
| How far the content-theme mix moved (0 = same, 1 = nothing in common) (`content_mix_shift`) | 0 | 0.75 | rising |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 1 | 1 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)=new_parent | **yes** |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)=3 | **yes** |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=1.0 | **yes** |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=5.0 | **yes** |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=7.0; change(late_order_share)=0.8333 | **yes** |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=7.0; change(weekend_order_share)=-0.0714 | no |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=7.0; change(app_order_share)=0.1667 | no |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=0.8889 | **yes** |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=0.75 | **yes** |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=stable | no |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=0.0 | no |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=rising | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** A recorded life transition; Household details re-captured in the window: a change in who they buy for; Questions to care about whether familiar products suit the new household (a young child, allergens, sensitive skin); The familiar category stays: orders in the baseline favourite category at least half of the baseline; Engagement moves across the day: the share of late-night orders (local 21:00-05:59) moves by 0.3 or more; The category and tier mix changes after the transition; Content interests move with the transition.
- **Result:** HS10 status **supported**; need state HS10 (supported, confidence high); member of **Life-stage shifters** (`hs10_life_stage_shifters`), activatable, channels email; sms; web.
- **Across the profile's 10 customers:** supported 10.

**Story (P44 Empty Nest):** The weekend family shop in the app always had two Cadbury 6-packs in it. The youngest child leaves home in August: chocolate stays, but it becomes a Roast Almond 2-pack ordered on the website on a weekday evening, for two. They ask care whether the 2-pack is the better value now there are only two of them.

#### Example: P44 Empty Nest (positive), user 1

- **Customer:** `cus_2f52e318deaf5e4c9dfc419e9180ed76` (source 00380000P44U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 6 | stable |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.5 | 0 | declining |
| Orders (`orders_total`) | 6 | 6 | stable |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 1 | 0 | declining |
| Share of orders placed in the app (`app_order_share`) | 0.8333 | 0 | declining |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 0.3333 | stable |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 0 | 1 | new |
| Product and price questions to care (`care_product_questions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)=pre_retirement | **yes** |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)=2 | **yes** |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=0.0 | no |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=6.0 | **yes** |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=6.0; change(late_order_share)=-0.5 | **yes** |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=6.0; change(weekend_order_share)=-1.0 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=6.0; change(app_order_share)=-0.8333 | **yes** |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=0.3333 | no |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=new | **yes** |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=1.0 | **yes** |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** A recorded life transition; Household details re-captured in the window: a change in who they buy for; The familiar category stays: orders in the baseline favourite category at least half of the baseline; Engagement moves across the day: the share of late-night orders (local 21:00-05:59) moves by 0.3 or more; Engagement moves across the week: the share of weekend orders moves by 0.3 or more; Engagement moves across channels: the share of app orders moves by 0.3 or more; Campaign response changes: visits from the brand's own campaigns start or stop; A question to care about whether familiar products still fit (pack size, how long it keeps, value).
- **Result:** HS10 status **supported**; need state HS10 (supported, confidence high); member of **Life-stage shifters** (`hs10_life_stage_shifters`), activatable, channels email; sms; web.
- **Across the profile's 5 customers:** supported 5.

**Story (P45 Newly Retired):** Oreo family packs ordered in the app at the weekend or late in the evening, after the working week. They retire in August: Oreo stays, but it becomes a regular pack ordered on the website on a weekday morning; they start opening the brand newsletter, and ask care whether there are smaller packs for two.

#### Example: P45 Newly Retired (positive), user 1

- **Customer:** `cus_95e2c6f56cd65d72aefdd9b1a9f1011b` (source 00380000P45U001; persona loyal premium buyer; known customer, market US, top category cookies, 6 orders and 9 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 6 | stable |
| Share of orders placed late at night (local time) (`late_order_share`) | 1 | 0 | declining |
| Orders (`orders_total`) | 6 | 6 | stable |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 1 | 0 | declining |
| Share of orders placed in the app (`app_order_share`) | 1 | 0 | declining |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 1 | rising |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 0 | 7 | new |
| Product and price questions to care (`care_product_questions`) | 0 | 1 | new |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)=retired | **yes** |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)=2 | **yes** |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=0.0 | no |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=6.0 | **yes** |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=6.0; change(late_order_share)=-1.0 | **yes** |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=6.0; change(weekend_order_share)=-1.0 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=6.0; change(app_order_share)=-1.0 | **yes** |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=1.0 | **yes** |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=new | **yes** |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=1.0 | **yes** |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** A recorded life transition; Household details re-captured in the window: a change in who they buy for; The familiar category stays: orders in the baseline favourite category at least half of the baseline; Engagement moves across the day: the share of late-night orders (local 21:00-05:59) moves by 0.3 or more; Engagement moves across the week: the share of weekend orders moves by 0.3 or more; Engagement moves across channels: the share of app orders moves by 0.3 or more; The category and tier mix changes after the transition; Campaign response changes: visits from the brand's own campaigns start or stop; A question to care about whether familiar products still fit (pack size, how long it keeps, value).
- **Result:** HS10 status **supported**; need state HS10 (supported, confidence low, alternative HS02); not in the use case's audience.
- **Across the profile's 5 customers:** supported 5.

**Story (P51 Empty Nest, New Treat):** The children leave home and ordering moves to weekday evenings on the website - but the chocolate gives way to Oreo: the familiar category does not stay (M2 missing), so a candidate (level 5-6).

#### Example: P51 Empty Nest, New Treat (positive), user 1

- **Customer:** `cus_1ca00a7a72055c4fa14c0e687cfb8a39` (source 00380000P51U001; persona loyal premium buyer; known customer, market US, top category cookies, 6 orders and 7 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 0 | stopped |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.6667 | 0 | declining |
| Orders (`orders_total`) | 6 | 6 | stable |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 1 | 0 | declining |
| Share of orders placed in the app (`app_order_share`) | 0.8333 | 0.1667 | declining |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 1 | rising |
| Visits from the brand's own campaigns (`brand_campaign_sessions`) | 1 | 1 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)=pre_retirement | **yes** |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)=2 | **yes** |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=0 | no |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=0.0 | no |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=6.0; change(late_order_share)=-0.6667 | **yes** |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=6.0; change(weekend_order_share)=-1.0 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=6.0; change(app_order_share)=-0.6666 | **yes** |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=1.0 | **yes** |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=stable | no |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=0 | no |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** A recorded life transition; Household details re-captured in the window: a change in who they buy for; Engagement moves across the day: the share of late-night orders (local 21:00-05:59) moves by 0.3 or more; Engagement moves across the week: the share of weekend orders moves by 0.3 or more; Engagement moves across channels: the share of app orders moves by 0.3 or more; The category and tier mix changes after the transition.
- **Result:** HS10 status **partial**; need state HS10 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P71 Quiet Empty Nester):** The youngest leaves home and the profile says so (empty nester, household of two). The weekend family shop in the app becomes late-evening weekday orders, still in the app, still Cadbury: the category keeps its place, its timing changes. Nothing said to care, no visits to the website.

#### Example: P71 Quiet Empty Nester (positive), user 1

- **Customer:** `cus_028e64e88d4b503ab54a557cf30efdb4` (source 00380000P71U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 5 | 6 | stable |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.2 | 1 | rising |
| Orders (`orders_total`) | 5 | 6 | rising |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 1 | 0 | declining |
| Share of orders placed in the app (`app_order_share`) | 1 | 1 | stable |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 0.45 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)=pre_retirement | **yes** |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)=2 | **yes** |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=0 | no |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=5.0; window(favourite_category_orders)=6.0 | **yes** |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=6.0; change(late_order_share)=0.8 | **yes** |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=6.0; change(weekend_order_share)=-1.0 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=6.0; change(app_order_share)=0.0 | no |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=0.45 | no |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=no_activity | unknown |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=0 | no |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=rising | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **Hidden signal in the data:** A recorded life transition; Household details re-captured in the window: a change in who they buy for; The familiar category stays: orders in the baseline favourite category at least half of the baseline; Engagement moves across the day: the share of late-night orders (local 21:00-05:59) moves by 0.3 or more; Engagement moves across the week: the share of weekend orders moves by 0.3 or more.
- **Result:** HS10 status **supported**; need state HS10 (supported, confidence high); member of **Life-stage shifters** (`hs10_life_stage_shifters`), activatable, channels email; sms.
- **Across the profile's 5 customers:** supported 5.

**Story (P72 New Grandparent):** A first grandchild starts visiting at weekends. They ask care whether the snacks suit a toddler, and the weekday chocolate orders become weekend Oreo orders for the visits: a change in responsibilities and in timing - but the familiar chocolate does not keep its place (M1 by care + M3, no M2; no life stage recorded).

#### Look-alike: P72 New Grandparent (ambiguous), user 1

- **Customer:** `cus_d71595626b9f5820991d44e4c22a999a` (source 00380000P72U001; persona loyal premium buyer; known customer, market US, top category cookies, 5 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Suitability questions to care (children, allergens, sensitive skin) (`care_suitability_questions`) | 0 | 1 | new |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 0 | stopped |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.1667 | 0 | stable |
| Orders (`orders_total`) | 6 | 5 | declining |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 0 | 1 | rising |
| Share of orders placed in the app (`app_order_share`) | 1 | 1 | stable |
| How far the basket mix moved (0 = same, 1 = nothing in common) (`basket_mix_shift`) | 0 | 0.8571 | rising |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)= | no |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)= | no |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=1.0 | **yes** |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=0.0 | no |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=5.0; change(late_order_share)=-0.1667 | no |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=5.0; change(weekend_order_share)=1.0 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=5.0; change(app_order_share)=0.0 | no |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=0.8571 | **yes** |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=no_activity | unknown |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=0.0 | no |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=declining | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** Questions to care about whether familiar products suit the new household (a young child, allergens, sensitive skin); Engagement moves across the week: the share of weekend orders moves by 0.3 or more; The category and tier mix changes after the transition.
- **Result:** HS10 status **partial**; need state HS10 (partial, confidence low); not in the use case's audience.
- **Across the profile's 5 customers:** partial 5.

**Story (P81 Steady Regular):** A Roast Almond 2-pack twice a month in the app, every month, no holiday extras, no reading: buying at the same rhythm in baseline and window. Like P16, a population baseline for the seasonal adjustment: a population of story customers alone is mostly changing, so the median change drifts with every profile added (HS05's favourite-category orders tipped from 0 to -1 when P79 / P80 were added, and again with P82 / P83: 20 steady buyers since).

#### Look-alike: P81 Steady Regular (control), user 1

- **Customer:** `cus_051683365e6054f7881864b83bdcd6cc` (source 00380000P81U001; persona loyal premium buyer; known customer, market US, top category chocolate, 6 orders and 0 visits in the window)

| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |
| --- | --- | --- | --- |
| Orders in the most-bought baseline category (`favourite_category_orders`) | 6 | 6 | stable |
| Share of orders placed late at night (local time) (`late_order_share`) | 0.5 | 0.3333 | stable |
| Orders (`orders_total`) | 6 | 6 | stable |
| Share of orders placed at the weekend (local time) (`weekend_order_share`) | 0.3333 | 0.6667 | rising |
| Share of orders placed in the app (`app_order_share`) | 1 | 1 | stable |

| Evidence | Source | Strength | Observed | Fired |
| --- | --- | --- | --- | --- |
| HS10_PROFILE_LIFE_STAGE_CHANGE | profile | core | life_stage(window)= | no |
| HS10_PROFILE_HOUSEHOLD_UPDATED | profile | core | household_size(window)= | no |
| HS10_CARE_SUITABILITY_QUESTIONS | care | core | window(care_suitability_questions)=0 | no |
| HS10_ORD_CATEGORY_KEPT | orders | core | baseline(favourite_category_orders)=6.0; window(favourite_category_orders)=6.0 | **yes** |
| HS10_ORD_HOUR_SHIFT | orders | core | window(orders_total)=6.0; change(late_order_share)=-0.1667 | no |
| HS10_ORD_WEEKDAY_SHIFT | orders | core | window(orders_total)=6.0; change(weekend_order_share)=0.3334 | **yes** |
| HS10_ORD_CHANNEL_SHIFT | orders | core | window(orders_total)=6.0; change(app_order_share)=0.0 | no |
| HS10_ORD_BASKET_SHIFT | orders | supporting | window(basket_mix_shift)=0.0 | no |
| HS10_WEB_CONTENT_SHIFT | web | supporting | window(content_mix_shift)=None | unknown |
| HS10_WEB_CAMPAIGN_RESPONSE_SHIFT | web | supporting | direction(brand_campaign_sessions)=no_activity | unknown |
| HS10_CARE_FIT_QUESTIONS | care | supporting | window(care_product_questions)=0 | no |
| HS10_COUNTER_CATEGORY_EXIT | orders | counter | direction(orders_total)=stable | no |
| HS10_COUNTER_PROMO_LED | orders | counter | window(promotion_order_share)=0.0 | no |

- **What looks like the signal:** The familiar category stays: orders in the baseline favourite category at least half of the baseline; Engagement moves across the week: the share of weekend orders moves by 0.3 or more.
- **Result:** HS10 status **none**; need state none (-, confidence none); not in the use case's audience.
- **Across the profile's 20 customers:** none 20.


## Controls with no use case

These profiles look like several signals at once but should reach none of them: they test that the rules do not over-read the data.

### P16 Settled Loyalist

Same products at the same rhythm in baseline and window; only the US calendar moves their basket (holiday items). Population baseline for the seasonal adjustment of the signal rules (step 4).

- **Customer:** `cus_59c040a1fbf457ef8f17f9fa7749d48d` (source 00380000P16U001, user 1; known, top category chocolate)
- **Evidence that fired:** HS01_MARKET_BALANCE_RISING, HS01_ORD_CATEGORY_KEPT, HS01_ORD_CONTINUED_TREATS, HS01_ORD_PACK_MIX, HS01_SOCIAL_BALANCE_TALK, HS02_MARKET_ON_THE_GO, HS02_ORD_CATEGORY_KEPT, HS02_ORD_SMALL_FORMAT_TRIAL, HS02_SOCIAL_RITUAL_TALK, HS03_MARKET_ROUTINE_START, HS04_MARKET_VALUES_SEARCH, HS04_SOCIAL_VALUES_TALK, HS05_MARKET_TREAT_OCCASION_HOLDS, HS05_SOCIAL_TREAT_TALK_HOLDS, HS06_MARKET_NICHE_RISING, HS06_ORD_TREATS_KEPT, HS07_MARKET_TRADITION, HS07_ORD_CONVENIENCE_SHIFT, HS07_ORD_RITUAL_KEPT, HS08_WEB_BRAND_HELD, HS09_WEB_PRODUCT_VIEWS_HELD, HS10_ORD_BASKET_SHIFT, HS10_ORD_CHANNEL_SHIFT, HS10_ORD_HOUR_SHIFT; counter: HS09_COUNTER_TREATS_CONTINUE
- **Result:** LOYA active, HS01 partial, HS09 counter; need state HS01 (confidence low); in no audience.

### P17 Promo-Driven Family Shopper

Buys family and sharing packs when FAMILY20 runs (holiday promotions), little in between, in both periods. Population baseline for the seasonal adjustment; the contrast case for promotion-explained change (HS02 later).

- **Customer:** `cus_a5558161e6a35f69a71feb9bf9ff5ceb` (source 00380000P17U001, user 1; known, top category cookies)
- **Evidence that fired:** HS01_MARKET_BALANCE_RISING, HS01_ORD_CATEGORY_KEPT, HS01_ORD_CONTINUED_TREATS, HS01_SOCIAL_BALANCE_TALK, HS01_WEB_UNSETTLED_RETURNS, HS02_MARKET_ON_THE_GO, HS02_ORD_CATEGORY_KEPT, HS02_ORD_RITUAL_BRAND_KEPT, HS02_SOCIAL_RITUAL_TALK, HS04_MARKET_VALUES_SEARCH, HS04_ORD_ROUTINE_KEPT, HS04_SOCIAL_VALUES_TALK, HS05_MARKET_TREAT_OCCASION_HOLDS, HS05_SOCIAL_TREAT_TALK_HOLDS, HS06_MARKET_NICHE_RISING, HS06_ORD_TREATS_KEPT, HS07_MARKET_TRADITION, HS07_ORD_PRICE_SHIFT, HS07_ORD_RITUAL_KEPT, HS08_WEB_BRAND_HELD, HS09_WEB_PRODUCT_VIEWS_HELD, HS10_ORD_BASKET_SHIFT, HS10_ORD_HOUR_SHIFT, HS10_ORD_WEEKDAY_SHIFT; counter: HS01_COUNTER_PROMO, HS07_COUNTER_PROMO_LED, HS09_COUNTER_TREATS_CONTINUE, HS10_COUNTER_PROMO_LED
- **Result:** LOYA active, HS01 counter, HS07 counter, HS09 counter, HS10 counter; need state none (confidence none); in no audience.

### P18 Anonymous Explorer

Browsers that read HS01-like content mixes (indulgence, balance, portions) and never log in. They resolve to anonymous customers anchored on their GA client id: web evidence can accumulate, but with no orders they never reach "supported", and as anonymous customers they are never activatable. (Browsers that later log in are P11.)

- **Customer:** `cus_c5a06c67c6fb56e0bf2980a2f9290f78` (source 786305578.1744229583, user 1; anonymous, top category -)
- **Evidence that fired:** HS01_WEB_THEME_MIX, HS01_WEB_UNSETTLED_RETURNS, HS09_WEB_LIFESTYLE_FALLS
- **Result:** no use case above none; need state none (confidence none); in no audience.

### P19 Stocked-Out Family Shopper

Buys the family cookie pack every order in both periods. In the window the pack is out of stock for six weeks (config stockouts, 2026-08-10..2026-09-20): the warehouse ships two sharing packs instead, or refunds the line. Shipped products show the family pack falling; what the customer ordered does not change. No Hidden Signal may fire.

- **Customer:** `cus_50ba019d3a7f595c9c66994cd6cdeb0e` (source 00380000P19U001, user 1; known, top category cookies)
- **Evidence that fired:** HS01_MARKET_BALANCE_RISING, HS01_ORD_CATEGORY_KEPT, HS01_ORD_CONTINUED_TREATS, HS01_SOCIAL_BALANCE_TALK, HS02_MARKET_ON_THE_GO, HS02_ORD_CATEGORY_KEPT, HS02_ORD_SMALL_FORMAT_TRIAL, HS02_SOCIAL_RITUAL_TALK, HS04_MARKET_VALUES_SEARCH, HS04_ORD_ROUTINE_KEPT, HS04_SOCIAL_VALUES_TALK, HS05_MARKET_TREAT_OCCASION_HOLDS, HS05_PROFILE_FAVOURITE_DECLARED, HS05_SOCIAL_TREAT_TALK_HOLDS, HS06_MARKET_NICHE_RISING, HS06_ORD_TREATS_KEPT, HS07_MARKET_TRADITION, HS07_ORD_CONVENIENCE_SHIFT, HS07_ORD_RITUAL_KEPT, HS10_ORD_CATEGORY_KEPT, HS10_ORD_WEEKDAY_SHIFT; counter: HS09_COUNTER_TREATS_CONTINUE
- **Result:** LOYA active, HS09 counter; need state none (confidence none); in no audience.

### P20 Service-Hit Shopper

Looks like P15 on orders and web: a chocolate favourite bought less while the content continues. But the window brings repeated delivery failures, each reported to care and refunded. Buying less is explained by the service, not by reconsidering the favourite: the counter evidence must stop HS05.

- **Customer:** `cus_edb2a6999dd15fdfb81c11beb4acdf93` (source 00380000P20U001, user 1; known, top category chocolate)
- **Evidence that fired:** HS01_MARKET_BALANCE_RISING, HS01_ORD_CONTINUED_TREATS, HS01_SOCIAL_BALANCE_TALK, HS01_WEB_THEME_MIX, HS01_WEB_UNSETTLED_RETURNS, HS02_MARKET_ON_THE_GO, HS02_ORD_SMALL_FORMAT_TRIAL, HS02_SOCIAL_RITUAL_TALK, HS04_MARKET_VALUES_SEARCH, HS04_ORD_CLAIM_SHIFT, HS04_SOCIAL_VALUES_TALK, HS05_MARKET_TREAT_OCCASION_HOLDS, HS05_ORD_FAVOURITE_DECLINING, HS05_PROFILE_FAVOURITE_DECLARED, HS05_SOCIAL_TREAT_TALK_HOLDS, HS05_WEB_ATTACHMENT_KEPT, HS05_WEB_FAVOURITE_UNBOUGHT_VIEWS, HS06_MARKET_NICHE_RISING, HS06_ORD_TREATS_KEPT, HS07_MARKET_TRADITION, HS07_WEB_TRADITION_CONTENT, HS08_WEB_LIFESTYLE_HELD, HS09_WEB_PRODUCT_VIEWS_HELD, HS10_ORD_CATEGORY_KEPT, HS10_ORD_WEEKDAY_SHIFT; counter: HS02_COUNTER_CATEGORY_EXIT, HS05_COUNTER_SERVICE_FAILURE, HS08_COUNTER_SERVICE_FAILURE
- **Result:** LOYA active, HS02 counter, HS05 counter, HS08 counter; need state none (confidence none); in no audience.

### P81 Steady Regular

A Roast Almond 2-pack twice a month in the app, every month, no holiday extras, no reading: buying at the same rhythm in baseline and window. Like P16, a population baseline for the seasonal adjustment: a population of story customers alone is mostly changing, so the median change drifts with every profile added (HS05's favourite-category orders tipped from 0 to -1 when P79 / P80 were added, and again with P82 / P83: 20 steady buyers since).

- **Customer:** `cus_051683365e6054f7881864b83bdcd6cc` (source 00380000P81U001, user 1; known, top category chocolate)
- **Evidence that fired:** HS01_MARKET_BALANCE_RISING, HS01_SOCIAL_BALANCE_TALK, HS02_MARKET_ON_THE_GO, HS02_SOCIAL_RITUAL_TALK, HS04_MARKET_VALUES_SEARCH, HS04_ORD_ROUTINE_KEPT, HS04_SOCIAL_VALUES_TALK, HS05_MARKET_TREAT_OCCASION_HOLDS, HS05_SOCIAL_TREAT_TALK_HOLDS, HS06_MARKET_NICHE_RISING, HS07_MARKET_TRADITION, HS07_ORD_RITUAL_KEPT, HS10_ORD_CATEGORY_KEPT, HS10_ORD_WEEKDAY_SHIFT
- **Result:** LOYA active; need state none (confidence none); in no audience.
