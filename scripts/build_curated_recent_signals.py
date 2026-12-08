"""Build the curated RECENT signal tables (decision OD23: last 3 vs usual), for every customer.

Two generic tables (no use-case names in them; use cases only read them):

  customer_recent_content  - content reading: what was in the last three occurrences
      one row per customer x occurrence_type x measure
      e.g. order / small_pack_unit_share   usual 0.31 | 1.0 > 1.0 > 1.0   holding higher

  customer_recent_timing   - timing reading: when a behaviour last happened
      one row per customer x occurrence_type x behaviour
      e.g. order / favourite_bought   usual 11.67 | 17 > 16 > 85   pace 3.37, open gap 2.66   overdue

An occurrence is one order, one web active day (all web events of one date) or one care case.
"Last 3" = the last three occurrences on or before as_of_date; "usual" = all earlier occurrences (at least 3).

Reads only curated domain tables (commerce, engagement) and the content topic catalogue.
Output validated against data_model/data_schema/curated/signals/customer_recent_*.schema.json; deterministic.
Design: docs/reference/signals/recent_signals_design.md

Usage: python scripts/build_curated_recent_signals.py      (run after scripts/build_curated_domain.py)
"""
import json
from pathlib import Path

import pandas as pd

from harmonize import write_valid_and_quarantine

ROOT = Path(__file__).resolve().parent.parent
CUR = ROOT / "data" / "curated"
SM = ROOT / "data_model" / "signal_model"
SCHEMA_DIR = ROOT / "data_model" / "data_schema" / "curated" / "signals"
AS_OF = json.loads((SM / "tables.json").read_text(encoding="utf-8"))["parameters"]["as_of_date"]


def read_curated_frame(path):
    """A curated table as a DataFrame, every value as text (empty cells are NaN)."""
    return pd.read_csv(CUR / path, dtype=str, keep_default_na=False, na_values=[""])


def read_content_topic_catalog():
    path = ROOT / "data_model" / "domain_model" / "engagement" / "content_topic_catalog.csv"
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


# ---------------------------------------------------------------- rules (fixed before tuning; see the design doc)
RECENT_COUNT = 3           # last_1, last_2, last_3
MIN_USUAL_COUNT = 3        # occurrences (content) or gaps (timing) needed before the last three
SHARE_THRESHOLD = 0.25     # a share must move this much (absolute) to differ
COUNT_RELATIVE = 0.5       # a count must move 50% of usual ...
COUNT_MINIMUM = 1.0        # ... and at least 1 to differ
SLOWER_PACE = 1.5          # mean of the last three gaps >= 1.5 x usual gap
FASTER_PACE = 0.67         # mean of the last three gaps <= 0.67 x usual gap
OVERDUE_RATIO = 2.0        # days since the last time >= 2 x usual gap
FAVOURITE_MIN_SHARE = 0.5  # a favourite counts only when it was at least half of usual food units

FOOD_CATEGORIES = ["cookies", "chocolate"]
TREAT_TIERS = ["indulgent", "classic"]
SMALL_PACKS = ["single", "mini"]
LARGE_PACKS = ["sharing", "family"]
CONTENT_PAGE_TYPES = ["article", "nutrition", "recipe"]
DEFAULT_TIME_ZONE = "America/New_York"   # when the customer has no web login with a time zone (as in the monthly signals)
LATE_FROM_HOUR, LATE_UNTIL_HOUR = 21, 6  # a late order: placed 21:00-05:59 in the customer's local time

as_of = pd.Timestamp(AS_OF)


# ---------------------------------------------------------------- orders: one row per order line, up to as_of_date
def load_order_lines():
    """Sale orders of known customers (not cancelled), one row per line, with the product's facts."""
    orders = read_curated_frame("commerce/sales_order.csv")
    lines = read_curated_frame("commerce/sales_order_line.csv")
    products = read_curated_frame("commerce/product.csv")

    is_known = orders["customer_id"].notna()
    is_sale = orders["order_type"] == "sale"
    is_not_cancelled = orders["order_status"] != "cancelled"
    orders = orders[is_known & is_sale & is_not_cancelled].copy()
    orders["occurred_on"] = pd.to_datetime(orders["ordered_at"].str[:10])
    orders = orders[orders["occurred_on"] <= as_of]
    orders = orders[["order_id", "customer_id", "ordered_at", "occurred_on", "promotion_code", "sales_channel"]]
    orders = add_local_time(orders)

    lines = lines[["order_id", "product_id", "quantity"]].copy()
    lines["quantity"] = lines["quantity"].astype(float)
    products = products[["product_id", "product_group_key", "category", "indulgence_tier", "pack_size"]]

    # inner joins: lines of returns, credits, cancelled or unknown orders drop out here
    order_lines = orders.merge(lines, on="order_id", how="inner")
    order_lines = order_lines.merge(products, on="product_id", how="inner")

    order_lines["food_units"] = order_lines["quantity"].where(order_lines["category"].isin(FOOD_CATEGORIES), 0.0)
    is_treat = order_lines["indulgence_tier"].isin(TREAT_TIERS)
    is_bfy = order_lines["indulgence_tier"] == "better_for_you"
    order_lines["treat_units"] = order_lines["food_units"].where(is_treat, 0.0)
    order_lines["better_for_you_units"] = order_lines["food_units"].where(is_bfy, 0.0)
    order_lines["small_pack_food_units"] = order_lines["food_units"].where(order_lines["pack_size"].isin(SMALL_PACKS), 0.0)
    order_lines["large_pack_food_units"] = order_lines["food_units"].where(order_lines["pack_size"].isin(LARGE_PACKS), 0.0)
    order_lines["small_pack_treat_units"] = order_lines["treat_units"].where(order_lines["pack_size"].isin(SMALL_PACKS), 0.0)
    return order_lines


