"""Shared reference data for the generator: SKUs and product pools, the web site map, places, search terms.

Topic -> signal theme is read from the same files the pipeline uses (client value map + content topic catalogue), so
the generator's own checks count themes exactly as curated signals will.
"""
import csv
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
rd = lambda p: list(csv.DictReader((REPO / p).open(encoding="utf-8")))

SKUS = {s["sku"]: s for s in rd("data/seed/cpg_demo_skus.csv")}
PRODUCTS = {p["sub_brand"]: p for p in rd("data/seed/cpg_demo_products.csv")}
POOLS = {
    "indulgent_large": [s for s in SKUS.values() if s["indulgence_tier"] == "indulgent" and s["pack_size"] in ("sharing", "family")],
    "indulgent_small": [s for s in SKUS.values() if s["indulgence_tier"] == "indulgent" and s["pack_size"] in ("mini", "single")],
    "better_for_you": [s for s in SKUS.values() if s["indulgence_tier"] == "better_for_you"],
    "sourced": [s for s in SKUS.values() if s["sourcing_claims"]],
    "beauty": [s for s in SKUS.values() if s["category"] == "Beauty"],
    "family": [s for s in SKUS.values() if s["pack_size"] == "family"],
    "food": [s for s in SKUS.values() if s["category"] != "Beauty"],
}

# raw page topic -> canonical topic (client value map) -> signal theme (content topic catalogue)
_vmap = json.loads((REPO / "data_model/mappings/cpg_demo/value_maps.json").read_text(encoding="utf-8"))["maps"]["web_content_topic"]
_theme = {r["content_topic"]: r["signal_theme"] for r in rd("data_model/domain_model/engagement/content_topic_catalog.csv")}
TOPIC_THEME = {raw: (_theme.get(canon) or None) for raw, canon in _vmap.items() if not raw.startswith("_")}

