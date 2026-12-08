"""Notebook sections shared by the HS01-HS03 validation notebooks (use_case/HS0x_validation/build_notebooks.py).

Each function returns a list of notebook cells. Every section is self-contained: it reads the tables it needs itself,
and relies only on names every notebook defines in its first cells: repo, CURATED, GOLDEN, CUSTOMER_ID, USE_CASE,
BASELINE, WINDOW, claim (the golden HS row), hidden_signal, me (the customer_360 row), check() and extra_signals (a dict
that the final scorecard shows: evidence outside the pipeline's rules).
"""
import nbformat


def md(text):
    return nbformat.v4.new_markdown_cell(text.strip())


def code(text):
    return nbformat.v4.new_code_cell(text.strip())


# ------------------------------------------------------------------------------------------------ benefit response
def benefit_cells(title, story, moving_from, moving_to):
    """The CQ answer in benefit terms: which benefits the customer's units (and content) carry, baseline vs window."""
    return [
        md(f"""
## {title}

{story}

Every product carries one or more **benefits** (curated `product_benefit`): `pleasure` from an indulgent tier or a
taste claim, `balance` from a better-for-you tier or a nutrition claim, `portion_control` from a single or mini pack,
`sharing` from a sharing or family pack, `self_care` from a skin claim, and so on. Content topics map to benefits too
(curated `reference/benefit_lookup`). We rebuild the customer's units and content views per benefit from orders and
web events.
"""),
        code('''
product_benefit = pd.read_csv(CURATED / "commerce" / "product_benefit.csv", dtype=str)
benefit_lookup = pd.read_csv(CURATED / "reference" / "benefit_lookup.csv", dtype=str)

# units per benefit: purchases (not cancelled, not returns), the product the customer chose
benefit_orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
benefit_orders = benefit_orders[(benefit_orders["customer_id"] == CUSTOMER_ID) & (benefit_orders["order_status"] != "cancelled")
                                & (benefit_orders["order_type"] == "sale")]
benefit_lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str)
benefit_lines = benefit_lines[benefit_lines["order_id"].isin(benefit_orders["order_id"])].copy()
benefit_lines["chosen_product_id"] = benefit_lines["ordered_product_id"].fillna(benefit_lines["product_id"])
benefit_lines["quantity"] = benefit_lines["quantity"].astype(float)
benefit_lines = benefit_lines.merge(benefit_orders[["order_id", "ordered_at"]], on="order_id")
benefit_lines["month"] = benefit_lines["ordered_at"].str[:7]
benefit_units = benefit_lines.merge(product_benefit[["product_id", "benefit_code"]].drop_duplicates(),
                                    left_on="chosen_product_id", right_on="product_id")

# content views per benefit: content page views, the topic's benefit
CONTENT_GROUPS = ["inspiration", "nutrition", "recipes", "occasions", "sustainability"]
topic_benefit = benefit_lookup[(benefit_lookup["source_table"] == "engagement/digital_event")
                               & (benefit_lookup["source_field"] == "content_topic")].set_index("source_value")["benefit_code"]
benefit_events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", dtype=str,
                             usecols=["customer_id", "event_at", "event_type", "content_group", "content_topic"])
benefit_views = benefit_events[(benefit_events["customer_id"] == CUSTOMER_ID) & (benefit_events["event_type"] == "page_view")
                               & benefit_events["content_group"].isin(CONTENT_GROUPS)].copy()
benefit_views["benefit_code"] = benefit_views["content_topic"].map(topic_benefit)
benefit_views = benefit_views.dropna(subset=["benefit_code"])
benefit_views["month"] = benefit_views["event_at"].str[:7]

benefit_monthly = (
    benefit_units.groupby(["month", "benefit_code"])["quantity"].sum().rename("units").to_frame()
    .join(benefit_views.groupby(["month", "benefit_code"]).size().rename("content_views"), how="outer")
    .fillna(0)
)
benefit_monthly["units"].unstack(fill_value=0)
'''),
        code(f'''
MOVING_FROM, MOVING_TO = {moving_from!r}, {moving_to!r}


def benefit_shares(months, column):
    """Each benefit's share of all benefit units (or views) in the period."""
    in_period = benefit_monthly.reset_index()
    in_period = in_period[in_period["month"].isin(months)].groupby("benefit_code")[column].sum()
    return (in_period / in_period.sum()).round(3) if in_period.sum() else in_period


unit_shares = pd.DataFrame({{"baseline": benefit_shares(BASELINE, "units"), "window": benefit_shares(WINDOW, "units")}}).fillna(0)
unit_shares["change"] = unit_shares["window"] - unit_shares["baseline"]

ax = unit_shares[["baseline", "window"]].T.plot(kind="barh", stacked=True, figsize=(9, 2.6), colormap="tab20")
ax.set_title("Share of the customer's units, by benefit")
ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
plt.tight_layout()
plt.show()

shift_to = unit_shares.reindex(MOVING_TO, fill_value=0)["change"].sum()
shift_from = unit_shares.reindex(MOVING_FROM, fill_value=0)["change"].sum()
moved = f"{{'+'.join(MOVING_TO)}} {{shift_to:+.2f}}" + (f", {{'+'.join(MOVING_FROM)}} {{shift_from:+.2f}}" if MOVING_FROM else "")
print("change in share of units:", moved)
extra_signals["benefit response (units)"] = (moved,
                                             "supports" if shift_to > 0.1 and (not MOVING_FROM or shift_from < 0) else "neutral")
unit_shares
'''),
        md("The pipeline writes the same table as `curated/signals/customer_benefit_monthly`. Does it match?"),
        code('''
pipeline_benefit = pd.read_csv(CURATED / "signals" / "customer_benefit_monthly.csv", dtype=str)
pipeline_benefit = pipeline_benefit[pipeline_benefit["customer_id"] == CUSTOMER_ID].set_index(["month", "benefit_code"])[["units", "content_views"]].astype(float)
benefit_compare = benefit_monthly.join(pipeline_benefit.add_suffix("_pipeline"), how="outer").fillna(0)
benefit_matches = ((benefit_compare["units"] - benefit_compare["units_pipeline"]).abs() < 1e-6) & \\
                  ((benefit_compare["content_views"] - benefit_compare["content_views_pipeline"]).abs() < 1e-6)
print(f"benefit rows matching the pipeline: {benefit_matches.sum()}/{len(benefit_matches)}")
'''),
    ]


