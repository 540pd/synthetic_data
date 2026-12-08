"""Write one HS02 validation notebook per customer into use_case/HS02_validation/.

Every notebook has the same cells; only CUSTOMER_ID (and the title) differ. Edit the cells here, then rerun:

    .venv/bin/python use_case/HS02_validation/build_notebooks.py        # all five, or e.g. `... build_notebooks.py 1`
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS02_validation/hs02_*.ipynb
"""
import sys
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import validation_cells as shared  # noqa: E402

# The five customers, in order: HS02 fit level 1 (the strongest) in golden customer_hidden_signal, highest evidence score.
CUSTOMERS = [
    "cus_0ed89ba5ac0452e6969c2ba36aaa3465",
    "cus_1d26a4efb6f0586e81faa281b2ed20f1",
    "cus_3fa25a06d43154588ed3138757349db4",
    "cus_759f935dfba55b158e1e136aa7de19d2",
    "cus_84c5032861df55619fc5367741ae161c",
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
# HS02 validation: {name} (`{customer_id}`)

**HS02, "A familiar ritual no longer fits":** the customer buys the **established format** of a ritual (the family pack)
less, but keeps the **brand** in another format, and still values the **occasion** the ritual was for (they read
occasion ideas on the web, or tell customer care the big pack no longer suits them). The ritual adapts; it doesn't end.
Not HS02: leaving the category, or switching format only because of promotions. Keep out: "customers prefer a smaller
package" is not the answer: the smaller pack is evidence of the ritual adapting.

**What this notebook proves**

1. Golden says this customer carries HS02. That is the claim.
2. We rebuild every piece of evidence ourselves, with plain pandas, from the **curated domain tables** (orders, order
   lines, products, web visits, care cases). We don't read the pipeline's signal tables to do it.
3. We check each HS02 rule, rule out the counter-evidence, and look at the other use cases, HS01 in particular.
4. We go beyond the rules: the benefit bought, volume in grams, one timeline across every source, the customer's own
   words, the household, campaign exposure, the other use cases, the recent reading and robustness.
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
USE_CASE = "HS02"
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
claim = hidden_signal[(hidden_signal["customer_id"] == CUSTOMER_ID) & (hidden_signal["use_case"] == "HS02")].iloc[0]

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

Evidence from several sources only counts if they all belong to the same person. The identity map lists every id tied
to this customer, the rule that tied it, and how sure that link is (1.0 = exact match).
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
We start from the raw curated facts: `sales_order`, `sales_order_line` and `product`. For every line we use the
product the customer **chose**: when a substitute was shipped instead, the customer's choice is still the original.

Two views of the same lines:

- **purchases**: real purchases only (not cancelled, not a return or credit). Used for order counts.
- **net units**: purchases minus returned units (returns and credits, except refunds for items that were out of stock,
  which the customer wanted). Used for how much of a brand the customer kept.

We build both for **all** customers, because step 5 compares this customer's change with everyone else's.
"""),
        code('''
orders = pd.read_csv(CURATED / "commerce" / "sales_order.csv", dtype=str)
lines = pd.read_csv(CURATED / "commerce" / "sales_order_line.csv", dtype=str)
products = pd.read_csv(CURATED / "commerce" / "product.csv", dtype=str)

orders = orders[(orders["order_status"] != "cancelled") & orders["customer_id"].notna()].copy()
orders["month"] = orders["ordered_at"].str[:7]
orders["has_promotion"] = orders["promotion_code"].notna()

lines["chosen_product_id"] = lines["ordered_product_id"].fillna(lines["product_id"])
lines["quantity"] = lines["quantity"].astype(float)          # negative on returns and credits

all_lines = (
    lines[["order_id", "chosen_product_id", "quantity"]]
    .merge(orders[["order_id", "customer_id", "month", "ordered_at", "order_type", "return_reason"]], on="order_id")
    .merge(products[["product_id", "product_name", "brand", "category", "indulgence_tier", "pack_size"]],
           left_on="chosen_product_id", right_on="product_id")
)
purchase_lines = all_lines[all_lines["order_type"] == "sale"].copy()
net_unit_lines = all_lines[(all_lines["order_type"] == "sale") | (all_lines["return_reason"] != "out_of_stock")].copy()

print(len(purchase_lines), "purchase lines,", len(net_unit_lines) - len(purchase_lines), "returned lines,",
      purchase_lines["customer_id"].nunique(), "customers")
'''),
        md("This customer's purchases and returns, line by line:"),
        code('''
my_lines = net_unit_lines[net_unit_lines["customer_id"] == CUSTOMER_ID].sort_values("ordered_at").copy()
my_lines["period"] = my_lines["month"].map(lambda m: "baseline" if m in BASELINE else "window" if m in WINDOW else "other")
my_lines[["ordered_at", "period", "order_type", "product_name", "brand", "category", "indulgence_tier", "pack_size", "quantity"]]
'''),
        md("""
Now one row per customer and month. An order counts as a **family-pack order** when any line is a family pack, and as
a **small snack-pack order** when any line is a mini or single pack of cookies or chocolate.
"""),
        code('''
purchase_lines["is_family_pack"] = purchase_lines["pack_size"] == "family"
purchase_lines["is_small_snack_pack"] = purchase_lines["pack_size"].isin(["mini", "single"]) & purchase_lines["category"].isin(["cookies", "chocolate"])
purchase_lines["is_indulgent"] = purchase_lines["indulgence_tier"] == "indulgent"
purchase_lines["indulgent_units"] = purchase_lines["quantity"] * (
    purchase_lines["is_indulgent"] & purchase_lines["pack_size"].isin(["mini", "single", "sharing", "family"]))

# one row per order: which kinds of line does it hold?
order_flags = purchase_lines.groupby("order_id")[["is_family_pack", "is_small_snack_pack", "is_indulgent"]].max()

sales = orders[orders["order_type"] == "sale"].merge(order_flags, on="order_id", how="left")
sales[["is_family_pack", "is_small_snack_pack", "is_indulgent"]] = sales[["is_family_pack", "is_small_snack_pack", "is_indulgent"]].fillna(False)

monthly = sales.groupby(["customer_id", "month"]).agg(
    orders=("order_id", "count"),
    family_pack_orders=("is_family_pack", "sum"),
    small_format_snack_orders=("is_small_snack_pack", "sum"),
    indulgent_orders=("is_indulgent", "sum"),
    promotion_orders=("has_promotion", "sum"),
)
monthly = monthly.join(purchase_lines.groupby(["customer_id", "month"])[["indulgent_units"]].sum()).fillna(0).reset_index()
monthly[monthly["customer_id"] == CUSTOMER_ID]
'''),
        code('''
my_units = my_lines[my_lines["month"].isin(BASELINE + WINDOW)]
by_pack = my_units.pivot_table(index="month", columns="pack_size", values="quantity", aggfunc="sum", fill_value=0)
by_pack = by_pack.reindex(BASELINE + WINDOW, fill_value=0)

ax = by_pack.plot(kind="bar", stacked=True, figsize=(9, 4))
ax.axvspan(2.5, 5.5, color="grey", alpha=0.12)
ax.text(1, ax.get_ylim()[1] * 0.92, "baseline", ha="center")
ax.text(4, ax.get_ylim()[1] * 0.92, "window", ha="center")
ax.set_title("Net units per month, by pack size")
ax.set_xlabel("")
ax.set_ylabel("units")
plt.tight_layout()
plt.show()
'''),
        md("""
## 4. Period totals, and the seasonal change of all customers

Sum each customer's months into a baseline and a window total. Buying moves with the season for everyone (summer,
back to school), so for order counts we also need the **seasonal change**: the median change of all customers who
bought in both periods. A count is *declining* or *rising* only when its change, beyond the seasonal change, passes the
indicator's threshold.
"""),
        code('''
customers = monthly["customer_id"].unique()


def period_totals(months):
    """Each customer's monthly numbers summed over the given months (0 when they bought nothing)."""
    in_period = monthly[monthly["month"].isin(months)]
    return in_period.groupby("customer_id").sum(numeric_only=True).reindex(customers, fill_value=0)