def add_local_time(orders):
    """Add is_late and is_weekend, judged in the customer's own time zone.

    The time zone is the customer's first web login that has one (else DEFAULT_TIME_ZONE).
    Example: ordered_at 2026-09-05T02:30:00Z for a customer in America/Los_Angeles -> 19:30 on Friday -> not late, not weekend.
    """
    logins = read_curated_frame("customer/login.csv")
    logins = logins[logins["customer_id"].notna() & logins["time_zone"].notna()]
    zones = logins.drop_duplicates("customer_id")[["customer_id", "time_zone"]]

    orders = orders.merge(zones, on="customer_id", how="left")
    orders["time_zone"] = orders["time_zone"].fillna(DEFAULT_TIME_ZONE)
    utc = pd.to_datetime(orders["ordered_at"], utc=True)

    hour = pd.Series(0, index=orders.index)
    weekday = pd.Series(0, index=orders.index)
    for zone in sorted(orders["time_zone"].unique()):
        in_zone = orders["time_zone"] == zone
        local = utc[in_zone].dt.tz_convert(zone)
        hour[in_zone] = local.dt.hour
        weekday[in_zone] = local.dt.day_of_week

    orders["is_late"] = (hour >= LATE_FROM_HOUR) | (hour < LATE_UNTIL_HOUR)
    orders["is_weekend"] = weekday >= 5
    return orders.drop(columns=["time_zone"])


def load_product_claims():
    """product_id x claim (e.g. responsibly_sourced_cocoa, contains_almonds, snack_packs)."""
    claims = read_curated_frame("commerce/product_claim.csv")
    return claims[["product_id", "claim"]].drop_duplicates()


def rank_orders_from_last(order_lines):
    """One row per order with order_rank: 1 = the customer's latest order, 2 = the one before, ..."""
    orders = order_lines[["customer_id", "order_id", "ordered_at"]].drop_duplicates()
    orders = orders.sort_values(["customer_id", "ordered_at", "order_id"], ascending=[True, False, False])
    orders["order_rank"] = orders.groupby("customer_id").cumcount() + 1
    return orders[["order_id", "order_rank"]]


def favourite_per_customer(order_lines, order_ranks, column):
    """The customer's usual favourite in `column` (product_group_key or category).

    Taken over the orders before the last three, and only when it was at least half of those food units;
    otherwise the usual period's top item drifts down in recent orders by chance (regression to the mean).

    Example: usual food units Oreo 8, belVita 2 -> favourite Oreo (80%); Oreo 4, belVita 3, Cadbury 3 -> none (40%).
    """
    lines = order_lines.merge(order_ranks, on="order_id", how="inner")
    usual_lines = lines[(lines["order_rank"] > RECENT_COUNT) & (lines["food_units"] > 0)]

    units = usual_lines.groupby(["customer_id", column], as_index=False)["food_units"].sum()
    total = usual_lines.groupby("customer_id", as_index=False)["food_units"].sum()
    total = total.rename(columns={"food_units": "usual_food_units"})
    units = units.merge(total, on="customer_id", how="inner")
    units["usual_share"] = units["food_units"] / units["usual_food_units"]

    units = units.sort_values(["customer_id", "food_units", column], ascending=[True, False, True])
    favourite = units.groupby("customer_id", as_index=False).first()
    favourite = favourite[favourite["usual_share"] >= FAVOURITE_MIN_SHARE]
    return favourite[["customer_id", column]].rename(columns={column: "favourite_" + column})


def add_favourites(order_lines):
    """Add favourite_product_group_key and favourite_category (empty when the customer has no clear favourite)."""
    order_ranks = rank_orders_from_last(order_lines)
    favourite_group = favourite_per_customer(order_lines, order_ranks, "product_group_key")
    favourite_category = favourite_per_customer(order_lines, order_ranks, "category")
    order_lines = order_lines.merge(favourite_group, on="customer_id", how="left")
    order_lines = order_lines.merge(favourite_category, on="customer_id", how="left")

    is_favourite_group = order_lines["product_group_key"] == order_lines["favourite_product_group_key"]
    is_favourite_category = order_lines["category"] == order_lines["favourite_category"]
    order_lines["favourite_group_units"] = order_lines["food_units"].where(is_favourite_group, 0.0)
    order_lines["favourite_category_units"] = order_lines["food_units"].where(is_favourite_category, 0.0)
    return order_lines, favourite_group