# ------------------------------------------------------------------------------------------------ market context
MARKET_RULES = {
    "HS01": '''
BALANCE_FAMILY = ["balance", "mindful_indulgence", "self_permission"]


def trends_rule(rows):
    """Search: a balance-family theme rising, treat occasions present and stable or rising, restriction not rising."""
    rising_balance = rows[rows["primary_theme"].isin(BALANCE_FAMILY)]["theme_direction"].eq("rising").any()
    treat = rows[rows["primary_theme"] == "treat_occasion"]["theme_direction"]
    restriction = rows[rows["primary_theme"] == "restriction"]["theme_direction"]
    return bool(rising_balance and len(treat) > 0 and treat.isin(["stable", "rising"]).all() and not restriction.eq("rising").any())


def social_rule(rows):
    """Conversation: balance talk rising, treat talk present and not declining, restriction talk not rising."""
    direction = rows.set_index("signal_theme")["theme_direction"]
    return bool(direction.get("balance") == "rising" and direction.get("treat_occasion") not in (None, "declining")
                and direction.get("restriction") != "rising")


MARKET_EVIDENCE = {"HS01_MARKET_BALANCE_RISING": ("trends", trends_rule), "HS01_SOCIAL_BALANCE_TALK": ("social", social_rule)}
''',
    "HS02": '''
def trends_rule(rows):
    """Search: on-the-go interest rising, treat occasions holding (stable or rising)."""
    on_the_go = rows[rows["primary_theme"] == "on_the_go"]["theme_direction"]
    treat = rows[rows["primary_theme"] == "treat_occasion"]["theme_direction"]
    return bool(on_the_go.eq("rising").any() and treat.isin(["stable", "rising"]).all())


def social_rule(rows):
    """Conversation: ritual / nostalgia talk rising."""
    return bool(rows.set_index("signal_theme")["theme_direction"].get("ritual") == "rising")


MARKET_EVIDENCE = {"HS02_MARKET_ON_THE_GO": ("trends", trends_rule), "HS02_SOCIAL_RITUAL_TALK": ("social", social_rule)}
''',
    "HS03": '''
def trends_rule(rows):
    """Search: beginner / starter routine searches rising."""
    return bool(((rows["primary_theme"] == "routine_start") & (rows["theme_direction"] == "rising")).any())


MARKET_EVIDENCE = {"HS03_MARKET_ROUTINE_START": ("trends", trends_rule)}
''',
}