# path: (title, content_group, raw content_topic, occasion, page category)
CONTENT = {
    "/inspiration/treat-yourself-moments": ("Treat yourself moments", "inspiration", "indulgence_treats", "after_dinner", "Chocolate"),
    "/occasions/movie-night-snacks": ("Movie night snacks", "occasions", "occasion_ideas", "tv_evening", "Cookies"),
    "/occasions/family-movie-night-ideas": ("Family movie night ideas", "occasions", "occasion_ideas", "tv_evening", "Brand"),
    "/occasions/quick-shared-treats": ("Quick shared treats for busy weeks", "occasions", "occasion_ideas", "sharing", "Cookies"),
    "/occasions/coffee-break-treats": ("Coffee break treats", "occasions", "indulgence_treats", "coffee_break", "Cookies"),
    "/occasions/breakfast-on-the-go": ("Breakfast on the go for busy mornings", "occasions", "occasion_ideas", "coffee_break", "Cookies"),
    "/occasions/small-get-together-ideas": ("Ideas for smaller get-togethers", "occasions", "occasion_ideas", "sharing", "Cookies"),
    "/inspiration/mindful-indulgence": ("Mindful indulgence", "inspiration", "mindful_balance", None, "Brand"),
    "/inspiration/balance-not-restriction": ("Balance, not restriction", "inspiration", "mindful_balance", None, "Brand"),
    "/nutrition/chocolate-portion-guide": ("Chocolate portion guide", "nutrition", "portion_guidance", None, "Chocolate"),
    "/nutrition/what-is-in-a-serving": ("What is in a serving", "nutrition", "portion_guidance", None, "Brand"),
    "/nutrition/cookies-nutrition": ("Cookies nutrition", "nutrition", "nutrition_facts", None, "Cookies"),
    "/nutrition/low-sugar-choices": ("Low sugar choices", "nutrition", "sugar_reduction", None, "Cookies"),
    "/nutrition/cutting-back-on-sugar": ("Cutting back on sugar", "nutrition", "sugar_reduction", None, "Brand"),
    "/occasions/sharing-boxes": ("Sharing boxes", "occasions", "gifting_ideas", "sharing", "Chocolate"),
    "/occasions/gift-ideas": ("Gift ideas", "occasions", "gifting_ideas", "gifting", "Chocolate"),
    "/recipes/easy-cookie-recipes": ("Easy cookie recipes", "recipes", "recipes", "sharing", "Cookies"),
    "/recipes/baking-basics-for-beginners": ("Baking basics for beginners", "recipes", "recipes", "sharing", "Cookies"),
    "/sustainability/cocoa-sourcing": ("Cocoa sourcing", "sustainability", "ingredient_sourcing", None, "Chocolate"),
    "/sustainability/our-packaging": ("Our packaging", "sustainability", "sustainability", None, "Brand"),
    "/inspiration/skincare-routine-basics": ("Skincare routine basics", "inspiration", "skincare_routine", None, "Beauty"),
    "/inspiration/daily-sun-care": ("Daily sun care", "inspiration", "sun_care", None, "Beauty"),
    "/inspiration/start-a-simple-skincare-routine": ("Start a simple skincare routine", "inspiration", "skincare_routine", None, "Beauty"),
    "/inspiration/how-to-layer-a-serum": ("How to layer a serum", "inspiration", "skincare_routine", None, "Beauty"),
    "/inspiration/advanced-age-care-routine": ("Advanced age-care routine", "inspiration", "skincare_routine", None, "Beauty"),
    "/inspiration/how-to-reapply-sunscreen": ("How to reapply sunscreen", "inspiration", "sun_care", None, "Beauty"),
}
# editorial depth tag (pageProperties{content_level}) on routine content
CONTENT_LEVEL = {"/inspiration/skincare-routine-basics": "beginner", "/inspiration/start-a-simple-skincare-routine": "beginner",
                 "/inspiration/daily-sun-care": "beginner", "/inspiration/how-to-layer-a-serum": "how_to",
                 "/inspiration/how-to-reapply-sunscreen": "how_to", "/inspiration/advanced-age-care-routine": "advanced",
                 "/recipes/baking-basics-for-beginners": "beginner"}
LEVEL_ONLY = {"/recipes/baking-basics-for-beginners"}   # drawn only when a phase asks for its level (other phases draw as before)
PAGE_TYPE = {"inspiration": "article", "occasions": "article", "nutrition": "nutrition", "recipes": "recipe", "sustainability": "article"}
PAGES_BY_TOPIC = {}
for path, (_, _, topic, _, _) in CONTENT.items():
    PAGES_BY_TOPIC.setdefault(topic, []).append(path)

# Question-like searches: every term starts with a question word or has 4+ words (the curated nl_search rule)
SEARCH = {
    "hs01_question": ["is a daily treat ok", "how many cookies is a portion", "can i still enjoy chocolate",
                      "what is a mindful treat", "how to enjoy treats and stay balanced", "should i stop eating chocolate"],
    "shop": ["cookies", "dark chocolate", "chocolate", "sharing box"],
    "values": ["where does your cocoa come from", "is your packaging recyclable", "sustainably sourced chocolate",
               "fair trade cocoa", "how is your chocolate made"],
    "tradeoff": ["is wholegrain still a treat", "which cookie is healthier", "is a wellness cookie as good as the original",
                 "how much sugar is in indulge cookies", "can a healthier cookie still taste good"],
    "routine": ["how to start a skincare routine", "what serum should i use first", "how often should i wear sunscreen",
                "is a simple skincare routine enough", "how to layer serum and sunscreen"],
    "niche": ["is a protein bar a good snack", "how much protein do i need in a snack", "is zero sugar oreo as good as the original",
              "are healthier snacks worth it", "what is a good high fibre snack"],
    "restriction": ["low sugar cookies", "sugar free chocolate", "no sugar snacks", "how to cut out sugar", "high protein snack"],
}