# ---------------------------------------------------------------- orders: content measures, one row per order
ORDER_MEASURES = {   # measure -> kind (share: a 0-1 share or yes/no; count: a count or amount)
    "units": "count", "food_units": "count", "treat_units": "count", "better_for_you_units": "count",
    "product_groups": "count", "treat_unit_share": "share", "better_for_you_unit_share": "share",
    "small_pack_unit_share": "share", "large_pack_unit_share": "share", "small_pack_treat_share": "share",
    "treat_and_better_for_you": "share", "uses_promotion": "share",
    "favourite_group_unit_share": "share", "favourite_category_unit_share": "share",
    "late_order": "share", "weekend_order": "share",
}


def order_measure_kinds(claims, channels):
    """ORDER_MEASURES plus one share per sales channel and per product claim (all shares)."""
    kinds = dict(ORDER_MEASURES)
    for channel in channels:
        kinds["channel:" + channel] = "share"
    for claim in claims:
        kinds["claim_unit_share:" + claim] = "share"
    return kinds


def claim_unit_shares(order_lines, claims):
    """One row per order, one column per claim: the share of the order's units carrying that claim.

    Example: an order of 2 Roast Almond bars (responsibly_sourced_cocoa, contains_almonds) and 2 Oreo
    -> claim_unit_share:responsibly_sourced_cocoa 0.5, claim_unit_share:contains_almonds 0.5, every other claim 0.
    """
    product_claims = load_product_claims()
    # inner join: only lines whose product carries a claim; a product with two claims gives two rows
    claimed = order_lines[["order_id", "product_id", "quantity"]].merge(product_claims, on="product_id", how="inner")
    claim_units = claimed.pivot_table(index="order_id", columns="claim", values="quantity", aggfunc="sum", fill_value=0.0)
    claim_units = claim_units.reindex(columns=claims, fill_value=0.0)

    units = order_lines.groupby("order_id")["quantity"].sum()
    shares = pd.DataFrame(index=units.index)
    for claim in claims:
        claim_total = claim_units[claim].reindex(units.index, fill_value=0.0)
        shares["claim_unit_share:" + claim] = (claim_total / units).where(units > 0)
    return shares.reset_index()


def build_order_measures(order_lines, claims, channels):
    """One row per order with every order measure. A share is empty when it does not apply (no food in the order)."""
    orders = order_lines.groupby(["customer_id", "order_id", "occurred_on"], as_index=False).agg(
        units=("quantity", "sum"),
        food_units=("food_units", "sum"),
        treat_units=("treat_units", "sum"),
        better_for_you_units=("better_for_you_units", "sum"),
        small_pack_food_units=("small_pack_food_units", "sum"),
        large_pack_food_units=("large_pack_food_units", "sum"),
        small_pack_treat_units=("small_pack_treat_units", "sum"),
        favourite_group_units=("favourite_group_units", "sum"),
        favourite_category_units=("favourite_category_units", "sum"),
        product_groups=("product_group_key", "nunique"),
        promotion_code=("promotion_code", "first"),
        favourite_group=("favourite_product_group_key", "first"),
        sales_channel=("sales_channel", "first"),
        is_late=("is_late", "first"),
        is_weekend=("is_weekend", "first"),
    )

    food = orders["food_units"].where(orders["food_units"] > 0)
    treat = orders["treat_units"].where(orders["treat_units"] > 0)
    has_food = food.notna()
    has_favourite = orders["favourite_group"].notna()

    orders["treat_unit_share"] = orders["treat_units"] / food
    orders["better_for_you_unit_share"] = orders["better_for_you_units"] / food
    orders["small_pack_unit_share"] = orders["small_pack_food_units"] / food
    orders["large_pack_unit_share"] = orders["large_pack_food_units"] / food
    orders["small_pack_treat_share"] = orders["small_pack_treat_units"] / treat
    both = (orders["treat_units"] > 0) & (orders["better_for_you_units"] > 0)
    orders["treat_and_better_for_you"] = both.astype(float).where(has_food)
    orders["uses_promotion"] = orders["promotion_code"].notna().astype(float)
    orders["favourite_group_unit_share"] = (orders["favourite_group_units"] / food).where(has_favourite)
    orders["favourite_category_unit_share"] = (orders["favourite_category_units"] / food).where(has_favourite)
    orders["product_groups"] = orders["product_groups"].astype(float)
    orders["late_order"] = orders["is_late"].astype(float)
    orders["weekend_order"] = orders["is_weekend"].astype(float)
    for channel in channels:
        orders["channel:" + channel] = (orders["sales_channel"] == channel).astype(float)
    orders = orders.merge(claim_unit_shares(order_lines, claims), on="order_id", how="left")

    orders["occurrence_type"] = "order"
    orders["occurrence_id"] = orders["order_id"]
    measures = list(order_measure_kinds(claims, channels))
    return orders[["customer_id", "occurrence_type", "occurrence_id", "occurred_on"] + measures]