def market_cells(use_case, what):
    return [
        md(f"""
## Market context, rebuilt: a tailwind, not proof

{what} This is about the **market**, not about this person, so it never counts towards the decision. We still rebuild
it, so that every rule the pipeline evaluates is checked here.

How the pipeline reads it: in the customer's market (their mailing country), for each product category they bought in
the baseline or window, in the window's last month, from curated Google Trends (`search_interest_theme_monthly`) and
Sprinklr (`social_theme_monthly`). The rule holds if it holds in any of those categories.
"""),
        code('''
contact_points = pd.read_csv(CURATED / "customer" / "contact_point.csv", dtype=str)
mailing = contact_points[(contact_points["customer_id"] == CUSTOMER_ID) & (contact_points["channel"] == "postal_address")
                         & (contact_points["usage"] == "mailing")]
market = mailing["country_code"].iloc[0] if len(mailing) else None

# categories bought (net of returns) in the baseline or window
market_orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
market_orders = market_orders[(market_orders["customer_id"] == CUSTOMER_ID) & (market_orders["order_status"] != "cancelled")
                              & (market_orders["return_reason"] != "out_of_stock")]
market_lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str).merge(market_orders[["order_id", "ordered_at"]], on="order_id")
market_lines["chosen_product_id"] = market_lines["ordered_product_id"].fillna(market_lines["product_id"])
market_lines["quantity"] = market_lines["quantity"].astype(float)
market_lines["month"] = market_lines["ordered_at"].str[:7]
market_lines = market_lines.merge(pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str), left_on="chosen_product_id", right_on="product_id")
mix = market_lines[market_lines["month"].isin(BASELINE + WINDOW)].groupby(
    ["month", "category", "brand", "indulgence_tier", "pack_size"])["quantity"].sum()
categories = sorted(mix[mix != 0].reset_index()["category"].unique())

last_month = WINDOW[-1] + "-01"
trends = pd.read_csv(CURATED / "intelligence" / "market_intelligence" / "search_interest_theme_monthly.csv", dtype=str)
social = pd.read_csv(CURATED / "intelligence" / "social_intelligence" / "social_theme_monthly.csv", dtype=str)
trends = trends[(trends["month"] == last_month) & (trends["market_code"] == market)]
social = social[(social["month"] == last_month) & (social["market_code"] == market)]
print("market:", market, "| categories bought:", categories, "| month:", last_month)
display(trends[trends["product_category"].isin(categories)].pivot_table(
    index="primary_theme", columns="product_category", values="theme_direction", aggfunc="first"))
'''),
        code(MARKET_RULES[use_case].strip() + '''


market_rows = []
for code_, (source, rule) in MARKET_EVIDENCE.items():
    table = trends if source == "trends" else social
    per_category = {c: rule(table[table["product_category"] == c]) for c in categories}
    holds = any(per_category.values()) if len(table) and categories else None
    market_rows.append({"evidence_code": code_, "source": source, "per_category": per_category, "holds": holds})
market_rules = pd.DataFrame(market_rows).set_index("evidence_code")
market_rules
'''),
    ]