baseline = period_totals(BASELINE)
window = period_totals(WINDOW)
for period in (baseline, window):
    period["promotion_order_share"] = (period["promotion_orders"] / period["orders"]).where(period["orders"] >= 3).round(4)

seasonal = {}
for indicator in ["family_pack_orders", "indulgent_orders", "small_format_snack_orders", "indulgent_units"]:
    both = (baseline[indicator] != 0) & (window[indicator] != 0)          # customers with activity in both periods
    seasonal[indicator] = round(float((window[indicator] - baseline[indicator])[both].median()), 4)

print("seasonal change (median, customers active in both periods):", seasonal)
pd.DataFrame({"baseline": baseline.loc[CUSTOMER_ID], "window": window.loc[CUSTOMER_ID]})
'''),
        code('''
def direction(before, now, threshold, expected=0.0):
    """new / stopped / no_activity on raw activity; else rising / declining / stable on the change beyond `expected`."""
    if before == 0 and now == 0:
        return "no_activity"
    if before == 0:
        return "new"
    if now == 0:
        return "stopped"
    beyond = (now - before) - expected
    return "rising" if beyond >= threshold else "declining" if beyond <= -threshold else "stable"


def check(name, value, rule, passes):
    return {"check": name, "value": value, "rule": rule, "passes": bool(passes)}


b, w = baseline.loc[CUSTOMER_ID], window.loc[CUSTOMER_ID]
'''),
        md("""
## 5. Must-have 1, the established format declines

Rule: at least 2 family-pack orders in the baseline, and at most half as many in the window.
"""),
        code('''
m1 = pd.DataFrame([
    check("baseline family-pack orders", b["family_pack_orders"], ">= 2", b["family_pack_orders"] >= 2),
    check("window family-pack orders", w["family_pack_orders"], f"<= half of baseline ({0.5 * b['family_pack_orders']})",
          w["family_pack_orders"] <= 0.5 * b["family_pack_orders"]),
])
family_pack_decline = m1["passes"].all()
print("M1 established format declines:", family_pack_decline)
m1
'''),
        code('''
change = (window["family_pack_orders"] - baseline["family_pack_orders"])[baseline["family_pack_orders"] > 0]
mine_change = w["family_pack_orders"] - b["family_pack_orders"]
print(f"{len(change)} customers bought family packs in the baseline; this customer's change {mine_change:+.0f} "
      f"is lower than {(change > mine_change).mean():.0%} of them")

ax = change.plot(kind="hist", bins=range(int(change.min()) - 1, int(change.max()) + 2), figsize=(7, 3), color="lightgrey", edgecolor="grey")
ax.axvline(mine_change, color="red", linewidth=2, label="this customer")
ax.axvline(seasonal["family_pack_orders"], color="black", linestyle="--", label="seasonal (median)")
ax.set_title("Change in family-pack orders, customers who bought them in the baseline")
ax.set_xlabel("window minus baseline")
ax.legend()
plt.tight_layout()
plt.show()
'''),
        md("""
## 6. Must-have 2, the ritual's brand is kept in another format

The **ritual brands** are the brands this customer bought in family packs in the baseline. We count their units:

- in the baseline, in any format;
- in the window, in **any format except the family pack**.

Rule: the baseline has at least 1 unit, and the window keeps at least half of it. The meaning (the brand) stays while
the form changes.
"""),
        code('''
my_net = net_unit_lines[net_unit_lines["customer_id"] == CUSTOMER_ID]

# net units per month, brand and pack size (returns subtract)
my_mix = my_net.groupby(["month", "category", "brand", "indulgence_tier", "pack_size"], as_index=False)["quantity"].sum()
ritual_brands = set(my_mix[my_mix["month"].isin(BASELINE) & (my_mix["pack_size"] == "family") & (my_mix["quantity"] > 0)]["brand"])
print("ritual brands:", sorted(ritual_brands))

ritual = my_mix[my_mix["brand"].isin(ritual_brands) & my_mix["month"].isin(BASELINE + WINDOW)].copy()
ritual["period"] = ritual["month"].map(lambda m: "baseline" if m in BASELINE else "window")
ritual.pivot_table(index=["brand", "pack_size"], columns="period", values="quantity", aggfunc="sum", fill_value=0)
'''),
        code('''
ritual_brand_baseline = ritual[ritual["period"] == "baseline"]["quantity"].sum()
ritual_brand_window = ritual[(ritual["period"] == "window") & (ritual["pack_size"] != "family")]["quantity"].sum()

m2 = pd.DataFrame([
    check("baseline units of the ritual brands (any format)", ritual_brand_baseline, ">= 1", ritual_brand_baseline >= 1),
    check("window units of the ritual brands (not family packs)", ritual_brand_window, f">= half of baseline ({0.5 * ritual_brand_baseline})",
          ritual_brand_window >= 0.5 * ritual_brand_baseline),
])
ritual_brand_kept = m2["passes"].all()
print("M2 ritual brand kept:", ritual_brand_kept)
m2
'''),
        md("""
## 7. Must-have 3, the meaning is still valued

Either one is enough: the customer still engages with the **occasion** on the web, or tells customer care that the
**big pack no longer fits** how they use it.
"""),
        md("""
### 7a. Web: occasion ideas hold or grow

We take this customer's web visits and their events from `digital_session` and `digital_event`, and count page views of
**occasion ideas** content. Rule: at least 2 in the window, and not declining (new, rising or stable; threshold 2).

First, how strongly is each visit tied to the customer (see `docs/identity_resolution.md`)?
"""),
        code('''
sessions = pd.read_csv(CURATED / "engagement" / "digital_session.csv", dtype=str)
events = pd.read_csv(CURATED / "engagement" / "digital_event.csv", dtype=str)

