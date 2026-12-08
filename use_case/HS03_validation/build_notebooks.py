"""Write one HS03 validation notebook per customer into use_case/HS03_validation/.

Every notebook has the same cells; only CUSTOMER_ID (and the title) differ. Edit the cells here, then rerun:

    .venv/bin/python use_case/HS03_validation/build_notebooks.py        # all five, or e.g. `... build_notebooks.py 1`
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS03_validation/hs03_*.ipynb
"""
import sys
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import validation_cells as shared  # noqa: E402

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
    return assemble(base_cells(customer_id, name), customer_id)


def base_cells(customer_id, name):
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
4. We go beyond the rules: whether the learning grew, the whole product journey (returns and rebuys after the window
   included), one timeline across every source, the customer's own words, the household, campaign exposure, the other
   use cases, the recent reading and robustness.
5. We compare our numbers with the pipeline's signal tables: they must match.
6. Last, a blind check against the answer key, which the pipeline never reads.

Run it from anywhere inside the repo. It only reads files.
"""),
        md("## 0. Setup"),
        code(f'''
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CUSTOMER_ID = "{customer_id}"
USE_CASE = "HS03"
extra_signals = {{}}      # evidence beyond the pipeline's rules, for the scorecard at the end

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
    **market_rules["holds"].to_dict(),
}, name="fires_ours")

rules = pipeline_rules[["evidence_source", "is_counter_evidence", "supports"]].join(our_rules, how="left")
rules["fires_pipeline"] = rules["supports"] == "true"
rules["matches"] = rules["fires_ours"].isna() | (rules["fires_ours"].astype("boolean") == rules["fires_pipeline"])
rules["note"] = rules["fires_ours"].isna().map({True: "no market data", False: ""})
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


# ------------------------------------------------------------------------------------------------ HS03 sections
def growth_cells():
    return [
        md("""
## Did the learning grow, or was it already there?

Must-have 1 checks the **level** in the window (3+ self-care weeks), not growth. A routine *taking hold* should show
more learning than before. We compare each self-care reader's weeks, baseline against window.
"""),
        code('''
learning = pd.DataFrame({"baseline": web_baseline["self_care_weeks"], "window": web_window["self_care_weeks"]})
learning = learning[(learning["baseline"] > 0) | (learning["window"] > 0)]
learning["change"] = learning["window"] - learning["baseline"]
my_change = ww["self_care_weeks"] - wb["self_care_weeks"]
print(f"self-care weeks {wb['self_care_weeks']:.0f} -> {ww['self_care_weeks']:.0f} (change {my_change:+.0f}); "
      f"{len(learning)} customers read self-care content in either period; this change is larger than {(learning['change'] < my_change).mean():.0%} of theirs")
print("golden strength (growth in self-care reading, 0-1):", claim["strength"])

ax = learning["change"].plot(kind="hist", bins=range(int(learning["change"].min()) - 1, int(learning["change"].max()) + 2),
                             figsize=(7, 3), color="lightgrey", edgecolor="grey")
ax.axvline(my_change, color="red", linewidth=2, label="this customer")
ax.set_title("Change in self-care weeks, window minus baseline")
ax.legend()
plt.tight_layout()
plt.show()
extra_signals["learning grew over the baseline"] = (f"{wb['self_care_weeks']:.0f} -> {ww['self_care_weeks']:.0f}", "supports" if my_change >= 2 else "caution")
'''),
    ]


def journey_cells():
    return [
        md("""
## The product journey: every skincare product, kept, rebought or sent back