# ------------------------------------------------------------------------------------------------ recent signals
def recent_cells(use_case, measure, measure_note):
    return [
        md(f"""
## Is it still happening? The recent reading

Everything above compares two fixed three-month periods. The **recent reading** (curated `customer_recent_content` and
`customer_recent_timing`, decision OD23) asks a different question, up to the as-of date: are the customer's **last 3**
orders, web days or care cases different from their **usual** (all earlier ones)? The {use_case} card names the
measures to read. Golden sums them up as `recent_reading`: *seen* (the shift is still there), *not_seen*, or
*too_little_history*.
"""),
        code('''
import json

card = json.loads((repo / "data_model" / "signal_model" / "use_case_definition.json").read_text())[USE_CASE]["recent"]
conditions = pd.DataFrame([{"facet": facet, **c} for facet, items in card.items() for c in items])

recent_content = pd.read_csv(CURATED / "signals" / "customer_recent_content.csv", dtype=str)
recent_timing = pd.read_csv(CURATED / "signals" / "customer_recent_timing.csv", dtype=str)
my_content = recent_content[recent_content["customer_id"] == CUSTOMER_ID]
my_timing = recent_timing[recent_timing["customer_id"] == CUSTOMER_ID]

recent_view = []
for c in conditions.itertuples():
    if isinstance(c.measure, str):
        row = my_content[(my_content["occurrence_type"] == c.occurrence_type) & (my_content["measure"] == c.measure)]
        found = row.iloc[0] if len(row) else None
        recent_view.append({"facet": c.facet, "needs": f"{c.measure} {c.condition}", "pattern": None if found is None else found["pattern"],
                            "reading": None if found is None else f"{found['status']} {found['direction'] if pd.notna(found['direction']) else ''}"})
    else:
        row = my_timing[(my_timing["occurrence_type"] == c.occurrence_type) & (my_timing["behaviour"] == c.behaviour)]
        found = row.iloc[0] if len(row) else None
        recent_view.append({"facet": c.facet, "needs": f"{c.behaviour} {c.condition}", "pattern": None if found is None else found["pattern"],
                            "reading": None if found is None else f"{found['timing_status']}, last on {found['last_1_on']}"})
display(pd.DataFrame(recent_view))
print("golden recent_reading:", claim["recent_reading"], "|", claim["recent_why"])
extra_signals["recent reading (last 3 vs usual)"] = (claim["recent_reading"], "supports" if claim["recent_reading"] == "seen" else "caution")
'''),
        md(f"""
By hand, one of them: **{measure}** per order ({measure_note}). The usual is the mean over all orders before the last
three (at least 3 needed). An order differs when a share moves by 0.25 or more, or a count by half the usual (at least 1).
The recent reading uses the product shipped on each line.
"""),
        code(f'''
MEASURE = "{measure}"
r_orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
r_orders = r_orders[(r_orders["customer_id"] == CUSTOMER_ID) & (r_orders["order_type"] == "sale") & (r_orders["order_status"] != "cancelled")
                    & (r_orders["ordered_at"].str[:10] <= claim["as_of_date"])]
r_lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str).merge(r_orders[["order_id", "ordered_at"]], on="order_id")
r_lines = r_lines.merge(pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str)[["product_id", "product_group_key", "category", "indulgence_tier", "pack_size"]], on="product_id")
r_lines["quantity"] = r_lines["quantity"].astype(float)
is_food = r_lines["category"].isin(["cookies", "chocolate"])
is_treat = is_food & r_lines["indulgence_tier"].isin(["indulgent", "classic"])
r_lines["food_units"] = r_lines["quantity"] * is_food
r_lines["treat_units"] = r_lines["quantity"] * is_treat
r_lines["large_pack_food_units"] = r_lines["quantity"] * (is_food & r_lines["pack_size"].isin(["sharing", "family"]))
r_lines["small_pack_treat_units"] = r_lines["quantity"] * (is_treat & r_lines["pack_size"].isin(["single", "mini"]))

per_order = r_lines.groupby(["order_id", "ordered_at"]).agg(
    food_units=("food_units", "sum"), treat_units=("treat_units", "sum"), large_pack_food_units=("large_pack_food_units", "sum"),
    small_pack_treat_units=("small_pack_treat_units", "sum"), product_groups=("product_group_key", "nunique")).reset_index()
per_order["large_pack_unit_share"] = per_order["large_pack_food_units"] / per_order["food_units"].where(per_order["food_units"] > 0)
per_order["small_pack_treat_share"] = per_order["small_pack_treat_units"] / per_order["treat_units"].where(per_order["treat_units"] > 0)
per_order["product_groups"] = per_order["product_groups"].astype(float)

values = per_order.dropna(subset=[MEASURE]).sort_values(["ordered_at", "order_id"], ascending=False)[["ordered_at", MEASURE]]
last_3, earlier = values.head(3), values.iloc[3:]
usual = earlier[MEASURE].mean() if len(earlier) >= 3 else None
is_share = MEASURE.endswith("share")


def differs(value):
    if usual is None:
        return 0
    bar = 0.25 if is_share else max(1.0, 0.5 * usual)
    return 1 if value - usual >= bar else -1 if usual - value >= bar else 0


last_3 = last_3.assign(differs=last_3[MEASURE].map(differs))
print(f"usual {{MEASURE}} = {{usual if usual is None else round(usual, 4)}} over {{len(earlier)}} earlier orders")
display(last_3)
print("pipeline pattern:", my_content[(my_content["occurrence_type"] == "order") & (my_content["measure"] == MEASURE)]["pattern"].tolist())
'''),
    ]