my_sessions = sessions[sessions["customer_id"] == CUSTOMER_ID].copy()
my_sessions["month"] = my_sessions["session_start_at"].str[:7]           # a visit counts in the month it started
my_events = events[["session_id", "event_at", "event_type", "content_group", "content_topic", "page_path", "search_term"]].merge(
    my_sessions[["session_id", "month"]], on="session_id")

my_sessions["identity_level"].value_counts().to_frame("visits")
'''),
        code('''
CONTENT_GROUPS = ["inspiration", "nutrition", "recipes", "occasions", "sustainability"]
content_views = my_events[my_events["content_group"].isin(CONTENT_GROUPS) & (my_events["event_type"] == "page_view")]

topic_views = content_views.pivot_table(index="month", columns="content_topic", values="session_id", aggfunc="count", fill_value=0)
topic_views = topic_views.reindex(BASELINE + WINDOW, fill_value=0)
topic_views
'''),
        code('''
ax = topic_views.plot(marker="o", figsize=(9, 3.5))
ax.axvspan(2.5, 5.5, color="grey", alpha=0.12)
ax.set_title("Content page views per month, by topic")
ax.set_ylabel("page views")
plt.tight_layout()
plt.show()
'''),
        md("One window visit with occasion ideas, step by step:"),
        code('''
occasion_views = content_views[content_views["content_topic"] == "occasion_ideas"]
window_visits = occasion_views[occasion_views["month"].isin(WINDOW)]["session_id"].unique()
if len(window_visits):
    display(my_events[my_events["session_id"] == window_visits[0]].sort_values("event_at")[
        ["event_at", "event_type", "content_group", "content_topic", "page_path", "search_term"]])
'''),
        code('''
occasion_before = int(occasion_views["month"].isin(BASELINE).sum())
occasion_now = int(occasion_views["month"].isin(WINDOW).sum())
occasion_direction = direction(occasion_before, occasion_now, threshold=2)

m3_web = pd.DataFrame([
    check("window occasion-ideas views", occasion_now, ">= 2", occasion_now >= 2),
    check("direction", f"{occasion_before} -> {occasion_now}: {occasion_direction}", "new, rising or stable",
          occasion_direction in ("new", "rising", "stable")),
])
occasion_shift = m3_web["passes"].all()
m3_web
'''),
        md("""
### 7b. Customer care: the big pack no longer fits

A packaging complaint about a **family or sharing pack** (too big, goes stale, doesn't reseal) describes a changed use
context, not simple dissatisfaction with the product.
"""),
        code('''
cases = pd.read_csv(CURATED / "engagement" / "service_case.csv", dtype=str)
pack_of_sku = products.drop_duplicates("sku").set_index("sku")["pack_size"]

my_cases = cases[cases["customer_id"] == CUSTOMER_ID].copy()
my_cases["month"] = my_cases["opened_at"].str[:7]
my_cases["product_pack_size"] = my_cases["product_sku"].map(pack_of_sku)
my_cases["large_pack_complaint"] = (my_cases["case_type"] == "complaint") & (my_cases["reason_category"] == "packaging") & \\
    my_cases["product_pack_size"].isin(["family", "sharing"])

my_cases[["opened_at", "channel", "case_type", "reason_category", "reason", "product_sku", "product_pack_size", "large_pack_complaint", "verbatim"]]
'''),
        code('''
large_pack_before = int(my_cases[my_cases["month"].isin(BASELINE)]["large_pack_complaint"].sum())
large_pack_complaints = int(my_cases[my_cases["month"].isin(WINDOW)]["large_pack_complaint"].sum())
care_large_pack = large_pack_complaints >= 1
print("large-pack complaints in the window:", large_pack_complaints, "-> fires:", care_large_pack)

meaning_valued = occasion_shift or care_large_pack
print("M3 meaning still valued:", meaning_valued, f"(web {occasion_shift}, care {care_large_pack})")
'''),
        md("""
## 8. Strengtheners

These don't decide HS02, but they add weight: trying small snack packs for the first time, and treat buying carrying on
(the category stays, so the ritual adapts rather than ends).
"""),
        code('''
small_direction = direction(b["small_format_snack_orders"], w["small_format_snack_orders"], 1, seasonal["small_format_snack_orders"])
treat_direction = direction(b["indulgent_orders"], w["indulgent_orders"], 1, seasonal["indulgent_orders"])

strengtheners = pd.DataFrame([
    check("first small snack packs", f"{b['small_format_snack_orders']} -> {w['small_format_snack_orders']}: {small_direction}", "new",
          small_direction == "new"),
    check("treat orders carry on", f"{b['indulgent_orders']} -> {w['indulgent_orders']}: {treat_direction}", "stable, rising or new",
          treat_direction in ("stable", "rising", "new")),
], index=["HS02_ORD_SMALL_FORMAT_TRIAL", "HS02_ORD_CATEGORY_KEPT"])
strengtheners
'''),
        md("""
## 9. Counter-evidence: what HS02 must not be

Each of these would explain the change another way. Both must be **false**.
"""),
        code('''
family_direction = direction(b["family_pack_orders"], w["family_pack_orders"], 2, seasonal["family_pack_orders"])

counters = pd.DataFrame([
    check("the ritual ends: treat units fall below half", f"{b['indulgent_units']} -> {w['indulgent_units']}",
          "baseline >= 2 and window < half", b["indulgent_units"] >= 2 and w["indulgent_units"] < 0.5 * b["indulgent_units"]),
    check("promotion-led: most window orders used a promotion while family packs fell",
          f"promotion share {w['promotion_order_share']}, family packs {family_direction}",
          ">= 0.5 and declining or stopped",
          pd.notna(w["promotion_order_share"]) and w["promotion_order_share"] >= 0.5 and family_direction in ("declining", "stopped")),
], index=["HS02_COUNTER_CATEGORY_EXIT", "HS02_COUNTER_PROMO_DRIVEN"])
no_counter_evidence = not counters["passes"].any()
print("no counter-evidence:", no_counter_evidence)
counters
'''),
        md("""
## 10. Market context: a tailwind, not proof

Google Trends and Sprinklr show on-the-go and ritual language in the customer's market and categories. That is about the
market, not about this person, so it never counts towards the decision. Golden records it separately:
"""),
        code('''
print("context:", claim["context_evidence"], "| market tailwind:", claim["has_market_tailwind"])
'''),
        md("""
## 11. Could it be another use case?

The closest neighbour is **HS01** (smaller packs because of balance). HS01 would need balance evidence: treats bought
with better-for-you products, or balance content on the web. Golden scores every use case; HS02 should be this
customer's primary reading.
"""),
        code('''