# ---------------------------------------------------------------- web: one row per event, up to as_of_date
def load_web_events(favourite_group):
    """Web events of known customers with the content theme, the visit's traffic medium and campaign,
    and whether the product viewed is the favourite."""
    events = read_curated_frame("engagement/digital_event.csv")
    products = read_curated_frame("commerce/product.csv")[["sku", "product_group_key"]]
    catalogue = read_content_topic_catalog()[["content_topic", "signal_theme"]]
    sessions = read_curated_frame("engagement/digital_session.csv")[["session_id", "traffic_medium", "campaign"]]

    events = events[events["customer_id"].notna()].copy()
    events["occurred_on"] = pd.to_datetime(events["event_at"].str[:10])
    events = events[events["occurred_on"] <= as_of]

    # left joins: an event without a product or a topic keeps its row with empty product group / theme
    events = events.merge(products, left_on="product_sku", right_on="sku", how="left")
    events = events.merge(catalogue, on="content_topic", how="left")
    events = events.merge(favourite_group, on="customer_id", how="left")
    events = events.merge(sessions, on="session_id", how="left")

    events["is_content_view"] = (events["event_type"] == "page_view") & events["page_type"].isin(CONTENT_PAGE_TYPES)
    events["is_product_view"] = events["event_type"] == "view_item"
    events["is_cart_add"] = events["event_type"] == "add_to_cart"
    events["is_purchase"] = events["event_type"] == "purchase"
    events["is_search"] = events["event_type"] == "search"
    events["is_favourite_view"] = events["is_product_view"] & (
        events["product_group_key"] == events["favourite_product_group_key"])
    return events


def web_vocabulary(events):
    """The values web measures are split by, in a fixed order: content topics and themes (from the catalogue),
    traffic mediums and content levels (from the data)."""
    catalogue = read_content_topic_catalog()
    return {"topics": sorted(catalogue["content_topic"].dropna().unique()),
            "themes": sorted(catalogue["signal_theme"].dropna().unique()),
            "mediums": sorted(events["traffic_medium"].dropna().unique()),
            "levels": sorted(events["content_level"].dropna().unique())}


# ---------------------------------------------------------------- web: content measures, one row per active day
def web_measure_kinds(vocabulary):
    kinds = {"sessions": "count", "content_views": "count", "product_views": "count",
             "favourite_product_views": "count", "cart_adds": "count", "abandoned_cart": "share", "searches": "count",
             "campaign_sessions": "count"}
    for topic in vocabulary["topics"]:
        kinds["topic_views_" + topic] = "count"
    for theme in vocabulary["themes"]:
        kinds["theme_views_" + theme] = "count"
    for medium in vocabulary["mediums"]:
        kinds["medium_sessions:" + medium] = "count"
    for level in vocabulary["levels"]:
        kinds["level_views:" + level] = "count"
    return kinds


def build_web_day_measures(events, vocabulary):
    """One row per customer x active web day with the web measures."""
    events = events.copy()
    for topic in vocabulary["topics"]:
        events["topic_views_" + topic] = events["is_content_view"] & (events["content_topic"] == topic)
    for theme in vocabulary["themes"]:
        events["theme_views_" + theme] = events["is_content_view"] & (events["signal_theme"] == theme)
    for level in vocabulary["levels"]:
        events["level_views:" + level] = events["is_content_view"] & (events["content_level"] == level)
    # the visit's id only where the visit came from a campaign / a medium; nunique then counts those visits
    events["campaign_session"] = events["session_id"].where(events["campaign"].notna())
    for medium in vocabulary["mediums"]:
        events["medium_session:" + medium] = events["session_id"].where(events["traffic_medium"] == medium)

    aggregations = {
        "sessions": ("session_id", "nunique"),
        "content_views": ("is_content_view", "sum"),
        "product_views": ("is_product_view", "sum"),
        "favourite_product_views": ("is_favourite_view", "sum"),
        "cart_adds": ("is_cart_add", "sum"),
        "purchases": ("is_purchase", "sum"),
        "searches": ("is_search", "sum"),
        "favourite_group": ("favourite_product_group_key", "first"),
    }
    aggregations["campaign_sessions"] = ("campaign_session", "nunique")
    for topic in vocabulary["topics"]:
        aggregations["topic_views_" + topic] = ("topic_views_" + topic, "sum")
    for theme in vocabulary["themes"]:
        aggregations["theme_views_" + theme] = ("theme_views_" + theme, "sum")
    for medium in vocabulary["mediums"]:
        aggregations["medium_sessions:" + medium] = ("medium_session:" + medium, "nunique")
    for level in vocabulary["levels"]:
        aggregations["level_views:" + level] = ("level_views:" + level, "sum")
    days = events.groupby(["customer_id", "occurred_on"], as_index=False).agg(**aggregations)

    # a cart that day without a purchase that day
    days["abandoned_cart"] = ((days["cart_adds"] > 0) & (days["purchases"] == 0)).astype(float)
    # favourite views only apply to customers with a clear favourite
    days["favourite_product_views"] = days["favourite_product_views"].where(days["favourite_group"].notna())

    measures = list(web_measure_kinds(vocabulary))
    for measure in measures:
        days[measure] = days[measure].astype(float)
    days["occurrence_type"] = "web_day"
    days["occurrence_id"] = days["customer_id"] + "|" + days["occurred_on"].dt.strftime("%Y-%m-%d")
    return days[["customer_id", "occurrence_type", "occurrence_id", "occurred_on"] + measures]