# ------------------------------------------------------------------------------------------------ one timeline
def timeline_cells():
    return [
        md("""
## One timeline across every source

The rules look at one source at a time. A person's story only shows when you lay everything on one line: orders, web
visits, care cases and profile changes, in date order.
"""),
        code('''
t_orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
t_orders = t_orders[(t_orders["customer_id"] == CUSTOMER_ID) & (t_orders["order_status"] != "cancelled")]
t_lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str).merge(t_orders[["order_id", "ordered_at", "order_type", "return_reason"]], on="order_id")
t_lines["chosen_product_id"] = t_lines["ordered_product_id"].fillna(t_lines["product_id"])
t_lines = t_lines.merge(pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str)[["product_id", "sub_brand", "pack_size"]],
                        left_on="chosen_product_id", right_on="product_id")
t_lines["item"] = t_lines["quantity"].astype(float).astype(int).astype(str) + " x " + t_lines["sub_brand"] + " (" + t_lines["pack_size"] + ")"
order_story = t_lines.groupby(["ordered_at", "order_type", "return_reason"], dropna=False)["item"].apply("; ".join).reset_index()
order_story["source"] = order_story["order_type"].map({"sale": "order"}).fillna("return")
order_story["what"] = order_story["item"] + order_story["return_reason"].map(lambda r: f"  [{r}]" if pd.notna(r) else "")
order_story = order_story.rename(columns={"ordered_at": "at"})[["at", "source", "what"]]

t_sessions = pd.read_csv(CURATED / "engagement" / "digital_session.csv", dtype=str)
t_sessions = t_sessions[t_sessions["customer_id"] == CUSTOMER_ID]
t_events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", dtype=str)
t_events = t_events[t_events["session_id"].isin(t_sessions["session_id"])]
t_events["did"] = t_events["content_topic"].where(t_events["event_type"] == "page_view")
t_events.loc[t_events["event_type"] == "search", "did"] = "search: " + t_events["search_term"]
t_events.loc[t_events["event_type"] == "purchase", "did"] = "PURCHASE"
visit_story = t_events.dropna(subset=["did"]).groupby("session_id")["did"].apply(lambda d: ", ".join(d.unique())).reset_index()
visit_story = t_sessions[["session_id", "session_start_at", "identity_level"]].merge(visit_story, on="session_id", how="left")
visit_story["source"] = "web"
visit_story["what"] = visit_story["did"].fillna("(no pages)") + "  [" + visit_story["identity_level"] + "]"
visit_story = visit_story.rename(columns={"session_start_at": "at"})[["at", "source", "what"]]

t_cases = pd.read_csv(CURATED / "engagement" / "service_case.csv", dtype=str)
t_cases = t_cases[t_cases["customer_id"] == CUSTOMER_ID]
case_story = pd.DataFrame({"at": t_cases["opened_at"], "source": "care",
                           "what": t_cases["case_type"] + " / " + t_cases["reason"] + ": " + t_cases["verbatim"].str[:90]})

t_profile = pd.read_csv(CURATED / "customer" / "profile_attribute.csv", dtype=str)
t_profile = t_profile[(t_profile["customer_id"] == CUSTOMER_ID) & t_profile["valid_from"].notna()]
profile_story = pd.DataFrame({"at": t_profile["valid_from"], "source": "profile",
                              "what": t_profile["attribute_name"] + " = " + t_profile["attribute_value"]})

timeline = pd.concat([order_story, visit_story, case_story, profile_story]).sort_values("at").reset_index(drop=True)
timeline["period"] = timeline["at"].str[:7].map(lambda m: "baseline" if m in BASELINE else "window" if m in WINDOW else "after" if m > WINDOW[-1] else "before")
with pd.option_context("display.max_colwidth", 140, "display.max_rows", 200):
    display(timeline[["at", "period", "source", "what"]])
'''),
        code('''
lanes = ["profile", "care", "web", "return", "order"]
fig, ax = plt.subplots(figsize=(12, 3))
for y, lane in enumerate(lanes):
    when = pd.to_datetime(timeline[timeline["source"] == lane]["at"].str[:10])
    ax.scatter(when, [y] * len(when), s=60, alpha=0.7)
ax.set_yticks(range(len(lanes)), lanes)
ax.axvspan(pd.Timestamp(WINDOW[0] + "-01"), pd.Timestamp(WINDOW[-1] + "-01") + pd.offsets.MonthEnd(1), color="grey", alpha=0.12)
ax.set_title("Everything the customer did, by source (grey = window)")
plt.tight_layout()
plt.show()
'''),
    ]


