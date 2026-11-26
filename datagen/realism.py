"""Realism benchmarks (gate 3), measured from the raw files only. Definitions in datagen/realism.yaml.

    .venv/bin/python -m datagen.realism          report on the current raw sample
"""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

from . import catalog, emit, us_calendar
from .model import load_config

STATE_TZ = {st: tz for places in catalog.PLACES.values() for _, st, _, _, _, tz in places}
Z99 = 2.576


@dataclass
class Result:
    id: str
    metric: str
    observed: float | None
    n: int
    low: float | None
    high: float | None
    expect: tuple[float, float]
    status: str            # pass | fail | insufficient
    why: str



def sales_orders(rows):
    """Orders that count as purchases: not cancelled, not a return / credit (reduction) order."""
    return [o for o in rows if o.get("IsReductionOrder") != "true" and o.get("Status") != "Cancelled"]

def wilson(k: int, n: int, z: float = Z99):
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def _utc(s: str) -> datetime:
    return datetime.strptime(s[:19].replace("T", " ").replace("Z", ""), "%Y-%m-%d %H:%M:%S")


def load_raw(cfg):
    p = {ds: emit.out_path(cfg, ds) for ds in emit.SOURCES}
    read = lambda ds: list(csv.DictReader(p[ds].open(encoding="utf-8")))
    contacts = {c["Id"]: c for c in read("contact")}
    products = {r["Id"]: r for r in read("salesforce_product")}
    lines = defaultdict(list)
    for li in read("salesforce_order_item"):
        lines[li["OrderId"]].append(li)
    events = [json.loads(x) for x in p["clickstream_events"].read_text(encoding="utf-8").splitlines() if x.strip()]
    visits = {}
    for e in sorted(events, key=lambda e: e["event_ts"]):
        visits.setdefault(e["visitId"], e)
    return contacts, read("salesforce_order"), lines, products, list(visits.values())


