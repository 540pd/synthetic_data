"""Write one HS03 validation notebook per customer into use_case/HS03_validation/.

Every notebook has the same cells; only CUSTOMER_ID (and the title) differ. Edit the cells here, then rerun:

    .venv/bin/python use_case/HS03_validation/build_notebooks.py
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS03_validation/hs03_*.ipynb
"""
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

# The five customers at HS03 fit level 1 (the strongest) in golden customer_hidden_signal, by strength.
CUSTOMERS = [
    "cus_a46c4c28b49e56dd9f86eeed8850a382",
    "cus_9b066c1692e951fb8b5a83916fa93f1f",
    "cus_236c8fa06b5859b3a3c23eeabfbd4342",
    "cus_3cdf879def0959aaa5b037f5e712d838",
    "cus_38569c35d4c55ac68f079eb509a0475b",
]


def md(text):
    return nbformat.v4.new_markdown_cell(text.strip())


def code(text):
    return nbformat.v4.new_code_cell(text.strip())


def cells(customer_id, name):
    return [
        md(f"""
# HS03 validation: {name} (`{customer_id}`)

**HS03, "A new routine is taking hold":** the customer is privately trying on a new routine (here: a skincare
routine). They keep **coming back to learn** about it, week after week. On the product side they are **still
exploring**: trying new products, not yet rebuying the same ones. And they show **self-identification**: they declare
the routine, ask first-person "how do I start" questions, or an interest that began anonymously becomes a logged-in
customer. Keep out: "skincare is trending" is not the answer. HS03 needs repeated behaviour by one person.
Not HS03: a routine that already existed (settled repeat buying, or the same routine in the baseline), or trial products
sent back because they didn't suit.

**What this notebook proves**

1. Golden says this customer carries HS03. That is the claim.
2. We rebuild every piece of evidence ourselves, with plain pandas, from the **curated domain tables** (web visits and
   events, orders, order lines, products, profile). We don't read the pipeline's signal tables to do it.
3. We check each HS03 rule, rule out the counter-evidence, and look at the other use cases.
4. We compare our numbers with the pipeline's signal tables: they must match.
5. Last, a blind check against the answer key, which the pipeline never reads.

Run it from anywhere inside the repo. It only reads files.
"""),
        md("## 0. Setup"),
        code(f'''
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CUSTOMER_ID = "{customer_id}"

# Find the repo root: the folder that holds data/curated
repo = Path.cwd()
while not (repo / "data" / "curated").exists():
    if repo == repo.parent:
        raise RuntimeError("Open this notebook from inside the cdf repo")
    repo = repo.parent

CURATED = repo / "data" / "curated"
GOLDEN = repo / "data" / "golden"

pd.set_option("display.max_columns", 50)
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 100)
'''),
        md("""
## 1. Golden's claim

`golden/customer_hidden_signal` holds one row per customer and use case. This is what we are going to test.
"""),
        code('''
hidden_signal = pd.read_csv(GOLDEN / "customer_hidden_signal.csv", dtype=str)
claim = hidden_signal[(hidden_signal["customer_id"] == CUSTOMER_ID) & (hidden_signal["use_case"] == "HS03")].iloc[0]

claim[["use_case_name", "fit_level", "fit_tier", "status", "confidence", "groups_met", "sources_fired", "signals_fired",
       "shift_evidence", "reason_evidence", "strengtheners_fired", "disqualifiers_fired", "context_evidence",
       "strength", "recent_reading"]].to_frame("golden says")
'''),
        md("""
The signal compares two periods of three months each: the **baseline** (before) and the **window** (now). Both are
counted back from the data's as-of date.
"""),
        code('''
as_of = pd.Period(claim["as_of_date"], freq="M")
WINDOW = [str(as_of - k) for k in (3, 2, 1)]      # the 3 full months before the as-of month
BASELINE = [str(as_of - k) for k in (6, 5, 4)]    # the 3 months before that

print("as of:   ", claim["as_of_date"])
print("baseline:", BASELINE)
print("window:  ", WINDOW)
'''),
        md("""
## 2. Who is this customer, and is all the evidence really theirs?

For HS03 the identity links matter twice. They tie the evidence to one person, and they are evidence themselves: a
browser that read about the routine **before** logging in was later linked to this known customer.
"""),
        code('''
customer_360 = pd.read_csv(GOLDEN / "customer_360.csv", dtype=str)
me = customer_360[customer_360["customer_id"] == CUSTOMER_ID].iloc[0]
me[["full_name", "age_band", "state_code", "customer_type", "loyalty_tier", "first_order_at", "orders_lifetime",
    "spend_lifetime", "top_category", "has_web_login", "browser_count", "identifier_count"]].to_frame("customer_360")
'''),
        code('''
identity_map = pd.read_csv(CURATED / "customer" / "customer_identity_map.csv", dtype=str)
my_ids = identity_map[identity_map["customer_id"] == CUSTOMER_ID].copy()
my_ids["match_confidence"] = my_ids["match_confidence"].astype(float)

my_ids.groupby(["id_namespace", "match_rule"]).agg(
    ids=("id_value", "count"),
    lowest_confidence=("match_confidence", "min"),
    first_seen=("first_seen_at", "min"),
)
'''),
        md("## 3. Web visits, rebuilt from curated sessions and events"),
        md("""
We take every web visit tied to a customer from `digital_session`, and its events from `digital_event`. Each content page
has a topic, and the topic catalogue maps topics to themes; the routine's theme is **`self_care`** (skincare and
sun-care).

For each visit we work out:

- **anonymous**: no event in the visit carries a login (the visit was tied to the customer later, through the browser);
- **self-care**: the visit touched self-care content. We note its calendar week, because HS03 looks for learning
  **spread over weeks**, not one burst;
- **beginner views**, **question-like searches**, and whether it **came from a Sprinklr self-care post**.

We build this for **all** customers, so we can see how unusual this customer is.
"""),
        code('''
sessions = pd.read_csv(CURATED / "engagement" / "digital_session.csv", dtype=str)
events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", dtype=str)
topic_catalog = pd.read_csv(repo / "data_model" / "domain_model" / "engagement" / "content_topic_catalog.csv", dtype=str)
social_posts = pd.read_csv(CURATED / "intelligence" / "social_intelligence" / "social_post.csv", dtype=str)

sessions = sessions[sessions["customer_id"].notna()].copy()
sessions["month"] = sessions["session_start_at"].str[:7]                    # a visit counts in the month it started
start = pd.to_datetime(sessions["session_start_at"].str[:10])
sessions["iso_week"] = start.dt.isocalendar()["year"].astype(str) + "-W" + start.dt.isocalendar()["week"].astype(str).str.zfill(2)

events = events[events["session_id"].isin(sessions["session_id"])]
CONTENT_GROUPS = ["inspiration", "nutrition", "recipes", "occasions", "sustainability"]
QUESTION_WORDS = {"is", "how", "can", "what", "why", "should", "does", "which"}


def is_question(term):
    words = str(term).lower().split() if pd.notna(term) else []
    return len(words) >= 4 or (len(words) > 0 and words[0] in QUESTION_WORDS)


events = events.merge(topic_catalog[["content_topic", "signal_theme"]], on="content_topic", how="left")
is_content = events["content_group"].isin(CONTENT_GROUPS)
events["has_login"] = events["login_ref"].notna()
events["is_self_care"] = is_content & (events["signal_theme"] == "self_care")
events["is_beginner_view"] = is_content & (events["event_type"] == "page_view") & (events["content_level"] == "beginner")
events["is_question_search"] = (events["event_type"] == "search") & events["search_term"].map(is_question)

per_visit = events.groupby("session_id")[["has_login", "is_self_care"]].max().join(
    events.groupby("session_id")[["is_beginner_view", "is_question_search"]].sum())
sessions = sessions.merge(per_visit, on="session_id", how="left")
sessions[["has_login", "is_self_care"]] = sessions[["has_login", "is_self_care"]].fillna(False)
sessions[["is_beginner_view", "is_question_search"]] = sessions[["is_beginner_view", "is_question_search"]].fillna(0)
sessions["is_anonymous"] = ~sessions["has_login"]

self_care_post_refs = "sprinklr.post_id:" + social_posts[social_posts["signal_theme"] == "self_care"]["social_post_id"]
sessions["from_self_care_post"] = sessions["social_post_ref"].isin(self_care_post_refs)

print(len(sessions), "visits of", sessions["customer_id"].nunique(), "customers")
'''),
        md("This customer's visits:"),
        code('''
my_sessions = sessions[sessions["customer_id"] == CUSTOMER_ID].sort_values("session_start_at")
my_sessions[["session_start_at", "iso_week", "identity_level", "is_anonymous", "is_self_care", "is_beginner_view",
             "is_question_search", "from_self_care_post", "traffic_source", "landing_page_path"]]
'''),
        md("""
Now one row per month. **Self-care weeks** = the number of different calendar weeks with a self-care visit (counted per
month, then added up over the period).
"""),
        code('''
def web_monthly(visits):
    by_month = visits.groupby(["customer_id", "month"]).agg(
        sessions=("session_id", "count"),
        anonymous_sessions=("is_anonymous", "sum"),
        beginner_content_views=("is_beginner_view", "sum"),
        natural_language_searches=("is_question_search", "sum"),
        self_care_post_sessions=("from_self_care_post", "sum"),
    )
    weeks = visits[visits["is_self_care"]].groupby(["customer_id", "month"])["iso_week"].nunique().rename("self_care_weeks")
    return by_month.join(weeks).fillna(0).reset_index()


web = web_monthly(sessions)
web[web["customer_id"] == CUSTOMER_ID]
'''),
        code('''
mine = web[web["customer_id"] == CUSTOMER_ID].drop(columns="customer_id").set_index("month").reindex(BASELINE + WINDOW, fill_value=0)
mine["logged_in_sessions"] = mine["sessions"] - mine["anonymous_sessions"]

fig, axes = plt.subplots(1, 2, figsize=(12, 3.5))
mine[["anonymous_sessions", "logged_in_sessions"]].plot(kind="bar", stacked=True, ax=axes[0], color=["#bbbbbb", "#1f77b4"])
axes[0].set_title("Visits per month: anonymous vs logged in")
mine[["self_care_weeks", "beginner_content_views"]].plot(kind="bar", ax=axes[1], color=["#9467bd", "#ff7f0e"])
axes[1].set_title("Self-care weeks and beginner views per month")
for ax in axes:
    ax.axvspan(2.5, 5.5, color="grey", alpha=0.12)
    ax.set_xlabel("")
plt.tight_layout()
plt.show()
'''),
        md("""
## 4. Period totals

Sum each customer's months into a baseline and a window total. A share (anonymous visits / all visits) needs at least
3 visits underneath it; with fewer it is left empty.
"""),
        code('''
customers = web["customer_id"].unique()


def web_period(months):
    totals = web[web["month"].isin(months)].groupby("customer_id").sum(numeric_only=True).reindex(customers, fill_value=0)
    totals["anonymous_session_share"] = (totals["anonymous_sessions"] / totals["sessions"]).where(totals["sessions"] >= 3).round(4)
    return totals


web_baseline = web_period(BASELINE)
web_window = web_period(WINDOW)
wb, ww = web_baseline.loc[CUSTOMER_ID], web_window.loc[CUSTOMER_ID]
pd.DataFrame({"baseline": wb, "window": ww})
'''),
        code('''
def check(name, value, rule, passes):
    return {"check": name, "value": value, "rule": rule, "passes": bool(passes)}
'''),
        md("""
## 5. Must-have 1, repeated learning over time

Rule: self-care content in at least **3 different weeks** of the window. One burst of reading is curiosity; coming back
week after week is a routine forming.
"""),
        code('''
m1 = pd.DataFrame([check("window self-care weeks", ww["self_care_weeks"], ">= 3", ww["self_care_weeks"] >= 3)])
repeated_learning = m1["passes"].all()

readers = web_window["self_care_weeks"][web_window["self_care_weeks"] > 0]
print(f"{len(readers)} customers read self-care content in the window; this customer's {ww['self_care_weeks']:.0f} weeks "
      f"is more than {(readers < ww['self_care_weeks']).mean():.0%} of them")
print(f"baseline self-care weeks: {wb['self_care_weeks']:.0f} -> window: {ww['self_care_weeks']:.0f}")
print("M1 repeated learning:", repeated_learning)
m1
'''),
        md("The self-care visits, week by week, with the pages read:"),
        code('''
my_events = events[events["session_id"].isin(my_sessions["session_id"])].merge(
    my_sessions[["session_id", "month", "iso_week"]], on="session_id")
my_events[my_events["is_self_care"] & (my_events["event_type"] == "page_view")].sort_values("event_at")[
    ["iso_week", "event_at", "content_topic", "content_level", "page_path"]]
'''),
        md("## 6. Purchases, rebuilt from curated orders"),
        md("""
From `sales_order`, `sales_order_line` and `product`. We keep purchases that weren't cancelled and use the product the
customer **chose** (not a substitute shipped in its place). For every line we ask two questions about the customer's
**whole** history:

- is this the **first time** they bought this sub-brand? (a new sub-brand: exploring)
- did they buy this **exact SKU** in an earlier order? (a repeat line: settling)
"""),
        code('''
orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str)
products = pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str)

my_orders = orders[(orders["customer_id"] == CUSTOMER_ID) & (orders["order_status"] != "cancelled")].copy()
my_orders["month"] = my_orders["ordered_at"].str[:7]

lines["chosen_product_id"] = lines["ordered_product_id"].fillna(lines["product_id"])
lines["quantity"] = lines["quantity"].astype(float)                 # negative on returns and credits
my_all_lines = (
    lines[["order_id", "chosen_product_id", "quantity"]]
    .merge(my_orders[["order_id", "ordered_at", "month", "order_type", "return_reason"]], on="order_id")
    .merge(products[["product_id", "sku", "product_name", "brand", "sub_brand", "category", "pack_size"]],
           left_on="chosen_product_id", right_on="product_id")
    .sort_values("ordered_at")
)

my_purchases = my_all_lines[my_all_lines["order_type"] == "sale"].copy()
first_sku_order = my_purchases.groupby("sku")["ordered_at"].min()
first_sub_brand_order = my_purchases.groupby("sub_brand")["ordered_at"].min()
my_purchases["is_repeat_sku"] = my_purchases["ordered_at"] > my_purchases["sku"].map(first_sku_order)
my_purchases["is_first_sub_brand_order"] = my_purchases["ordered_at"] == my_purchases["sub_brand"].map(first_sub_brand_order)

my_purchases[["ordered_at", "month", "product_name", "category", "sub_brand", "pack_size", "quantity", "is_first_sub_brand_order", "is_repeat_sku"]]
'''),
        md("""
Returns matter for HS03 too: a trial product sent back because it **didn't suit** the person (`did_not_suit`,
`skin_reaction`, `changed_mind`) means the exploration is not turning into a routine. Refunds for out-of-stock items
are not returns of a choice, so they are left out.
"""),
        code('''
PREFERENCE_REASONS = ["did_not_suit", "skin_reaction", "changed_mind"]
my_returns = my_all_lines[my_all_lines["order_type"].isin(["return", "credit"]) & (my_all_lines["return_reason"] != "out_of_stock")].copy()
my_returns["preference_returned_units"] = -my_returns["quantity"] * my_returns["return_reason"].isin(PREFERENCE_REASONS)
my_returns[["ordered_at", "order_type", "return_reason", "product_name", "category", "quantity"]]
'''),
        code('''
def orders_period(months):
    purchases = my_purchases[my_purchases["month"].isin(months)]
    returns = my_returns[my_returns["month"].isin(months)]
    net_lines = my_all_lines[my_all_lines["month"].isin(months) & (my_all_lines["return_reason"] != "out_of_stock")]
    return pd.Series({
        "new_sub_brands": purchases[purchases["is_first_sub_brand_order"]]["sub_brand"].nunique(),
        "repeat_sku_lines": int(purchases["is_repeat_sku"].sum()),
        "preference_returned_units": returns["preference_returned_units"].sum(),
        "beauty_units": net_lines[net_lines["category"] == "beauty"]["quantity"].sum(),
    })


ob, ow = orders_period(BASELINE), orders_period(WINDOW)
pd.DataFrame({"baseline": ob, "window": ow})
'''),
        md("""
## 7. Must-have 2, the product side is still open

Rule: at least **2 new sub-brands** tried in the window, and **no** repeat of an earlier SKU. The customer is exploring
the routine's products, not yet loyal to any of them.
"""),
        code('''
m2 = pd.DataFrame([
    check("window new sub-brands", ow["new_sub_brands"], ">= 2", ow["new_sub_brands"] >= 2),
    check("window repeat-SKU lines", ow["repeat_sku_lines"], "< 1", ow["repeat_sku_lines"] < 1),
])
exploratory = m2["passes"].all()
print("M2 product side open:", exploratory)
m2
'''),
        md("""
## 8. Must-have 3, self-identification

Any one of three is enough:

- **declared**: the customer told us, in the preference centre, that they are building a skincare routine (in the window);
- **identity progression**: at least half the baseline visits were anonymous, and fewer than half in the window. The
  interest began before the customer logged in and became a known customer's, so we can watch it progress;
- **first-person questions**: question-like searches in the window, alongside self-care visits.
"""),
        code('''
attributes = pd.read_csv(CURATED / "customer" / "profile_attribute.csv", dtype=str)
my_prefs = attributes[(attributes["customer_id"] == CUSTOMER_ID) & (attributes["attribute_name"] == "declared_preference")]
display(my_prefs[["attribute_value", "valid_from", "source_system", "source_field"]])

declared_in_window = set(my_prefs[my_prefs["valid_from"].str[:7].isin(WINDOW)]["attribute_value"])
declared_routine = "skincare_routine" in declared_in_window
'''),
        code('''
searches = my_events[(my_events["event_type"] == "search") & my_events["month"].isin(WINDOW)]
display(searches[["event_at", "search_term", "is_question_search"]])

m3 = pd.DataFrame([
    check("declared skincare routine in the window", sorted(declared_in_window), "has skincare_routine", declared_routine),
    check("identity progression: anonymous share", f"{wb['anonymous_session_share']} -> {ww['anonymous_session_share']}",
          "baseline >= 0.5 and window < 0.5",
          pd.notna(wb["anonymous_session_share"]) and pd.notna(ww["anonymous_session_share"])
          and wb["anonymous_session_share"] >= 0.5 and ww["anonymous_session_share"] < 0.5),
    check("first-person questions", f"{ww['natural_language_searches']:.0f} questions, {ww['self_care_weeks']:.0f} self-care weeks",
          ">= 1 and >= 1", ww["natural_language_searches"] >= 1 and ww["self_care_weeks"] >= 1),
], index=["HS03_PROFILE_DECLARED_ROUTINE", "HS03_IDENTITY_PROGRESSION", "HS03_WEB_QUESTIONS"])
identity_progression, web_questions = m3.loc["HS03_IDENTITY_PROGRESSION", "passes"], m3.loc["HS03_WEB_QUESTIONS", "passes"]
self_identification = m3["passes"].any()
print("M3 self-identification:", self_identification)
m3
'''),
        md("""
## 9. Strengtheners

These don't decide HS03, but they add weight: arriving from a Sprinklr post about self-care routines, and reading
beginner content.
"""),
        code('''
strengtheners = pd.DataFrame([
    check("window visits from a self-care post", ww["self_care_post_sessions"], ">= 1", ww["self_care_post_sessions"] >= 1),
    check("window beginner content views", ww["beginner_content_views"], ">= 2", ww["beginner_content_views"] >= 2),
], index=["HS03_WEB_FROM_SELF_CARE_POST", "HS03_WEB_BEGINNER_CONTENT"])
strengtheners
'''),
        md("""
## 10. Counter-evidence: what HS03 must not be

Each of these would explain the behaviour another way. All three must be **false**.
"""),
        code('''
counters = pd.DataFrame([
    check("settled: repeat-buying the same SKUs while reading self-care", f"{ow['repeat_sku_lines']} repeat lines, {ww['self_care_weeks']:.0f} weeks",
          ">= 3 and >= 1", ow["repeat_sku_lines"] >= 3 and ww["self_care_weeks"] >= 1),
    check("trials sent back because they didn't suit", ow["preference_returned_units"], ">= 2", ow["preference_returned_units"] >= 2),
    check("already established in the baseline", f"{wb['self_care_weeks']:.0f} weeks, {ob['beauty_units']:.0f} beauty units",
          ">= 3 and >= 2", wb["self_care_weeks"] >= 3 and ob["beauty_units"] >= 2),
], index=["HS03_COUNTER_SETTLED_REPEAT", "HS03_COUNTER_TRIAL_RETURNED", "HS03_COUNTER_ESTABLISHED"])
no_counter_evidence = not counters["passes"].any()
print("no counter-evidence:", no_counter_evidence)
counters
'''),
        md("""
## 11. Market context: a tailwind, not proof

Google Trends shows beginner and routine searches rising in the customer's market. That is about the market, not about
this person, so it never counts towards the decision ("skincare is trending" is exactly the answer HS03 must not give).
"""),
        code('''
print("context:", claim["context_evidence"], "| market tailwind:", claim["has_market_tailwind"])
'''),
        md("""
## 12. Could it be another use case?

The neighbours: **HS08** (the routine existed before and lapsed, so this would be a restart), **HS06** (a niche
behaviour led by social validation rather than self-identification), **HS10** (a life event drives the routine).
Golden scores every use case; HS03 should be this customer's primary reading.
"""),
        code('''
mine_all = hidden_signal[hidden_signal["customer_id"] == CUSTOMER_ID]
mine_all[["use_case", "use_case_name", "fit_level", "status", "is_primary_reading", "is_alternative_reading", "disqualifiers_fired"]]
'''),
        md("""
## 13. Do our numbers match the pipeline's?

We rebuilt everything above without the pipeline's signal code. Now we compare with what it wrote:

- `curated/signals/customer_signal_change`: the indicator values per period;
- `curated/signals/hs_customer_evidence`: whether each HS03 rule fired.
"""),
        code('''
signal_change = pd.read_csv(CURATED / "signals" / "customer_signal_change.csv", dtype=str)
pipeline = signal_change[signal_change["customer_id"] == CUSTOMER_ID].set_index("indicator_code")

ours = pd.DataFrame({
    "self_care_weeks": [wb["self_care_weeks"], ww["self_care_weeks"]],
    "beginner_content_views": [wb["beginner_content_views"], ww["beginner_content_views"]],
    "web_natural_language_searches": [wb["natural_language_searches"], ww["natural_language_searches"]],
    "web_social_self_care_post_sessions": [wb["self_care_post_sessions"], ww["self_care_post_sessions"]],
    "anonymous_session_share": [wb["anonymous_session_share"], ww["anonymous_session_share"]],
    "new_sub_brands": [ob["new_sub_brands"], ow["new_sub_brands"]],
    "repeat_sku_lines": [ob["repeat_sku_lines"], ow["repeat_sku_lines"]],
    "preference_returned_units": [ob["preference_returned_units"], ow["preference_returned_units"]],
    "beauty_units": [ob["beauty_units"], ow["beauty_units"]],
}, index=["baseline_ours", "window_ours"]).T.astype(float)

compare = ours.join(pipeline[["baseline_value", "window_value"]].astype(float))


def same(a, b):
    """Equal within rounding, or both empty."""
    return ((a - b).abs() < 1e-4) | (a.isna() & b.isna())


compare["matches"] = same(compare["baseline_ours"], compare["baseline_value"]) & same(compare["window_ours"], compare["window_value"])
compare
'''),
        code('''
evidence = pd.read_csv(CURATED / "signals" / "hs_customer_evidence.csv", dtype=str)
pipeline_rules = evidence[(evidence["customer_id"] == CUSTOMER_ID) & (evidence["use_case"] == "HS03")].set_index("evidence_code")

our_rules = pd.Series({
    "HS03_WEB_REPEATED_LEARNING": repeated_learning,
    "HS03_ORD_EXPLORATORY": exploratory,
    **m3["passes"].to_dict(),
    **strengtheners["passes"].to_dict(),
    **counters["passes"].to_dict(),
}, name="fires_ours")

rules = pipeline_rules[["evidence_source", "is_counter_evidence", "supports"]].join(our_rules, how="left")
rules["fires_pipeline"] = rules["supports"] == "true"
rules["matches"] = rules["fires_ours"].isna() | (rules["fires_ours"].astype("boolean") == rules["fires_pipeline"])
rules["note"] = rules["fires_ours"].isna().map({True: "market context, not recomputed", False: ""})
rules[["evidence_source", "is_counter_evidence", "fires_ours", "fires_pipeline", "matches", "note"]]
'''),
        md("## 14. Verdict"),
        code('''
personal_sources = set()
if repeated_learning or web_questions:
    personal_sources.add("web")
if exploratory:
    personal_sources.add("orders")
if declared_routine:
    personal_sources.add("profile")
if identity_progression:
    personal_sources.add("identity")

verdict = pd.DataFrame([
    check("M1 repeated learning over time", repeated_learning, "required", repeated_learning),
    check("M2 product side still open", exploratory, "required", exploratory),
    check("M3 self-identification", ", ".join(m3.index[m3["passes"]]), "required", self_identification),
    check("no counter-evidence", ", ".join(counters.index[counters["passes"]]) or "none fired", "required", no_counter_evidence),
    check("independent personal sources", ", ".join(sorted(personal_sources)), ">= 2 (brief §5)", len(personal_sources) >= 2),
    check("our numbers match the pipeline", f"{compare['matches'].sum()}/{len(compare)} values, {rules['matches'].sum()}/{len(rules)} rules", "all",
          compare["matches"].all() and rules["matches"].all()),
])
proven = verdict["passes"].all()
display(verdict)
print(f"HS03 proven from curated data: {proven}")
print(f"Golden says: status {claim['status']}, fit level {claim['fit_level']} ({claim['fit_tier']}); primary reading: {claim['is_primary_reading']}")
'''),
        md("""
## 15. Blind check against the answer key

The generator wrote an answer key (`data/seed/seed_manifest.csv`) saying which profile each person was built from. The
pipeline never reads it. We read it only now, after the verdict, to see whether the evidence led to the right answer.
"""),
        code('''
answer_key = pd.read_csv(repo / "data" / "seed" / "seed_manifest.csv", dtype=str)
truth = answer_key[(answer_key["source_object"] == "Contact") & (answer_key["source_id"] == me["anchor_value"])]
display(truth[["profile_id", "profile_user", "notes", "use_case", "seed_role", "alternative_use_case"]])
print("built as an HS03 positive:", (truth["use_case"] == "HS03").any() and (truth["seed_role"] == "positive").any())
'''),
    ]


def main():
    c360 = pd.read_csv(REPO / "data" / "golden" / "customer_360.csv", dtype=str).set_index("customer_id")
    for old in HERE.glob("hs03_*.ipynb"):
        old.unlink()
    for rank, customer_id in enumerate(CUSTOMERS, 1):
        name = c360.loc[customer_id, "full_name"]
        nb = nbformat.v4.new_notebook()
        nb.cells = cells(customer_id, name)
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        path = HERE / f"hs03_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