# ------------------------------------------------------------------------------------------------ care text
def care_text_cells(phrase_groups):
    """phrase_groups: {name: (phrases, reading)}; reading is how a hit reads for this use case (supports / caution)."""
    return [
        md("""
## Customer care, in the customer's own words

The rules read the case's **reason code** only. The free text (the `verbatim`) can carry more: a life event, how the
product is used, a feeling. We search it for a few phrase groups, and count how often each group appears across all
customers. This is **not** part of the pipeline's decision: it's evidence a human analyst would also read.
"""),
        code(f'''
PHRASE_GROUPS = {phrase_groups!r}

all_cases = pd.read_csv(CURATED / "engagement" / "service_case.csv", dtype=str)
text_hits = []
for group, (phrases, reading) in PHRASE_GROUPS.items():
    pattern = "|".join(phrases)
    in_all = all_cases["verbatim"].str.contains(pattern, case=False, na=False)
    mine = all_cases[in_all & (all_cases["customer_id"] == CUSTOMER_ID)]
    text_hits.append({{"phrase group": group, "this customer": len(mine), "customers with it": all_cases[in_all]["customer_id"].nunique(),
                      "example": mine["verbatim"].iloc[0] if len(mine) else None}})
    extra_signals[f"care text: {{group}}"] = (f"{{len(mine)}} case(s)", reading if len(mine) else "neutral")
with pd.option_context("display.max_colwidth", 160):
    display(pd.DataFrame(text_hits))
'''),
    ]


# ------------------------------------------------------------------------------------------------ golden activation
def golden_activation_cells(use_case):
    return [
        md(f"""
## What golden does with it

Proving the signal is half the job; golden also has to **act** on it. Three tables: the **need state** (the
customer's primary use case, the brief's understanding need and brand act), the **audience** the customer enters, and
**consent** (customer_360): can the brand actually reach them?
"""),
        code('''
need_state = pd.read_csv(GOLDEN / "customer_need_state.csv", dtype=str)
audience = pd.read_csv(GOLDEN / "customer_audience.csv", dtype=str)
my_need = need_state[need_state["customer_id"] == CUSTOMER_ID].iloc[0]
my_audiences = audience[audience["customer_id"] == CUSTOMER_ID]

display(my_need[["primary_use_case", "primary_status", "primary_need", "primary_brand_act", "confidence",
                 "alternative_use_case", "is_ambiguous", "rationale"]].to_frame("need state"))
display(my_audiences[["audience_id", "audience_name", "use_case", "is_activatable", "suppression_reason", "eligible_channels", "entered_at"]])
display(me[["can_email", "can_sms", "can_personalize", "can_advertise", "email_is_bounced"]].to_frame("consent"))

in_audience = (my_audiences["use_case"] == USE_CASE).any()
activatable = (my_audiences[my_audiences["use_case"] == USE_CASE]["is_activatable"] == "true").any()
print(f"primary need state is {USE_CASE}: {my_need['primary_use_case'] == USE_CASE} | in the {USE_CASE} audience: {in_audience} | activatable: {activatable}")
if activatable:
    extra_signals["golden acts on it (audience)"] = ("activatable", "supports")
elif my_need["is_ambiguous"] == "true":
    extra_signals["golden acts on it (audience)"] = (f"held back: ambiguous with {my_need['alternative_use_case']}", "caution")
else:
    extra_signals["golden acts on it (audience)"] = ("not activated", "caution")
'''),
    ]


# ------------------------------------------------------------------------------------------------ base rates
def base_rate_cells():
    return [
        md("""
## How rare is each piece of evidence?

A rule that fires for almost everyone tells us little about this customer. For each rule we count how often it fires
across **all** customers, and within each group golden made (supported / partial / none / counter). Good evidence
fires mostly for *supported* customers; market context fires for nearly everyone, which is why it never counts.

This uses the pipeline's `hs_customer_evidence` for the population: for this customer we have shown above that it
gives exactly our results.
"""),
        code('''
all_evidence = pd.read_csv(CURATED / "signals" / "hs_customer_evidence.csv", dtype=str)
all_evidence = all_evidence[all_evidence["use_case"] == USE_CASE].merge(
    hidden_signal[hidden_signal["use_case"] == USE_CASE][["customer_id", "status"]], on="customer_id")
all_evidence["fires"] = all_evidence["supports"] == "true"

base_rates = all_evidence.pivot_table(index="evidence_code", columns="status", values="fires", aggfunc="mean").round(2)
base_rates.insert(0, "all customers", all_evidence.groupby("evidence_code")["fires"].mean().round(2))
base_rates["this customer"] = all_evidence[all_evidence["customer_id"] == CUSTOMER_ID].set_index("evidence_code")["fires"]
print("customers per golden status:", all_evidence.drop_duplicates("customer_id")["status"].value_counts().to_dict())
base_rates.sort_values("all customers")
'''),
    ]


