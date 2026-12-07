"""Prototype: "last 3 vs usual" signals for every customer.

Two generic tables (no use-case names in them), built for every customer:

1. occurrence_measure.csv - one row per customer x occurrence x measure.
   An occurrence is one order or one web active day. Each measure is a
   plain fact about that occurrence (units, treat share, small-pack share,
   balance content views, ...).

2. recent_vs_usual.csv - one row per customer x measure.
   last_1, last_2, last_3 = the measure at the last, second-last and
   third-last occurrence where the measure applies.
   usual = the mean over all earlier occurrences (needs at least 3).
   status says whether the last three differ from usual.

Then two use-case lenses (HS01, HS05) read only from recent_vs_usual.csv,
to test the idea against today's fit levels.

Example of one recent_vs_usual row:

    customer_id  measure                 usual  last_3  last_2  last_1  status   direction
    cus_123      small_pack_unit_share   0.10   0.00    0.60    1.00    emerging higher

Run: .venv/bin/python scripts/prototype_recent_vs_usual.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "curated"
OUT = ROOT / "data" / "prototype" / "recent_vs_usual"

RECENT_COUNT = 3          # last_1, last_2, last_3
MIN_USUAL_COUNT = 3       # occurrences needed before the last three
SHARE_THRESHOLD = 0.25    # a share must move this much (absolute) to differ
COUNT_RELATIVE = 0.5      # a count must move 50% of usual ...
COUNT_MINIMUM = 1.0       # ... and at least 1 to differ

TREAT_TIERS = ["indulgent", "classic"]
SMALL_PACKS = ["single", "mini"]
LARGE_PACKS = ["sharing", "family"]
FOOD_CATEGORIES = ["cookies", "chocolate"]
FAVOURITE_MIN_SHARE = 0.5  # favourite = at least half of usual food units


# ---------------------------------------------------------------------------
# Step 1: order occurrences
# ---------------------------------------------------------------------------

def load_order_lines():
    """Sale orders of known customers, one row per order line, with product facts."""
    orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv")
    lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv")
    products = pd.read_csv(CURATED / "commerce" / "product.csv")

    is_known = orders["customer_id"].notna()
    is_sale = orders["order_type"] == "sale"
    is_not_cancelled = orders["order_status"] != "cancelled"
    orders = orders[is_known & is_sale & is_not_cancelled]
    orders = orders[["order_id", "customer_id", "ordered_at", "promotion_code"]]

    lines = lines[["order_id", "product_id", "quantity"]]
    products = products[["product_id", "product_group_key", "category",
                         "indulgence_tier", "pack_size"]]

    # inner joins: lines of returns / cancelled / unknown orders drop out
    order_lines = orders.merge(lines, on="order_id", how="inner")
    order_lines = order_lines.merge(products, on="product_id", how="inner")
    return order_lines


def rank_from_last(table, time_column):
    """Add occurrence_rank: 1 = the customer's latest occurrence, 2 = the one before, ..."""
    table = table.sort_values(["customer_id", time_column], ascending=[True, False])
    table["occurrence_rank"] = table.groupby("customer_id").cumcount() + 1
    return table


def favourite_per_customer(order_lines, order_ranks, column):
    """The customer's usual favourite: most units in `column`, over orders before the last three."""
    lines = order_lines.merge(order_ranks[["order_id", "occurrence_rank"]], on="order_id")
    usual_lines = lines[lines["occurrence_rank"] > RECENT_COUNT]
    usual_lines = usual_lines[usual_lines["category"].isin(FOOD_CATEGORIES)]

    units = usual_lines.groupby(["customer_id", column], as_index=False)["quantity"].sum()
    total = usual_lines.groupby("customer_id", as_index=False)["quantity"].sum()
    total = total.rename(columns={"quantity": "usual_food_units"})
    units = units.merge(total, on="customer_id")
    units["usual_share"] = units["quantity"] / units["usual_food_units"]

    units = units.sort_values(["customer_id", "quantity"], ascending=[True, False])
    favourite = units.groupby("customer_id", as_index=False).first()

    # a favourite only counts when it was dominant; otherwise the top item of the usual
    # period drifts down in recent orders by chance (regression to the mean)
    favourite = favourite[favourite["usual_share"] >= FAVOURITE_MIN_SHARE]
    return favourite[["customer_id", column]].rename(columns={column: "favourite_" + column})


