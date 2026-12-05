"""Consumer care (Pega service requests) generated from each customer's own behaviour.

Three kinds of case, all tied to the customer's orders and segment:
  * credit cases    - every credit raised by customer care (damaged, missing, wrong item, melted, stale) has its case:
                      the customer contacts care, the agent logs the case and refunds (same product, same order)
  * return requests - a beauty return handled by customer care starts as a return request
  * segment cases   - the profile spec's care patterns (e.g. a quality complaint about the favourite before it fades,
                      packaging complaints about the family pack, product questions while comparing); with_credit
                      delivery failures also create their refund (a Salesforce credit order)
  * enquiries       - a small background chance of a product question in any month
  * compliments     - a small background chance of praise for the customer's favourite product
  * follow-ups      - a complaint still open after two days may be chased by the consumer: a child request (parent id)
Each case has a lifecycle on the extract date, with Pega's standard statuses: quality complaints are investigated with the lot
(Pending-Investigation), some cases wait on the consumer (Pending-Customer) and some questions are never answered back
(Resolved-Withdrawn, No Action). A refunded or replaced complaint may be reopened when the fix never arrives: Pega keeps
the same case, counts the reopen and records the first resolve and the last reopen. Lifecycle draws use their own stream,
so the orders and refunds do not move.
Cases from consumers who are not in the CRM are added at write time (emit), so identity resolution meets unknowns.
"""
from __future__ import annotations

import zlib
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np

from . import catalog, us_calendar
from .model import Config, Profile

CREDIT_REASON = {"delivery_damaged": "damaged_in_transit", "delivery_missing": "missing_item", "delivery_wrong_item": "wrong_item",
                 "quality_melted": "melted", "quality_stale": "quality_issue"}


@dataclass
class Case:
    at: datetime
    reason: str                        # key of config.care.reasons
    kind: str                          # credit | return | segment | enquiry
    channel: str
    channel_detail: str
    sku: dict | None
    order: object | None = None        # simulate.Order the case is about (its number is known at write time)
    resolved_at: datetime | None = None
    verbatim_no: int = 0
    lot: str = ""
    plant: str = ""
    seq: int = 0
    pending: str = ""                  # Pega status while not resolved: Pending-Customer | Pending-Investigation | "" (Open)
    withdrawn: bool = False            # the consumer never replied: Resolved-Withdrawn, No Action
    parent: "Case | None" = None       # the case a follow-up chases
    first_resolved_at: datetime | None = None   # set when the case was reopened: its first resolve
    reopened_at: datetime | None = None         # the (last) reopen; resolved_at is then the resolve after it (None: open again)
    reopen_count: int = 0


def life_rng(at: datetime, key: str):
    """A case's own stream for lifecycle and wording (does not consume the customer's stream)."""
    return np.random.default_rng([int(at.timestamp()), zlib.crc32(key.encode())])


def _channel(cfg: Config, rng):
    chans = cfg.care["channels"]
    keys = list(chans)
    w = [chans[k][0] for k in keys]
    k = keys[int(rng.choice(len(keys), p=[x / sum(w) for x in w]))]
    return k, chans[k][1]


def _lot(rng, at: datetime) -> tuple[str, str]:
    made = at - timedelta(days=int(rng.integers(20, 120)))
    return f"L{made:%y}{made.timetuple().tm_yday:03d}{'XYZ'[int(rng.integers(3))]}", f"Plant-{['PA', 'OH', 'GA', 'TX'][int(rng.integers(4))]}-{int(rng.integers(1, 9)):02d}"