mine_all = hidden_signal[hidden_signal["customer_id"] == CUSTOMER_ID]
mine_all[["use_case", "use_case_name", "fit_level", "status", "is_primary_reading", "is_alternative_reading", "disqualifiers_fired"]]
'''),
        md("""
## 12. Do our numbers match the pipeline's?

We rebuilt everything above without the pipeline's signal code. Now we compare with what it wrote:

- `curated/signals/customer_signal_change`: the indicator values per period, and their direction;
- `curated/signals/hs_customer_evidence`: whether each HS02 rule fired.
"""),
        code('''
signal_change = pd.read_csv(CURATED / "signals" / "customer_signal_change.csv", dtype=str)
pipeline = signal_change[signal_change["customer_id"] == CUSTOMER_ID].set_index("indicator_code")

ours = pd.DataFrame([
    {"indicator": "family_pack_orders", "baseline_ours": b["family_pack_orders"], "window_ours": w["family_pack_orders"], "direction_ours": family_direction},
    {"indicator": "ritual_brand_units", "baseline_ours": ritual_brand_baseline, "window_ours": ritual_brand_window, "direction_ours": None},
    {"indicator": "occasion_content_views", "baseline_ours": occasion_before, "window_ours": occasion_now, "direction_ours": occasion_direction},
    {"indicator": "care_large_pack_complaints", "baseline_ours": large_pack_before, "window_ours": large_pack_complaints, "direction_ours": None},
    {"indicator": "small_format_snack_orders", "baseline_ours": b["small_format_snack_orders"], "window_ours": w["small_format_snack_orders"], "direction_ours": small_direction},
    {"indicator": "indulgent_orders", "baseline_ours": b["indulgent_orders"], "window_ours": w["indulgent_orders"], "direction_ours": treat_direction},
    {"indicator": "indulgent_units", "baseline_ours": b["indulgent_units"], "window_ours": w["indulgent_units"], "direction_ours": None},
    {"indicator": "promotion_order_share", "baseline_ours": b["promotion_order_share"], "window_ours": w["promotion_order_share"], "direction_ours": None},
]).set_index("indicator")

compare = ours.join(pipeline[["baseline_value", "window_value", "direction"]])
compare[["baseline_value", "window_value"]] = compare[["baseline_value", "window_value"]].astype(float)
compare[["baseline_ours", "window_ours"]] = compare[["baseline_ours", "window_ours"]].astype(float)


def same(ours, theirs):
    """Equal within rounding, or both empty. An empty 'ours' means we didn't compute it."""
    return ours.isna() | ((ours - theirs).abs() < 1e-4) | (ours.isna() & theirs.isna())


compare["matches"] = (
    same(compare["baseline_ours"], compare["baseline_value"])
    & same(compare["window_ours"], compare["window_value"])
    & (compare["direction_ours"].isna() | (compare["direction_ours"] == compare["direction"]))
)
compare
'''),
        code('''
evidence = pd.read_csv(CURATED / "signals" / "hs_customer_evidence.csv", dtype=str)
pipeline_rules = evidence[(evidence["customer_id"] == CUSTOMER_ID) & (evidence["use_case"] == "HS02")].set_index("evidence_code")