# ---------------------------------------------------------------- content reading: last 3 vs usual
def to_long(occurrences):
    """Wide occurrence rows -> one row per customer x occurrence x measure; empty values (does not apply) dropped.

    occurrence_rank is counted per measure: the last three = the last three occurrences where the measure applies.
    """
    id_columns = ["customer_id", "occurrence_type", "occurrence_id", "occurred_on"]
    long = occurrences.melt(id_vars=id_columns, var_name="measure", value_name="value")
    long = long.dropna(subset=["value"])
    long = long.sort_values(["customer_id", "occurrence_type", "measure", "occurred_on", "occurrence_id"],
                            ascending=[True, True, True, False, False])
    long["occurrence_rank"] = long.groupby(["customer_id", "occurrence_type", "measure"]).cumcount() + 1
    return long


def differs(value, usual, kind):
    """+1 if value is clearly above usual, -1 if clearly below, 0 otherwise (or when either is missing)."""
    if pd.isna(value) or pd.isna(usual):
        return 0
    if kind == "share":
        threshold = SHARE_THRESHOLD
    else:
        threshold = max(COUNT_MINIMUM, COUNT_RELATIVE * usual)
    gap = value - usual
    if gap >= threshold:
        return 1
    if gap <= -threshold:
        return -1
    return 0


def content_status(usual_count, last_3, d1, d2, d3):
    """(status, direction) from how last_1, last_2, last_3 differ from usual.

    Example: differs 3/2/1 = +1, +1, +1 -> holding higher; 0, +1, +1 -> emerging higher; +1, +1, 0 -> fading higher.
    """
    if usual_count < MIN_USUAL_COUNT or pd.isna(last_3):
        return "too_little_history", None
    for sign, word in [(1, "higher"), (-1, "lower")]:
        hits = [d1 == sign, d2 == sign, d3 == sign]
        if all(hits):
            return "holding", word
        if d1 == sign and sum(hits) == 2:
            return "emerging", word
        if d1 == 0 and d2 == sign and d3 == sign:
            return "fading", word
        if d1 == sign and sum(hits) == 1:
            return "new", word
    return "none", None


def show(value):
    """A number for a pattern: '-' when missing, whole numbers without '.0', else 2 decimals."""
    if pd.isna(value):
        return "-"
    value = round(float(value), 2)
    if value == int(value):
        return str(int(value))
    return str(value)