# ------------------------------------------------------------------------------------------------ scorecard
def scorecard_cells(use_case):
    return [
        md(f"""
## Scorecard: everything we found for {use_case}

Two kinds of evidence: the pipeline's **rules** (they decide the status and level), and the **extra signals** this
notebook looked at beyond the rules: benefit response, the recent reading, care text, use-case behaviour, robustness.
The extra signals don't change golden's answer; they say how much a human analyst should trust it.
"""),
        code('''
rule_card = rules.reset_index()[["evidence_code", "evidence_source", "is_counter_evidence", "fires_pipeline"]].rename(
    columns={"evidence_code": "signal", "evidence_source": "source"})
rule_card["kind"] = "rule"
rule_card["observed"] = rule_card["fires_pipeline"].map({True: "fires", False: "doesn't fire"})
rule_card["reading"] = [("against" if f else "clear") if c == "true" else ("supports" if f else "neutral")
                        for f, c in zip(rule_card["fires_pipeline"], rule_card["is_counter_evidence"])]

extra_card = pd.DataFrame([{"signal": k, "source": "", "kind": "extra", "observed": v[0], "reading": v[1]} for k, v in extra_signals.items()])
scorecard = pd.concat([rule_card[["kind", "signal", "source", "observed", "reading"]], extra_card], ignore_index=True)
with pd.option_context("display.max_rows", 100, "display.max_colwidth", 80):
    display(scorecard)
print(scorecard.groupby(["kind", "reading"]).size().unstack(fill_value=0))
'''),
    ]


# ------------------------------------------------------------------------------------------------ numbering
def number_sections(cells):
    """Number the '## ' headings 0, 1, 2 ... in order (any old number is replaced)."""
    import re
    n = 0
    for cell in cells:
        if cell.cell_type == "markdown" and cell.source.startswith("## "):
            cell.source = re.sub(r"^## (\d+\. )?", f"## {n}. ", cell.source, count=1)
            n += 1
    return cells


# ------------------------------------------------------------------------------------------------ own words
def own_words_cells(intro, word_groups):
    """word_groups: [(label, words, reading if any text has them, reading if none)]. Needs my_events and my_cases."""
    return [
        md(f"""
## In the customer's own words

The rules read reason codes and counts. The customer's **own words** (what they typed into search, what they told
customer care) say what the numbers can't. {intro}
"""),
        code(f'''
WORD_GROUPS = {word_groups!r}

searched = my_events[my_events["event_type"] == "search"]
said = pd.concat([
    pd.DataFrame({{"at": searched["event_at"], "where": "search", "text": searched["search_term"]}}),
    pd.DataFrame({{"at": my_cases["opened_at"], "where": "care: " + my_cases["reason"], "text": my_cases["verbatim"]}}),
]).sort_values("at")
for label, words, hit, miss in WORD_GROUPS:
    said[label] = said["text"].str.lower().map(lambda t: [w for w in words if w in t])
    with_words = int((said[label].str.len() > 0).sum())
    extra_signals[f"own words: {{label}}"] = (f"{{with_words}} of {{len(said)}}", hit if with_words else miss)
with pd.option_context("display.max_colwidth", 200):
    display(said)
'''),
    ]


# ------------------------------------------------------------------------------------------------ campaign exposure
def exposure_cells(content_label, sessions_expr):
    """sessions_expr: Python expression giving the set of session ids that carry the use case's reason content."""
    return [
        md(f"""
## What brought the customer to the {content_label} content?

If the brand's own campaigns put the content in front of the customer, part of the "reason" evidence is the brand
talking, not the customer looking. We list every visit with how it started (organic search, newsletter, a social post)
and, for social posts, the post's theme and hashtags (Sprinklr).
"""),
        code(f'''
social_posts = pd.read_csv(CURATED / "intelligence" / "social_intelligence" / "social_post.csv", dtype=str)
social_posts["social_post_ref"] = "sprinklr.post_id:" + social_posts["social_post_id"]
visits = my_sessions.merge(social_posts[["social_post_ref", "platform", "signal_theme", "hashtags"]], on="social_post_ref", how="left")

reason_visits = {sessions_expr}
visits["reason_content"] = visits["session_id"].isin(reason_visits)
visits["brand_campaign"] = visits["campaign"].notna()
display(visits.sort_values("session_start_at")[["session_start_at", "traffic_medium", "traffic_source", "campaign", "platform",
                                                "signal_theme", "hashtags", "landing_page_path", "reason_content"]])

in_window = visits[visits["month"].isin(WINDOW) & visits["reason_content"]]
from_brand = int(in_window["brand_campaign"].sum())
print(f"window visits with {content_label} content: {{len(in_window)}}, of which started by a brand campaign: {{from_brand}}")
extra_signals["{content_label} visits the customer started (not a campaign)"] = (
    f"{{len(in_window) - from_brand}} of {{len(in_window)}}", "supports" if len(in_window) and from_brand < len(in_window) / 2 else "caution")
'''),
    ]