def measure(cfg) -> dict:
    """metric -> (numerator, denominator) for proportions / ratios, (value, n) for values."""
    contacts, all_orders, lines, products, visits = load_raw(cfg)
    orders = [o for o in all_orders if o.get("IsReductionOrder") != "true"]      # placed orders (returns / credits are measured below)
    reduction = [o for o in all_orders if o.get("IsReductionOrder") == "true"]
    tz_of = lambda c: STATE_TZ.get(contacts[c]["MailingState"], "America/New_York") if c in contacts else "America/New_York"
    m = {}
    o_local = []
    for o in orders:
        tz = tz_of(o["BillToContactId"])
        utc = _utc(o["OrderedDate"])
        o_local.append((utc, tz, o))
    loc = lambda utc, tz: (us_calendar.local_date(utc, tz), us_calendar.local_hour(utc, tz))
    n = len(o_local)
    m["weekend_order_share"] = (sum(loc(u, tz)[0].weekday() >= 5 for u, tz, _ in o_local), n)
    m["night_order_share"] = (sum(loc(u, tz)[1] < 6 for u, tz, _ in o_local), n)
    m["evening_order_share"] = (sum(17 <= loc(u, tz)[1] <= 21 for u, tz, _ in o_local), n)
    v_local = [(_utc(v["event_ts"]), STATE_TZ.get(v["geo"]["region"], "America/New_York"), v) for v in visits]
    nv = len(v_local)
    m["night_visit_share"] = (sum(loc(u, tz)[1] < 6 for u, tz, _ in v_local), nv)
    m["evening_visit_share"] = (sum(17 <= loc(u, tz)[1] <= 21 for u, tz, _ in v_local), nv)
    ev = [(u, tz, v) for u, tz, v in v_local if 17 <= loc(u, tz)[1] <= 21]
    m["mobile_share_evening_visits"] = (sum(v["device"]["deviceType"] == "mobile" for _, _, v in ev), len(ev))
    # pre-holiday uplift: orders per day inside build-up windows vs other days, over baseline + window
    start, end = cfg.months("baseline")[0][0], cfg.months("window")[-1][1]
    build_up = set()
    for e in us_calendar.us_events(start.year):
        if e.key in ("memorial_day", "july_4", "labor_day", "halloween"):
            build_up |= {e.start + timedelta(days=i) for i in range((e.day - e.start).days)}   # build-up, not the day itself
    build_up = {d for d in build_up if start <= d <= end}
    days = (end - start).days + 1
    in_win = sum(1 for u, tz, _ in o_local if loc(u, tz)[0] in build_up)
    out_win = sum(1 for u, tz, _ in o_local if start <= loc(u, tz)[0] <= end and loc(u, tz)[0] not in build_up)
    m["pre_holiday_order_uplift"] = ((in_win, len(build_up)), (out_win, days - len(build_up)))
    # sunscreen units in May-Aug
    sun = [(int(float(li["Quantity"])), _utc(o["OrderedDate"]).month) for o in orders for li in lines[o["Id"]]
           if products[li["Product2Id"]]["StockKeepingUnit"].startswith("SUN-")]
    m["sunscreen_summer_share"] = (sum(q for q, mo in sun if 5 <= mo <= 8), sum(q for q, _ in sun))
    # email visits on a send day or the day after
    sends = set(us_calendar.email_send_days(start, cfg.data_through, tuple(cfg.email_send_weekdays)))
    em = [(u, tz) for u, tz, v in v_local if v["session"]["medium"] == "email"]
    m["email_visits_on_send_days"] = (sum(loc(u, tz)[0] in sends or loc(u, tz)[0] - timedelta(days=1) in sends for u, tz in em), len(em))
    # rhythm and basket size
    gaps = []
    by_c = defaultdict(list)
    for u, tz, o in o_local:
        by_c[o["BillToContactId"]].append(u)
    for ts in by_c.values():
        ts.sort()
        gaps += [(b - a).total_seconds() / 86400 for a, b in zip(ts, ts[1:])]
    m["median_days_between_orders"] = (statistics.median(gaps) if gaps else None, len(gaps))
    m["lines_per_order"] = (statistics.mean(len(lines[o["Id"]]) for o in orders) if orders else None, len(orders))
    per = defaultdict(int)
    for u, tz, v in v_local:
        per[(v["gaClientId"], u.strftime("%Y-%m"))] += 1
    m["visits_per_active_month"] = (statistics.mean(per.values()) if per else None, len(per))
    # returns, refunds and cancellations
    fam = lambda o: {products[li["Product2Id"]]["Family"] for li in lines[o["Id"]]}
    kept = [o for o in orders if o["Status"] != "Cancelled"]
    online = [o for o in orders if o["Sales_Channel__c"] in ("web", "app")]
    m["cancelled_order_share"] = (sum(o["Status"] == "Cancelled" for o in online), len(online))
    snack = [o for o in kept if fam(o) & {"Cookies", "Chocolate"}]
    m["snack_credit_rate"] = (sum(o["Type"] == "Credit Order" for o in reduction), len(snack))
    beauty = [li for o in kept for li in lines[o["Id"]] if products[li["Product2Id"]]["Family"] == "Beauty"]
    m["beauty_return_rate"] = (sum(o["Type"] == "Return Order" for o in reduction), len(beauty))
    melted = [o for o in reduction if o["Return_Reason__c"] == "melted"]
    m["melted_credits_in_summer"] = (sum(_utc(o["OrderedDate"]).month in (6, 7, 8, 9) for o in melted), len(melted))
    by_id = {o["Id"]: o for o in all_orders}
    lag = [(_utc(o["OrderedDate"]) - _utc(by_id[o["OriginalOrderId"]]["OrderedDate"])).total_seconds() / 86400
           for o in reduction if o["OriginalOrderId"] in by_id and o["Return_Reason__c"] != "out_of_stock"]
    m["median_days_to_return"] = (statistics.median(lag) if lag else None, len(lag))
    # stock-outs: substituted vs refunded affected lines
    subs = sum(bool(li.get("Substituted_For__c")) for o in kept for li in lines[o["Id"]])
    oos_snack = sum(1 for o in reduction if o["Return_Reason__c"] == "out_of_stock"
                    for li in lines[o["Id"]] if products[li["Product2Id"]]["Family"] in ("Cookies", "Chocolate"))
    m["stockout_substitution_share"] = (subs, subs + oos_snack)
    # consumer care (Pega): contacts per sales order; every customer-care credit has its case
    pega = sorted((Path(__file__).resolve().parents[1] / "data/sample/consumer/consumer_care/pega/service_operations").glob("pega_data_*.csv"))
    sr = list(csv.DictReader(pega[-1].open(encoding="utf-8"))) if pega else []
    emails = {c["Email"].lower() for c in contacts.values() if c.get("Email")}
    m["care_contacts_per_order"] = (sum(x["consumer_email"].lower() in emails for x in sr), len(kept))     # CRM customers only
    care_credits = [o for o in reduction if o["Type"] == "Credit Order" and o["Sales_Channel__c"] == "customer_care" and o["Return_Reason__c"] != "out_of_stock"]
    by_no = {o["Id"]: o["OrderNumber"] for o in all_orders}
    with_case = {x["order_reference"] for x in sr if x["reason_code_level_0"] == "Complaint"}
    m["care_credits_with_case"] = (sum(by_no[o["OriginalOrderId"]] in with_case for o in care_credits), len(care_credits))
    # Google Trends: calendar seasonality of the search series (market data)
    gt = sorted((Path(__file__).resolve().parents[1] / "data/sample/intelligence/market_intelligence/google_trends/search_trends").glob("google_trends_*.csv"))
    theme = {r["keyword"]: r["primary_theme"] for r in csv.DictReader((Path(__file__).resolve().parents[1] / "data_model/signal_model/keyword_theme_map.csv").open(encoding="utf-8"))}
    ser = {}
    for r in (csv.DictReader(gt[-1].open(encoding="utf-8")) if gt else []):
        ser.setdefault((r["keyword"], r["market_code"]), []).append((r["date"], int(r["search_volume_index"]), r["is_partial"] == "true"))
    treat = [v for (k, _), v in ser.items() if theme.get(k) == "treat_occasion"]
    m["gift_treat_peak_in_december"] = (sum(max((x for x in v if not x[2]), key=lambda x: x[1])[0].startswith("Dec") for v in treat), len(treat))
    resolve = [v for (k, _), v in ser.items() if theme.get(k) in ("restriction", "wellness")]
    lift = lambda v: statistics.mean(x[1] for x in v if x[0].startswith("Jan")) > statistics.median(x[1] for x in v)
    m["new_year_lift_restriction_wellness"] = (sum(lift(v) for v in resolve), len(resolve))
    return m