The rules read the window only. A routine taking hold shows in what happens **next**: does a product get bought
again (the routine settling on it), or go back (it didn't suit)? We list every beauty product across the customer's
whole history up to the as-of date, after the window included.
"""),
        code('''
beauty = my_all_lines[(my_all_lines["category"] == "beauty") & (my_all_lines["ordered_at"].str[:10] <= claim["as_of_date"])].copy()
beauty["period"] = beauty["month"].map(lambda m: "baseline" if m in BASELINE else "window" if m in WINDOW else "after" if m > WINDOW[-1] else "before")
beauty["bought"] = beauty["quantity"].where(beauty["order_type"] == "sale", 0)
beauty["returned"] = -beauty["quantity"].where(beauty["order_type"] != "sale", 0)
journey = beauty.groupby(["sub_brand", "product_name"]).agg(
    first_bought=("ordered_at", "min"), last_activity=("ordered_at", "max"),
    orders=("order_id", lambda o: beauty.loc[o.index][beauty.loc[o.index, "order_type"] == "sale"]["order_id"].nunique()),
    bought=("bought", "sum"), returned=("returned", "sum"),
    return_reasons=("return_reason", lambda r: ", ".join(sorted(set(r.dropna())))),
).sort_values("first_bought")
journey["first_bought"] = journey["first_bought"].str[:10]
journey["last_activity"] = journey["last_activity"].str[:10]
with pd.option_context("display.max_colwidth", 70):
    display(journey)
with pd.option_context("display.max_colwidth", 70):
    display(beauty[["ordered_at", "period", "order_type", "product_name", "quantity", "return_reason"]])

after = beauty[beauty["period"] == "after"]
rebought_after = int((after["order_type"] == "sale").sum())
returned_after = after[after["order_type"] != "sale"]
did_not_suit_after = int(returned_after["return_reason"].isin(PREFERENCE_REASONS).sum())
print(f"after the window: {rebought_after} beauty purchase lines, {len(returned_after)} return lines ({did_not_suit_after} because it didn't suit)")
extra_signals["after the window: trial sent back"] = (f"{did_not_suit_after} line(s)", "caution" if did_not_suit_after else "clear")
extra_signals["products bought more than once (ever)"] = (f"{int((journey['orders'] > 1).sum())} of {len(journey)}", "neutral")
'''),
    ]


def care_cells():
    return [
        md("""
## Customer care: what the customer asked or reported

HS03's rules don't read customer care. Questions about how to use a product, or reports of a reaction, tell us how
the trial is going.
"""),
        code('''
cases = pd.read_csv(CURATED / "engagement" / "service_case.csv", dtype=str)
my_cases = cases[cases["customer_id"] == CUSTOMER_ID].sort_values("opened_at")
with pd.option_context("display.max_colwidth", 160):
    display(my_cases[["opened_at", "channel", "case_type", "reason_category", "reason", "product_sku", "status", "verbatim"]])
'''),
    ]


def robustness_cells():
    return [
        md("""
## Robustness: how close to the edge is each must-have?

Must-have 1 needs 3 self-care weeks: how many spare weeks does the customer have? Must-have 2 needs 2 new sub-brands and
no repeat: we drop each window order in turn and recheck it.
"""),
        code('''
print(f"M1: {ww['self_care_weeks']:.0f} self-care weeks against 3 needed (spare: {ww['self_care_weeks'] - 3:.0f})")

window_orders = my_purchases[my_purchases["month"].isin(WINDOW)]["order_id"].unique()
drops = []
for order_id in window_orders:
    kept = my_purchases[my_purchases["order_id"] != order_id]
    first_sub = kept.groupby("sub_brand")["ordered_at"].min()
    first_sku = kept.groupby("sku")["ordered_at"].min()
    in_window = kept[kept["month"].isin(WINDOW)]
    new_subs = in_window[in_window["ordered_at"] == in_window["sub_brand"].map(first_sub)]["sub_brand"].nunique()
    repeats = int((in_window["ordered_at"] > in_window["sku"].map(first_sku)).sum())
    drops.append({"dropped order": my_purchases[my_purchases["order_id"] == order_id]["ordered_at"].iloc[0][:10],
                  "new sub-brands": new_subs, "repeat lines": repeats, "M2 still holds": new_subs >= 2 and repeats < 1})
drops = pd.DataFrame(drops)
holds = int(drops["M2 still holds"].sum())
print(f"M2 still holds with any one window order removed: {holds} of {len(drops)}")
extra_signals["robustness: M1 spare weeks, M2 drop any one order"] = (
    f"{ww['self_care_weeks'] - 3:.0f} spare; M2 holds {holds}/{len(drops)}",
    "supports" if ww["self_care_weeks"] > 3 and holds == len(drops) else "caution")
drops
'''),
    ]


HS03_WORDS = [
    ("starting out", ["beginner", "start", "first", "how do i", "how to", "routine", "what order", "which"], "supports", "neutral"),
    ("didn't suit", ["reaction", "irritat", "rash", "breakout", "didn't suit", "did not suit", "sensitive", "burn"], "caution", "clear"),
    ("life event", ["wedding", "new job", "pregnan", "baby", "moved", "turned 30", "turned 40", "retired"], "caution", "clear"),
]


# ------------------------------------------------------------------------------------------------ per-customer notes
NOTES = {}      # customer_id -> {"story" | "journey" | "own_words" | "household" | "exposure" | "neighbours" | "recent" | "conclusion": markdown}

NOTES["cus_a46c4c28b49e56dd9f86eeed8850a382"] = {
    "journey": """
**Two serums, and neither stayed.** The retinol serum (10 Sep) was bought **again** on 2 Nov and returned six days
later as *did not suit*. The hyaluronic serum (9 Oct) was refunded the next day because it was **out of stock**: she
never received it. Of the two products in her window, one she never had and the other she eventually sent back.
""",
    "story": """
**Reading the timeline (Michelle Murphy).** From an anonymous reader to a customer, then a wobble:

| When | What happened | What it means |
| --- | --- | --- |
| Jun–Jul | four visits **before she had an account**, all reading beginner sun-care and routine basics; two came from Neutrogena influencer posts | the interest starts anonymously |
| 1 Aug | her profile is created (single, young professional) | becomes a known customer |
| 13–26 Aug | logged in: *how to reapply sunscreen*, *how to layer a serum* | learning how |
| 6 Sep | declares a **skincare routine** | self-identification |
| 10 Sep | first order: a **retinol serum**, straight from an X post | |
| 28 Sep | searches **"is a simple skincare routine enough"** | the beginner's doubt |
| 9–10 Oct | orders a **hyaluronic serum** (again from an X post); refunded next day: out of stock | the second product never arrives |
| 1 Nov | searches **"how to start a skincare routine"** | back to the start, two months in |
| 2 Nov, 8 Nov | buys the retinol serum **again**, then returns it: *did not suit* | the trial fails |
| 20 Nov | reads *start a simple skincare routine* | starting over |

What she reads is mostly **sun care** (daily sun-care, how to reapply sunscreen); what she buys is **serums**. She never
buys a sunscreen, unlike 28 of the 33 customers golden supports for HS03.
""",
    "own_words": """
**What she said.** Two searches, both a beginner's: *"is a simple skincare routine enough"* (28 Sep) and *"how to start a
skincare routine"* (1 Nov). The second comes two months after she declared the routine, and the day before she rebuys
the serum she returns a week later. She is still at the start. There are no care cases.
""",
    "household": """
**A new profile, not a life event.** Her household (*single*, one person) is dated 1 Aug, the day her profile was
created. HS10's must-have *household updated* and HS07's strengthener both read that as a change in who she buys for.
It isn't: she just became a known customer. Across all customers, 15 of the 50 for whom HS10's household rule fires
are new profiles like hers.
""",
    "exposure": """
**Learning: her own. Buying: the brand's.** Four of her six window visits to self-care content came from Google. But
both window **orders** came straight from Neutrogena posts on X (*#suncare*): she arrived on the shop from the post and
bought. The reading is self-driven; the purchases are campaign-led.
""",
    "neighbours": """
**HS08 is the reading to watch.** HS08 (*an aspiration is hard to sustain*) sits at level 7 with *return to basics*
(beginner content) and her content reading holding. Since November she fits it better: the trial serum went back, and
she is reading *how to start* again. If the routine doesn't restart, HS08, not HS03, will describe her.

HS10 (level 8) fires only because of the new-profile household (above). HS01, HS06 and HS09 fire on generic web
evidence (questions, product views) and sit at level 9–10.
""",
    "recent": """
**"Not seen", and for a real reason.** The recent reading wants her product groups per order to rise, but she has only
three orders, too few for a usual. Her self-care reading is *steady*. The real recent news is in the product journey
above: rebuy, then *did not suit*. The recent reading doesn't look at returns.
""",
    "conclusion": """
## Analyst's conclusion: Michelle Murphy

**HS03 holds on the rules, but the routine is not taking hold yet, and one must-have rests on an order she never
received.** M1 (six self-care weeks, from two) and M3 (declared, identity progression, a question) are solid, and the
answer key confirms an HS03 positive. Golden puts her in the HS03 audience.

**What a sceptic should know.**

1. **Must-have 2 counts a product she never got.** Her two "new sub-brands" are the retinol serum and the hyaluronic
   serum; the second was refunded as out of stock the next day. Without it she tried one new sub-brand, and M2 fails
   (the robustness test: 0 of 2). The rule counts *ordered*, not *received*.
2. **The trial failed after the window.** She rebought the retinol serum on 2 Nov and returned it on 8 Nov as *did not
   suit*. HS03's counter-rule (*trials returned*) needs 2 units in the window, so it can't see this.
3. **She's back at the start.** *"how to start a skincare routine"* on 1 Nov, *start a simple skincare routine* on
   20 Nov. HS08 (an aspiration hard to sustain) is becoming the better reading.
4. **She reads sun care, buys serums.** The content she keeps returning to (daily sun care, reapplying sunscreen) has
   no product in her basket. A *routine* message could start there.
5. **HS10's household rule misreads new customers.** Her profile was created in the window, so *household updated*
   fires for HS10 and HS07. That happens for 15 of the 50 customers where it fires.

**Suggested improvements** (not made here): count new sub-brands only from lines that weren't refunded as out of
stock; let the recent reading see returns that didn't suit; ignore household values recorded on the day the profile
was created.
""",
}

NOTES["cus_9b066c1692e951fb8b5a83916fa93f1f"] = {
    "journey": """
**He went back for the one he didn't get.** The retinol serum (25 Aug) was bought once and kept. The hyaluronic serum
(11 Oct) was refunded two days later as **out of stock**, and on 12 Nov he ordered it **again** and kept it. That's
the first product in this customer's routine bought for real a second time: the routine starting to settle.

Out-of-stock Hydro Boost is not a one-off: **13 of the 33** customers golden supports for HS03 had it refunded as out
of stock in the window. The routine's key product was hard to get.
""",
    "story": """
**Reading the timeline (Keith Rodriguez).** Almost the same path as Michelle Murphy (notebook 1), with a different
ending:

| When | What happened | What it means |
| --- | --- | --- |
| Jun–Jul | four visits **before he had an account**, all from Google: *daily sun care*, *start a simple skincare routine*, *routine basics* | the interest starts anonymously, on his own |
| 7 Aug | his profile is created (single, young professional) | becomes a known customer |
| 20 Aug | logged in, from the newsletter: searches **"how to layer serum and sunscreen"** | learning how |
| 25 Aug | first order: a **retinol serum** | |
| 15 Sep | declares a **skincare routine** | self-identification |
| 28 Sep – 8 Oct | three weeks of beginner reading | still learning |
| 11–13 Oct | orders a **hyaluronic serum**; refunded: out of stock | |
| 5 Nov | searches **"how often should i wear sunscreen"** (twice) | |
| 12 Nov | orders the hyaluronic serum **again**, from an Instagram post | goes back for it |
""",
    "own_words": """
**What he said.** Three searches, all about **sunscreen**: *"how to layer serum and sunscreen"* and, twice, *"how often
should i wear sunscreen"*. Like Michelle Murphy, he reads and asks about sun care but has never bought a sunscreen,
which makes them unusual: 28 of the 33 customers golden supports for HS03 do buy one. No care cases.
""",
    "household": """
**A new profile, not a life event.** As for Michelle Murphy: his household is dated 7 Aug, the day his profile was
created, so HS10's and HS07's *household updated* rules fire on it.
""",
    "exposure": """
**Started on his own, kept going with the brand.** All four anonymous baseline visits came from Google. In the window,
four of six self-care visits came from brand campaigns (two newsletters, an X post, an Instagram post), and his last
order came from Instagram.
""",
    "neighbours": """
**No rival.** HS08 (level 7) sees beginner content and his content reading holding, but unlike Michelle he doesn't
fall back: no return, and he reorders. HS10 (level 8) fires on the new-profile household only. The rest sit at
level 9–10 on generic web evidence.
""",
    "recent": """
**"Not seen", structurally.** He has three orders, too few for a usual, so the product-group measure can't read
anything; his self-care reading is *steady*. For a new customer, HS03's recent reading can hardly ever be *seen*. The
real recent news (a reorder of the hyaluronic serum, kept) is in the product journey.
""",
    "conclusion": """
## Analyst's conclusion: Keith Rodriguez

**HS03 holds, and his routine is taking hold.** M1 (five self-care weeks, from two) and M3 (declared, anonymous to
known, a question) are solid; he went back for the product he didn't receive and kept it. The answer key calls him a
*Committed Routine Starter* (P52). Golden puts him in the HS03 audience.

**What a sceptic should know.**

1. **Must-have 2 counts an order he didn't receive**, exactly as for Michelle Murphy: without the out-of-stock
   hyaluronic serum, one new sub-brand, and M2 fails (0 of 2 in the robustness test). Here the reading turns out right,
   because he reordered it in November, but the rule got there by luck.
2. **A stock-out sits behind the routine.** 13 of 33 HS03 customers had the same product refunded as out of stock.
   That's a supply problem hitting exactly the customers building a routine, and an easy thing to fix or message.
3. **Learning grew only moderately.** 2 → 5 self-care weeks, more growth than 49% of self-care readers.
4. **He asks about sunscreen and doesn't buy one.** The obvious next product for his routine.
5. **The recent reading can't see new customers** (too few orders), whatever they do.

**Suggested improvements** (not made here): count new sub-brands from received lines only; read a reorder after an
out-of-stock refund as persistence; for HS03's recent reading, use the product journey (rebuys and returns) rather
than order measures that need a long history.
""",
}

NOTES["cus_236c8fa06b5859b3a3c23eeabfbd4342"] = {
    "journey": """
**Both serums arrived, and one is already rebought.** The hyaluronic serum (29 Aug) was received and kept: unlike
Michelle Murphy and Keith Rodriguez, he wasn't hit by the stock-out. The retinol serum (16 Oct) was bought **again** on
6 Nov and kept. Nothing went back.
""",
    "story": """
**Reading the timeline (Marcus Huber).** A student who reads like a beginner and buys like a regular:

| When | What happened | What it means |
| --- | --- | --- |
| Jun–Jul | four visits **before he had an account**, all from Google, all to *skincare routine basics*, in three different weeks | the interest is already there, on his own |
| 6 Aug | his profile is created (student, single) | becomes a known customer |
| 13 Aug | newsletter: *start a simple skincare routine* | |
| 29 Aug | first order, straight from an X post (*#suncare*): **hyaluronic serum** | |
| 4–22 Sep | X posts bring him to *daily sun care*, *how to reapply sunscreen*, *start a simple routine* | |
| 29 Sep | declares a **skincare routine** | self-identification |
| 6 Oct | searches **"is a simple skincare routine enough"** | |
| 16 Oct | second order, again from an X post: **retinol serum** | |
| 30 Oct | searches **"how to layer serum and sunscreen"** | |
| 6 Nov | rebuys the retinol serum, from the newsletter | settling on a product |
| 9–13 Nov | **"is a simple skincare routine enough"** again, then **"how to start a skincare routine"** | still asking the beginner's questions |
""",
    "own_words": """
**What he said.** Four searches, all a beginner's, and one of them twice: *"is a simple skincare routine enough"* on
6 Oct and again on 9 Nov. He wants a **simple** routine and isn't sure two serums are it. On 13 Nov, a week after
rebuying the retinol serum, he searches *"how to start a skincare routine"*. Like Michelle Murphy and Keith Rodriguez
he asks about sunscreen (*"how to layer serum and sunscreen"*) and hasn't bought one.
""",
    "household": """
**A new profile, not a life event.** His household (single, student) is dated 6 Aug, the day his profile was created,
so HS10's and HS07's *household updated* rules fire on it, as for the first two HS03 customers.
""",
    "exposure": """
**Started on his own; the brand drove everything after.** All four anonymous baseline visits came from Google. In the
window, four of five self-care visits came from brand campaigns (X posts, the newsletter), and **all three orders**
came straight from a campaign: two X posts and the newsletter. Of the HS03 customers so far, he is the most
campaign-led buyer.
""",
    "neighbours": """
**HS08 (level 7) again, for a different reason.** HS08 sees beginner content and steady reading. For Michelle Murphy
that fitted a trial that failed; for Marcus it's someone who keeps buying but still feels like a beginner. Nothing
else comes near: HS10 (level 8) on the new-profile household, the rest at 9–10 on generic web evidence.
""",
    "recent": """
**"Not seen", structurally,** as for Keith Rodriguez: three orders, too few for a usual. His self-care reading is
*steady*, and in November it speeds up (gaps of 10 and 4 days). The rebuy on 6 Nov is the strongest recent sign, and
the recent reading doesn't read it.
""",
    "conclusion": """
## Analyst's conclusion: Marcus Huber

**HS03 holds; the routine is settling in his basket but not yet in his head.** He rebought the retinol serum and
kept both serums, but in November he is still asking *"is a simple routine enough"* and *"how to start"*. The answer key
calls him a *Committed Routine Starter* (P52). Golden puts him in *Routine builders*, reachable by email, SMS and web.

**What a sceptic should know.**

1. **The learning was already there.** Three self-care weeks in the baseline (all anonymous, all *routine basics*),
   five in the window: +2, more growth than only 45% of self-care readers (golden's strength: 0.33). He sits right at
   the *already established* counter-rule's 3-week line; it doesn't fire only because he hadn't bought anything yet.
   What is new is the buying, not the learning.
2. **Must-have 2 rests on exactly two orders.** Two new sub-brands from two window orders: drop either and M2 fails.
   That's true of all three HS03 customers so far.
3. **The brand drives his buying.** All three orders came straight from X posts or the newsletter.
4. **He wants simple.** The same question twice, five weeks apart. A message that confirms two products are enough
   (and adds a sunscreen, which he asks about) fits him better than more choice.

**Suggested improvements** (not made here): make M1 read growth over the baseline (golden's strength already measures
it); treat a rebuy that is kept as the routine settling, a positive for HS03, rather than only as a step towards the
*settled* counter-rule.
""",
}

NOTES["cus_3cdf879def0959aaa5b037f5e712d838"] = {
    "journey": """
**A broken parcel, then a four-week wait.** The hyaluronic serum (18 Sep) was received and kept. The retinol serum
(1 Oct) was returned on 27 Oct as **damaged in transit**: not a judgement on the product, and HS03's counter-rule
rightly ignores it. There's no replacement order. She bought it again on **22 Nov**, almost four weeks later, from an
Instagram post. So she got her second product nearly two months after first ordering it.
""",
    "story": """
**Reading the timeline (Cindy Kline).** A student in a shared house, who was reading before she was a customer:

| When | What happened | What it means |
| --- | --- | --- |
| Jun–Jul | three anonymous weeks of *routine basics* and *start a simple routine*, from Google | the interest is already there, on her own |
| 15 Aug | her profile is created (student, shared household of three) | becomes a known customer |
| 30 Aug – 18 Sep | X posts (*#suncare*) bring her back; first order, a **hyaluronic serum**, straight from a post | |
| 22 Sep | declares a **skincare routine** | self-identification |
| 29 Sep | searches **"how to start a skincare routine"** | |
| 1 Oct | second order, again from an X post: **retinol serum** | |
| 14 Oct | searches **"what serum should i use first"** | two serums, unsure of the order |
| 27 Oct | returns the retinol serum: **damaged in transit** | |
| 8 Nov | searches **"is a simple skincare routine enough"** (twice) | |
| 22 Nov | buys the retinol serum again, from Instagram | picks it back up |
""",
    "own_words": """
**What she said.** Four searches, all a beginner's. *"what serum should i use first"* is the most telling: she owns two
serums and doesn't know how to combine them. Like Marcus Huber she then asks *"is a simple skincare routine enough"*,
twice in a minute. No care case about the damaged parcel: she just sent it back.
""",
    "household": """
**A new profile, not a life event,** as for the other HS03 customers: her household (shared, three people) is dated
15 Aug, the day her profile was created, so HS10's and HS07's *household updated* rules fire on it.
""",
    "exposure": """
**Almost entirely brand-led.** Three of her four window self-care visits came from brand campaigns, and **all three
orders** came straight from a post (two on X, one on Instagram). The only visit she started herself in the window was
one Google search for *start a simple skincare routine*.
""",
    "neighbours": """
**HS08 (level 7) has three rules here, not two.** Besides beginner content and reading held, *brand held* fires: she
came from a brand campaign in both periods. HS08 is still well behind HS03, but it's the closest reading of any HS03
customer so far.
""",
    "recent": """
**"Not seen", structurally,** as for the others: three orders, too few for a usual. Her self-care reading is
*steady* but slowing (gaps of 9, 15 and 25 days). The rebuy on 22 Nov, a day before the as-of date, is her real
recent sign.
""",
    "conclusion": """
## Analyst's conclusion: Cindy Kline

**HS03 holds, but it is the thinnest of the five so far, and the learning is not new.** The answer key calls her a
*Committed Routine Starter* (P52), and golden puts her in *Routine builders*.

**What a sceptic should know.**

1. **Her learning barely grew.** Three self-care weeks in the baseline, four in the window: +1, more growth than only
   22% of self-care readers (golden's strength: 0.17). M1 passes with **one week to spare**. She also sits on the
   *already established* counter-rule's 3-week line; it doesn't fire only because she hadn't bought anything in the
   baseline. What's new is the buying.
2. **Must-have 2 rests on two orders**, as for every HS03 customer so far: drop either and it fails.
3. **The brand drove every purchase.** All three orders came straight from X or Instagram posts.
4. **A delivery problem cost her a month.** The retinol serum arrived damaged; she rebought it only on 22 Nov. A
   proactive replacement would have kept her routine on track. Together with the Hydro Boost stock-out (notebooks 1
   and 2), three of four HS03 customers so far had a product not arrive or arrive broken.
5. **She needs how-to, not more products.** *"what serum should i use first"* and *"is a simple routine enough"*. The
   *how to layer a serum* page answers it; a message pointing there fits her.

**Suggested improvements** (not made here): require growth over the baseline for M1; flag a return for damage
without a replacement as a service gap, not just a neutral return.
""",
}

NOTES["cus_38569c35d4c55ac68f079eb509a0475b"] = {
    "journey": """
**Both serums kept, one rebought.** The retinol serum (29 Aug) was ordered **in the app**, the only HS03 order so far
that wasn't placed on the website, so there is no web visit before it. The hyaluronic serum (29 Oct) came from the
newsletter, and he rebought it on 23 Nov, the as-of date itself, again from the newsletter. Nothing went back.
""",
    "story": """
**Reading the timeline (Ricky Webb).** A student whose reading was as strong before the window as during it:

| When | What happened | What it means |
| --- | --- | --- |
| Jun–Jul | anonymous self-care reading in **four** different weeks: *routine basics*, *start a simple routine*; two of the four visits came from Neutrogena posts | the interest is already fully there |
| 1 Aug | his profile is created (student, single) | becomes a known customer |
| 19 Aug | searches **"how to layer serum and sunscreen"** | |
| 29 Aug | first order, **in the app**: a retinol serum | |
| 7 Sep | searches **"is a simple skincare routine enough"** | |
| 28 Sep | declares a **skincare routine** | self-identification |
| 21 Oct | reads *daily sun care* again, from an X post | |
| 29 Oct | second order, from the newsletter: a **hyaluronic serum** | |
| 22 Nov | searches **"how to layer serum and sunscreen"** again | the same question, three months on |
| 23 Nov | rebuys the hyaluronic serum, from the newsletter | |
""",
    "own_words": """
**What he said.** Three searches, and the first and last are the same: *"how to layer serum and sunscreen"* on 19 Aug
and again on 22 Nov. Three months in, he still doesn't know how to combine a serum with a sunscreen, and like the other
four HS03 customers he has never bought one. No care cases.
""",
    "household": """
**A new profile, not a life event,** as for all five HS03 customers: his household (single, student) is dated 1 Aug,
the day his profile was created, so HS10's and HS07's *household updated* rules fire on it.
""",
    "exposure": """
**Campaign-led in both periods.** Two of his four baseline visits already came from Neutrogena posts (Facebook, X),
and three of four window self-care visits too. Both web orders came from the newsletter. That's why HS08's *brand
held* fires for him: the brand reached him before the window as much as during it.
""",
    "neighbours": """
**HS08 (level 7) with three rules,** as for Cindy Kline: beginner content, reading held and *brand held*. For Ricky
"held" is the right word: nothing about his reading changed between the periods. HS08 is the reading that describes
his web behaviour; only the buying and the declaration make him HS03.
""",
    "recent": """
**"Not seen", and his reading is slowing.** Three orders, too few for a usual, as for the others. But his self-care
reading is the only one of the five that the recent reading calls *slower*: gaps of 44, 12 and 20 days between his
last visits, against a usual of 15.
""",
    "conclusion": """
## Analyst's conclusion: Ricky Webb

**HS03 holds on the rules, but the "new routine" is only half new: the buying is new, the learning is not.** The
answer key calls him a *Committed Routine Starter* (P52), and golden puts him in *Routine builders*.

**What a sceptic should know.**

1. **His learning didn't grow at all.** Four self-care weeks in the baseline, four in the window: golden's strength is
   **0**, and his change is larger than only 11% of self-care readers'. M1 still passes because it checks the level in
   the window, with one week to spare. He still reaches fit level 1, the strongest.
2. **He is the clearest case for the *already established* counter-rule.** It needs 3+ self-care weeks *and* 2+
   beauty units in the baseline. He has four weeks, but no orders, because he wasn't a customer yet. The rule can never
   fire for someone who was reading before they had an account.
3. **Must-have 2 rests on two orders**, as for all five: drop either and it fails.
4. **He asks the same question three months apart:** *"how to layer serum and sunscreen"*. A how-to message, with a
   sunscreen, is what he's asking for.
5. **His reading is slowing,** the only one of the five.

**Suggested improvements** (not made here): require growth over the baseline for M1, or let golden's strength score
affect the fit level; let *already established* count baseline reading on its own, rather than requiring baseline
orders that a not-yet customer can't have.
""",
}


def note(customer_id, key):
    text = NOTES.get(customer_id, {}).get(key)
    return [md(text)] if text else []


def assemble(base, customer_id):
    """Base cells + the shared and HS03 sections, in reading order; headings numbered at the end."""
    def at(prefix):
        return next(i for i, c in enumerate(base) if c.source.startswith(prefix))

    upto_counters = base[:at("## 11. Market context")]                 # setup ... counter-evidence
    reconcile = base[at("## 13. Do our numbers"):at("## 14. Verdict")]
    verdict = base[at("## 14. Verdict"):at("## 15. Blind check")]
    blind = base[at("## 15. Blind check"):]

    out = (upto_counters
           + growth_cells()
           + journey_cells() + note(customer_id, "journey")
           + shared.benefit_cells("The benefit response: self-care enters the basket",
                                  "HS03 says a new routine is forming. In benefit terms: `self_care` (skin claims on products, self-care "
                                  "content) appears or grows in what the customer buys and reads.",
                                  [], ["self_care"])
           + shared.timeline_cells() + note(customer_id, "story")
           + care_cells()
           + shared.own_words_cells(
               "For HS03 we look for a beginner's words (starting out, how to, which order), for signs a product didn't "
               "suit (against HS03: a trial returned), and for a life event behind the routine (HS10).",
               HS03_WORDS) + note(customer_id, "own_words")
           + shared.household_cells() + note(customer_id, "household")
           + shared.exposure_cells("self-care", 'set(my_sessions[my_sessions["is_self_care"]]["session_id"])')
           + note(customer_id, "exposure")
           + shared.neighbour_cells("HS03") + note(customer_id, "neighbours")
           + shared.market_cells("HS03", "Google Trends shows beginner and routine searches rising in the customer's market.")
           + shared.recent_cells("HS03", "product_groups", "the number of different product groups in the order")
           + note(customer_id, "recent")
           + robustness_cells()
           + reconcile
           + shared.base_rate_cells()
           + shared.golden_activation_cells("HS03")
           + verdict
           + shared.scorecard_cells("HS03")
           + blind
           + note(customer_id, "conclusion"))
    return shared.number_sections(out)


def main():
    c360 = pd.read_csv(REPO / "data" / "golden" / "customer_360.csv", dtype=str).set_index("customer_id")
    chosen = [int(a) for a in sys.argv[1:]] or range(1, len(CUSTOMERS) + 1)
    for rank, customer_id in enumerate(CUSTOMERS, 1):
        if rank not in chosen:
            continue
        name = c360.loc[customer_id, "full_name"]
        nb = nbformat.v4.new_notebook()
        nb.cells = cells(customer_id, name)
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        path = HERE / f"hs03_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