# ------------------------------------------------------------------------------------------------ other use cases
def neighbour_cells(use_case):
    return [
        md(f"""
## Other use cases: what else fires, and is {use_case} the better reading?

The same behaviour can feed several use cases. Golden scores all ten; here is every **personal** rule that fires for
this customer in another use case (market context left out: it fires for everyone in the market). Each one is an
alternative story we have to be able to reject, or accept.
"""),
        code('''
evidence = pd.read_csv(CURATED / "signals" / "hs_customer_evidence.csv", dtype=str)
my_evidence = evidence[evidence["customer_id"] == CUSTOMER_ID]
others = my_evidence[(my_evidence["use_case"] != USE_CASE) & (my_evidence["supports"] == "true")
                     & (my_evidence["is_counter_evidence"] == "false") & (my_evidence["evidence_source"] != "market")]
others = others.merge(hidden_signal[hidden_signal["customer_id"] == CUSTOMER_ID][["use_case", "use_case_name", "fit_level", "status"]], on="use_case")
with pd.option_context("display.max_colwidth", 110):
    display(others[["use_case", "use_case_name", "fit_level", "status", "evidence_code", "observed_value"]])

rivals = hidden_signal[(hidden_signal["customer_id"] == CUSTOMER_ID) & (hidden_signal["use_case"] != USE_CASE)
                       & (hidden_signal["status"] == "supported")]
extra_signals["another use case also supported"] = (", ".join(rivals["use_case"]) or "none", "caution" if len(rivals) else "clear")
'''),
    ]


# ------------------------------------------------------------------------------------------------ household
def household_cells():
    """The profile's household (a snapshot with valid_from), set against life events in the customer's own words (needs `said`)."""
    return [
        md("""
## The household: what the profile says, and when it was last updated

`profile_attribute` keeps the **current** value of each attribute and when it became valid: no history. A household
change in the baseline or window would be a life event (HS10), unless it was recorded the day the profile was created
(a new customer, not a change). A profile that hasn't changed for years, while the customer's own words describe a life
event, means the profile is out of date.
"""),
        code('''
profile = pd.read_csv(CURATED / "customer" / "profile_attribute.csv", dtype=str)
household = profile[(profile["customer_id"] == CUSTOMER_ID) & profile["attribute_name"].isin(["household_type", "household_size", "life_stage"])]
household = household[["attribute_name", "attribute_value", "valid_from", "source_field"]].copy()
household["months_unchanged"] = ((pd.Timestamp(claim["as_of_date"]) - pd.to_datetime(household["valid_from"].str[:10])).dt.days / 30.4).round(0)
display(household)

# a household recorded on the day the customer's profile was created is a new customer, not a change
profile_created = identity_map[(identity_map["customer_id"] == CUSTOMER_ID) & (identity_map["match_rule"] == "anchor")]["first_seen_at"].min()
set_at_creation = household["valid_from"].str[:10].eq(str(profile_created)[:10]).all()
changed_recently = household["valid_from"].str[:7].isin(BASELINE + WINDOW).any() and not set_at_creation
life_event_said = said["life event"].str.len().gt(0).any() if "life event" in said else False
print("profile created:", str(profile_created)[:10], "| household recorded at creation:", set_at_creation)
print("household changed in the baseline or window:", changed_recently, "| a life event in the customer's own words:", life_event_said)
if life_event_said and not changed_recently:
    extra_signals["profile household up to date"] = ("stale: own words describe a life event the profile doesn't show", "caution")
elif set_at_creation and household["valid_from"].str[:7].isin(BASELINE + WINDOW).any():
    extra_signals["profile household up to date"] = ("new profile in the period: 'household updated' rules read it as a change", "caution")
else:
    extra_signals["profile household up to date"] = ("no conflict", "clear")
'''),
    ]