def build_order_measures(order_lines):
    """One row per order with generic measures."""
    lines = order_lines.copy()
    lines["is_food"] = lines["category"].isin(FOOD_CATEGORIES)
    lines["food_units"] = lines["quantity"].where(lines["is_food"], 0)
    lines["treat_units"] = lines["food_units"].where(lines["indulgence_tier"].isin(TREAT_TIERS), 0)
    lines["better_for_you_units"] = lines["food_units"].where(lines["indulgence_tier"] == "better_for_you", 0)
    lines["small_pack_food_units"] = lines["food_units"].where(lines["pack_size"].isin(SMALL_PACKS), 0)
    lines["large_pack_food_units"] = lines["food_units"].where(lines["pack_size"].isin(LARGE_PACKS), 0)
    lines["small_pack_treat_units"] = lines["treat_units"].where(lines["pack_size"].isin(SMALL_PACKS), 0)

    orders = lines.groupby(["customer_id", "order_id", "ordered_at"], as_index=False).agg(
        units=("quantity", "sum"),
        food_units=("food_units", "sum"),
        treat_units=("treat_units", "sum"),
        better_for_you_units=("better_for_you_units", "sum"),
        small_pack_food_units=("small_pack_food_units", "sum"),
        large_pack_food_units=("large_pack_food_units", "sum"),
        small_pack_treat_units=("small_pack_treat_units", "sum"),
        product_groups=("product_group_key", "nunique"),
        promotion_code=("promotion_code", "first"),
    )
    orders = rank_from_last(orders, "ordered_at")

    # favourite product group and category, from the orders before the last three
    fav_group = favourite_per_customer(lines, orders, "product_group_key")
    fav_category = favourite_per_customer(lines, orders, "category")
    lines = lines.merge(fav_group, on="customer_id", how="left")
    lines = lines.merge(fav_category, on="customer_id", how="left")
    lines["favourite_group_units"] = lines["food_units"].where(
        lines["product_group_key"] == lines["favourite_product_group_key"], 0)
    lines["favourite_category_units"] = lines["food_units"].where(
        lines["category"] == lines["favourite_category"], 0)
    favourite_units = lines.groupby("order_id", as_index=False).agg(
        favourite_group_units=("favourite_group_units", "sum"),
        favourite_category_units=("favourite_category_units", "sum"),
        has_favourite=("favourite_product_group_key", "first"),
    )
    orders = orders.merge(favourite_units, on="order_id", how="left")

    # shares over food units; empty when the order has no food (the measure does not apply)
    food = orders["food_units"].where(orders["food_units"] > 0)
    treat = orders["treat_units"].where(orders["treat_units"] > 0)
    orders["treat_unit_share"] = orders["treat_units"] / food
    orders["better_for_you_unit_share"] = orders["better_for_you_units"] / food
    orders["small_pack_unit_share"] = orders["small_pack_food_units"] / food
    orders["large_pack_unit_share"] = orders["large_pack_food_units"] / food
    orders["small_pack_treat_share"] = orders["small_pack_treat_units"] / treat
    orders["treat_and_better_for_you"] = (
        (orders["treat_units"] > 0) & (orders["better_for_you_units"] > 0)).astype(float).where(food.notna())
    orders["uses_promotion"] = orders["promotion_code"].notna().astype(float)

    # favourite measures only for customers who have a favourite
    has_favourite = orders["has_favourite"].notna()
    orders["favourite_group_unit_share"] = (orders["favourite_group_units"] / food).where(has_favourite)
    orders["favourite_category_unit_share"] = (orders["favourite_category_units"] / food).where(has_favourite)

    # days since the customer's previous order (empty for the first order)
    orders["ordered_date"] = pd.to_datetime(orders["ordered_at"].str[:10])
    orders = orders.sort_values(["customer_id", "ordered_date"])
    orders["days_since_previous"] = orders.groupby("customer_id")["ordered_date"].diff().dt.days

    # days since the previous order that had the favourite (only on orders that have it)
    favourite_orders = orders[orders["favourite_group_units"] > 0].copy()
    favourite_orders["days_since_previous_favourite"] = (
        favourite_orders.groupby("customer_id")["ordered_date"].diff().dt.days)
    orders = orders.merge(favourite_orders[["order_id", "days_since_previous_favourite"]],
                          on="order_id", how="left")

    measures = ["units", "food_units", "treat_units", "product_groups",
                "treat_unit_share", "better_for_you_unit_share", "small_pack_unit_share",
                "large_pack_unit_share", "small_pack_treat_share", "treat_and_better_for_you",
                "uses_promotion", "favourite_group_unit_share", "favourite_category_unit_share",
                "days_since_previous", "days_since_previous_favourite"]
    orders["occurrence_type"] = "order"
    orders["occurrence_id"] = orders["order_id"]
    orders["occurred_on"] = orders["ordered_date"]
    keep = ["customer_id", "occurrence_type", "occurrence_id", "occurred_on"] + measures
    return orders[keep], fav_group