def _case(cfg: Config, rng, at: datetime, reason: str, kind: str, sku, order=None, last=None, reopen: bool = False) -> Case:
    ch, detail = _channel(cfg, rng)
    spec = cfg.care["reasons"][reason]
    lo, hi = cfg.care["resolved_within_hours"]
    resolved = at + timedelta(hours=int(rng.integers(lo, hi + 1)))
    lot, plant = _lot(rng, at) if spec.get("lot") and sku else ("", "")
    case = Case(at, reason, kind, ch, detail, sku, order, resolved, int(rng.integers(len(spec["verbatim"]))), lot, plant)
    # lifecycle (own stream): investigation, waiting on the consumer, or never answered back
    L, lr = cfg.care["lifecycle"], life_rng(at, "life:" + reason)
    refunded = kind == "credit" or spec["resolution"] == "Refund"
    if reason in L["investigate"]:
        case.pending = "Pending-Investigation"
        d0, d1 = L["investigation_days"]
        case.resolved_at = at + timedelta(days=int(lr.integers(d0, d1 + 1)), hours=int(lr.integers(0, 24)))
    elif not refunded and kind not in ("follow_up", "return") and spec["level0"] != "Compliment" \
            and (spec["level0"] == "Enquiry" or spec["category"] == "Packaging") and lr.random() < L["withdrawn"]:
        case.pending, case.withdrawn = "Pending-Customer", True
        case.resolved_at = at + timedelta(days=L["withdrawn_after_days"])
    elif not refunded and (kind == "return" or spec["category"] == "Packaging") and lr.random() < L["pending_customer"]:
        case.pending = "Pending-Customer"
        case.resolved_at += timedelta(hours=int(lr.integers(*L["pending_customer_hours"])))
    if last is not None and ((last - at).days < cfg.care["open_if_after"] or case.resolved_at > last):
        case.resolved_at = None                                # not resolved by the extract date: still open / pending
    # reopen (own stream): a refund or replacement that never arrived brings the consumer back to the same case
    rr = life_rng(at, "reopen:" + reason)
    if case.resolved_at and spec["level0"] == "Complaint" and spec["resolution"] in ("Refund", "Replacement") \
            and (rr.random() < L["reopen"] or reopen):
        back = case.resolved_at + timedelta(days=int(rr.integers(*L["reopen_after_days"])), hours=int(rr.integers(0, 12)))
        if last is None or back <= last:
            case.first_resolved_at, case.reopened_at, case.reopen_count, case.pending = case.resolved_at, back, 1, ""
            again = back + timedelta(hours=int(rr.integers(*L["reopen_resolved_hours"])))
            case.resolved_at = again if last is None or again <= last else None      # None: reopened and still open
    return case


def _bought(orders, months: list[tuple[date, date]] | None = None):
    """SKUs bought (with units) in the given months, from sales that were not cancelled."""
    units = Counter()
    for o in orders:
        if o.status == "cancelled" or (months and not any(m0 <= o.at.date() <= m1 for m0, m1 in months)):
            continue
        for sku, qty, _ in o.items:
            units[sku["sku"]] += qty
    return units


def _product(kind: str, orders, cfg: Config):
    base = _bought(orders, cfg.months("baseline")) or _bought(orders)
    if not base:
        return None
    if kind == "window":                                       # the most bought SKU of the window (what the question is about now)
        win = _bought(orders, cfg.months("window")) or {}
        return catalog.SKUS[max(win, key=lambda s: (win[s], s))] if win else None
    if kind == "niche":                                        # the most bought better-for-you SKU of the window (HS06)
        win = _bought(orders, cfg.months("window")) or {}
        bfy = [s for s in win if catalog.SKUS[s]["indulgence_tier"] == "better_for_you"]
        return catalog.SKUS[max(bfy, key=lambda s: (win[s], s))] if bfy else None
    if kind == "favourite":                                    # the most bought SKU of the most bought category
        cat = Counter()
        for s, n in base.items():
            cat[catalog.SKUS[s]["category"]] += n
        top = cat.most_common(1)[0][0]
        return catalog.SKUS[max((s for s in base if catalog.SKUS[s]["category"] == top), key=lambda s: (base[s], s))]
    if kind == "family_pack":
        fam = [s for s in base if catalog.SKUS[s]["pack_size"] == "family"]
        return catalog.SKUS[max(fam, key=lambda s: (base[s], s))] if fam else None
    return catalog.SKUS[max(base, key=lambda s: (base[s], s))]