def evaluate(cfg=None, spec_path: Path = Path(__file__).with_name("realism.yaml")) -> list[Result]:
    cfg = cfg or load_config()
    bench = yaml.safe_load(spec_path.read_text(encoding="utf-8"))["benchmarks"]
    m = measure(cfg)
    out = []
    for b in bench:
        lo_e, hi_e = b["expect"]
        val = m[b["metric"]]
        if b["kind"] == "proportion":
            k, n = val
            obs = k / n if n else None
            lo, hi = wilson(k, n)
        elif b["kind"] == "ratio":
            (a, da), (c, dc) = val
            n = a
            obs = (a / da) / (c / dc) if a and c and da and dc else None
            se = math.sqrt(1 / a + 1 / c) if a and c else None
            lo, hi = (obs * math.exp(-Z99 * se), obs * math.exp(Z99 * se)) if obs else (None, None)
        else:
            obs, n = val
            lo = hi = obs
        if n < b["min_n"] or obs is None:
            status = "insufficient"
        else:
            status = "fail" if (hi < lo_e or lo > hi_e) else "pass"
        out.append(Result(b["id"], b["metric"], obs, n, lo, hi, (lo_e, hi_e), status, b["why"]))
    return out


def report(results: list[Result]) -> str:
    f = lambda x: "-" if x is None else f"{x:.3f}"
    rows = [f"  {r.id} {r.metric:28s} {r.status:12s} observed={f(r.observed)} (99% {f(r.low)}..{f(r.high)}, n={r.n}) expect {r.expect[0]}..{r.expect[1]}"
            for r in results]
    return "\n".join(rows)


if __name__ == "__main__":
    print(report(evaluate()))
