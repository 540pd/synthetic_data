"""Write one HS01 validation notebook per customer into use_case/HS01_validation/.

Every notebook has the same cells; only CUSTOMER_ID (and the title) differ. Edit the cells here, then rerun:

    .venv/bin/python use_case/HS01_validation/build_notebooks.py
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS01_validation/hs01_*.ipynb
"""
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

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
    return [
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
}, name="fires_ours")

rules = pipeline_rules[["evidence_source", "is_counter_evidence", "supports"]].join(our_rules, how="left")
rules["fires_pipeline"] = rules["supports"] == "true"
rules["matches"] = rules["fires_ours"].isna() | (rules["fires_ours"].astype("boolean") == rules["fires_pipeline"])
rules["note"] = rules["fires_ours"].isna().map({True: "market context, not recomputed", False: ""})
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


def main():
    c360 = pd.read_csv(REPO / "data" / "golden" / "customer_360.csv", dtype=str).set_index("customer_id")
    for old in HERE.glob("hs01_*.ipynb"):
        old.unlink()
    for rank, customer_id in enumerate(CUSTOMERS, 1):
        name = c360.loc[customer_id, "full_name"]
        nb = nbformat.v4.new_notebook()
        nb.cells = cells(customer_id, name)
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        path = HERE / f"hs01_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