def cases(cfg: Config, prof: Profile, no: int, orders: list, returns: list, rng, tz: str, make_return) -> list[Case]:
    """All care cases of one customer. make_return(order, at, reason, sku) builds a credit for with_credit cases."""
    C = cfg.care
    last = datetime.combine(cfg.data_through, datetime.max.time())
    out = []
    # 1. credits and customer-care returns: the contact comes first, then the refund / return label
    for r in returns:
        if r.channel != "customer_care" or r.reason == "out_of_stock":
            continue
        reason = C["credit_case"].get(r.reason) if r.kind == "credit" else "return_request"
        if not reason:
            continue
        at = r.at - timedelta(minutes=int(rng.integers(5, 120)))
        out.append(_case(cfg, rng, at, reason, "credit" if r.kind == "credit" else "return", r.lines[0][1], r.original, last))
    # 2. the segment's patterns
    for pat in prof.care:
        months = cfg.months(pat.phase)
        months = months[-1:] if pat.last_month else months
        sku = _product(pat.product, orders, cfg)
        if sku is None:
            continue
        for _ in range(int(rng.integers(pat.cases[0], pat.cases[1] + 1))):
            m0, m1 = months[int(rng.integers(len(months)))]
            at = us_calendar.pick_datetime(rng, "session", m0, m1, tz)
            if at > last:
                continue
            order = None
            if pat.with_credit:                                 # a delivery failure on an order of that month, on a line not yet refunded
                credited = Counter((id(r.original), li) for r in returns for li, _, q, _ in r.lines for _ in range(q))
                def open_lines(o):
                    return [(i, s) for i, (s, q, _) in enumerate(o.items, 1) if q - credited[(id(o), i)] >= 1]
                cand = [o for o in orders if o.status != "cancelled" and m0 <= o.at.date() <= m1 and o.at < at and open_lines(o)]
                same = [o for o in cand if any(s["sku"] == sku["sku"] for _, s in open_lines(o))]
                if not (same or cand):
                    continue
                order = (same or cand)[-1]
                sku = next((s for _, s in open_lines(order) if s["sku"] == sku["sku"]), open_lines(order)[0][1])
                returns.append(make_return(order, at + timedelta(minutes=int(rng.integers(10, 90))), CREDIT_REASON[pat.reason], sku))
            out.append(_case(cfg, rng, at, pat.reason, "segment", sku, order, last, reopen=pat.reopened))
    # 3. background product questions and compliments
    bought = _bought(orders)
    praise = np.random.default_rng([prof.number, no, 53])
    fav = _product("favourite", orders, cfg)
    if fav is not None:
        for ph in ("baseline", "window", "current"):
            for m0, m1 in cfg.months(ph):
                if praise.random() < C["compliment_rate"]:
                    at = us_calendar.pick_datetime(praise, "session", m0, m1, tz)
                    if at <= last:
                        out.append(_case(cfg, praise, at, "compliment_product", "enquiry", fav, None, last))
    if bought:
        for ph in ("baseline", "window", "current"):
            for m0, m1 in cfg.months(ph):
                if rng.random() < C["enquiry_rate"]:
                    at = us_calendar.pick_datetime(rng, "session", m0, m1, tz)
                    if at <= last:
                        sku = catalog.SKUS[sorted(bought)[int(rng.integers(len(bought)))]]
                        out.append(_case(cfg, rng, at, ["question_ingredients", "question_compare", "question_price"][int(rng.integers(3))],
                                         "enquiry", sku, None, last))
    # 4. follow-ups: the consumer chases a complaint that is still open after a couple of days
    L = C["lifecycle"]
    for c in sorted(out, key=lambda c: c.at):
        if cfg.care["reasons"][c.reason]["level0"] != "Complaint":
            continue
        end = min(c.first_resolved_at or c.resolved_at or last, last)     # chased while first open
        start = c.at + timedelta(hours=L["follow_up_after_hours"])
        lr = life_rng(c.at, "follow_up:" + c.reason)
        if end <= start or lr.random() >= L["follow_up"]:
            continue
        f = _case(cfg, lr, start + timedelta(seconds=int(lr.integers(0, int((end - start).total_seconds())))), "follow_up", "follow_up", c.sku, c.order, last)
        f.parent = c
        out.append(f)
    return sorted(out, key=lambda c: c.at)


def care_metrics(cfg: Config, cases_: list[Case], phase_of) -> dict:
    """Per phase counts, as curated signals compute them (customer_service_monthly)."""
    out = Counter()
    orders = {}
    for c in cases_:
        if cfg.care["reasons"][c.reason]["category"] == "Delivery" and c.order is not None:
            orders.setdefault(phase_of(c.at.date()), set()).add(id(c.order))
    for ph in ("baseline", "window", "current"):
        out[f"{ph}.care_delivery_orders"] = len(orders.get(ph, ()))   # distinct orders with a delivery failure (one failure per order)
    for c in cases_:
        ph = phase_of(c.at.date())
        spec = cfg.care["reasons"][c.reason]
        out[f"{ph}.care_cases"] += 1
        out[f"{ph}.care_{spec['category'].lower().replace(' ', '_')}_cases"] += 1
        out[f"{ph}.care_reopened_cases"] += c.reopen_count > 0
    return dict(out)