# ---------------------------------------------------------------------------
# Step 2: web active-day occurrences
# ---------------------------------------------------------------------------

CONTENT_TOPICS = ["indulgence", "self_care", "gifting", "nutrition", "occasion_ideas",
                  "recipes", "balance", "sourcing", "sustainability", "portion", "restriction"]
CONTENT_THEMES = ["treat_occasion", "balance", "wellness", "restriction", "self_care", "values"]


def build_web_day_measures(favourite_group):
    """One row per customer x active web day with generic measures."""
    events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", low_memory=False)
    products = pd.read_csv(CURATED / "commerce" / "product.csv")[["sku", "product_group_key"]]

    events = events[events["customer_id"].notna()].copy()
    events["occurred_on"] = pd.to_datetime(events["event_at"].str[:10])
    events = events.merge(products, left_on="product_sku", right_on="sku", how="left")
    events = events.merge(favourite_group, on="customer_id", how="left")

    is_page = events["event_type"] == "page_view"
    events["is_content_view"] = is_page & (events["page_type"].isin(["article", "nutrition", "recipe"]))
    events["is_product_view"] = events["event_type"] == "view_item"
    events["is_cart_add"] = events["event_type"] == "add_to_cart"
    events["is_purchase"] = events["event_type"] == "purchase"
    events["is_search"] = events["event_type"] == "search"
    events["is_favourite_view"] = events["is_product_view"] & (
        events["product_group_key"] == events["favourite_product_group_key"])
    for topic in CONTENT_TOPICS:
        events["views_" + topic] = events["is_content_view"] & (events["content_topic"] == topic)

    # theme = group of topics, from the shared content topic catalogue
    catalogue = pd.read_csv(ROOT / "data_model" / "domain_model" / "engagement" / "content_topic_catalog.csv")
    catalogue = catalogue[["content_topic", "signal_theme"]].dropna()
    events = events.merge(catalogue, on="content_topic", how="left")
    for theme in CONTENT_THEMES:
        events["theme_views_" + theme] = events["is_content_view"] & (events["signal_theme"] == theme)

    aggregations = {
        "sessions": ("session_id", "nunique"),
        "content_views": ("is_content_view", "sum"),
        "product_views": ("is_product_view", "sum"),
        "favourite_product_views": ("is_favourite_view", "sum"),
        "cart_adds": ("is_cart_add", "sum"),
        "purchases": ("is_purchase", "sum"),
        "searches": ("is_search", "sum"),
        "has_favourite": ("favourite_product_group_key", "first"),
    }
    for topic in CONTENT_TOPICS:
        aggregations["views_" + topic] = ("views_" + topic, "sum")
    for theme in CONTENT_THEMES:
        aggregations["theme_views_" + theme] = ("theme_views_" + theme, "sum")
    days = events.groupby(["customer_id", "occurred_on"], as_index=False).agg(**aggregations)

    # a cart that day without a purchase that day
    days["abandoned_cart"] = ((days["cart_adds"] > 0) & (days["purchases"] == 0)).astype(float)
    days["favourite_product_views"] = days["favourite_product_views"].where(days["has_favourite"].notna())

    days = days.sort_values(["customer_id", "occurred_on"])
    days["days_since_previous"] = days.groupby("customer_id")["occurred_on"].diff().dt.days

    measures = ["sessions", "content_views", "product_views", "favourite_product_views",
                "cart_adds", "abandoned_cart", "searches", "days_since_previous"]
    measures += ["views_" + topic for topic in CONTENT_TOPICS]
    measures += ["theme_views_" + theme for theme in CONTENT_THEMES]
    days["occurrence_type"] = "web_day"
    days["occurrence_id"] = days["customer_id"] + "|" + days["occurred_on"].dt.strftime("%Y-%m-%d")
    keep = ["customer_id", "occurrence_type", "occurrence_id", "occurred_on"] + measures
    return days[keep]


# ---------------------------------------------------------------------------
# Step 3: long table and "last 3 vs usual"
# ---------------------------------------------------------------------------

