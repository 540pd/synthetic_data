"""Write one HS01 validation notebook per customer into use_case/HS01_validation/.

The notebooks share their checks (this file and use_case/validation_cells.py); what each customer's data shows beyond the
rules is written up per customer in NOTES. Edit here, then rebuild all five or only some (by number) and run them:

    .venv/bin/python use_case/HS01_validation/build_notebooks.py          # all five
    .venv/bin/python use_case/HS01_validation/build_notebooks.py 1        # only notebook 1
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS01_validation/hs01_1_*.ipynb
"""
import sys
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import validation_cells as shared  # noqa: E402

# The five customers, in order. All are at HS01 fit level 1 (the strongest) in golden customer_hidden_signal.
CUSTOMERS = [
    "cus_7260cace3c5152caa2e0edc09b9cdcaf",
    "cus_0189afa72ee554f7a32ab3a9d8904de2",
    "cus_0e8295f3c1d95f1e825c9d571fe139b1",
    "cus_11b5c6ddf53d580d9fab68781a19e91e",
    "cus_f5aa796d6d455852b4a1237b5f790a4b",
]


def md(text):
    return nbformat.v4.new_markdown_cell(text.strip())


def code(text):
    return nbformat.v4.new_code_cell(text.strip())


def cells(customer_id, name):
    base = [
        md(f"""
# HS01 validation: {name} (`{customer_id}`)

**HS01, "Indulgence is being renegotiated":** the customer keeps buying treats (the *category* stays), but *how* they
buy them changes towards balance: smaller packs, or treats bought next to better-for-you products. A reason for the
change shows up outside the orders: balance content on the web, a question to customer care, or a declared preference.
Not HS01: leaving the category, swapping treats for lower-sugar products, or buying because of a promotion.

**What this notebook proves**

1. Golden says this customer carries HS01. That is the claim.
2. We rebuild every piece of evidence ourselves, with plain pandas, from the **curated domain tables** (orders, order
   lines, products, web visits, care cases, profile). We don't read the pipeline's signal tables to do it.
3. We check each HS01 rule, rule out the counter-evidence, and look at the other use cases.
4. We compare our numbers with the pipeline's signal tables: they must match.
5. **Beyond the rules**, we look for every other trace of HS01 in this customer's data: the benefit response (the
   brief's actual question), grams and price instead of units, the order in which things happened, the customer's own
   words, what brought them to the content, the readings of other use cases, the recent reading, and how robust the
   result is.
6. Last, a blind check against the answer key, which the pipeline never reads.

Run it from anywhere inside the repo. It only reads files.
"""),
        md("## 0. Setup"),
        code(f'''
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CUSTOMER_ID = "{customer_id}"
USE_CASE = "HS01"
extra_signals = {{}}      # evidence beyond the pipeline's rules, shown in the final scorecard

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
claim = hidden_signal[(hidden_signal["customer_id"] == CUSTOMER_ID) & (hidden_signal["use_case"] == "HS01")].iloc[0]

claim[["use_case_name", "fit_level", "fit_tier", "status", "confidence", "groups_met", "sources_fired", "signals_fired",
       "shift_evidence", "continuity_evidence", "reason_evidence", "strengtheners_fired", "disqualifiers_fired",
       "context_evidence", "recent_reading"]].to_frame("golden says")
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

Evidence from four sources only counts if all four belong to the same person. The identity map lists every id tied to
this customer, the rule that tied it, and how sure that link is (1.0 = exact match).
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
    seen_in=("observed_in", "first"),
)
'''),
        md("## 3. Purchases, rebuilt from curated orders"),
        md("""
We start from the raw curated facts: `sales_order`, `sales_order_line` and `product`. We keep real purchases only (not
cancelled, not a return or credit). For every line we use the product the customer **chose**: when a substitute was
shipped instead, the customer's choice is still the original product.

We build this for **all** customers, because step 5 compares this customer's change with everyone else's.
"""),
        code('''
orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str)
products = pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str)

sales = orders[(orders["order_status"] != "cancelled") & (orders["order_type"] == "sale") & orders["customer_id"].notna()].copy()
sales["month"] = sales["ordered_at"].str[:7]
sales["has_promotion"] = sales["promotion_code"].notna()

lines["chosen_product_id"] = lines["ordered_product_id"].fillna(lines["product_id"])
lines["quantity"] = lines["quantity"].astype(float)

purchase_lines = (
    lines[["order_id", "chosen_product_id", "quantity"]]
    .merge(sales[["order_id", "customer_id", "month", "ordered_at"]], on="order_id")
    .merge(products[["product_id", "product_name", "category", "indulgence_tier", "pack_size"]],
           left_on="chosen_product_id", right_on="product_id")
)
is_indulgent = purchase_lines["indulgence_tier"] == "indulgent"
purchase_lines["indulgent_small_units"] = purchase_lines["quantity"] * (is_indulgent & purchase_lines["pack_size"].isin(["mini", "single"]))
purchase_lines["indulgent_large_units"] = purchase_lines["quantity"] * (is_indulgent & purchase_lines["pack_size"].isin(["sharing", "family"]))
purchase_lines["better_for_you_units"] = purchase_lines["quantity"] * (purchase_lines["indulgence_tier"] == "better_for_you")
purchase_lines["is_indulgent"] = is_indulgent
purchase_lines["is_better_for_you"] = purchase_lines["indulgence_tier"] == "better_for_you"

print(len(sales), "purchase orders,", len(purchase_lines), "lines,", sales["customer_id"].nunique(), "customers")
'''),
        md("This customer's purchases, line by line:"),
        code('''
my_lines = purchase_lines[purchase_lines["customer_id"] == CUSTOMER_ID].sort_values("ordered_at")
my_lines["period"] = my_lines["month"].map(lambda m: "baseline" if m in BASELINE else "window" if m in WINDOW else "other")
my_lines[["ordered_at", "period", "product_name", "category", "indulgence_tier", "pack_size", "quantity"]]
'''),
        md("Now one row per customer and month: units by kind, and order counts."),
        code('''
# one row per order: does it contain a treat, a better-for-you product, or both?
order_flags = purchase_lines.groupby("order_id")[["is_indulgent", "is_better_for_you"]].max()
order_flags["has_both"] = order_flags["is_indulgent"] & order_flags["is_better_for_you"]

sales_flagged = sales.merge(order_flags, on="order_id", how="left")
sales_flagged[["is_indulgent", "is_better_for_you", "has_both"]] = sales_flagged[["is_indulgent", "is_better_for_you", "has_both"]].fillna(False)

orders_monthly = sales_flagged.groupby(["customer_id", "month"]).agg(
    orders=("order_id", "count"),
    indulgent_orders=("is_indulgent", "sum"),
    indulgent_with_bfy_orders=("has_both", "sum"),
    promotion_orders=("has_promotion", "sum"),
)
units_monthly = purchase_lines.groupby(["customer_id", "month"])[["indulgent_small_units", "indulgent_large_units", "better_for_you_units"]].sum()

monthly = orders_monthly.join(units_monthly).fillna(0).reset_index()
monthly[monthly["customer_id"] == CUSTOMER_ID]
'''),
        code('''
mine = monthly[monthly["customer_id"] == CUSTOMER_ID].set_index("month")
months = BASELINE + WINDOW
chart = mine[["indulgent_large_units", "indulgent_small_units", "better_for_you_units"]].reindex(months, fill_value=0)

ax = chart.plot(kind="bar", stacked=True, figsize=(9, 4), color=["#8c564b", "#e377c2", "#2ca02c"])
ax.axvspan(2.5, 5.5, color="grey", alpha=0.12)
ax.text(1, ax.get_ylim()[1] * 0.92, "baseline", ha="center")
ax.text(4, ax.get_ylim()[1] * 0.92, "window", ha="center")
ax.set_title("Units bought per month")
ax.set_xlabel("")
ax.set_ylabel("units")
plt.tight_layout()
plt.show()
'''),
        md("""
## 4. Period totals and the purchase indicators

Sum each customer's months into a baseline and a window total, then compute the indicators the HS01 rules use. A
share needs at least 3 units (or orders) underneath it; with fewer it is left empty, because it would be noise.
"""),
        code('''
customers = monthly["customer_id"].unique()


def period_totals(months):
    """Each customer's monthly numbers summed over the given months (0 when they bought nothing)."""
    in_period = monthly[monthly["month"].isin(months)]
    return in_period.groupby("customer_id").sum(numeric_only=True).reindex(customers, fill_value=0)


def purchase_indicators(totals):
    out = pd.DataFrame(index=totals.index)
    out["indulgent_units"] = totals["indulgent_small_units"] + totals["indulgent_large_units"]
    out["indulgent_orders"] = totals["indulgent_orders"]
    out["better_for_you_units"] = totals["better_for_you_units"]
    out["indulgent_small_pack_share"] = (totals["indulgent_small_units"] / out["indulgent_units"]).where(out["indulgent_units"] >= 3).round(4)
    out["indulgent_with_bfy_share"] = (totals["indulgent_with_bfy_orders"] / totals["indulgent_orders"]).where(totals["indulgent_orders"] >= 3).round(4)
    out["promotion_order_share"] = (totals["promotion_orders"] / totals["orders"]).where(totals["orders"] >= 3).round(4)
    return out


baseline = purchase_indicators(period_totals(BASELINE))
window = purchase_indicators(period_totals(WINDOW))

pd.DataFrame({"baseline": baseline.loc[CUSTOMER_ID], "window": window.loc[CUSTOMER_ID]})
'''),
        md("""
## 5. Must-have 1, category kept: still buying treats

Rule: treats bought in the baseline, at least 2 treat orders in the window, and window treat units at least half of
the baseline's. This is what separates HS01 from a customer who is leaving the category.
"""),
        code('''
def check(name, value, rule, passes):
    return {"check": name, "value": value, "rule": rule, "passes": bool(passes)}


b, w = baseline.loc[CUSTOMER_ID], window.loc[CUSTOMER_ID]
m1 = pd.DataFrame([
    check("baseline treat units", b["indulgent_units"], ">= 1", b["indulgent_units"] >= 1),
    check("window treat orders", w["indulgent_orders"], ">= 2", w["indulgent_orders"] >= 2),
    check("window treat units", w["indulgent_units"], f">= half of baseline ({0.5 * b['indulgent_units']})", w["indulgent_units"] >= 0.5 * b["indulgent_units"]),
])
category_kept = m1["passes"].all()
print("M1 category kept:", category_kept)
m1
'''),
        md("""
## 6. Must-have 2, benefit shift: how the treats are bought changes

Two ways to meet it, and either is enough:

- **pack mix:** the share of treat units in mini or single packs rises by at least 0.2;
- **co-purchase:** the share of treat orders that also hold a better-for-you product rises by at least 0.2.

Pack mixes move with the season for everyone (summer, gifting), so a raw rise is not enough. We take the **median change
of all comparable customers** as the seasonal baseline and only count the rise **beyond** it (the *excess change*).
"""),
        code('''
change = window - baseline
seasonal = {}
excess = {}
for indicator in ["indulgent_small_pack_share", "indulgent_with_bfy_share"]:
    comparable = change[indicator].dropna()          # customers with enough data in both periods
    seasonal[indicator] = round(comparable.median(), 4)
    excess[indicator] = round(change.loc[CUSTOMER_ID, indicator] - seasonal[indicator], 4)
    rank = (comparable < change.loc[CUSTOMER_ID, indicator]).mean()
    print(f"{indicator}: {len(comparable)} comparable customers, seasonal change {seasonal[indicator]:+.4f}, "
          f"this customer {change.loc[CUSTOMER_ID, indicator]:+.4f} -> excess {excess[indicator]:+.4f}, "
          f"higher than {rank:.0%} of customers")
'''),
        code('''
fig, axes = plt.subplots(1, 2, figsize=(11, 3.5))
for ax, indicator in zip(axes, ["indulgent_small_pack_share", "indulgent_with_bfy_share"]):
    change[indicator].dropna().plot(kind="hist", bins=20, ax=ax, color="lightgrey", edgecolor="grey")
    ax.axvline(seasonal[indicator], color="black", linestyle="--", label="seasonal (median)")
    ax.axvline(change.loc[CUSTOMER_ID, indicator], color="red", linewidth=2, label="this customer")
    ax.set_title(f"change in {indicator}, all customers")
    ax.set_xlabel("window minus baseline")
    ax.legend()
plt.tight_layout()
plt.show()
'''),
        code('''
m2 = pd.DataFrame([
    check("pack mix: excess change in small-pack share", excess["indulgent_small_pack_share"], ">= 0.2", excess["indulgent_small_pack_share"] >= 0.2),
    check("co-purchase: excess change in treat + better-for-you share", excess["indulgent_with_bfy_share"], ">= 0.2", excess["indulgent_with_bfy_share"] >= 0.2),
])
pack_mix, co_purchase = m2["passes"]
benefit_shift = pack_mix or co_purchase
print("M2 benefit shift:", benefit_shift)
m2
'''),
        md("""
## 7. Must-have 3, a reason outside the orders

Orders show *what* changed. HS01 also needs a second, non-order source showing *why*: any one of web, care or profile.
"""),
        md("""
### 7a. Web: moving between treat content and balance content

We take this customer's web visits and their events from `digital_session` and `digital_event`. Each content page has a
topic, and the topic catalogue maps topics to themes (`treat_occasion`, `balance`, `wellness`, `restriction` …).

First, how strongly is each visit tied to the customer (see `docs/identity_resolution.md`)?
"""),
        code('''
sessions = pd.read_csv(CURATED / "engagement" / "digital_session.csv", dtype=str)
events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", dtype=str)
topic_catalog = pd.read_csv(repo / "data_model" / "domain_model" / "engagement" / "content_topic_catalog.csv", dtype=str)

my_sessions = sessions[sessions["customer_id"] == CUSTOMER_ID].copy()
my_sessions["month"] = my_sessions["session_start_at"].str[:7]           # a visit counts in the month it started
my_events = events[["session_id", "event_at", "event_type", "content_group", "content_topic", "search_term", "page_path"]].merge(
    my_sessions[["session_id", "month", "is_first_session"]], on="session_id")

my_sessions["identity_level"].value_counts().to_frame("visits")
'''),
        code('''
CONTENT_GROUPS = ["inspiration", "nutrition", "recipes", "occasions", "sustainability"]

content = my_events[my_events["content_group"].isin(CONTENT_GROUPS)].merge(
    topic_catalog[["content_topic", "signal_theme"]], on="content_topic", how="left")
content["signal_theme"] = content["signal_theme"].fillna("none")

theme_views = content[content["event_type"] == "page_view"].pivot_table(
    index="month", columns="signal_theme", values="session_id", aggfunc="count", fill_value=0).reindex(BASELINE + WINDOW, fill_value=0)
theme_views
'''),
        code('''
shown = [t for t in ["treat_occasion", "balance", "wellness", "restriction"] if t in theme_views.columns]
ax = theme_views[shown].plot(marker="o", figsize=(9, 3.5))
ax.axvspan(2.5, 5.5, color="grey", alpha=0.12)
ax.set_title("Content page views per month, by theme")
ax.set_ylabel("page views")
plt.tight_layout()
plt.show()
'''),
        md("A visit **mixes themes** when it touches two or more themes. Here is one such visit from the window, step by step:"),
        code('''
themed = content[content["signal_theme"] != "none"]
themes_per_visit = themed.groupby(["session_id", "month"])["signal_theme"].nunique().reset_index(name="themes")
mixing_visits = themes_per_visit[(themes_per_visit["themes"] >= 2) & themes_per_visit["month"].isin(WINDOW)]
print(len(mixing_visits), "visits in the window mix themes")

if len(mixing_visits):
    example = mixing_visits["session_id"].iloc[0]
    display(my_events[my_events["session_id"] == example].merge(
        topic_catalog[["content_topic", "signal_theme"]], on="content_topic", how="left"
    ).sort_values("event_at")[["event_at", "event_type", "content_topic", "signal_theme", "page_path", "search_term"]])
'''),
        code('''
window_views = content[(content["event_type"] == "page_view") & content["month"].isin(WINDOW)]["signal_theme"].value_counts()
baseline_views = content[(content["event_type"] == "page_view") & content["month"].isin(BASELINE)]["signal_theme"].value_counts()
treat_views, balance_views, wellness_views = (window_views.get(t, 0) for t in ["treat_occasion", "balance", "wellness"])

m3_web = pd.DataFrame([
    check("window treat / occasion views", treat_views, ">= 1", treat_views >= 1),
    check("window balance or wellness views", balance_views + wellness_views, ">= 1", balance_views >= 1 or wellness_views >= 1),
    check("window visits mixing themes", len(mixing_visits), ">= 2", len(mixing_visits) >= 2),
])
web_theme_mix = m3_web["passes"].all()
m3_web
'''),
        md("""
### 7b. Customer care: questions about balance

A question comparing a treat with its lighter version, or about ingredients and nutrition, counts. Price questions and
complaints about large packs don't.
"""),
        code('''
cases = pd.read_csv(CURATED / "engagement" / "service_case.csv", dtype=str)
my_cases = cases[cases["customer_id"] == CUSTOMER_ID].copy()
my_cases["month"] = my_cases["opened_at"].str[:7]

is_enquiry = my_cases["case_type"] == "enquiry"
my_cases["balance_question"] = is_enquiry & my_cases["reason_category"].isin(["product_information", "price"]) & \\
    my_cases["reason"].isin(["product_comparison", "ingredients_nutrition"])
my_cases["suitability_question"] = is_enquiry & (my_cases["reason_category"] == "suitability")

my_cases[["opened_at", "channel", "case_type", "reason_category", "reason", "product_sku", "balance_question", "verbatim"]]
'''),
        code('''
in_window = my_cases[my_cases["month"].isin(WINDOW)]
care_questions = int(in_window["balance_question"].sum() + in_window["suitability_question"].sum())
care_portion = care_questions >= 1
print("balance or suitability questions in the window:", care_questions, "-> fires:", care_portion)
'''),
        md("""
### 7c. Profile: declared balance alongside treats

Zero-party data: the customer told us. It counts only when both `balanced_lifestyle` and `treats` were declared in the
window; on its own it is weak, which is why HS01 never relies on it alone.
"""),
        code('''
attributes = pd.read_csv(CURATED / "customer" / "profile_attribute.csv", dtype=str)
my_prefs = attributes[(attributes["customer_id"] == CUSTOMER_ID) & (attributes["attribute_name"] == "declared_preference")]
display(my_prefs[["attribute_value", "valid_from", "source_system", "source_field"]])

declared_in_window = set(my_prefs[my_prefs["valid_from"].str[:7].isin(WINDOW)]["attribute_value"])
profile_balance = {"balanced_lifestyle", "treats"} <= declared_in_window
print("declared in the window:", sorted(declared_in_window), "-> fires:", profile_balance)
'''),
        code('''
reason = web_theme_mix or care_portion or profile_balance
print("M3 reason outside the orders:", reason, f"(web {web_theme_mix}, care {care_portion}, profile {profile_balance})")
'''),
        md("""
## 8. Strengtheners

These don't decide HS01, but they add weight: still ordering treats, asking question-like searches, and coming back to
the site without settling on a purchase.
"""),
        code('''
QUESTION_WORDS = {"is", "how", "can", "what", "why", "should", "does", "which"}


def is_question(term):
    words = str(term).lower().split() if pd.notna(term) else []
    return len(words) >= 4 or (len(words) > 0 and words[0] in QUESTION_WORDS)


searches = my_events[(my_events["event_type"] == "search") & my_events["month"].isin(WINDOW)].copy()
searches["is_question"] = searches["search_term"].map(is_question)
display(searches[["event_at", "search_term", "is_question"]])

window_sessions = my_sessions[my_sessions["month"].isin(WINDOW)]
purchase_visits = set(my_events[my_events["event_type"] == "purchase"]["session_id"])
returning_visits = int((window_sessions["is_first_session"] == "false").sum())
conversion_share = round(window_sessions["session_id"].isin(purchase_visits).mean(), 4) if len(window_sessions) >= 3 else None

strengtheners = pd.DataFrame([
    check("window treat orders", w["indulgent_orders"], ">= 1", w["indulgent_orders"] >= 1),
    check("window question-like searches", int(searches["is_question"].sum()), ">= 1", searches["is_question"].sum() >= 1),
    check("window return visits / share ending in a purchase", f"{returning_visits} / {conversion_share}", ">= 3 and <= 0.5",
          returning_visits >= 3 and conversion_share is not None and conversion_share <= 0.5),
], index=["HS01_ORD_CONTINUED_TREATS", "HS01_WEB_QUESTIONS", "HS01_WEB_UNSETTLED_RETURNS"])
strengtheners
'''),
        md("""
## 9. Counter-evidence: what HS01 must not be

Each of these would explain the change another way. All four must be **false**.
"""),
        code('''
restriction_now = window_views.get("restriction", 0)
restriction_before = baseline_views.get("restriction", 0)
restriction_rising = (restriction_before == 0 and restriction_now > 0) or (restriction_now - restriction_before >= 2)

counters = pd.DataFrame([
    check("category exit: treat orders stopped", f"{b['indulgent_orders']} -> {w['indulgent_orders']}",
          "baseline > 0 and window = 0", b["indulgent_orders"] > 0 and w["indulgent_orders"] == 0),
    check("restriction-led: diet content beats balance content and is rising", f"restriction {restriction_before} -> {restriction_now}, balance {balance_views}",
          "restriction > balance and rising", restriction_now > balance_views and restriction_rising),
    check("substitution: treats replaced by better-for-you", f"treats {b['indulgent_units']} -> {w['indulgent_units']}, BFY {b['better_for_you_units']} -> {w['better_for_you_units']}",
          "treats halve and BFY grows", b["indulgent_units"] >= 2 and w["indulgent_units"] < 0.5 * b["indulgent_units"] and w["better_for_you_units"] > b["better_for_you_units"]),
    check("promotion-led: most window orders used a promotion", w["promotion_order_share"], ">= 0.5",
          pd.notna(w["promotion_order_share"]) and w["promotion_order_share"] >= 0.5),
], index=["HS01_COUNTER_CATEGORY_EXIT", "HS01_COUNTER_RESTRICTION", "HS01_COUNTER_SUBSTITUTION", "HS01_COUNTER_PROMO"])
no_counter_evidence = not counters["passes"].any()
print("no counter-evidence:", no_counter_evidence)
counters
'''),
        md("""
## 10. Market context: a tailwind, not proof

Google Trends and Sprinklr show balance language rising in the customer's market and categories. That is about the
market, not about this person, so it never counts towards the decision. Golden records it separately:
"""),
        code('''
print("context:", claim["context_evidence"], "| market tailwind:", claim["has_market_tailwind"])
'''),
        md("""
## 11. Could it be another use case?

The same behaviour can sometimes be read two ways (for example smaller packs because the household shrank: HS10).
Golden scores every use case; HS01 should be this customer's primary reading.
"""),
        code('''
mine_all = hidden_signal[hidden_signal["customer_id"] == CUSTOMER_ID]
mine_all[["use_case", "use_case_name", "fit_level", "status", "is_primary_reading", "is_alternative_reading", "disqualifiers_fired"]]
'''),
        md("""
## 12. Do our numbers match the pipeline's?

We rebuilt everything above without the pipeline's signal code. Now we compare with what it wrote:

- `curated/signals/customer_signal_change`: the indicator values per period;
- `curated/signals/hs_customer_evidence`: whether each HS01 rule fired.
"""),
        code('''
signal_change = pd.read_csv(CURATED / "signals" / "customer_signal_change.csv", dtype=str)
pipeline = signal_change[signal_change["customer_id"] == CUSTOMER_ID].set_index("indicator_code")

ours = pd.DataFrame({
    "baseline_ours": baseline.loc[CUSTOMER_ID],
    "window_ours": window.loc[CUSTOMER_ID],
})
ours.loc["theme_views_treat_occasion"] = [baseline_views.get("treat_occasion", 0), treat_views]
ours.loc["theme_views_balance"] = [baseline_views.get("balance", 0), balance_views]
ours.loc["theme_views_restriction"] = [restriction_before, restriction_now]

compare = ours.join(pipeline[["baseline_value", "window_value", "excess_change"]].astype(float))
compare["excess_ours"] = pd.Series(excess)
compare["matches"] = (
    ((compare["baseline_ours"] - compare["baseline_value"]).abs().fillna(0) < 1e-4)
    & ((compare["window_ours"] - compare["window_value"]).abs().fillna(0) < 1e-4)
    & (compare["baseline_ours"].isna() == compare["baseline_value"].isna())
    & (compare["window_ours"].isna() == compare["window_value"].isna())
    & ((compare["excess_ours"] - compare["excess_change"]).abs().fillna(0) < 1e-4)
)
compare
'''),
        code('''
evidence = pd.read_csv(CURATED / "signals" / "hs_customer_evidence.csv", dtype=str)
pipeline_rules = evidence[(evidence["customer_id"] == CUSTOMER_ID) & (evidence["use_case"] == "HS01")].set_index("evidence_code")

our_rules = pd.Series({
    "HS01_ORD_CATEGORY_KEPT": category_kept,
    "HS01_ORD_PACK_MIX": pack_mix,
    "HS01_ORD_CO_PURCHASE": co_purchase,
    "HS01_WEB_THEME_MIX": web_theme_mix,
    "HS01_CARE_PORTION_QUESTIONS": care_portion,
    "HS01_PROFILE_DECLARED_BALANCE": profile_balance,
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
        md("## 13. Verdict"),
        code('''
personal_sources = set()
if category_kept or pack_mix or co_purchase:
    personal_sources.add("orders")
if web_theme_mix:
    personal_sources.add("web")
if care_portion:
    personal_sources.add("care")
if profile_balance:
    personal_sources.add("profile")

verdict = pd.DataFrame([
    check("M1 category kept", category_kept, "required", category_kept),
    check("M2 benefit shift (pack mix or co-purchase)", f"pack mix {pack_mix}, co-purchase {co_purchase}", "required", benefit_shift),
    check("M3 reason outside the orders", f"web {web_theme_mix}, care {care_portion}, profile {profile_balance}", "required", reason),
    check("no counter-evidence", ", ".join(counters.index[counters["passes"]]) or "none fired", "required", no_counter_evidence),
    check("independent personal sources", ", ".join(sorted(personal_sources)), ">= 2 (brief §5)", len(personal_sources) >= 2),
    check("our numbers match the pipeline", f"{compare['matches'].sum()}/{len(compare)} values, {rules['matches'].sum()}/{len(rules)} rules", "all",
          compare["matches"].all() and rules["matches"].all()),
])
proven = verdict["passes"].all()
display(verdict)
print(f"HS01 proven from curated data: {proven}")
print(f"Golden says: status {claim['status']}, fit level {claim['fit_level']} ({claim['fit_tier']}); primary reading: {claim['is_primary_reading']}")
'''),
        md("""
## 14. Blind check against the answer key

The generator wrote an answer key (`data/seed/seed_manifest.csv`) saying which profile each person was built from. The
pipeline never reads it. We read it only now, after the verdict, to see whether the evidence led to the right answer.
"""),
        code('''
answer_key = pd.read_csv(repo / "data" / "seed" / "seed_manifest.csv", dtype=str)
truth = answer_key[(answer_key["source_object"] == "Contact") & (answer_key["source_id"] == me["anchor_value"])]
display(truth[["profile_id", "profile_user", "notes", "use_case", "seed_role", "alternative_use_case"]])
print("built as an HS01 positive:", (truth["use_case"] == "HS01").any() and (truth["seed_role"] == "positive").any())
'''),
    ]
    return assemble(base, customer_id)


# ------------------------------------------------------------------------------------------------ HS01 sections
def volume_cells():
    return [
        md("""
## Units hide volume: grams and price

The rules count **units** (packs). But a party-size pack and a mini pack are both "1 unit". To see how much treat the
customer actually buys, and whether the change saves money, we weigh it: grams = units x the pack's net weight, and
price per 100 g = spend / grams.

Two alternative readings to rule out: *cutting back* (treat volume collapses while better-for-you grows: substitution,
an HS01 counter-rule, which the pipeline tests in units only), and *saving money* (cheaper packs: a price story, which
HS07's price rule reads as price per pack).
"""),
        code('''
priced = lines[["order_id", "chosen_product_id", "quantity", "line_amount"]].merge(
    sales[sales["customer_id"] == CUSTOMER_ID][["order_id", "month"]], on="order_id").merge(
    products[["product_id", "indulgence_tier", "pack_size", "net_quantity", "net_unit"]], left_on="chosen_product_id", right_on="product_id")
priced = priced[priced["month"].isin(BASELINE + WINDOW)].copy()
priced["period"] = priced["month"].map(lambda m: "baseline" if m in BASELINE else "window")
priced["grams"] = priced["quantity"] * priced["net_quantity"].astype(float)
priced["spend"] = priced["line_amount"].astype(float)
print("pack weights are in:", priced["net_unit"].unique().tolist())

volume = priced.groupby(["indulgence_tier", "period"])[["quantity", "grams", "spend"]].sum()
volume["grams_per_unit"] = (volume["grams"] / volume["quantity"]).round(0)
volume["price_per_100g"] = (100 * volume["spend"] / volume["grams"]).round(2)
volume
'''),
        code('''
def total(tier, period, column):
    rows = priced[(priced["indulgence_tier"] == tier) & (priced["period"] == period)]
    return rows[column].sum()


treat_grams_before, treat_grams_now = total("indulgent", "baseline", "grams"), total("indulgent", "window", "grams")
bfy_grams_before, bfy_grams_now = total("better_for_you", "baseline", "grams"), total("better_for_you", "window", "grams")
treat_price_before = round(100 * total("indulgent", "baseline", "spend") / treat_grams_before, 2)
treat_price_now = round(100 * total("indulgent", "window", "spend") / treat_grams_now, 2) if treat_grams_now else None

grams_change = treat_grams_now / treat_grams_before - 1
substitution_in_grams = treat_grams_now < 0.5 * treat_grams_before and bfy_grams_now > bfy_grams_before
print(f"treat grams {treat_grams_before:.0f} -> {treat_grams_now:.0f} ({grams_change:+.0%}); "
      f"better-for-you grams {bfy_grams_before:.0f} -> {bfy_grams_now:.0f}")
print(f"treat price per 100 g: {treat_price_before} -> {treat_price_now}")
print("the substitution counter-rule, if it counted grams instead of units, would fire:", substitution_in_grams)

extra_signals["treat volume in grams"] = (f"{grams_change:+.0%}", "caution" if substitution_in_grams else "supports")
extra_signals["treat price per 100 g"] = (f"{treat_price_before} -> {treat_price_now}",
                                         "supports" if treat_price_now and treat_price_now >= treat_price_before else "caution")
'''),
    ]


HS01_WORDS = [
    ("balance language", ["healthier", "enjoy", "balance", "portion", "sugar", "lighter", "moderation", "serving", "treat ok"], "supports", "neutral"),
    ("restriction language", ["stop", "quit", "cut out", "give up", "diet", "no sugar"], "caution", "clear"),
    ("life event", ["kids have left", "left home", "new baby", "moved", "retired", "living alone", "pregnan"], "caution", "clear"),
]


def robustness_cells():
    return [
        md("""
## Robustness: does it hang on a single order?

Small numbers can flip. We drop each window order in turn, recompute the order must-haves (category kept, and pack mix
or co-purchase beyond the seasonal change) and see whether HS01 still holds.
"""),
        code('''
small_before = baseline.loc[CUSTOMER_ID, "indulgent_small_pack_share"]
bfy_before = baseline.loc[CUSTOMER_ID, "indulgent_with_bfy_share"]
window_orders = my_lines[my_lines["month"].isin(WINDOW)]["order_id"].unique()

drops = []
for order_id in window_orders:
    kept = my_lines[my_lines["month"].isin(WINDOW) & (my_lines["order_id"] != order_id)]
    small, large = kept["indulgent_small_units"].sum(), kept["indulgent_large_units"].sum()
    flags = kept.groupby("order_id")[["is_indulgent", "is_better_for_you"]].max()
    treat_orders = int(flags["is_indulgent"].sum())
    both_orders = int((flags["is_indulgent"] & flags["is_better_for_you"]).sum())
    small_share = round(small / (small + large), 4) if small + large >= 3 else None
    bfy_share = round(both_orders / treat_orders, 4) if treat_orders >= 3 else None
    pack_mix_ok = small_share is not None and pd.notna(small_before) and small_share - small_before - seasonal["indulgent_small_pack_share"] >= 0.2
    co_purchase_ok = bfy_share is not None and pd.notna(bfy_before) and bfy_share - bfy_before - seasonal["indulgent_with_bfy_share"] >= 0.2
    kept_ok = b["indulgent_units"] >= 1 and treat_orders >= 2 and small + large >= 0.5 * b["indulgent_units"]
    drops.append({"dropped order": my_lines[my_lines["order_id"] == order_id]["ordered_at"].iloc[0][:10],
                  "small-pack share": small_share, "co-purchase share": bfy_share, "category kept": kept_ok,
                  "pack mix": pack_mix_ok, "co-purchase": co_purchase_ok, "HS01 orders still hold": kept_ok and (pack_mix_ok or co_purchase_ok)})
drops = pd.DataFrame(drops)
holds = int(drops["HS01 orders still hold"].sum())
print(f"HS01's order evidence still holds with any one window order removed: {holds} of {len(drops)}")
extra_signals["robustness: drop any one window order"] = (f"holds {holds}/{len(drops)}", "supports" if holds == len(drops) else "caution")
drops
'''),
    ]


# ------------------------------------------------------------------------------------------------ per-customer notes
NOTES = {}      # customer_id -> {"story" | "own_words" | "exposure" | "neighbours" | "recent" | "conclusion": markdown}

NOTES["cus_7260cace3c5152caa2e0edc09b9cdcaf"] = {
    "story": """
**Reading the timeline (Joseph Fisher).** The order of events says more than any single rule:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | 7 orders, nearly all Oreo family or party-size packs; web visits are shopping only (product page → buy) | the established habit |
| 30 Jul | searches "chocolate" and looks at **Oreo Zero Sugar**, buys nothing | the first sign, 9 days before any change in orders |
| 8 Aug | first window order: **Oreo Thins mini packs + Zero Sugar snack packs**; no party size ever again | the switch is abrupt, not a slow drift |
| 9 Aug | asks care: *"Which is the healthier choice, the Party Size or the wellness range?"* | looking for confirmation the day after deciding |
| 16 Aug | compares Oreo Thins with belVita, adds Thins to the cart, leaves | still weighing |
| 20 Aug – 17 Sep | reads *what is in a serving*, *balance not restriction*, *mindful indulgence*; searches **"can i still enjoy chocolate"** | the reason, in his own words |
| 30 Sep | declares **balanced lifestyle** and **treats** in the preference centre | self-description comes last |
| 1 Nov | chocolate returns: a **single** Cadbury Fruit & Nut bar (in June he bought the 6-bar pack) | enjoyment kept, in a portion |

Behaviour came first, words later. That is the HS01 pattern: a renegotiation acted out before it is put into words.
""",
    "own_words": """
**What he said.** *"can i still enjoy chocolate"* is almost the brief's consumer question (*"Can enjoyment still belong
in the way I want to live?"*). The word **still** is the renegotiation: he hasn't given up treats, he is asking for
permission to keep them. The care question compares a treat with the wellness range rather than asking to cut it out:
balance, not restriction. No life event appears in his words, and his household (couple, young professional) hasn't
changed since November 2025. The pipeline only reads the care case's reason code and flags the search as
"question-like"; the wording itself is evidence it doesn't use.
""",
    "exposure": """
**Brand influence.** Two of the three window visits with balance content were started by brand campaigns (the monthly
newsletter on 20 Aug, an X post *#everythinginmoderation* on 17 Sep). That's why the scorecard flags *caution*. But the
switch (8 Aug), the Zero Sugar look (30 Jul) and the care question (9 Aug) all came **before** any balance campaign
reached him. The campaigns reinforced a change he had already started; they didn't cause it. The pipeline doesn't
tell these apart: reason evidence counts the same whether the customer looked for it or was sent it.
""",
    "neighbours": """
**Why not the others.** Four other use cases fire on real evidence here:

- **HS02, a ritual no longer fits (level 7):** his orders match HS02 exactly. Family packs went 4 → 0 and Oreo stays
  (8 → 9 units). Orders alone can't tell HS01 from HS02. What separates them is everything else: HS02 needs occasion
  content or a "the pack is too big" complaint (neither is here), and HS02 doesn't explain the better-for-you products he
  added. The balance reading on the web and in care makes this HS01.
- **HS07, tradition adapting (level 7, 5 of 7 signals):** its *price shift* fires because price **per pack** fell from
  6.38 to 4.00. Per 100 g he now pays **more** (1.15 → 1.52; section 11). This isn't a price story, and the HS07 price
  rule reads the wrong unit.
- **HS10, a life transition (level 7):** his habits did change in August: all orders moved from web to the app, and he
  orders less at weekends. But there is no life event (no profile change, nothing in his words), and HS10 needs one.
- **HS05, an old favourite reconsidered (level 8):** his favourite (Oreo party size) was last bought on 27 Jul and is
  overdue. But he still buys Oreo every month: the brand is kept, only the format changed.
""",
    "recent": """
**Still happening.** The last three orders (1 Oct, 7 Oct, 1 Nov) are all small-pack treats, two with a better-for-you
product: golden's recent reading is *seen*. Two things to watch: his web visits are now overdue (last on 22 Oct, 2.6x his
usual gap), so the reading online has paused while the buying carries on; and he buys about one treat per order now
(usual 1.56).
""",
    "conclusion": """
## Analyst's conclusion: Joseph Fisher

**HS01 holds, and strongly.** Four independent personal sources agree (orders, web, care, profile). The order of events
is coherent: look, switch, ask, read, declare. His own words echo the brief's consumer question almost exactly. Golden
reaches the same answer by the same rules (every value and rule matches), puts him in the *Balance-seeking treaters*
audience, and he can be reached by email, SMS and web. The brand act **AU02 Permission Granting** fits what he asked:
*can I still enjoy chocolate?*

**What a sceptic should know.**

1. **Units flatter "category kept".** In grams his treat volume fell **72%** while better-for-you rose from 0 to 731 g.
   HS01's substitution guard counts units, so it doesn't fire; counted in grams, it would. He still buys a treat in every
   month, and chocolate came back as a single bar in November, so *renegotiated* is a better reading than *cutting
   back*. But he is closer to the edge than level 1 suggests.
2. **"Category kept" hangs on one order.** Drop the 8 Aug order and window treat units fall to 4, below half the
   baseline's 10: the must-have fails. The margin is thin for the same reason as point 1: smaller packs mean fewer units.
3. **Not every rule tells customers apart.** The care question fires for 24% of *counter* customers and 27% of
   *supported* ones; unsettled return visits for 82% and 94%. The evidence that separates him is pack mix, co-purchase,
   the web theme mix and the declared preference.
4. **Brand content reinforced the change.** Two of three balance visits came from campaigns, but the change started
   before them.
5. **HS07's price rule reads price per pack.** Per gram he pays more, which contradicts a price story.

**Suggested improvements to the rules** (not made here): measure treat volume in grams next to units (for "category
kept" and the substitution guard); read price per 100 g, not per pack; record whether reason evidence came through a
brand campaign.
""",
}

NOTES["cus_0189afa72ee554f7a32ab3a9d8904de2"] = {
    "story": """
**Reading the timeline (Gregory Perez).** Two categories, two different paths:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | Oreo regular and family packs, Cadbury Fruit & Nut 6-bar packs; web visits are shopping only | the established habit |
| 17 Aug | first window order: **two single Cadbury bars + a belVita single**; no web visit since 21 Jul | the switch comes first, with no online trigger at all |
| 20 Aug | first content visit: *treat-yourself moments*, then *mindful indulgence* | looking for a frame for what he's doing |
| 10 Sep | declares **balanced lifestyle** and **treats** | self-description |
| 11 Sep | searches **"should i stop eating chocolate"**, reads cookie nutrition and portions | the doubt |
| 24 Sep | asks care: *"Which is the healthier choice, the Oreo Regular Pack or the wellness range?"* | comparing, not quitting |
| 7 Oct | searches **"how many cookies is a portion"**, reads *balance not restriction* | the answer he settles on |
| 17 Oct | **cookies come back**: three Oreo Thins mini packs + Zero Sugar | indulgent cookies return, in portions |

Chocolate never left: from 17 Aug he buys single bars every time. Indulgent cookies paused for two months (only
belVita and Zero Sugar in Aug–Sep) and came back as Thins only after he asked what a portion is.
""",
    "own_words": """
**What he said.** His three questions trace the renegotiation from start to end: *"should i stop eating chocolate"*
(11 Sep, the restriction option) → *"which is the healthier choice"* (24 Sep, comparing) → *"how many cookies is a
portion"* (7 Oct, balance). The pipeline counts the first one as **support** for HS01 ("a question-like search"),
without reading it. On its own it points the other way: towards restriction, which HS01 must not be. Only the sequence
resolves it. HS01's restriction counter-rule reads **content views** (none here), never the words.
""",
    "exposure": """
**Brand influence: none.** All four window visits with balance content were started by Gregory himself (direct or
Google), and no brand campaign reached him in the window (his last newsletter visit was 21 Jul). The switch on 17 Aug
came before any content at all. This is the cleanest case of a self-driven change so far, the opposite of Joseph
Fisher (notebook 1), where campaigns started two of three balance visits.
""",
    "neighbours": """
**Why not the others.**

- **HS09, a trade-off is preventing commitment (excluded):** three HS09 signals fire. He alternates between treat and
  better-for-you products in the same visit, his product views doubled (5 → 10), and he asks questions. That is a real
  trade-off. But HS09 is about trade-offs that **stop** a purchase; his ends in buying **both** in every order. The
  co-purchase is how he resolved it, so HS09's counter-rule (treats continue) rightly excludes it.
- **HS02, a ritual no longer fits (level 7):** family packs 2 → 0 and Oreo kept (8 → 6 units). It needs occasion
  content or a large-pack complaint (neither is here), and doesn't explain the better-for-you products.
- **HS07, tradition adapting (level 7):** price per pack fell from 7.00 to 3.34. Per 100 g he pays **53% more**
  (1.45 → 2.22). He is paying a premium for portions, not saving money.
- **HS10, a life transition (level 7):** fewer weekend orders, a basket change, newsletter visits stopped. But his
  profile (established family, a couple, since Feb 2025) hasn't changed and nothing he wrote mentions a life event.
""",
    "recent": """
**Still happening, but quieter.** His last three orders (18 Sep, 7 Oct, 17 Oct) are all small-pack treats with a
better-for-you product: golden reads *seen*, and treat units per order went **up** (3 in the last one). But he hasn't
ordered since 17 Oct: 37 days by the as-of date, 2.3x his usual gap (*overdue*). He still visits (14 Nov: treat and
balance content), so it's not a lapse yet. Re-check after the next run.
""",
    "conclusion": """
## Analyst's conclusion: Gregory Perez

**HS01 holds, and it's the most convincing case so far.** Treat units held exactly (10 → 10) and no single order
carries the result (5 of 5 in the robustness test). The change is **self-driven**: no campaign reached him, and the
switch came before any content. His own words trace the whole renegotiation, from *"should I stop"* to *"how many is a
portion"*. Golden agrees on every value and rule, and he is in the *Balance-seeking treaters* audience, reachable by
email, SMS and web (and the only one so far who allows advertising). AU02 Permission Granting is exactly the answer to
his first question.

**What a sceptic should know.**

1. **Grams again.** Treat volume fell **70%** in grams (4,843 → 1,476 g) while better-for-you rose to 781 g. Counted in
   grams, the substitution guard would fire, as for Joseph Fisher. Here, though, units held and cookies came back, so
   *renegotiated* fits better than *cutting back*.
2. **A restriction question counted as support.** *"should i stop eating chocolate"* is scored as an HS01 question.
   It came right before the portion question, so the reading is right, but by luck of sequence, not by design.
3. **He pays 53% more per 100 g.** A premium for portion packs. For the brand this is good news: the renegotiation
   doesn't cost revenue per gram.
4. **No order for 37 days.** Watch whether this becomes a lapse (HS08 territory) or is just a gap.

**Suggested improvements to the rules** (not made here): read search **content**, not only its form ("should I stop"
reads restriction, "how many is a portion" reads balance); the grams and price-per-100 g points from notebook 1.
""",
}

NOTES["cus_0e8295f3c1d95f1e825c9d571fe139b1"] = {
    "story": """
**Reading the timeline (Jose Taylor).** A chocolate buyer, in a shared household of three:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | Cadbury Fruit & Nut **6-bar packs** in every order, an Oreo regular pack in three | the established habit |
| 4 Aug | the monthly newsletter brings him to *mindful indulgence*, his first content visit ever | the first exposure to balance |
| 7 Aug | three days later, the first window order: **single Cadbury bars + a 12-bar box of CLIF Builders protein bars** | the switch |
| 18 Aug | finds *coffee-break treats* and the *chocolate portion guide* on Google | looks further on his own |
| 26 Aug | a single bar arrives damaged; he complains and returns it | delivery, not evidence |
| 25 Sep, 2 Oct | newsletter visits to the portion guide and *balance not restriction*; searches **"how many cookies is a portion"** twice | the question |
| 6 Oct | declares **balanced lifestyle** and **treats** | self-description |
| 15 Oct | asks care what is **in the 6-bar pack** | weighing the old format again |
| 25 Oct, 30 Oct | the **6-bar pack comes back** next to the single bars; Oreo returns as a Thins mini pack | the old format creeps back |

Single bars and protein bars in every window order. In late October the sharing pack returns alongside them.
""",
    "own_words": """
**What he said: little.** His only own words in the window are *"how many cookies is a portion"*, twice. He asks about
cookies, but he is a chocolate buyer: Oreo comes back on 30 Oct as a Thins mini pack, four weeks after the question.
The care case the pipeline counts as a balance question (15 Oct, *"Can you tell me what is in the Fruit & Nut 6-bar
pack?"*) has no balance word in it. The rule counts it because its reason code is *ingredients_nutrition*. It's
neutral, and it's about the big pack. No life event and no restriction language.
""",
    "exposure": """
**Brand influence: strong, and possibly the trigger.** Four of his five window visits with balance content were started
by a brand campaign: three monthly newsletters and an Instagram influencer post (*#everythinginmoderation #belvita*,
25 Oct). His first balance visit came from the newsletter **three days before** the switch. For Joseph Fisher (notebook
1) and Gregory Perez (notebook 2) the switch came first; here the campaign could have started it. That doesn't make
HS01 wrong (the change is real and has held for three months), but the reason evidence is partly ours, not his.
""",
    "neighbours": """
**Why not the others.**

- **HS09, a trade-off is preventing commitment (excluded):** he alternates between treats and better-for-you in the
  same visit and asks questions. But he buys both in every order, so the trade-off doesn't block a purchase, and HS09's
  counter-rule (treats continue) rightly excludes it.
- **HS05, an old favourite reconsidered (level 8):** 7 views of his favourite category without buying, and the care
  question about the 6-bar pack. That fits someone reconsidering the old format, and late October shows him buying it
  again. Worth watching: if the singles stop, this becomes the better reading.
- **HS07, tradition adapting (level 7):** price per pack fell from 12.73 to 8.53. Per 100 g his treats cost **more**
  (2.40 → 2.72). Not a price story.
- **HS10, a life transition (level 7):** more orders on the app (+0.43), campaign visits are new. His profile
  (shared household of three since March 2024) hasn't changed; there's no life event.
- **HS02, a ritual no longer fits (level 10):** no family packs to give up. His big pack was the 6-bar *sharing* pack.
""",
    "recent": """
**Wobbling.** Golden reads *seen*: the last three orders all carry treats with a better-for-you product. But the
small-pack share of treats in the last three orders is 0.67, 0.67, 1.0 against his usual 0.44: two of the three don't
differ by the 0.25 needed, because the 6-bar pack came back on 25 and 30 Oct. Treat units per order are *fading*
(3 → 3 → 1). The latest order (15 Nov) is a single bar and protein bars again, so it's not reverting yet, but the
pack-mix part is the weakest it has been.
""",
    "conclusion": """
## Analyst's conclusion: Jose Taylor

**HS01 holds, but it's the weakest of the three so far.** The rules are all met, the numbers match the pipeline, the
result doesn't hang on any one order (6 of 6), and treat units even grew (10 → 12). Golden puts him in *Balance-seeking
treaters* with no competing reading, reachable by email, SMS and web.

**What a sceptic should know.**

1. **More protein bar than chocolate, by weight.** His better-for-you products are CLIF Builders protein bars, mostly
   in **12-bar boxes**: 3,672 g in the window against 2,342 g of treats (down 56% from 5,296 g). In grams, the
   substitution guard would fire. Units hide it: a 12-bar box counts as one unit, like a single chocolate bar.
2. **Only the treat side is in "smaller portions".** The pack-mix rule reads treat packs only. His better-for-you
   products come in family-size boxes. Balance here means a single bar next to a big box of protein bars, not
   "smaller everything".
3. **The reason may be ours.** The newsletter brought him to balance content three days before the switch, and four of
   five balance visits came from campaigns. His own words are one cookie-portion question.
4. **The care "balance question" is neutral.** It's counted because of its reason code (*ingredients_nutrition*); the
   text just asks what is in the 6-bar pack.
5. **The big pack is creeping back.** 6-bar packs on 25 and 30 Oct, and treats per order are fading. If it carries on,
   HS05 (reconsidering the favourite) or a simple return to the habit becomes the better reading.

**Suggested improvements to the rules** (not made here): count better-for-you volume in grams in the substitution
guard; read care questions by their text, not only the reason code; record when reason evidence follows a brand
campaign within days (as here), so a campaign-led change can be told apart from a self-driven one.
""",
}

NOTES["cus_11b5c6ddf53d580d9fab68781a19e91e"] = {
    "story": """
**Reading the timeline (Katie Little).** A single-person household buying chocolate in 6-bar sharing packs:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | one order a month: Cadbury Fruit & Nut **6-bar packs** (an Oreo regular pack once) | the established habit |
| 2 Aug | finds *balance not restriction* and the portion content **on Google**, her first content visit | self-driven start |
| 7 Aug | asks care what is in the 6-bar pack | weighing the old format |
| 14–15 Aug | reads *coffee-break treats* and *balance not restriction* again, then the first window order: **two single bars + a 12-bar box of CLIF Builders** | the switch |
| 31 Aug | the protein bars arrive melted; she complains and returns them, then **keeps buying them** | the new habit survives a bad experience |
| 10 Sep | a Facebook influencer post (*#everythinginmoderation*) lands her on the portion guide; she searches **"should i stop eating chocolate"** | the doubt |
| 13 Oct, 18 Oct | newsletter to *mindful indulgence*; declares **balanced lifestyle** and **treats** | self-description |
| 29 Oct | searches **"is a daily treat ok"**; orders two single bars and protein bars the next day | the answer she settles on |

She orders twice as often (3 → 6 orders) and every window order is the same: single bars plus protein bars.
""",
    "own_words": """
**What she said.** Two searches frame the change: *"should i stop eating chocolate"* (10 Sep, restriction language) and
*"is a daily treat ok"* (29 Oct, asking for permission). The second is the brief's consumer question in other words, and
the brand act AU02 (Permission Granting) answers it directly. Her two care cases carry no balance words: one asks what
is in the 6-bar pack (counted as a balance question because of its reason code), the other reports melted protein bars.
""",
    "exposure": """
**Brand influence: mixed.** Two of her four window visits with balance content came from campaigns (a Facebook
influencer post, the October newsletter). But the change started on her own: her first balance visit came from Google
on 2 Aug, two weeks before the switch, and no campaign reached her before 10 Sep.
""",
    "neighbours": """
**HS07 is also supported at level 1, and that changes what golden does.** HS07 (*tradition is adapting*) meets all
three of its must-haves:

- *shift:* more convenience formats (+0.6), more "free-from" products (+0.23), and a lower price per pack
  (14.40 → 9.11);
- *continuity:* treat orders kept (3 → 6);
- *reason:* **tradition content**: the only HS07 reason that fires. It's her views of **gifting** pages (13 and 29 Oct),
  both reached from the monthly newsletter in the run-up to the holidays.

Why HS01 is the better reading: HS01's reason evidence comes from three sources (web themes, care, the declared
preference) and her own words; HS07's comes from one, campaign-led and seasonal. Her price per 100 g of treats went
**up** (2.58 → 3.00), against HS07's price story. Golden's scores agree: HS01 15 against HS07 11, evidence score 92.6
against 82.7, and HS07's recent reading is *not seen* while HS01's is *seen*.

The rest: **HS09** (excluded) sees her compare treats with better-for-you, but she buys both every time. **HS05**
(level 8) sees 8 views of her favourite without buying. **HS10** (level 7) sees her move to the app (+0.67), but she has
lived alone since April 2024 and no life event appears.
""",
    "recent": """
**Still happening.** The last three orders (13 Sep, 8 Oct, 30 Oct) are all single bars with protein bars: golden reads
*seen*. The better-for-you share of units is *fading* (one 6-bar box instead of 12 on 8 Oct), and her last order was
on 30 Oct. On 17 Nov she was reading *sharing boxes*, probably for the holidays. Watch whether the 6-bar pack returns.
""",
    "conclusion": """
## Analyst's conclusion: Katie Little

**HS01 holds, but golden doesn't act on it.** Every HS01 rule is met and matches the pipeline, the order evidence
survives dropping any order (6 of 6), and the answer key confirms an HS01 positive with no alternative (P24, Chocolate
Mindful Treater). But HS07 is *supported* too, so golden marks her reading **ambiguous, low confidence**, and the
audience step waits: **she is in no audience and gets no HS01 message.** She is the only one of HS01's seven level-1
customers held back this way.

**What a sceptic should know.**

1. **The tie rule ignores how strong each reading is.** Golden calls a reading ambiguous whenever a second use case is
   *supported* and has web evidence of its own, however wide the gap. Here HS01 leads on score (15 vs 11), sources
   (4 vs 3) and recency (seen vs not seen), and HS07's only reason is two newsletter visits to gifting pages before the
   holidays. Holding back is a safe default, but here it costs a true positive.
2. **Protein bars outweigh chocolate five to one.** 4,488 g of CLIF Builders against 891 g of treats; treat grams fell
   **73%**. In grams, the substitution guard would fire. Units hide it.
3. **A restriction question, counted as support,** as with Gregory Perez (notebook 2): *"should i stop eating
   chocolate"*. Her later *"is a daily treat ok"* is the real answer.
4. **The care "balance question" is neutral**: what is in the 6-bar pack, counted by reason code.

**Suggested improvements to the rules** (not made here): let a clear lead (score margin, more sources, a recent reading
that is *seen* against *not seen*) settle ambiguity instead of holding the customer back; treat seasonal, campaign-led
content (gifting in October) as weak reason evidence for HS07; the grams and text points from notebooks 1–3.
""",
}

NOTES["cus_f5aa796d6d455852b4a1237b5f790a4b"] = {
    "story": """
**Reading the timeline (Joshua Lozano).** A family with teenagers, five people, buying Oreo family packs:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | 8 orders: Oreo family and regular packs, a Cadbury 6-bar pack once, a belVita 12-pack once | the established habit |
| 1 Aug | finds *treat-yourself moments* and *cookies nutrition* on Google | the first sign |
| 4 Aug | declares **balanced lifestyle** and **treats**, before any change in his orders | the intention comes first |
| 17 Aug | first window order: **still two Oreo family packs**, plus two single Cadbury bars, Zero Sugar snack packs and four belVita singles | adding, not replacing |
| 3–4 Sep | searches **"how to enjoy treats and stay balanced"** and **"is a daily treat ok"**; reads *what is in a serving* | the question, in the brief's own words |
| Sep–Oct | every order mixes a big Oreo pack with single bars, Thins or Zero Sugar | the new basket |
| 17 Oct | asks care whether Oreo regular packs are **suitable for young children** | a different question (see below) |
| 22 Nov | family pack + single bar + Zero Sugar: the same mix | still going |

For the first time among the five, the declaration comes **before** the change in orders.
""",
    "own_words": """
**What he said.** *"how to enjoy treats and stay balanced"* is the clearest HS01 sentence among all five customers: it
holds both halves of the renegotiation. *"is a daily treat ok"* asks for permission, as Katie Little did (notebook 4).
The care question is different: *"Is the Oreo regular pack suitable for young children?"* The pipeline counts it as an
HS01 reason because its reason code is *suitability*, but it's about who eats the cookies, not about balance. His
household is a family with **teenagers**, so young children may be visitors; the data doesn't say. HS10 picks it up too
(a suitability question), without a life event.
""",
    "exposure": """
**Brand influence: little.** One of three window visits with balance content came from a campaign (the September
newsletter, *what is in a serving*). He found the content on Google and declared his preference before any campaign
reached him.
""",
    "neighbours": """
**Why not the others.**

- **HS05, an old favourite reconsidered (level 7):** cookie orders fell (8 → 6) and he looked at his favourite 6 times
  without buying. But he buys Oreo in every window order, family packs included: the favourite isn't in question,
  it's being balanced.
- **HS02, a ritual no longer fits (level 8):** the opposite of HS02: the family pack stays (4 of 6 window orders).
- **HS07, tradition adapting (level 7):** price per unit fell (5.73 → 3.98) because single bars are cheap units. Per
  100 g his treats cost more (1.21 → 1.39).
- **HS10, a life transition (level 7):** a basket change and a children's-suitability question, but his profile
  (family with teens, five people, since June 2025) hasn't changed.
- **HS09 (excluded):** compares treats with better-for-you products, buys both.
""",
    "recent": """
**Still happening.** The last three orders (6 Oct, 25 Oct, 22 Nov) carry 0.67, 0.80 and 0.50 small-pack treats,
against his usual 0.17: *holding higher*. Treats with better-for-you is *emerging* (two of the last three). He keeps
reading nutrition content (31 Oct, 17 Nov).
""",
    "conclusion": """
## Analyst's conclusion: Joshua Lozano

**HS01 holds, in a different shape from the other four.** He didn't shrink anything: treat units **rose** 13 → 22 and
treat grams **rose 5%**, the only one of the five whose treat volume grew. Family packs stay; single bars, Thins, Zero
Sugar and belVita singles join them. Balance here is **adding portioned options to a family basket**, not cutting
back. It's also the only case where the grams don't worry us: counted in grams, the substitution guard still doesn't
fire. The answer key calls him exactly that: P26, *Family Rebalancer*. Golden agrees (high confidence, no alternative)
and he's in the *Balance-seeking treaters* audience, reachable by email, SMS and web.

**What a sceptic should know.**

1. **The pack-mix shift is the weakest of the five.** Small packs are 59% of his treats, an excess change of +0.38,
   higher than only 75% of customers (the others: 82–88%). Co-purchase (94th percentile) carries the order evidence.
2. **Little balance content on the web.** One balance page in the window; the rest is treat occasions and nutrition
   (wellness). The theme mix rule fires on treat + wellness.
3. **The care reason isn't about balance.** *"suitable for young children?"* counts as HS01 reason evidence because of
   its reason code.
4. **Who eats what is unknown.** In a household of five, the single bars could be his and the family packs everyone
   else's. HS01 reads the customer, but here the "customer" is a household.

**Suggested improvements to the rules** (not made here): read care text, not only the reason code (as in notebooks
3 and 4); for households of three or more, read the pack shift per category or next to household size, so "adding a
portion pack next to the family pack" is recognised as its own pattern.
""",
}


def note(customer_id, key):
    text = NOTES.get(customer_id, {}).get(key)
    return [md(text)] if text else []


def assemble(base, customer_id):
    """Base cells + the shared and HS01 sections, in reading order; headings numbered at the end."""
    def at(prefix):
        return next(i for i, c in enumerate(base) if c.source.startswith(prefix))

    upto_counters = base[:at("## 10. Market context")]                 # setup ... counter-evidence
    reconcile = base[at("## 12. Do our numbers"):at("## 13. Verdict")]
    verdict = base[at("## 13. Verdict"):at("## 14. Blind check")]
    blind = base[at("## 14. Blind check"):]

    out = (upto_counters
           + shared.benefit_cells("The benefit response: the brief's actual question",
                                  "CQ 1 asks whether the **category response** stays (still buying treats) while the **benefit response** "
                                  "changes: from pleasure towards balance or portion control.",
                                  ["pleasure", "sharing"], ["balance", "portion_control"])
           + volume_cells()
           + shared.timeline_cells() + note(customer_id, "story")
           + shared.own_words_cells(
               "For HS01 the brief's consumer question is *\"Can enjoyment still belong in the way I want to live?\"*. "
               "We mark balance words (for HS01), restriction words (against it: HS01 is balance, not restriction), and "
               "life-event words, which would point to HS10 instead.", HS01_WORDS) + note(customer_id, "own_words")
           + shared.exposure_cells("balance", 'set(content[content["signal_theme"].isin(["balance", "wellness"])]["session_id"])')
           + note(customer_id, "exposure")
           + shared.neighbour_cells("HS01") + note(customer_id, "neighbours")
           + shared.market_cells("HS01", "Google Trends and Sprinklr show balance language rising in the customer's market.")
           + shared.recent_cells("HS01", "small_pack_treat_share", "treat units in single or mini packs / all treat units")
           + note(customer_id, "recent")
           + robustness_cells()
           + reconcile
           + shared.base_rate_cells()
           + shared.golden_activation_cells("HS01")
           + verdict
           + shared.scorecard_cells("HS01")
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
        path = HERE / f"hs01_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