def build_recent_content(long, measure_kinds):
    """One row per customer x occurrence_type x measure: last_1..3 vs usual, status, pattern."""
    keys = ["customer_id", "occurrence_type", "measure"]

    recent = long[long["occurrence_rank"] <= RECENT_COUNT]
    table = recent.pivot_table(index=keys, columns="occurrence_rank", values="value", aggfunc="first")
    table = table.rename(columns={1: "last_1", 2: "last_2", 3: "last_3"}).reset_index()
    for column in ["last_1", "last_2", "last_3"]:
        if column not in table.columns:
            table[column] = float("nan")

    last_dates = recent[recent["occurrence_rank"] == 1][keys + ["occurred_on"]]
    last_dates = last_dates.rename(columns={"occurred_on": "last_1_on"})
    table = table.merge(last_dates, on=keys, how="left")

    earlier = long[long["occurrence_rank"] > RECENT_COUNT]
    usual = earlier.groupby(keys, as_index=False).agg(usual=("value", "mean"), usual_count=("value", "size"))
    table = table.merge(usual, on=keys, how="left")
    table["usual_count"] = table["usual_count"].fillna(0).astype(int)
    table["usual"] = table["usual"].round(4)

    table["measure_kind"] = table["measure"].map(measure_kinds)
    table["days_since_last_1"] = (as_of - table["last_1_on"]).dt.days

    rows = []
    for row in table.itertuples(index=False):
        d1 = differs(row.last_1, row.usual, row.measure_kind)
        d2 = differs(row.last_2, row.usual, row.measure_kind)
        d3 = differs(row.last_3, row.usual, row.measure_kind)
        status, direction = content_status(row.usual_count, row.last_3, d1, d2, d3)
        has_usual = pd.notna(row.usual)
        rows.append({
            "customer_id": row.customer_id,
            "occurrence_type": row.occurrence_type,
            "measure": row.measure,
            "measure_kind": row.measure_kind,
            "usual": row.usual,
            "usual_count": row.usual_count,
            "last_3": round(row.last_3, 4),
            "last_2": round(row.last_2, 4),
            "last_1": round(row.last_1, 4),
            "last_1_on": row.last_1_on,
            "days_since_last_1": row.days_since_last_1,
            "differs_3": d3 if has_usual and pd.notna(row.last_3) else None,
            "differs_2": d2 if has_usual and pd.notna(row.last_2) else None,
            "differs_1": d1 if has_usual else None,
            "status": status,
            "direction": direction,
            "pattern": f"usual {show(row.usual)} | {show(row.last_3)} > {show(row.last_2)} > {show(row.last_1)}",
            "as_of_date": AS_OF,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- timing reading: the dates each behaviour happened
def order_behaviour_dates(order_lines):
    """customer x behaviour x date for order behaviours (one row per date it happened)."""
    lines = order_lines.copy()
    lines["order"] = True
    lines["favourite_bought"] = lines["favourite_group_units"] > 0
    lines["tier_bought:treat"] = lines["treat_units"] > 0
    lines["tier_bought:better_for_you"] = lines["better_for_you_units"] > 0
    lines["pack_bought:small"] = lines["small_pack_food_units"] > 0
    lines["pack_bought:large"] = lines["large_pack_food_units"] > 0
    lines["promotion_used"] = lines["promotion_code"].notna()
    lines["late_order"] = lines["is_late"]
    lines["weekend_order"] = lines["is_weekend"]
    flags = ["order", "favourite_bought", "tier_bought:treat", "tier_bought:better_for_you",
             "pack_bought:small", "pack_bought:large", "promotion_used", "late_order", "weekend_order"]

    happened = lines.melt(id_vars=["customer_id", "occurred_on"], value_vars=flags, var_name="behaviour", value_name="did")
    happened = happened[happened["did"]][["customer_id", "behaviour", "occurred_on"]]

    by_category = lines[["customer_id", "occurred_on", "category"]].copy()
    by_category["behaviour"] = "category_bought:" + by_category["category"]
    by_category = by_category[["customer_id", "behaviour", "occurred_on"]]

    by_channel = lines[["customer_id", "occurred_on", "sales_channel"]].copy()
    by_channel["behaviour"] = "channel_used:" + by_channel["sales_channel"]
    by_channel = by_channel[["customer_id", "behaviour", "occurred_on"]]

    # inner join: only lines whose product carries a claim
    by_claim = lines[["customer_id", "occurred_on", "product_id"]].merge(load_product_claims(), on="product_id", how="inner")
    by_claim["behaviour"] = "claim_bought:" + by_claim["claim"]
    by_claim = by_claim[["customer_id", "behaviour", "occurred_on"]]

    dates = pd.concat([happened, by_category, by_channel, by_claim], ignore_index=True).drop_duplicates()
    dates["occurrence_type"] = "order"
    return dates


def web_behaviour_dates(events):
    """customer x behaviour x date for web behaviours (one row per date it happened)."""
    events = events.copy()
    events["visit"] = True
    events["content_viewed"] = events["is_content_view"]
    events["product_viewed"] = events["is_product_view"]
    events["favourite_viewed"] = events["is_favourite_view"]
    events["cart_added"] = events["is_cart_add"]
    events["searched"] = events["is_search"]
    events["purchased_online"] = events["is_purchase"]
    events["campaign_visit"] = events["campaign"].notna()
    flags = ["visit", "content_viewed", "product_viewed", "favourite_viewed", "cart_added", "searched", "purchased_online",
             "campaign_visit"]

    happened = events.melt(id_vars=["customer_id", "occurred_on"], value_vars=flags, var_name="behaviour", value_name="did")
    happened = happened[happened["did"]][["customer_id", "behaviour", "occurred_on"]]

    content = events[events["is_content_view"]]
    by_topic = content[content["content_topic"].notna()][["customer_id", "occurred_on", "content_topic"]].copy()
    by_topic["behaviour"] = "topic_viewed:" + by_topic["content_topic"]
    by_theme = content[content["signal_theme"].notna()][["customer_id", "occurred_on", "signal_theme"]].copy()
    by_theme["behaviour"] = "theme_viewed:" + by_theme["signal_theme"]
    by_level = content[content["content_level"].notna()][["customer_id", "occurred_on", "content_level"]].copy()
    by_level["behaviour"] = "level_viewed:" + by_level["content_level"]
    by_medium = events[events["traffic_medium"].notna()][["customer_id", "occurred_on", "traffic_medium"]].copy()
    by_medium["behaviour"] = "arrived_from:" + by_medium["traffic_medium"]

    # a day with a cart add and no purchase that day
    day = events.groupby(["customer_id", "occurred_on"], as_index=False).agg(
        cart_adds=("is_cart_add", "sum"), purchases=("is_purchase", "sum"))
    abandoned = day[(day["cart_adds"] > 0) & (day["purchases"] == 0)].copy()
    abandoned["behaviour"] = "cart_abandoned"

    keep = ["customer_id", "behaviour", "occurred_on"]
    dates = pd.concat([happened, by_topic[keep], by_theme[keep], by_level[keep], by_medium[keep], abandoned[keep]],
                      ignore_index=True).drop_duplicates()
    dates["occurrence_type"] = "web_day"
    return dates


def care_behaviour_dates():
    """customer x behaviour x date for care cases (one row per date it happened)."""
    cases = read_curated_frame("engagement/service_case.csv")
    cases = cases[cases["customer_id"].notna()].copy()
    cases["occurred_on"] = pd.to_datetime(cases["opened_at"].str[:10])
    cases = cases[cases["occurred_on"] <= as_of]

    any_case = cases[["customer_id", "occurred_on"]].copy()
    any_case["behaviour"] = "case"
    by_type = cases[cases["case_type"].notna()][["customer_id", "occurred_on", "case_type"]].copy()
    by_type["behaviour"] = "case_type:" + by_type["case_type"]
    by_reason = cases[cases["reason_category"].notna()][["customer_id", "occurred_on", "reason_category"]].copy()
    by_reason["behaviour"] = "reason:" + by_reason["reason_category"]

    keep = ["customer_id", "behaviour", "occurred_on"]
    dates = pd.concat([any_case[keep], by_type[keep], by_reason[keep]], ignore_index=True).drop_duplicates()
    dates["occurrence_type"] = "care_case"
    return dates


def profile_behaviour_dates():
    """customer x behaviour x date for profile changes: the valid_from date of each recorded attribute value.

    Two behaviours per row: profile_changed:<attribute> and profile_set:<attribute>=<value>,
    e.g. profile_changed:life_stage and profile_set:life_stage=new_parent on 2026-08-14.
    """
    attributes = read_curated_frame("customer/profile_attribute.csv")
    attributes = attributes[attributes["customer_id"].notna() & attributes["valid_from"].notna()].copy()
    attributes["occurred_on"] = pd.to_datetime(attributes["valid_from"].str[:10])
    attributes = attributes[attributes["occurred_on"] <= as_of]

    changed = attributes[["customer_id", "occurred_on"]].copy()
    changed["behaviour"] = "profile_changed:" + attributes["attribute_name"]
    value_set = attributes[["customer_id", "occurred_on"]].copy()
    value_set["behaviour"] = "profile_set:" + attributes["attribute_name"] + "=" + attributes["attribute_value"]

    keep = ["customer_id", "behaviour", "occurred_on"]
    dates = pd.concat([changed[keep], value_set[keep]], ignore_index=True).drop_duplicates()
    dates["occurrence_type"] = "profile_change"
    return dates


# ---------------------------------------------------------------- timing reading: gaps, pace, overdue
def timing_status(gap_3, usual_count, pace, open_gap):
    """overdue > slower > faster > steady; too_little_history without three recent and three usual gaps."""
    if pd.isna(gap_3) or usual_count < MIN_USUAL_COUNT:
        return "too_little_history"
    if open_gap >= OVERDUE_RATIO:
        return "overdue"
    if pace >= SLOWER_PACE:
        return "slower"
    if pace <= FASTER_PACE:
        return "faster"
    return "steady"


def build_recent_timing(dates):
    """One row per customer x occurrence_type x behaviour: last three dates, gaps, usual gap, pace, overdue.

    Example: favourite bought on 1 Jul, 13 Jul, 25 Jul, 6 Aug, 22 Aug, 7 Sep, 1 Dec ...
    gaps (days before each date) are taken newest first: gap_1 before the last time, gap_2 before the second-last,
    gap_3 before the third-last; usual_gap = the mean of the gaps before those.
    """
    keys = ["occurrence_type", "customer_id", "behaviour"]
    dates = dates.sort_values(keys + ["occurred_on"])
    dates["gap"] = dates.groupby(keys)["occurred_on"].diff().dt.days
    dates = dates.sort_values(keys + ["occurred_on"], ascending=[True, True, True, False])
    dates["rank"] = dates.groupby(keys).cumcount() + 1

    summary = dates.groupby(keys, as_index=False).agg(times_total=("occurred_on", "size"))
    for rank in [1, 2, 3]:
        at_rank = dates[dates["rank"] == rank][keys + ["occurred_on", "gap"]]
        at_rank = at_rank.rename(columns={"occurred_on": f"last_{rank}_on", "gap": f"gap_{rank}"})
        summary = summary.merge(at_rank, on=keys, how="left")

    earlier_gaps = dates[(dates["rank"] > RECENT_COUNT) & dates["gap"].notna()]
    usual = earlier_gaps.groupby(keys, as_index=False).agg(usual_gap=("gap", "mean"), usual_count=("gap", "size"))
    summary = summary.merge(usual, on=keys, how="left")
    summary["usual_count"] = summary["usual_count"].fillna(0).astype(int)

    summary["days_since_last_1"] = (as_of - summary["last_1_on"]).dt.days
    recent_mean = summary[["gap_1", "gap_2", "gap_3"]].mean(axis=1)
    usual_gap = summary["usual_gap"].where(summary["usual_gap"] > 0)
    summary["pace_vs_usual"] = (recent_mean / usual_gap).where(summary["gap_3"].notna()).round(2)
    summary["open_gap_vs_usual"] = (summary["days_since_last_1"] / usual_gap).round(2)
    summary["usual_gap"] = summary["usual_gap"].round(2)

    rows = []
    for row in summary.itertuples(index=False):
        rows.append({
            "customer_id": row.customer_id,
            "occurrence_type": row.occurrence_type,
            "behaviour": row.behaviour,
            "times_total": row.times_total,
            "last_1_on": row.last_1_on,
            "last_2_on": row.last_2_on,
            "last_3_on": row.last_3_on,
            "gap_1": row.gap_1,
            "gap_2": row.gap_2,
            "gap_3": row.gap_3,
            "usual_gap": row.usual_gap,
            "usual_count": row.usual_count,
            "pace_vs_usual": row.pace_vs_usual,
            "days_since_last_1": row.days_since_last_1,
            "open_gap_vs_usual": row.open_gap_vs_usual,
            "timing_status": timing_status(row.gap_3, row.usual_count, row.pace_vs_usual, row.open_gap_vs_usual),
            "pattern": f"usual {show(row.usual_gap)} | {show(row.gap_3)} > {show(row.gap_2)} > {show(row.gap_1)}",
            "as_of_date": AS_OF,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- plain rows for the validator
def plain_rows(table, schema):
    """DataFrame -> list of dicts with plain Python values the schema validator accepts.

    Empty -> None; dates -> 'YYYY-MM-DD'; integer columns -> int; number columns -> float; text stays text.
    """
    def json_type(column):
        kind = schema["properties"][column]["type"]
        return kind if isinstance(kind, str) else kind[0]

    rows = []
    for record in table.to_dict("records"):
        row = {}
        for column, value in record.items():
            if value is None or (not isinstance(value, str) and pd.isna(value)):
                row[column] = None
            elif hasattr(value, "strftime"):
                row[column] = value.strftime("%Y-%m-%d")
            elif json_type(column) == "integer":
                row[column] = int(value)
            elif json_type(column) == "number":
                row[column] = float(value)
            else:
                row[column] = value
        rows.append(row)
    return rows


# ---------------------------------------------------------------- build
order_lines = load_order_lines()
order_lines, favourite_group = add_favourites(order_lines)
claims = sorted(load_product_claims()["claim"].unique())
channels = sorted(order_lines["sales_channel"].dropna().unique())
events = load_web_events(favourite_group)
vocabulary = web_vocabulary(events)

order_measures = build_order_measures(order_lines, claims, channels)
web_day_measures = build_web_day_measures(events, vocabulary)
measure_kinds = {**order_measure_kinds(claims, channels), **web_measure_kinds(vocabulary)}
long = pd.concat([to_long(order_measures), to_long(web_day_measures)], ignore_index=True)
recent_content = build_recent_content(long, measure_kinds)

behaviour_dates = pd.concat([order_behaviour_dates(order_lines), web_behaviour_dates(events), care_behaviour_dates(),
                             profile_behaviour_dates()], ignore_index=True)
recent_timing = build_recent_timing(behaviour_dates)

# ---------------------------------------------------------------- write + validate
schemas = {t: json.loads((SCHEMA_DIR / f"{t}.schema.json").read_text(encoding="utf-8"))
           for t in ("customer_recent_content", "customer_recent_timing")}
produced = {"customer_recent_content": plain_rows(recent_content, schemas["customer_recent_content"]),
            "customer_recent_timing": plain_rows(recent_timing, schemas["customer_recent_timing"])}
summary = write_valid_and_quarantine(produced, schemas, lambda t: CUR / "signals" / f"{t}.csv", CUR / "signals" / "_quarantine_recent")
for t, s in summary.items():
    print(f"{t:32} rows={s['rows']:6} quarantined={s['quarantined']:3}")