SHARE_MEASURES = {"treat_unit_share", "better_for_you_unit_share", "small_pack_unit_share",
                  "large_pack_unit_share", "small_pack_treat_share", "treat_and_better_for_you",
                  "uses_promotion", "favourite_group_unit_share", "favourite_category_unit_share",
                  "abandoned_cart"}


def to_long(occurrences):
    """Wide occurrence rows -> one row per customer x occurrence x measure (empty values dropped)."""
    id_columns = ["customer_id", "occurrence_type", "occurrence_id", "occurred_on"]
    long = occurrences.melt(id_vars=id_columns, var_name="measure", value_name="value")
    long = long.dropna(subset=["value"])
    long["value"] = long["value"].astype(float)
    return long


TIMED_BEHAVIOURS = ["favourite_product_views", "cart_adds", "abandoned_cart", "searches"]
TIMED_BEHAVIOURS += ["views_" + topic for topic in CONTENT_TOPICS]
TIMED_BEHAVIOURS += ["theme_views_" + theme for theme in CONTENT_THEMES]


def behaviour_gaps(long):
    """For sparse web behaviours: the days between one time the customer did it and the time before.

    Example for theme_views_treat_occasion on web days 1 May (2 views), 3 May (0), 20 May (1):
    the behaviour happened on 1 May and 20 May, so gap_theme_views_treat_occasion = 19 on 20 May.
    """
    did_it = long[long["measure"].isin(TIMED_BEHAVIOURS) & (long["value"] > 0)].copy()
    did_it = did_it.sort_values(["customer_id", "occurrence_type", "measure", "occurred_on"])
    did_it["gap"] = did_it.groupby(["customer_id", "occurrence_type", "measure"])["occurred_on"].diff().dt.days
    did_it = did_it.dropna(subset=["gap"])
    did_it["measure"] = "gap_" + did_it["measure"]
    did_it["value"] = did_it["gap"]
    return did_it.drop(columns=["gap"])


def rank_from_last_per_measure(long):
    """occurrence_rank per measure: last 3 = the last three occurrences where the measure applies."""
    long = long.sort_values(["customer_id", "occurrence_type", "measure", "occurred_on"],
                            ascending=[True, True, True, False])
    long["occurrence_rank"] = long.groupby(["customer_id", "occurrence_type", "measure"]).cumcount() + 1
    return long


def differs(value, usual, measure):
    """+1 if value is clearly above usual, -1 if clearly below, 0 otherwise."""
    if pd.isna(value) or pd.isna(usual):
        return 0
    gap = value - usual
    if measure in SHARE_MEASURES:
        threshold = SHARE_THRESHOLD
    else:
        threshold = max(COUNT_MINIMUM, COUNT_RELATIVE * usual)
    if gap >= threshold:
        return 1
    if gap <= -threshold:
        return -1
    return 0


def read_status(row):
    """Status and direction from how last_1..last_3 differ from usual."""
    if row["usual_count"] < MIN_USUAL_COUNT or pd.isna(row["last_3"]):
        return pd.Series({"status": "too_little_history", "direction": ""})

    d1, d2, d3 = row["differs_1"], row["differs_2"], row["differs_3"]
    for sign, word in [(1, "higher"), (-1, "lower")]:
        hits = [d1 == sign, d2 == sign, d3 == sign]
        if all(hits):
            return pd.Series({"status": "holding", "direction": word})
        if d1 == sign and sum(hits) == 2:
            return pd.Series({"status": "emerging", "direction": word})
        if d1 == 0 and d2 == sign and d3 == sign:
            return pd.Series({"status": "fading", "direction": word})
        if d1 == sign and sum(hits) == 1:
            return pd.Series({"status": "new", "direction": word})
    return pd.Series({"status": "none", "direction": ""})