# Places used for addresses: city, state, postal code, latitude, longitude, time zone
PLACES = {
    "US": [("San Francisco", "CA", "94105", 37.7936, -122.3958, "America/Los_Angeles"),
           ("Seattle", "WA", "98101", 47.6101, -122.3344, "America/Los_Angeles"),
           ("Portland", "OR", "97205", 45.5202, -122.6838, "America/Los_Angeles"),
           ("Denver", "CO", "80202", 39.7525, -104.9995, "America/Denver"),
           ("Phoenix", "AZ", "85004", 33.4510, -112.0703, "America/Phoenix"),
           ("Austin", "TX", "78701", 30.2711, -97.7437, "America/Chicago"),
           ("Chicago", "IL", "60601", 41.8857, -87.6182, "America/Chicago"),
           ("Minneapolis", "MN", "55402", 44.9765, -93.2716, "America/Chicago"),
           ("Atlanta", "GA", "30303", 33.7550, -84.3900, "America/New_York"),
           ("Miami", "FL", "33131", 25.7663, -80.1917, "America/New_York"),
           ("Boston", "MA", "02116", 42.3493, -71.0754, "America/New_York"),
           ("New York", "NY", "10118", 40.7484, -73.9857, "America/New_York"),
           ("Philadelphia", "PA", "19103", 39.9523, -75.1716, "America/New_York"),
           ("Raleigh", "NC", "27601", 35.7804, -78.6391, "America/New_York")],
    "CA": [("Toronto", "ON", "M5V 2T6", 43.6426, -79.3871, "America/Toronto"),
           ("Vancouver", "BC", "V6B 1A1", 49.2827, -123.1207, "America/Vancouver"),
           ("Montreal", "QC", "H3B 4W8", 45.5019, -73.5674, "America/Toronto")],
}
AREA_CODES = {"CA": "415", "WA": "206", "OR": "503", "CO": "303", "AZ": "602", "TX": "512", "IL": "312", "MN": "612",
              "GA": "404", "FL": "305", "MA": "617", "NY": "212", "PA": "215", "NC": "919", "ON": "416", "BC": "604", "QC": "514"}
# the same city's overlay codes: numbering for profiles 50-99, so their numbers never meet those of profiles 1-49
OVERLAY_AREA_CODES = {"CA": "628", "WA": "564", "OR": "971", "CO": "720", "AZ": "480", "TX": "737", "IL": "872", "MN": "952",
                      "GA": "470", "FL": "786", "MA": "857", "NY": "646", "PA": "267", "NC": "984", "ON": "647", "BC": "778", "QC": "438"}
LEAD_SOURCES = {"health_and_wellness_seeker": ["Website Signup", "Sampling Event", "Social"],
                "indulgence_seeker": ["Website Signup", "Social", "Sampling Event"],
                "loyal_premium_buyer": ["Website Signup", "Retail Partner", "Referral"],
                "brand_advocate": ["Referral", "Website Signup"], "promotion_driven_family_shopper": ["Promotion", "Retail Partner"],
                "digital_first_new_customer": ["Website Signup", "Social"], "socially_influenced_prospect": ["Social"],
                "lapsed_customer": ["Promotion", "Website Signup"], "at_risk_customer": ["Website Signup", "Promotion", "Customer Care"]}
BIRTH_YEARS = {"digital_first_new_customer": (1996, 2004), "socially_influenced_prospect": (1997, 2005),
               "promotion_driven_family_shopper": (1982, 1992), "loyal_premium_buyer": (1962, 1980),
               "health_and_wellness_seeker": (1978, 1996), "indulgence_seeker": (1975, 1998), "lapsed_customer": (1970, 1995),
               "brand_advocate": (1972, 1994), "at_risk_customer": (1968, 1992)}
LIFE_STAGE_BIRTH_YEARS = {"student": (2001, 2007), "young_professional": (1991, 2001), "new_parent": (1988, 1998),
                          "established_family": (1972, 1988), "pre_retirement": (1958, 1968), "retired": (1945, 1958)}