our_rules = pd.Series({
    "HS02_ORD_FAMILY_PACK_DECLINE": family_pack_decline,
    "HS02_ORD_RITUAL_BRAND_KEPT": ritual_brand_kept,
    "HS02_WEB_OCCASION_SHIFT": occasion_shift,
    "HS02_CARE_LARGE_PACK_FIT": care_large_pack,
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
if family_pack_decline or ritual_brand_kept:
    personal_sources.add("orders")
if occasion_shift:
    personal_sources.add("web")
if care_large_pack:
    personal_sources.add("care")

verdict = pd.DataFrame([
    check("M1 established format declines", family_pack_decline, "required", family_pack_decline),
    check("M2 ritual brand kept in another format", ritual_brand_kept, "required", ritual_brand_kept),
    check("M3 meaning still valued", f"web {occasion_shift}, care {care_large_pack}", "required", meaning_valued),
    check("no counter-evidence", ", ".join(counters.index[counters["passes"]]) or "none fired", "required", no_counter_evidence),
    check("independent personal sources", ", ".join(sorted(personal_sources)), ">= 2 (brief §5)", len(personal_sources) >= 2),
    check("our numbers match the pipeline", f"{compare['matches'].sum()}/{len(compare)} values, {rules['matches'].sum()}/{len(rules)} rules", "all",
          compare["matches"].all() and rules["matches"].all()),
])
proven = verdict["passes"].all()
display(verdict)
print(f"HS02 proven from curated data: {proven}")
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
print("built as an HS02 positive:", (truth["use_case"] == "HS02").any() and (truth["seed_role"] == "positive").any())
'''),
    ]


# ------------------------------------------------------------------------------------------------ HS02 sections
def volume_cells():
    return [
        md("""
## Units hide volume: how much of the ritual brand is kept, in grams

Must-have 2 counts **units** of the ritual brand. A family pack and a snack pack are both "1 unit", so "the brand is
kept" can hide a large drop in how much the household actually eats. We weigh it: grams = units x the pack's net
weight, and price per 100 g = spend / grams.
"""),
        code('''
priced = lines[["order_id", "chosen_product_id", "quantity", "line_amount"]].merge(
    sales[sales["customer_id"] == CUSTOMER_ID][["order_id", "month"]], on="order_id").merge(
    products[["product_id", "brand", "pack_size", "net_quantity", "net_unit"]], left_on="chosen_product_id", right_on="product_id")
priced = priced[priced["month"].isin(BASELINE + WINDOW) & priced["brand"].isin(ritual_brands)].copy()
priced["period"] = priced["month"].map(lambda m: "baseline" if m in BASELINE else "window")
priced["grams"] = priced["quantity"] * priced["net_quantity"].astype(float)
priced["spend"] = priced["line_amount"].astype(float)

volume = priced.groupby(["period", "pack_size"])[["quantity", "grams", "spend"]].sum()
volume["price_per_100g"] = (100 * volume["spend"] / volume["grams"]).round(2)
display(volume)

per_period = priced.groupby("period")[["quantity", "grams", "spend"]].sum()
grams_change = per_period.loc["window", "grams"] / per_period.loc["baseline", "grams"] - 1
price_before = round(100 * per_period.loc["baseline", "spend"] / per_period.loc["baseline", "grams"], 2)
price_now = round(100 * per_period.loc["window", "spend"] / per_period.loc["window", "grams"], 2)
print(f"ritual brand grams {per_period.loc['baseline', 'grams']:.0f} -> {per_period.loc['window', 'grams']:.0f} ({grams_change:+.0%}); "
      f"units {per_period.loc['baseline', 'quantity']:.0f} -> {per_period.loc['window', 'quantity']:.0f}")
print(f"price per 100 g: {price_before} -> {price_now}")
extra_signals["ritual brand volume in grams"] = (f"{grams_change:+.0%}", "caution" if grams_change < -0.5 else "supports")
extra_signals["ritual brand price per 100 g"] = (f"{price_before} -> {price_now}", "supports" if price_now >= price_before else "caution")
'''),
    ]


def robustness_cells():
    return [
        md("""
## Robustness: does it hang on a single order?

We drop each of the customer's orders (and returns) in the baseline and window in turn, and recompute the two order
must-haves: family packs halve (M1), and the ritual brand is kept in another format (M2).
"""),
        code('''
my_sales = sales[(sales["customer_id"] == CUSTOMER_ID) & sales["month"].isin(BASELINE + WINDOW)]
my_period_lines = my_net[my_net["month"].isin(BASELINE + WINDOW)]
drops = []
for order_id in my_period_lines["order_id"].unique():
    kept_sales = my_sales[my_sales["order_id"] != order_id]
    kept_lines = my_period_lines[my_period_lines["order_id"] != order_id]
    fam_b = kept_sales[kept_sales["month"].isin(BASELINE)]["is_family_pack"].sum()
    fam_w = kept_sales[kept_sales["month"].isin(WINDOW)]["is_family_pack"].sum()
    in_base = kept_lines[kept_lines["month"].isin(BASELINE)]
    brands = set(in_base[(in_base["pack_size"] == "family") & (in_base["quantity"] > 0)]["brand"])
    rb = in_base[in_base["brand"].isin(brands)]["quantity"].sum()
    in_win = kept_lines[kept_lines["month"].isin(WINDOW)]
    rw = in_win[in_win["brand"].isin(brands) & (in_win["pack_size"] != "family")]["quantity"].sum()
    m1_ok = fam_b >= 2 and fam_w <= 0.5 * fam_b
    m2_ok = rb >= 1 and rw >= 0.5 * rb
    row = my_period_lines[my_period_lines["order_id"] == order_id].iloc[0]
    drops.append({"dropped": row["ordered_at"][:10], "type": row["order_type"], "family packs": f"{fam_b} -> {fam_w}",
                  "ritual brand units": f"{rb:g} -> {rw:g}", "M1": m1_ok, "M2": m2_ok, "HS02 orders still hold": m1_ok and m2_ok})
drops = pd.DataFrame(drops)
holds = int(drops["HS02 orders still hold"].sum())
print(f"HS02's order evidence still holds with any one order removed: {holds} of {len(drops)}")
extra_signals["robustness: drop any one order"] = (f"holds {holds}/{len(drops)}", "supports" if holds == len(drops) else "caution")
drops
'''),
    ]


HS02_WORDS = [
    ("pack no longer fits", ["too big", "too much", "stale", "goes soft", "reseal", "closed again", "half of it", "waste"], "supports", "neutral"),
    ("the occasion", ["family", "party", "movie", "weekend", "lunchbox", "on the go", "guests", "together", "tradition"], "supports", "neutral"),
    ("life event", ["kids have left", "left home", "empty nest", "new baby", "moved", "retired", "living alone",
                    "just the two of us", "just us", "divorce", "pregnan"], "caution", "clear"),
]


# ------------------------------------------------------------------------------------------------ per-customer notes
NOTES = {}      # customer_id -> {"story" | "own_words" | "household" | "exposure" | "neighbours" | "recent" | "conclusion": markdown}

NOTES["cus_0ed89ba5ac0452e6969c2ba36aaa3465"] = {
    "story": """
**Reading the timeline (Veronica Harrison).** One Oreo family pack every few weeks, then a clean break:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | four orders, each with **one Oreo family pack** (18 oz); a Cadbury 6-bar pack once | the established ritual |
| 17 Jul | the last family pack she ever buys | |
| 10 Aug | reads **small get-together ideas**; that evening orders **five Oreo Thins packs** | the occasion shrinks, the brand stays |
| Aug–Oct | seven orders, all Thins or single Cadbury bars; returns to *small get-together ideas* and *coffee-break treats* | the new pattern |
| 1 Oct | complains: *"The kids have left home and the family size is just too much. Very disappointed."* | the reason, seven weeks after the switch (eleven after her last family pack) |
| 3 Oct | chases the complaint: *"have not heard back"*; both cases closed 4 Oct with *information* | |
| 19–21 Nov | reads *gift ideas*, then buys a Cadbury Roast Almond **6-bar pack** with her Thins | probably a gift (see the recent reading) |

She explains the change in October, long after she has made it.
""",
    "own_words": """
**What she said.** One sentence carries the whole hidden signal: *"The kids have left home and the family size is just
too much."* It has all three parts: a **life event** (the kids left), the **format** no longer fitting (too much), and
the ritual's **meaning** (it was a *family* size). The pipeline reads only the reason code, *pack_too_large*: enough to
fire HS02's care rule, but the life event is lost.
""",
    "household": """
**The profile is 32 months out of date.** It still says *family with young children*, a household of four, last
updated in April 2024. Her own words say the children have left. Two consequences:

- **HS10 can't see it.** HS10 (*a life transition changes category expectations*) needs a life-stage change in the
  profile, and there is none. The only record of her life event is a sentence in a care case.
- **Activation could misfire.** Anything personalised on household (family-size offers, content for young children)
  would speak to a household that no longer exists.
""",
    "exposure": """
**Brand influence: none.** All four window visits with occasion content were her own (direct or Google). The
newsletter only starts bringing her to occasion content in November, after the window.
""",
    "neighbours": """
**Why HS02, and where HS10 fits.**

- **HS10, a life transition (level 7):** the life event is real, and it's the **why** behind the change. But HS10 says
  the transition changes what she expects from the *category*, and here nothing about the category changed: same brand,
  same treat, same kind of occasion, only smaller. HS02 describes **what** changed (the format of a family ritual). The
  two readings fit together: the life event caused the ritual to stop fitting. Golden can't link them, because it
  never sees the life event.
- **HS01, indulgence renegotiated (level 7):** smaller packs fire HS01's pack-mix rule, but there is no balance
  evidence: no better-for-you products, no balance content, no balance words. Correctly not HS01.
- **HS07, tradition adapting (level 7):** price per pack fell from 8.99 to 3.74, but per 100 g she pays **49% more**
  (1.02 → 1.52). Not a price story.
""",
    "recent": """
**"Not seen", because of a probable gift.** The recent reading needs her last three orders to carry fewer large packs
than usual. Two do (8 and 11 Nov, single bars only), but the latest (21 Nov) holds a Cadbury Roast Almond **6-bar pack**,
which counts as a large pack. It's a different brand from the ritual's (Oreo), and she read *gift ideas* two days
before. Most likely a holiday gift, not a return of the ritual. The recent reading can't tell the two apart.
""",
    "conclusion": """
## Analyst's conclusion: Veronica Harrison

**HS02 holds, and the textbook case is richer than the rules show.** All must-haves are met, the numbers match the
pipeline, no single order carries the result (11 of 11), and the answer key confirms an HS02 positive (P09, Ritual
Adapter). She is in the *Ritual adapters* audience, reachable by email, SMS and web, with brand act AU13 *Ritual
Refresh*.

**What the data shows beyond the rules.**

1. **She buys more Oreo, not less.** 2,056 g → 2,610 g (+27%), at 49% more per 100 g. "Too much" means too much **per
   opening**, not per month: the family pack no longer fits a household of two, so she buys smaller packs more often
   (4 → 7 orders). This is exactly HS02 (the form changes, the ritual stays), and it rules out cutting back.
2. **The occasion shrank with the household.** Her occasion reading is *small get-together ideas*.
3. **The life event is in her words, not in the data model.** The profile still describes young children; HS10 can't
   fire; personalisation could address the wrong household.
4. **"Mini" is a half-size pack.** The Oreo Thins *Regular Pack* (261 g) is labelled `mini` in the catalogue, so it
   counts as a "small snack pack". It's half the family pack, not a snack pack.
5. **The recent reading says "not seen" because of a probable gift.**

**Suggested improvements** (not made here): read care verbatims for life events and feed them to HS10 (and flag the
profile for an update); exclude gift-season, off-brand large packs from HS02's recent reading, or read it per ritual
brand; check the catalogue's pack-size labels against net weight.
""",
}

NOTES["cus_1d26a4efb6f0586e81faa281b2ed20f1"] = {
    "story": """
**Reading the timeline (Larry Coleman).** Five Oreo family packs, then never again:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | five orders, **one Oreo family pack each**, nothing else; one search for *"sharing box"* (3 Jul) | the established ritual |
| 30 Jul | the last family pack | |
| 8 Aug | first window order: **six Oreo Thins packs** | the switch, before any occasion content |
| 11–20 Aug | the newsletter brings him to *breakfast on the go*, *movie-night snacks* and *family movie-night ideas* | |
| 15 Sep, 19 Oct | comes back **on his own** (Google) to *movie-night snacks* | the occasion he cares about |
| Aug–Oct | eight orders, every one with Oreo Thins (Cadbury single bars in three) | the new pattern |
| 23 Oct | complains: *"too big for us now; half of it goes stale before we finish it"* | the reason, eleven weeks after the switch |
| Nov | three more orders, Thins and single bars; still reading occasion ideas | still going |

Like Veronica Harrison (notebook 1), he changes first and explains later.
""",
    "own_words": """
**What he said.** *"too big for us now; half of it goes stale before we finish it."* Two things are in that sentence.
**"Goes stale"** names the actual problem: **freshness per opening**, not the amount he wants. And **"for us now"**
implies something changed at home, without saying what. No life-event phrase matches, and we shouldn't invent one.
""",
    "household": """
**The household: probably changed, unconfirmed.** The profile says *family with teens*, four people, unchanged for 26
months. "Too big for us **now**" suggests the household got smaller (teenagers grow up and leave), but nothing in the
data says so. Unlike Veronica's, his words don't contradict the profile; they just leave the question open. HS10 has
nothing to read here.
""",
    "exposure": """
**Brand influence: a nudge, after the fact.** The newsletter brought him to occasion content twice in August, but
only **after** the switch on 8 Aug. His later visits to *movie-night snacks* were his own (Google), so the campaign
showed him an occasion he then came back to by himself.
""",
    "neighbours": """
**Why HS02.**

- **HS10, a life transition (level 7):** the basket change fires, and so do two timing rules: more weekend orders and
  more late orders. In his local time (Oregon), weekend orders went from 0 of 5 to 3 of 8, and evening orders after 8 pm
  from 1 to 3. That fits a movie-night ritual, but the counts are small, and there's no life event. HS02 fits better.
- **HS01, indulgence renegotiated (level 7):** smaller packs fire the pack-mix rule, but there's nothing about
  balance: no better-for-you products, no balance content. Correctly not HS01.
- **HS07, tradition adapting (level 7):** price per unit fell (5.24 → 3.77); per 100 g it rose 49% (1.02 → 1.52).
""",
    "recent": """
**Still happening, and speeding up.** No large pack in his last three orders (usual share 0.38): *holding lower*. He
orders more often than before (the last gaps 9, 10 and 5 days against a usual 14), and still reads occasion ideas in
November. Golden reads *seen*.
""",
    "conclusion": """
## Analyst's conclusion: Larry Coleman

**HS02 holds, cleanly.** Every must-have is met, the numbers match the pipeline, no single order carries the result
(13 of 13), and the answer key confirms an HS02 positive (P09, Ritual Adapter). He is in *Ritual adapters*, reachable
by email, SMS and web, with brand act AU13 *Ritual Refresh*.

**What the data shows beyond the rules.**

1. **He eats much more Oreo than before.** 2,570 g → 4,176 g (**+62%**), treat units 5 → 20, at 49% more per 100 g.
   The family pack's problem was staleness, not size: fresh smaller packs, opened one at a time, mean more gets eaten.
   For the brand, the ritual's adaptation *grew* the business with this customer.
2. **The ritual has a name: movie night.** Three of his five window occasion visits are movie-night pages, two found on
   his own; a few more weekend and evening orders point the same way. A *Ritual Refresh* message can be specific.
3. **"For us now" is a hint, not a fact.** Something at home may have changed; the profile (family with teens,
   26 months old) can't confirm it.
4. **The care rule fires on a reason code that undersells the complaint.** *pack_too_large* records "too big"; the
   text says "goes stale", which points to resealable or portioned packs, a product answer, not only a message.

**Suggested improvements** (not made here): keep the care verbatim's *why* (stale, too much, doesn't reseal) next to
the reason code; read occasion content by occasion (movie night, breakfast) so activation can name the ritual.
""",
}

NOTES["cus_3fa25a06d43154588ed3138757349db4"] = {
    "story": """
**Reading the timeline (Justin Gonzales).** A breakfast ritual, not a treat ritual:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | six orders, each **one belVita 12-pack** (48 biscuits), nothing else | breakfast for a household |
| 25 Jul | the last 12-pack of the window | |
| 2 Aug | phones care: *"The kids have left home and the belVita 12-pack family size is just too much"* | the reason, **before** the switch |
| 4 Aug | *"still waiting for a reply … this is my second message"* | |
| 6–15 Aug | reads *breakfast on the go* twice, on his own | the occasion |
| 19 Aug – 27 Oct | seven orders of **belVita single packs** (2–4 at a time); one Oreo Thins pack on 15 Oct | the new pattern |
| 17 Nov | a **12-pack again**, next to single packs | see the recent reading |

Unlike Veronica Harrison and Larry Coleman (notebooks 1 and 2), he says why **first** and changes afterwards.
""",
    "own_words": """
**What he said.** *"The kids have left home and the family size is just too much"*, almost word for word what
Veronica Harrison said (notebook 1), about a different brand. The occasion is in his reading, not his words: every
occasion page he visits is *breakfast on the go*. His follow-up (*"this is my second message"*) shows the complaint
waited two days for an answer.
""",
    "household": """
**The profile contradicts itself and him.** It says *couple, young professional*, two people, unchanged for 35
months: no children at all. He says the kids have left home. Either the profile was wrong from the start or it was never
updated; in both cases nothing in the data model knows this household changed. HS10 can't fire.
""",
    "exposure": """
**Brand influence: little.** Three of five window visits to occasion content were his own (Google or direct); two came
from the newsletter. He first read *breakfast on the go* in May, also from the newsletter, but he went back to it on
his own after the complaint.
""",
    "neighbours": """
**Why HS02, and two HS02 rules that don't fit him.**

- **HS10, a life transition (level 7):** basket change, more orders on the app, **fewer** weekend orders (−0.5).
  Fewer weekend orders fits a weekday breakfast routine for one or two people. The life event is in his words; the
  profile can't show it. As in notebook 1, HS10 is the *why*, HS02 the *what*.
- **HS01 (level 10):** correctly nowhere near: there are no treats to renegotiate.
- **HS07 (level 8):** price per unit fell from 8.48 to 1.35 (a single pack against a 12-pack); per 100 g it rose
  **75%** (1.42 → 2.48).
- **HS02's treat rules are blind here.** The counter-rule *"the ritual ends"* reads **treat** units, and he had none
  (0 → 1), so it can never fire for a breakfast ritual. The strengthener *"treat orders carry on"* fires because of one
  Oreo Thins pack, which has nothing to do with his ritual.
""",
    "recent": """
**Still happening, with a 12-pack on 17 Nov.** The last three orders hold no, no, then one large pack (share 0, 0, 0.33
against a usual 0.5): *fading lower*. Golden still reads *seen*, carried by large packs being bought far less often
(115 days since the previous one). Why a 12-pack in mid-November? One guess, which the data can't confirm: the kids
coming home for Thanksgiving (26 Nov). Worth checking after the next run.
""",
    "conclusion": """
## Analyst's conclusion: Justin Gonzales

**HS02 holds, and he's the case that tests the card's edges.** Every must-have is met, the numbers match the pipeline,
no single order carries it (13 of 13), and the answer key confirms an HS02 positive (P28, *Breakfast on the Go*). He's
in *Ritual adapters*, reachable by email, SMS and web (and allows advertising).

**What the data shows beyond the rules.**

1. **His ritual really did shrink.** belVita grams fell **67%** (3,594 → 1,200 g) while units quadrupled (6 → 24): one
   12-pack is 48 biscuits, a single pack 4. Unlike notebooks 1 and 2, where the household ate *more* after the change,
   here fewer people are eating breakfast. The ritual adapts *and* gets smaller. He pays 75% more per 100 g for it.
2. **The ritual isn't a treat.** HS02's counter-rule (*the ritual ends*) and one strengthener read treat units, so they
   are blind to a better-for-you breakfast ritual: if he stopped buying belVita altogether, nothing would flag it.
3. **The reason came first.** He complained two weeks before the switch, then changed. Activation can lean on that:
   he has told the brand exactly what he needs.
4. **The profile is wrong** (a couple with no children who say the kids left home); HS10 can't see the transition.
5. **Care made him wait.** A second message after two days.

**Suggested improvements** (not made here): let HS02's "ritual ends" counter-rule read the **ritual brand's** units
(here belVita), not treat units; read life events from care text (as in notebook 1); keep an eye on short-lived returns
to the big pack around holidays.
""",
}

NOTES["cus_759f935dfba55b158e1e136aa7de19d2"] = {
    "story": """
**Reading the timeline (Sheila Morales).** From the party size to the regular pack, still a sharing pack:

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | five orders, each with an **Oreo Party Size** (685 g), sometimes a Regular Pack next to it | the established ritual |
| 30 Jul | the last Party Size | |
| 6 Aug | the newsletter brings her to *small get-together ideas* and *quick shared treats* | |
| 13 Aug – 28 Oct | seven orders of **Oreo Regular Packs** (377 g), one to two at a time; Cadbury twice | the new pattern: still a sharing pack, just smaller |
| 15 Sep | the newsletter again, *small get-together ideas* | |
| 4 Oct | phones care: *"once opened the Party Size cannot be closed again and goes soft"* | the reason, seven weeks after the switch |
| 20 Nov | an Oreo **Family Size** (514 g) next to two Regular Packs | the big pack, back for the holidays? |
""",
    "own_words": """
**What she said.** *"once opened the Party Size cannot be closed again and goes soft."* That's a complaint about the
**pack** (it doesn't reseal), not about the **occasion** (a household that got smaller). Her words alone would point
to a product fix, a resealable party pack, rather than a changed ritual. The occasion evidence comes from her web
reading (*small get-together ideas*), not her words. Like Larry Coleman (notebook 2), the problem she names is
freshness.
""",
    "household": """
**No conflict.** The profile says *couple, established family*, two people, unchanged for 52 months, and nothing she
said describes a life event. A couple buying party-size packs makes sense if the packs were for gatherings, which is
how the answer key describes her.
""",
    "exposure": """
**Brand influence: all of it, in the window.** Both window visits to occasion content came from the monthly
newsletter. She came back to *small get-together ideas* on her own only in November, after the window. Her switch
(13 Aug) came a week after the first newsletter visit (6 Aug). Of the four HS02 customers so far, she is the only one
whose occasion evidence is entirely campaign-led.
""",
    "neighbours": """
**Why HS02, and no close rival.** Nothing else comes near: HS01, HS04, HS05, HS07, HS08 and HS10 all sit at level 8
on generic evidence (treats kept, brand content held, a basket change). There's no balance evidence for HS01 and no
life event for HS10. The real alternative isn't another use case. It's **no hidden signal at all**: a customer
annoyed by a pack that doesn't reseal, who switched to the next pack down.
""",
    "recent": """
**"Not seen", by design.** The recent reading looks for fewer **large** packs, and large means sharing *or* family.
Her Party Size and her Regular Pack are both large, so her usual share is 1.0 and her last three orders are 0.5, 1.0
and 1.0. The switch she made is invisible to this measure. The Family Size on 20 Nov doesn't change that.
""",
    "conclusion": """
## Analyst's conclusion: Sheila Morales

**HS02 holds on the rules, but it's the thinnest case of the four.** Every must-have is met, the numbers match the
pipeline, no single order carries it (12 of 12), and the answer key confirms an HS02 positive (P29, *Smaller
Gatherings Host*). She's in *Ritual adapters*.

**What a sceptic should know.**

1. **She didn't move to small packs.** Party Size (685 g) to Regular Pack (377 g): both are sharing packs. Her volume
   barely changed (**−9%** in grams) and her benefit mix moved only +0.07 towards portion control (two single Cadbury
   bars). The "first small snack packs" strengthener fires on those two bars alone.
2. **Her words are about the pack, not the occasion.** *"cannot be closed again and goes soft"* fits a pack-design
   problem as well as a ritual that no longer fits.
3. **The occasion evidence is all newsletter.** Both window visits came from campaigns. Without them, must-have 3
   would rest on the packaging complaint alone.
4. **The recent reading can't see her switch.** Both packs count as "large", so it says *not seen* whatever she does.

The pieces still line up (smaller gatherings content, a smaller sharing pack, an explicit complaint about the big one),
and the answer key agrees. But a human reading her record would want one more signal before calling it a changed
ritual rather than an annoying pack.

**Suggested improvements** (not made here): read the shift as a step **down** in pack weight, not only "family to
small"; use the same step in the recent reading; mark reason evidence that comes only from campaigns.
""",
}

NOTES["cus_84c5032861df55619fc5367741ae161c"] = {
    "story": """
**Reading the timeline (Brian Wright).** A quiet customer: eight web visits in seven months.

| When | What happened | What it means |
| --- | --- | --- |
| May–Jul | four orders, **one Oreo family pack each**, nothing else | the established ritual |
| 1–9 Jul | searches **"chocolate"** and **"dark chocolate"** | looking beyond cookies |
| 24 Jul | the last family pack of the window | |
| 14 Aug | first window order: **Oreo Thins** + belVita singles; a week later, **single Cadbury bars** | the switch, and a second treat |
| Aug–Oct | eight orders alternating Oreo Thins and single Cadbury bars | the new pattern |
| 24 Aug, 29 Sep | reads *breakfast on the go*, then *quick shared treats* (both on his own) | his only occasion reading |
| 21 Sep | complains: *"too big for us now; half of it goes stale before we finish it"* | the reason, five weeks after the switch |
| 12 Nov | an **Oreo family pack again**, next to a single bar | the old format back? |
| 22 Nov | Oreo Thins + a Cadbury Roast Almond **6-bar pack** | gift season (as for Veronica Harrison, notebook 1) |
""",
    "own_words": """
**What he said.** The same words as Larry Coleman (notebook 2): *"too big for us now; half of it goes stale before we
finish it."* Freshness again, and the same open hint (*"for us now"*). His only other words are two searches for
chocolate in July, a month before single Cadbury bars appear in his orders.
""",
    "household": """
**No conflict, one open question.** The profile says *family with teens*, four people, unchanged for 29 months. As for
Larry, *"for us now"* suggests a smaller household without saying so.
""",
    "exposure": """
**Brand influence: none in the window.** Both occasion visits were his own (direct). The newsletter brought him to the
site twice in July and not since: HS10's *campaign response stopped* rule picks that up.
""",
    "neighbours": """
**Why HS02.**

- **HS01, indulgence renegotiated (level 7, partial):** smaller packs and three belVita singles in his first window
  order. But belVita doesn't come back, and he reads no balance content. Not HS01.
- **HS07, tradition adapting (level 7):** price per unit fell (5.24 → 3.19), per 100 g of Oreo it rose 49%.
- **HS10 (level 8):** a basket change and newsletter visits stopping; no life event.
""",
    "recent": """
**"Not seen": the family pack came back.** His last three orders (7, 12 and 22 Nov) hold large packs in two: the Oreo
**family pack** on 12 Nov and a Cadbury 6-bar on 22 Nov. The second looks like a gift; the first is the ritual's own
format, three and a half months after he stopped buying it. One pack isn't a reversal, but it's the first real sign of
one among the five.
""",
    "conclusion": """
## Analyst's conclusion: Brian Wright

**HS02 holds, at the edge.** The answer key calls him a **boundary user** (P09, *Ritual Adapter (boundary user)*),
and the data shows why:

1. **The web evidence sits exactly on the threshold.** Must-have 3 by web needs at least 2 occasion views; he has
   exactly 2, one of them *breakfast on the go*, which isn't his ritual's occasion. Lose one and the web half fails;
   must-have 3 would then rest on the care complaint alone.
2. **A quiet customer.** Eight web visits in seven months; little to read.
3. **The family pack came back** on 12 Nov. Golden's recent reading is *not seen*, and here that's a fair reading.

**What holds well.** The orders are clear (family packs 4 → 0, Oreo kept 4 → 9 units, 12 of 12 in the robustness
test), the complaint is explicit, and he still eats more Oreo by weight (**+14%**) at 49% more per 100 g, the same
freshness story as Larry Coleman. He's in *Ritual adapters*, reachable by email, SMS and web.

**A detail.** Single Cadbury bars appear a month after he searched for chocolate. Part of the new pattern is a second
treat added, not only the old one resized.

**Suggested improvement** (not made here): for customers this close to a threshold, golden could flag the reading as
fragile (as level 1 hides that a single page view decides one must-have).
""",
}


def note(customer_id, key):
    text = NOTES.get(customer_id, {}).get(key)
    return [md(text)] if text else []


def assemble(base, customer_id):
    """Base cells + the shared and HS02 sections, in reading order; headings numbered at the end."""
    def at(prefix):
        return next(i for i, c in enumerate(base) if c.source.startswith(prefix))

    upto_counters = base[:at("## 10. Market context")]                 # setup ... counter-evidence
    reconcile = base[at("## 12. Do our numbers"):at("## 13. Verdict")]
    verdict = base[at("## 13. Verdict"):at("## 14. Blind check")]
    blind = base[at("## 14. Blind check"):]

    out = (upto_counters
           + shared.benefit_cells("The benefit response: the format changes, the meaning stays",
                                  "HS02 says the **form** of the ritual changes while its **meaning** stays. In benefit terms: units "
                                  "move from `sharing` (family and sharing packs) towards `portion_control` (single and mini packs), "
                                  "while `pleasure` holds, and the content the customer reads still carries the occasion "
                                  "(`occasion_ideas` maps to `sharing`).",
                                  ["sharing"], ["portion_control"])
           + volume_cells()
           + shared.timeline_cells() + note(customer_id, "story")
           + shared.own_words_cells(
               "For HS02 we look for three things: the pack no longer fitting (for HS02), the occasion itself (the meaning "
               "the ritual carries), and a life event, which would make HS10 (a life transition) the better reading.",
               HS02_WORDS) + note(customer_id, "own_words")
           + shared.household_cells() + note(customer_id, "household")
           + shared.exposure_cells("occasion", 'set(occasion_views["session_id"])') + note(customer_id, "exposure")
           + shared.neighbour_cells("HS02") + note(customer_id, "neighbours")
           + shared.market_cells("HS02", "Google Trends and Sprinklr show on-the-go and ritual language in the customer's market.")
           + shared.recent_cells("HS02", "large_pack_unit_share", "food units in sharing or family packs / all food units")
           + note(customer_id, "recent")
           + robustness_cells()
           + reconcile
           + shared.base_rate_cells()
           + shared.golden_activation_cells("HS02")
           + verdict
           + shared.scorecard_cells("HS02")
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
        path = HERE / f"hs02_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