def build_recent_vs_usual(long, as_of):
    """One row per customer x occurrence type x measure."""
    keys = ["customer_id", "occurrence_type", "measure"]

    recent = long[long["occurrence_rank"] <= RECENT_COUNT]
    recent_values = recent.pivot_table(index=keys, columns="occurrence_rank",
                                       values="value", aggfunc="first")
    recent_values.columns = ["last_" + str(rank) for rank in recent_values.columns]
    recent_values = recent_values.reset_index()

    last_dates = recent[recent["occurrence_rank"] == 1][keys + ["occurred_on"]]
    last_dates = last_dates.rename(columns={"occurred_on": "last_1_on"})

    earlier = long[long["occurrence_rank"] > RECENT_COUNT]
    usual = earlier.groupby(keys, as_index=False).agg(
        usual=("value", "mean"),
        usual_count=("value", "size"),
    )

    table = recent_values.merge(last_dates, on=keys, how="left")
    table = table.merge(usual, on=keys, how="left")
    table["usual_count"] = table["usual_count"].fillna(0).astype(int)
    for column in ["last_1", "last_2", "last_3"]:
        if column not in table:
            table[column] = float("nan")
    table["days_since_last_1"] = (as_of - table["last_1_on"]).dt.days

    # for gap measures: the gap still open today, compared with the usual gap ("overdue")
    is_gap = table["measure"].str.startswith("days_since_previous") | table["measure"].str.startswith("gap_")
    table["open_gap_vs_usual"] = (table["days_since_last_1"] / table["usual"]).where(is_gap).round(2)

    # for gap measures: how long the last three took, compared with usual (pace)
    recent_mean = table[["last_1", "last_2", "last_3"]].mean(axis=1)
    table["recent_gap_vs_usual"] = (recent_mean / table["usual"]).where(is_gap).round(2)

    for rank in [1, 2, 3]:
        table["differs_" + str(rank)] = [
            differs(value, usual_value, measure)
            for value, usual_value, measure in zip(table["last_" + str(rank)], table["usual"], table["measure"])
        ]
    status = table.apply(read_status, axis=1)
    table = pd.concat([table, status], axis=1)

    table["pattern"] = (
        "usual " + table["usual"].round(2).astype(str) + " | "
        + table["last_3"].round(2).astype(str) + " > "
        + table["last_2"].round(2).astype(str) + " > "
        + table["last_1"].round(2).astype(str)
    )
    table["as_of_date"] = as_of.strftime("%Y-%m-%d")
    columns = keys + ["usual", "usual_count", "last_3", "last_2", "last_1", "last_1_on",
                      "days_since_last_1", "open_gap_vs_usual", "recent_gap_vs_usual", "differs_3", "differs_2", "differs_1",
                      "status", "direction", "pattern", "as_of_date"]
    return table[columns]


# ---------------------------------------------------------------------------
# Step 4: use-case lenses (read only the generic table)
# ---------------------------------------------------------------------------

def signal_flags(recent_vs_usual):
    """One row per customer, one column per (occurrence type, measure): status_direction."""
    table = recent_vs_usual.copy()
    table["reading"] = table["status"] + "_" + table["direction"]
    table["reading"] = table["reading"].str.rstrip("_")
    table["column"] = table["occurrence_type"] + ":" + table["measure"]
    return table.pivot_table(index="customer_id", columns="column", values="reading", aggfunc="first")


def is_shift(reading, direction):
    """Emerging or holding in a direction counts as a recent shift."""
    return reading in ("emerging_" + direction, "holding_" + direction)


def is_not_lower(reading):
    """Kept: not emerging or holding lower, and enough history to say so."""
    if pd.isna(reading) or reading == "too_little_history":
        return False
    return not is_shift(reading, "lower")


def hs01_lens(flags):
    """HS01: treat buying kept + portion/balance shift in recent orders + balance interest on the web."""
    rows = []
    for customer_id, f in flags.iterrows():
        kept = is_not_lower(f.get("order:treat_units"))
        portion_shift = any([
            is_shift(f.get("order:small_pack_treat_share"), "higher"),
            is_shift(f.get("order:small_pack_unit_share"), "higher"),
            is_shift(f.get("order:treat_and_better_for_you"), "higher"),
            is_shift(f.get("order:better_for_you_unit_share"), "higher"),
        ])
        web_reason = any([
            is_shift(f.get("web_day:theme_views_balance"), "higher"),
            is_shift(f.get("web_day:theme_views_wellness"), "higher"),
        ])
        rows.append({"customer_id": customer_id, "use_case": "HS01",
                     "continuity_recent": kept, "shift_recent": portion_shift,
                     "reason_recent": web_reason,
                     "recent_reading": kept and portion_shift})
    return pd.DataFrame(rows)


def wide_values(recent_vs_usual, value_column):
    """One row per customer, one column per (occurrence type, measure) holding value_column."""
    table = recent_vs_usual[recent_vs_usual[value_column].notna()].copy()
    table["column"] = table["occurrence_type"] + ":" + table["measure"]
    return table.pivot_table(index="customer_id", columns="column",
                             values=value_column, aggfunc="first")


SLOWER_RATIO = 1.5    # the last three gaps average 1.5x the usual gap
OVERDUE_RATIO = 2.0   # the gap still open today is twice the usual gap


