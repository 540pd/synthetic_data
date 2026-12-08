"""Write one HS02 validation notebook per customer into use_case/HS02_validation/.

Every notebook has the same cells; only CUSTOMER_ID (and the title) differ. Edit the cells here, then rerun:

    .venv/bin/python use_case/HS02_validation/build_notebooks.py
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace use_case/HS02_validation/hs02_*.ipynb
"""
from pathlib import Path

import nbformat
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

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


def main():
    c360 = pd.read_csv(REPO / "data" / "golden" / "customer_360.csv", dtype=str).set_index("customer_id")
    for old in HERE.glob("hs02_*.ipynb"):
        old.unlink()
    for rank, customer_id in enumerate(CUSTOMERS, 1):
        name = c360.loc[customer_id, "full_name"]
        nb = nbformat.v4.new_notebook()
        nb.cells = cells(customer_id, name)
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        path = HERE / f"hs02_{rank}_{customer_id[:12]}.ipynb"
        nbformat.write(nb, path)
        print("wrote", path.relative_to(REPO))


if __name__ == "__main__":
    main()