def row_of(table, customer_id):
    if customer_id in table.index:
        return table.loc[customer_id]
    return pd.Series(dtype=float)


def at_least(value, limit):
    return pd.notna(value) and value >= limit


def hs05_lens(flags, recent_vs_usual):
    """HS05: favourite bought less (less often, or less of the basket), while it is still viewed on the web."""
    pace = wide_values(recent_vs_usual, "recent_gap_vs_usual")
    open_gap = wide_values(recent_vs_usual, "open_gap_vs_usual")
    recent_total = recent_vs_usual.copy()
    recent_total["recent_total"] = recent_total[["last_1", "last_2", "last_3"]].sum(axis=1, min_count=1)
    recent_total = wide_values(recent_total, "recent_total")

    rows = []
    for customer_id, f in flags.iterrows():
        p = row_of(pace, customer_id)
        o = row_of(open_gap, customer_id)
        t = row_of(recent_total, customer_id)
        favourite_down = any([
            is_shift(f.get("order:favourite_group_unit_share"), "lower"),
            is_shift(f.get("order:favourite_category_unit_share"), "lower"),
            at_least(p.get("order:days_since_previous_favourite"), SLOWER_RATIO),
            at_least(o.get("order:days_since_previous_favourite"), OVERDUE_RATIO),
        ])
        # continuity needs real recent attention: favourite or treat content viewed in the last 3 web days
        still_viewed = at_least(t.get("web_day:favourite_product_views"), 1) and is_not_lower(
            f.get("web_day:favourite_product_views"))
        treat_pace = p.get("web_day:gap_theme_views_treat_occasion")
        treat_open = o.get("web_day:gap_theme_views_treat_occasion")
        treat_content_kept = (pd.notna(treat_pace) and treat_pace < SLOWER_RATIO
                              and pd.notna(treat_open) and treat_open < OVERDUE_RATIO)
        rows.append({"customer_id": customer_id, "use_case": "HS05",
                     "shift_recent": favourite_down,
                     "continuity_recent": still_viewed or treat_content_kept,
                     "reason_recent": False,
                     "recent_reading": favourite_down and (still_viewed or treat_content_kept)})
    return pd.DataFrame(rows)


def compare_with_fit_levels(lenses):
    """Join the lens readings to today's fit levels (window-based model)."""
    fit = pd.read_csv(CURATED / "use_case" / "customer_use_case_map.csv")
    fit = fit[["customer_id", "use_case", "fit_level", "fit_tier"]]
    table = lenses.merge(fit, on=["customer_id", "use_case"], how="left")
    table["fit_level"] = table["fit_level"].fillna(10).astype(int)
    table["fit_tier"] = table["fit_tier"].fillna("not_a_fit")
    return table


# ---------------------------------------------------------------------------

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    order_lines = load_order_lines()
    order_measures, favourite_group = build_order_measures(order_lines)
    web_day_measures = build_web_day_measures(favourite_group)

    as_of = max(order_measures["occurred_on"].max(), web_day_measures["occurred_on"].max())
    occurrences = pd.concat([order_measures, web_day_measures], ignore_index=True)

    long = to_long(occurrences)
    long = pd.concat([long, behaviour_gaps(long)], ignore_index=True)
    long = rank_from_last_per_measure(long)
    long.to_csv(OUT / "occurrence_measure.csv", index=False)

    recent_vs_usual = build_recent_vs_usual(long, as_of)
    recent_vs_usual.to_csv(OUT / "recent_vs_usual.csv", index=False)

    flags = signal_flags(recent_vs_usual)
    lenses = pd.concat([hs01_lens(flags), hs05_lens(flags, recent_vs_usual)], ignore_index=True)
    comparison = compare_with_fit_levels(lenses)
    comparison.to_csv(OUT / "use_case_lens_comparison.csv", index=False)

    print("as of", as_of.date())
    print("occurrence_measure rows", len(long), "| recent_vs_usual rows", len(recent_vs_usual),
          "| customers", recent_vs_usual["customer_id"].nunique())
    print("\nstatus counts")
    print(recent_vs_usual.groupby(["occurrence_type", "status"]).size().unstack(fill_value=0))
    for use_case in ["HS01", "HS05"]:
        part = comparison[comparison["use_case"] == use_case]
        print("\n" + use_case + ": recent reading by today's fit tier")
        print(pd.crosstab(part["fit_tier"], part["recent_reading"], margins=True))


if __name__ == "__main__":
    main()
