"""Turn a profile spec into users: identity, devices, web sessions and orders, all in memory.

Each user is drawn from a seeded generator (profile number, user number, attempt). After drawing, the user's
metrics are computed the same way the curated signals compute them, and the spec's constraints are checked; a user
that misses a constraint is redrawn with the next attempt. Identity (name, address, ids) never changes between
attempts, only behaviour, so outputs are reproducible: same specs -> same files.
"""
from __future__ import annotations

import operator
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import numpy as np
from faker import Faker

from . import care, catalog, us_calendar
from .model import Config, Phase, Profile

QUESTION_WORDS = {"is", "how", "can", "what", "why", "should", "does", "which"}
CONTENT_GROUPS = {"inspiration", "nutrition", "recipes", "occasions", "sustainability"}
MAX_ATTEMPTS = 400


def nl_search(term: str) -> bool:
    w = term.lower().split()
    return len(w) >= 4 or (bool(w) and w[0] in QUESTION_WORDS)


@dataclass
class Device:
    kind: str
    os: str
    os_version: str
    width: float
    height: float
    ga_client_id: str
    rd_user_id: str
    sessions: int = 0


@dataclass
class Step:
    event: str                 # page_view | scroll | search | view_item | add_to_cart | remove_from_cart | purchase | refund
    path: str
    extra: dict = field(default_factory=dict)


@dataclass
class Session:
    start: datetime
    phase: str
    kind: str                  # explore | browse | buy
    device: Device
    medium: str
    steps: list[Step]
    session_number: int = 0
    logged_in: bool = True
    order: "Order | None" = None


@dataclass
class Order:
    at: datetime
    phase: str
    channel: str
    items: list[tuple[dict, int, float]]          # (sku row, quantity, discount)
    session: Session | None = None
    ref: str = ""
    status: str = "fulfilled"                      # fulfilled | cancelled (cancelled within hours, before fulfilment)
    subs: dict = field(default_factory=dict)       # line index (from 1) -> (substitute sku row, quantity, discount) shipped instead
    unshipped: set = field(default_factory=set)    # line indexes refunded as out of stock
    exposed: dict = field(default_factory=dict)    # line index -> True when the stock-out had a substitute (for coverage)


@dataclass
class Return:
    """A reduction order: goods returned (beauty) or a refund / credit without a return (snacks)."""
    original: Order
    at: datetime
    kind: str                                      # return | credit
    reason: str
    channel: str                                   # web (started online: refund event) | customer_care
    lines: list[tuple[int, dict, int, float]]      # (original line index from 1, sku row, quantity returned, amount refunded)
    phase: str = ""
    seq: int = 0
    origin: str = "rate"                           # rate (benchmark rates) | care (a segment's planned delivery failure)

    @property
    def amount(self):
        return round(sum(a for *_, a in self.lines), 2)


@dataclass
class User:
    profile: Profile
    no: int
    persona: str
    person: dict
    devices: list[Device]
    sessions: list[Session]
    orders: list[Order]
    attempt: int
    metrics: dict = field(default_factory=dict)
    returns: list = field(default_factory=list)
    realism_salt: int = 0
    cases: list = field(default_factory=list)       # consumer care (Pega service requests)

    @property
    def is_boundary(self):
        return self.no == self.profile.users.boundary_user


# ---------------------------------------------------------------- identity (stable across attempts)
def ids(prof: Profile, no: int) -> dict:
    pp, uu = f"{prof.number:02d}", f"{no:03d}"
    return {"contact_id": f"00380000P{pp}U{uu}", "user_id": f"00580000P{pp}U{uu}", "individual_id": f"0PK80000P{pp}U{uu}",
            "web_user_id": f"WEB-{pp}{uu}"}


def person(cfg: Config, prof: Profile, no: int) -> dict:
    fake = Faker("en_US" if prof.identity.market == "US" else "en_CA")
    fake.seed_instance(prof.number * 1000 + no)
    rng = np.random.default_rng([prof.number, no, 0])
    persona = prof.users.personas[no - 1]
    gender = rng.choice(["Female", "Male", "Female", "Male", "Nonbinary"])
    first = fake.first_name_female() if gender == "Female" else fake.first_name_male() if gender == "Male" else fake.first_name_nonbinary()
    last = fake.last_name()
    salutation = {"Female": "Ms.", "Male": "Mr.", "Nonbinary": "Mx."}[gender]
    city, state, postal, lat, lon, tz = catalog.PLACES[prof.identity.market][int(rng.integers(len(catalog.PLACES[prof.identity.market])))]
    seq = prof.number * 100 + no                    # unique per user (profile, user < 100); 555 exchange numbers are fictional
    # profiles 1-49: phone 555-<seq>, mobile 555-<5000 + seq>. Profiles 50-99 would reach the 5000s (another customer's
    # mobile) and 5-digit mobiles, so they number under the city's overlay area code: phone <seq - 5000>, mobile <seq>.
    area = catalog.AREA_CODES[state] if prof.number < 50 else catalog.OVERLAY_AREA_CODES[state]
    phone_no, mobile_no = (seq, 5000 + seq) if prof.number < 50 else (seq - 5000, seq)
    c0, c1 = prof.identity.created_between
    created = _dt(rng, c0, c1)
    household = prof.profile_attributes.household[int(rng.integers(len(prof.profile_attributes.household)))]
    by0, by1 = catalog.LIFE_STAGE_BIRTH_YEARS.get(household[2], catalog.BIRTH_YEARS.get(persona, (1975, 1998)))
    return {
        **ids(prof, no), "persona": persona, "salutation": salutation, "first_name": first, "last_name": last,
        "middle_name": "", "suffix": "", "full_name": f"{salutation} {first} {last}", "gender": str(gender),
        "email": f"{first.lower()}.{last.lower().replace(' ', '')}.p{prof.number:02d}{no:02d}@example.com",
        "phone": f"{area}-555-{phone_no:04d}", "mobile_phone": f"{area}-555-{mobile_no:04d}",
        "street": fake.street_address(), "city": city, "state": state, "postal_code": postal,
        "country": "USA" if prof.identity.market == "US" else "Canada", "country_code": prof.identity.market,
        "latitude": f"{lat + rng.uniform(-0.03, 0.03):.4f}", "longitude": f"{lon + rng.uniform(-0.03, 0.03):.4f}",
        "time_zone": tz, "birth_date": date(int(rng.integers(by0, by1 + 1)), int(rng.integers(1, 13)), int(rng.integers(1, 29))),
        "lead_source": str(rng.choice(catalog.LEAD_SOURCES.get(persona, ["Website Signup"]))),
        "created": created, "life_stage": household[2],
        "household_type": household[0], "household_size": household[1],
        "loyalty_tier": str(rng.choice(prof.identity.loyalty.tiers)) if prof.identity.loyalty else "",
        "loyalty_enrolled": (created + timedelta(days=int(rng.integers(5, 120)))).date() if prof.identity.loyalty else None,
    }


# ---------------------------------------------------------------- behaviour (redrawn per attempt)
def _dt(rng, d0: date, d1: date, hours=(7, 22)) -> datetime:
    d = d0 + timedelta(days=int(rng.integers(0, (d1 - d0).days + 1)))
    return datetime(d.year, d.month, d.day, int(rng.integers(hours[0], hours[1] + 1)), int(rng.integers(0, 60)), int(rng.integers(0, 60)))


def _pick(rng, weights: dict):
    keys = list(weights)
    p = np.array([weights[k] for k in keys], dtype=float)
    return keys[int(rng.choice(len(keys), p=p / p.sum()))]


def _basket(rng, cfg: Config, phase: Phase, month: int, promo: bool | None = None) -> list:
    items = []
    for i, line in enumerate(phase.basket):
        if i and rng.random() >= line.share_of_orders:
            continue
        pool = [catalog.SKUS[s] for s in line.skus] if line.skus else catalog.POOLS[line.pool]
        w = [cfg.sunscreen_month_weight.get(month, 1.0) if s["product_line"] == "Sunscreen" else 1.0 for s in pool]
        sku = pool[int(rng.choice(len(pool), p=[x / sum(w) for x in w]))]
        qty = int(rng.integers(line.qty[0], line.qty[1] + 1))
        disc = round(float(sku["list_price_usd"]) * qty * cfg.promotion_rate, 2) if (phase.promotion if promo is None else promo) else 0.0
        items.append((sku, qty, disc))
    return items


def _seasonal_adds(rng, cfg: Config, prof: Profile, phase: Phase, household: str, local_day: date) -> list:
    """US retail calendar: snack buyers add event items (Halloween minis, July 4 sharing packs, lunchbox singles ...)."""
    if not any((line.pool in ("indulgent_large", "indulgent_small", "better_for_you", "sourced", "family", "food"))
               or (line.skus and any(catalog.SKUS[s]["category"] != "Beauty" for s in line.skus)) for line in phase.basket):
        return []
    adds = []
    for ev in us_calendar.events_on(local_day):
        eff = cfg.seasonality.get(ev.key)
        if not eff or (eff.households and household not in eff.households):
            continue
        if rng.random() < prof.seasonal_effects.get(ev.key, eff.probability):
            sku = catalog.SKUS[eff.skus[int(rng.integers(len(eff.skus)))]]
            qty = int(rng.integers(eff.qty[0], eff.qty[1] + 1))
            disc = round(float(sku["list_price_usd"]) * qty * cfg.promotion_rate, 2) if phase.promotion else 0.0
            adds.append((sku, qty, disc))
    return adds


def _product_step(sku: dict) -> Step:
    p = catalog.PRODUCTS[sku["sub_brand"]]
    return Step("view_item", p["page_path"], {"product": p})


def _device_for(devices: list, utc: datetime, tz: str, rng):
    """Desktop on weekday working hours, mobile in the evenings and at weekends (when the user has both)."""
    if len(devices) == 1:
        return devices[0]
    h, wd = us_calendar.local_hour(utc, tz), us_calendar.local_date(utc, tz).weekday()
    desktop = next((d for d in devices if d.kind == "desktop"), None)
    mobile = next((d for d in devices if d.kind == "mobile"), devices[0])
    if desktop and wd < 5 and 9 <= h < 17:
        return desktop if rng.random() < 0.7 else mobile
    return mobile if rng.random() < 0.8 else (desktop or mobile)


def draw(cfg: Config, prof: Profile, no: int, attempt: int, who: dict, salt: int = 0) -> User:
    rng = np.random.default_rng([prof.number, no, attempt + 1])
    tz = who["time_zone"]
    devices = []
    for kind in prof.identity.devices[: 1 + int(rng.random() < 0.6)]:
        os_, osv, w, h = {"mobile": ("iOS", "18", 390.0, 844.0) if rng.random() < 0.55 else ("Android", "15", 412.0, 915.0),
                          "desktop": ("Windows", "11", 1920.0, 1080.0) if rng.random() < 0.7 else ("macOS", "15", 1512.0, 982.0),
                          "tablet": ("iPadOS", "18", 820.0, 1180.0)}[kind]
        devices.append(Device(kind, os_, osv, w, h, f"{int(rng.integers(100000000, 1999999999))}.{int(rng.integers(1735000000, 1764000000))}",
                              f"RD-{int(rng.integers(10000, 99999))}"))
    sends = us_calendar.email_send_days(cfg.months("baseline")[0][0], cfg.data_through, tuple(cfg.email_send_weekdays))
    sessions, orders, order_days = [], [], []
    rng_r = np.random.default_rng([prof.number, no, attempt, 41, salt])   # returns / stock-outs / cart removals: own stream
    R = {**cfg.returns, **prof.returns}

    def when(kind, m0, m1, medium=None, avoid=(), gap=0, only_days=None, exclude_days=(), only_hours=None):
        if medium == "email":
            days = [d for d in sends if m0 <= d <= m1]
            if only_days:                                       # the order still keeps its weekday / promotion constraint
                days = [d for d in days if d in set(only_days)]
            if days:
                d = days[int(rng.integers(len(days)))] + timedelta(days=0 if only_days else int(rng.choice([0, 0, 0, 1])))
                d = min(d, m1)
                return us_calendar.pick_datetime(rng, kind, d, d, tz, last_utc=cfg.data_through, only_hours=only_hours)
        return us_calendar.pick_datetime(rng, kind, m0, m1, tz, avoid=list(avoid), min_gap_days=gap, last_utc=cfg.data_through,
                                         only_days=only_days, exclude_days=exclude_days, only_hours=only_hours)

    for name in cfg.phases:
        phase = prof.phase_for(no, name)
        phase_sessions = []
        active = {cfg.month(r)[0] for r in phase.active_months}
        ordering = {cfg.month(r)[0] for r in phase.order_months}
        for m0, m1 in cfg.months(name):
            if active and m0 not in active:                 # a gap month: no orders, no visits
                continue
            if prof.identity.known and not phase.anonymous: # known activity starts after the account exists
                first = (who["created"] + timedelta(days=1)).date()
                if first > m1:
                    continue
                m0 = max(m0, first)
            promo_days = us_calendar.event_days(phase.promotion_events, m0, m1) if phase.promotion_events else []
            if phase.promotion_events:   # promotion-driven: orders inside the promo windows (discounted), a few outside at full price
                plan = [True] * (int(rng.integers(phase.orders_per_month[0], phase.orders_per_month[1] + 1)) if promo_days else 0) + \
                       [False] * int(rng.integers(phase.off_promo_orders_per_month[0], phase.off_promo_orders_per_month[1] + 1))
            else:
                plan = [None] * int(rng.integers(phase.orders_per_month[0], phase.orders_per_month[1] + 1))
                if ordering and m0 not in ordering:          # a lapse month: visits go on, no order
                    plan = []
            for promo in plan:
                channel = _pick(rng, phase.channel_mix)
                medium = _pick(rng, phase.traffic) if channel == "web" else None
                # an email-driven web order happens on a send day (or the day after), like the other email visits
                at = when("order", m0, m1, medium=medium if (medium == "email" and promo is None) else None, avoid=order_days,
                          gap=prof.min_days_between_orders,
                          only_days=promo_days if promo else ([m0 + timedelta(days=i) for i in range((m1 - m0).days + 1)
                                                               if (m0 + timedelta(days=i)).weekday() in phase.order_weekdays]
                                                              if phase.order_weekdays else None),
                          exclude_days=promo_days if promo is False else (), only_hours=phase.order_hours or None)
                local_day = us_calendar.local_date(at, tz)
                order_days.append(local_day)
                items = _basket(rng, cfg, phase, local_day.month, promo) + _seasonal_adds(rng, cfg, prof, phase, who["household_type"], local_day)
                o = Order(at, name, channel, items)
                orders.append(o)
                if channel == "web":
                    steps = [Step("page_view", "/shop")]
                    for sku, qty, disc in o.items:
                        steps += [_product_step(sku), Step("add_to_cart", catalog.PRODUCTS[sku["sub_brand"]]["page_path"],
                                                           {"product": catalog.PRODUCTS[sku["sub_brand"]], "sku": sku, "qty": qty, "discount": disc})]
                    if rng_r.random() < R.get("remove_from_cart_rate", 0):          # second thoughts before checkout
                        alt = [x for x in catalog.SKUS.values() if x["category"] == o.items[0][0]["category"] and x not in [i[0] for i in o.items]]
                        if alt:
                            x = alt[int(rng_r.integers(len(alt)))]
                            pr = catalog.PRODUCTS[x["sub_brand"]]
                            steps += [_product_step(x), Step("add_to_cart", pr["page_path"], {"product": pr, "sku": x, "qty": 1, "discount": 0}),
                                      Step("remove_from_cart", pr["page_path"], {"product": pr, "sku": x, "qty": 1, "discount": 0})]
                    steps.append(Step("purchase", "/checkout", {"order": o}))
                    s = Session(at - timedelta(minutes=int(rng.integers(3, 25))), name, "buy", devices[0], medium, steps)
                    s.order, o.session = o, s
                    phase_sessions.append(s)
            for _ in range(int(rng.integers(phase.explore_sessions_per_month[0], phase.explore_sessions_per_month[1] + 1))):
                medium = _pick(rng, phase.traffic)
                start = when("session", m0, m1, medium)
                seasonal = [t for ev in us_calendar.events_on(us_calendar.local_date(start, tz)) for t in ev.content]
                steps = []
                for _ in range(int(rng.integers(phase.pages_per_explore[0], phase.pages_per_explore[1] + 1))):
                    topic = _pick(rng, phase.explore_topics)
                    if seasonal and rng.random() < 0.3:          # holiday content draws a share of the visit
                        topic = seasonal[int(rng.integers(len(seasonal)))]
                    pages = [pg for pg in catalog.PAGES_BY_TOPIC[topic]
                             if pg not in catalog.LEVEL_ONLY or catalog.CONTENT_LEVEL[pg] in phase.content_levels]
                    if phase.occasions:
                        pages = [pg for pg in pages if catalog.CONTENT[pg][3] in phase.occasions] or pages
                    if phase.content_levels:
                        pages = [pg for pg in pages if catalog.CONTENT_LEVEL.get(pg, phase.content_levels[0]) in phase.content_levels] or pages
                    path = pages[int(rng.integers(len(pages)))]
                    steps += [Step("page_view", path), Step("scroll", path, {"scroll": int(rng.choice([25, 50, 75, 90, 100]))})]
                if phase.basket and rng.random() < 0.6:
                    pool = phase.basket[0]
                    skus = [catalog.SKUS[s] for s in pool.skus] if pool.skus else catalog.POOLS[pool.pool]
                    steps.append(_product_step(skus[int(rng.integers(len(skus)))]))
                phase_sessions.append(Session(start, name, "explore", devices[0], medium, steps))
            for _ in range(int(rng.integers(phase.compare_sessions_per_month[0], phase.compare_sessions_per_month[1] + 1))):
                medium = _pick(rng, phase.traffic)
                a, b = (catalog.SKUS[x] for x in phase.compare_pairs[int(rng.integers(len(phase.compare_pairs)))])
                steps = [Step("page_view", "/shop"), _product_step(a), _product_step(b)]
                if rng.random() < 0.5:
                    steps.append(_product_step(a))                   # back to the first one
                pick = a if rng.random() < 0.5 else b
                steps.append(Step("add_to_cart", catalog.PRODUCTS[pick["sub_brand"]]["page_path"],
                                  {"product": catalog.PRODUCTS[pick["sub_brand"]], "sku": pick, "qty": 1, "discount": 0}))
                phase_sessions.append(Session(when("session", m0, m1, medium), name, "compare", devices[0], medium, steps))
            for _ in range(int(rng.integers(phase.browse_sessions_per_month[0], phase.browse_sessions_per_month[1] + 1))):
                medium = _pick(rng, phase.traffic)
                if phase.browse_skus:                                # looking at chosen products again and again (HS05)
                    sku = catalog.SKUS[phase.browse_skus[int(rng.integers(len(phase.browse_skus)))]]
                else:
                    sku = list(catalog.SKUS.values())[int(rng.integers(len(catalog.SKUS)))]
                steps = [Step("page_view", "/shop")]
                if rng.random() < 0.4:
                    steps.append(Step("search", "/search", {"term": str(rng.choice(catalog.SEARCH["shop"]))}))
                phase_sessions.append(Session(when("session", m0, m1, medium), name, "browse", devices[0], medium, steps + [_product_step(sku)]))
        # question-like searches: spread over the phase's explore sessions (else any session)
        n_q = int(rng.integers(phase.question_searches[0], phase.question_searches[1] + 1))
        hosts = [s for s in phase_sessions if s.kind in ("explore", "compare")] or phase_sessions
        for _ in range(n_q if hosts else 0):
            s = hosts[int(rng.integers(len(hosts)))]
            s.steps.insert(min(2, len(s.steps)), Step("search", "/search", {"term": str(rng.choice(catalog.SEARCH[phase.search_terms]))}))
        sessions += phase_sessions
    returns = _returns(cfg, prof, orders, rng_r, tz)
    rng_c = np.random.default_rng([prof.number, no, attempt, 43, salt])  # consumer care: own stream

    def credit(order, at, reason, sku):                       # the refund of a delivery failure logged in care
        done = Counter(li for r in returns if r.original is order for li, _, q, _ in r.lines for _ in range(q))
        i = next(k for k, (s, q, _) in enumerate(order.items, 1) if s["sku"] == sku["sku"] and q - done[k] >= 1)
        s, qty, disc = order.items[i - 1]
        return Return(order, at, "credit", reason, "customer_care", [(i, s, 1, round(float(s["list_price_usd"]) - disc / qty, 2))], origin="care")

    cases = care.cases(cfg, prof, no, orders, returns, rng_c, tz, credit)
    for r in returns:
        if r.channel == "web" and r.kind == "return":                  # return started in the account area: a refund event
            start = r.at - timedelta(minutes=int(rng_r.integers(2, 9)))
            steps = [Step("page_view", "/account/orders"), Step("refund", "/account/orders", {"return": r})]
            sessions.append(Session(start, cfg.phase_of(start.date()) or "current", "account", devices[0], "none", steps))
    # phases follow the UTC month the pipeline will see; devices follow local time; session numbers count per device
    for s in sessions:
        s.phase = cfg.phase_of(s.start.date()) or s.phase
        s.device = s.device if s.kind == "buy" else _device_for(devices, s.start, tz, rng)
    for o in orders:
        o.phase = cfg.phase_of(o.at.date()) or o.phase
    sessions.sort(key=lambda s: s.start)
    for s in sessions:
        s.device.sessions += 1
        s.session_number = s.device.sessions
        s.logged_in = prof.identity.web_login and not (s.phase and prof.phase_for(no, s.phase).anonymous)
    orders.sort(key=lambda o: o.at)
    for r in returns:
        r.phase = cfg.phase_of(r.at.date()) or "current"
    u = User(prof, no, who["persona"], who, devices, sessions, orders, attempt)
    u.returns = sorted(returns, key=lambda r: r.at)
    u.cases = cases
    return u


def _weighted(rng, weights: dict) -> str:
    keys = list(weights)
    p = [weights[k] for k in keys]
    return keys[int(rng.choice(len(keys), p=[x / sum(p) for x in p]))]


def _stockouts(cfg: Config, o: Order, rng, tz, last) -> list:
    """Lines of an order whose SKU is out of stock on the order's local day: substituted, or refunded as out of stock."""
    S = cfg.stockouts
    day = us_calendar.local_date(o.at, tz)
    out = []
    for i, (sku, qty, disc) in enumerate(o.items, 1):
        ep = next((e for e in S.get("episodes", []) if e["sku"] == sku["sku"] and e["from"] <= day <= e["to"]), None)
        if not ep:
            continue
        o.exposed[i] = bool(ep.get("substitute")) and sku["category"] != "Beauty"
        if o.exposed[i] and rng.random() < S.get("allow_substitution", 0):
            alt = catalog.SKUS[ep["substitute"]]
            q = qty * int(ep.get("qty_factor", 1))
            charged = round(float(sku["list_price_usd"]) * qty - disc, 2)            # the customer pays what they ordered
            o.subs[i] = (alt, q, round(float(alt["list_price_usd"]) * q - charged, 2))
        else:
            o.unshipped.add(i)
            at = o.at + timedelta(hours=int(rng.integers(18, 44)))               # refunded when the warehouse picks the order
            if at <= last:
                out.append(Return(o, at, "credit", "out_of_stock", o.channel,
                                  [(i, sku, qty, round(float(sku["list_price_usd"]) * qty - disc, 2))]))
    return out


def _returns(cfg: Config, prof: Profile, orders: list, rng, tz) -> list:
    """Cancellations, snack refunds / credits and beauty returns at the configured (benchmark) rates."""
    R = {**cfg.returns, **prof.returns}
    out = []
    last = datetime.combine(cfg.data_through, datetime.max.time())       # naive UTC, like pick_datetime
    for o in orders:
        if o.channel in ("web", "app") and rng.random() < R.get("cancel_rate", 0):
            o.status = "cancelled"
            continue
        out += _stockouts(cfg, o, rng, tz, last)
        local_month = us_calendar.local_date(o.at, tz).month
        snack = [(i, it) for i, it in enumerate(o.items, 1) if it[0]["category"] in ("Cookies", "Chocolate") and i not in o.unshipped and i not in o.subs]
        heat = R.get("chocolate_heat", {}).get(local_month, 1.0) if any(it[0]["category"] == "Chocolate" for _, it in snack) else 1.0
        if snack and rng.random() < R.get("snack_credit_rate", 0) * heat:
            choc = [x for x in snack if x[1][0]["category"] == "Chocolate"]
            i, (sku, qty, disc) = (choc or snack)[int(rng.integers(len(choc or snack)))]
            melted = heat > 1 and sku["category"] == "Chocolate" and rng.random() < R.get("melted_share_in_heat", 0)
            reason = "melted" if melted else _weighted(rng, R["credit_reasons"])
            unit = round(float(sku["list_price_usd"]) - disc / qty, 2)
            d0, d1 = R.get("credit_days", [1, 7])
            day = us_calendar.local_date(o.at, tz) + timedelta(days=int(rng.integers(d0, d1 + 1)))
            at = us_calendar.pick_datetime(rng, "order", day, day, tz)
            if at <= last:
                out.append(Return(o, at, "credit", reason, "customer_care", [(i, sku, 1, unit)]))
        for i, (sku, qty, disc) in enumerate(o.items, 1):
            if sku["category"] == "Beauty" and i not in o.unshipped and rng.random() < R.get("beauty_return_rate", 0):
                d0, d1 = R.get("return_days", [5, 30])
                day = us_calendar.local_date(o.at, tz) + timedelta(days=int(rng.integers(d0, d1 + 1)))
                at = us_calendar.pick_datetime(rng, "order", day, day, tz)
                via_web = prof.identity.web_login and rng.random() < R.get("beauty_return_via_web", 0)
                if at <= last:
                    out.append(Return(o, at, "return", _weighted(rng, R["return_reasons"]), "web" if via_web else "customer_care",
                                      [(i, sku, qty, round(float(sku["list_price_usd"]) * qty - disc, 2))]))
    return out


PREFERENCE_REASONS = {"did_not_suit", "skin_reaction", "changed_mind"}          # the product did not fit the person (vs service failures)


# ---------------------------------------------------------------- metrics (as curated signals compute them)
def metrics(cfg: Config, u: User) -> dict:
    out = {}
    for name in cfg.phases:
        ss = [s for s in u.sessions if s.phase == name]
        os_ = [o for o in u.orders if o.phase == name and o.status != "cancelled"]     # curated skips cancelled orders
        rets = [r for r in u.returns if r.phase == name]                              # reduction orders, by their own date
        content = [(s, st) for s in ss for st in s.steps if st.path in catalog.CONTENT and catalog.CONTENT[st.path][1] in CONTENT_GROUPS]
        themes = {}
        for s, st in content:
            if st.event == "page_view":
                th = catalog.TOPIC_THEME.get(catalog.CONTENT[st.path][2]) or "none"
                themes[th] = themes.get(th, 0) + 1
        ind_units = lambda small: sum(q for o in os_ for sku, q, _ in o.items
                                      if sku["indulgence_tier"] == "indulgent" and (sku["pack_size"] in ("mini", "single")) == small)
        small, large = ind_units(True), ind_units(False)
        tiers = [{sku["indulgence_tier"] for sku, _, _ in o.items} for o in os_]
        ind_orders = sum("indulgent" in t for t in tiers)
        purchase = sum(s.kind == "buy" for s in ss)
        p = {
            "sessions": len(ss), "returning_sessions": sum(s.session_number > 1 for s in ss), "purchase_sessions": purchase,
            "conversion_share": round(purchase / len(ss), 4) if ss else None,
            "question_searches": sum(st.event == "search" and nl_search(st.extra["term"]) for s in ss for st in s.steps),
            "orders": len(os_), "web_orders": sum(o.channel == "web" for o in os_), "indulgent_orders": ind_orders,
            "promotion_orders": sum(any(d > 0 for _, _, d in o.items) for o in os_),
            "indulgent_small_pack_share": round(small / (small + large), 4) if small + large else None,
            "indulgent_with_bfy_share": round(sum({"indulgent", "better_for_you"} <= t for t in tiers) / ind_orders, 4) if ind_orders else None,
            "better_for_you_units": sum(q for o in os_ for sku, q, _ in o.items if sku["indulgence_tier"] == "better_for_you"),
            "sourcing_claim_units": sum(q for o in os_ for sku, q, _ in o.items if sku["sourcing_claims"]),
            "spend": round(sum(float(sku["list_price_usd"]) * q - d for o in os_ for sku, q, d in o.items) - sum(r.amount for r in rets), 2),
            "returned_units": sum(q for r in rets if r.reason != "out_of_stock" for _, _, q, _ in r.lines),
            "preference_returned_units": sum(q for r in rets if r.reason in PREFERENCE_REASONS for _, _, q, _ in r.lines),
            "refund_amount": round(sum(r.amount for r in rets), 2),
        }
        for th, n in themes.items():
            p[f"theme_views.{th}"] = n
        p["theme_views.balance_or_wellness"] = themes.get("balance", 0) + themes.get("wellness", 0)
        mixed = 0
        for s in ss:                                    # visits whose content spans 2+ signal themes (curated: multi_theme_sessions)
            th = {catalog.TOPIC_THEME.get(catalog.CONTENT[st.path][2]) for st in s.steps
                  if st.path in catalog.CONTENT and catalog.CONTENT[st.path][1] in CONTENT_GROUPS} - {None}
            mixed += len(th) >= 2
        p["multi_theme_sessions"] = mixed
        p["restriction_views"] = themes.get("restriction", 0)
        p["content_views"] = sum(st.event == "page_view" for s, st in content)
        tz = u.person.get("time_zone", "America/New_York")
        p["late_orders"] = sum(not 6 <= us_calendar.local_hour(o.at, tz) < 21 for o in os_)
        p["weekend_orders"] = sum(us_calendar.local_date(o.at, tz).weekday() >= 5 for o in os_)
        p["app_orders"] = sum(o.channel == "app" for o in os_)
        p["beginner_content_views"] = sum(st.event == "page_view" and catalog.CONTENT_LEVEL.get(st.path) == "beginner" for s, st in content)
        p["occasion_content_views"] = sum(st.event == "page_view" and catalog.CONTENT[st.path][2] == "occasion_ideas" for s, st in content)
        p["tradition_content_views"] = sum(st.event == "page_view" and catalog.CONTENT[st.path][2] in ("recipes", "gifting_ideas") for s, st in content)
        p["classic_units"] = sum(q for o in os_ for sku, q, _ in o.items if sku["indulgence_tier"] == "classic")
        p["cookie_units"] = sum(q for o in os_ for sku, q, _ in o.items if sku["category"] == "Cookies")
        p["better_for_you_orders"] = sum(any(sku["indulgence_tier"] == "better_for_you" for sku, _, _ in o.items) for o in os_)
        p["social_sessions"] = sum(s.medium == "social" for s in ss)
        p["family_pack_orders"] = sum(any(sku["pack_size"] == "family" for sku, _, _ in o.items) for o in os_)
        p["small_format_snack_orders"] = sum(any(sku["pack_size"] in ("mini", "single") and sku["category"] in ("Cookies", "Chocolate")
                                                 for sku, _, _ in o.items) for o in os_)
        weeks = {s.start.date().isocalendar()[:2] for s in ss
                 if any(st.path in catalog.CONTENT and catalog.TOPIC_THEME.get(catalog.CONTENT[st.path][2]) == "self_care"
                        and catalog.CONTENT[st.path][1] in CONTENT_GROUPS for st in s.steps)}
        p["self_care_weeks"] = len(weeks)
        p["anonymous_session_share"] = round(sum(not s.logged_in for s in ss) / len(ss), 4) if len(ss) >= 3 else None
        p["abandoned_cart_adds"] = sum(st.event == "add_to_cart" for s in ss if s.kind != "buy" for st in s.steps)
        p["tier_comparison_sessions"] = sum({"indulgent", "better_for_you"} <= {catalog.PRODUCTS[st.extra["product"]["sub_brand"]]["indulgence_tier"]
                                             for st in s.steps if st.event == "view_item"} for s in ss)
        for cat in {sku["category"] for o in u.orders for sku, _, _ in o.items}:   # product views in visits with no purchase (HS05)
            p[f"unbought_views.{cat.lower()}"] = sum(st.event == "view_item" and st.extra["product"]["category"] == cat
                                                     for s in ss if not any(x.event == "purchase" for x in s.steps) for st in s.steps)
        for cat in {sku["category"] for o in u.orders for sku, _, _ in o.items}:
            p[f"category_orders.{cat.lower()}"] = sum(any(sku["category"] == cat for sku, _, _ in o.items) for o in os_)
        p["_mix"] = {(sku["category"], sku["indulgence_tier"], sku["pack_size"]): 0 for o in os_ for sku, _, _ in o.items}
        for o in os_:
            for sku, q, _ in o.items:
                p["_mix"][(sku["category"], sku["indulgence_tier"], sku["pack_size"])] += q
        for r in rets:                                     # net units: returned / credited units come off the mix
            if r.reason == "out_of_stock":                 # wanted but not shipped: preference unchanged
                continue
            for _, sku, q, _ in r.lines:
                k = (sku["category"], sku["indulgence_tier"], sku["pack_size"])
                p["_mix"][k] = p["_mix"].get(k, 0) - q
        p["_themes"] = dict(themes)
        p["avg_order_value"] = round(p["spend"] / len(os_), 2) if os_ else None
        out.update({f"{name}.{k}": v for k, v in p.items()})
    for k in ("indulgent_small_pack_share", "indulgent_with_bfy_share", "spend", "sourcing_claim_units", "avg_order_value"):
        b, w = out.get(f"baseline.{k}"), out.get(f"window.{k}")
        out[f"change.{k}"] = round(w - b, 4) if b is not None and w is not None else None
    def tvd(a, b):
        ta, tb = sum(a.values()), sum(b.values())
        if not ta or not tb:
            return None
        return round(sum(abs(a.get(k, 0) / ta - b.get(k, 0) / tb) for k in set(a) | set(b)) / 2, 4)
    out["change.basket_mix_shift"] = tvd(out.pop("baseline._mix"), out.pop("window._mix"))
    out["change.content_mix_shift"] = tvd(out.pop("baseline._themes"), out.pop("window._themes"))
    for ph in cfg.phases:
        out.pop(f"{ph}._mix", None), out.pop(f"{ph}._themes", None)
    seen_sku, seen_sub = set(), set()
    for o in sorted((o for o in u.orders if o.status != "cancelled"), key=lambda o: o.at):
        subs = {sku["sub_brand"] for sku, _, _ in o.items}
        if o.phase in cfg.phases:
            out[f"{o.phase}.new_sub_brands"] = out.get(f"{o.phase}.new_sub_brands", 0) + len(subs - seen_sub)
            out[f"{o.phase}.repeat_sku_lines"] = out.get(f"{o.phase}.repeat_sku_lines", 0) + sum(sku["sku"] in seen_sku for sku, _, _ in o.items)
        seen_sub |= subs
        seen_sku |= {sku["sku"] for sku, _, _ in o.items}
    # gap and return (curated: order_gap_return): orders before, 2+ empty months, then an order in the window
    seq = [sum(m0 <= o.at.date() <= m1 for o in u.orders if o.status != "cancelled") for ph in ("baseline", "window") for m0, m1 in cfg.months(ph)]
    nb = len(cfg.months("baseline"))
    out["sequence.order_gap_return"] = int(any(
        seq[k] and any(seq[:nb]) and (last := max((i for i in range(k) if seq[i]), default=None)) is not None and k - last - 1 >= 2
        for k in range(nb, len(seq))))
    out["sequence.orders_by_month"] = seq
    out.update(care.care_metrics(cfg, u.cases, lambda d: cfg.phase_of(d) or "current"))
    dp = u.profile.profile_attributes.declared_preferences
    out["profile.declared_balance_in_window"] = bool(
        dp and {"balanced_lifestyle", "treats"} <= set(dp.values) and dp.updated in [f"M{k}" for k in range(*_phase_bounds(cfg, "window"))])
    return out


def _phase_bounds(cfg: Config, name: str):
    a, b = (int(x[1:] or 0) for x in cfg.phases[name])
    return a, b + 1


OPS = {">=": operator.ge, "<=": operator.le, "==": operator.eq, ">": operator.gt, "<": operator.lt}


def failures(constraints: dict, m: dict) -> list[str]:
    bad = []
    for key, rule in constraints.items():
        v = m.get(key, 0 if (key.endswith(("views", "new_sub_brands", "repeat_sku_lines", "returned_units", "_cases")) or ".theme_views." in key) else None)
        rule = str(rule).strip()
        if rule in ("true", "false"):
            ok = v is (rule == "true")
        else:
            op, num = rule.split(None, 1) if " " in rule else (rule[:2], rule[2:])
            ok = v is not None and OPS[op](v, float(num))
        if not ok:
            bad.append(f"{key}={v} (want {rule})")
    return bad


def generate(cfg: Config, prof: Profile, no: int, salt: int = 0) -> User:
    who = person(cfg, prof, no)
    last = None
    for attempt in range(MAX_ATTEMPTS):
        u = draw(cfg, prof, no, attempt, who, salt)
        u.metrics = metrics(cfg, u)
        last = failures(prof.constraints_for(no), u.metrics)
        if not last:
            return u
    raise RuntimeError(f"{prof.profile_id} user {no}: no draw met the spec after {MAX_ATTEMPTS} attempts; last misses: {last}")


# ---------------------------------------------------------------- realism coverage per profile (segment level)
REQUIRED_EXPECTED = 0.5        # a case is required in a profile when its expected count there is at least this


def coverage(cfg: Config, prof: Profile, users: list) -> dict:
    """case -> (observed, expected) over a profile's users, from the profile's own (segment) rates."""
    R, S = {**cfg.returns, **prof.returns}, cfg.stockouts
    kept = [o for u in users for o in u.orders if o.status != "cancelled"]
    rets = [r for u in users for r in u.returns]
    online = [o for u in users for o in u.orders if o.channel in ("web", "app")]
    snack = [o for o in kept if any(s["category"] in ("Cookies", "Chocolate") for s, _, _ in o.items)]
    heat = lambda o: (R.get("chocolate_heat", {}).get(o.at.month, 1.0)
                      if any(s["category"] == "Chocolate" for s, _, _ in o.items) else 1.0)
    beauty = [it for o in kept for i, it in enumerate(o.items, 1) if it[0]["category"] == "Beauty" and i not in o.unshipped]
    exp_ret = len(beauty) * R.get("beauty_return_rate", 0)
    with_sub = sum(v for o in kept for v in o.exposed.values())
    no_sub = sum(not v for o in kept for v in o.exposed.values())
    allow = S.get("allow_substitution", 0)
    buys = sum(s.kind == "buy" for u in users for s in u.sessions)
    return {
        "cancellation": (sum(o.status == "cancelled" for o in online), len(online) * R.get("cancel_rate", 0)),
        "snack_credit": (sum(r.kind == "credit" and r.reason != "out_of_stock" and r.origin == "rate" for r in rets),
                         sum(min(1.0, R.get("snack_credit_rate", 0) * heat(o)) for o in snack)),
        "beauty_return": (sum(r.kind == "return" for r in rets), exp_ret),
        "web_return": (sum(r.kind == "return" and r.channel == "web" for r in rets),
                       exp_ret * R.get("beauty_return_via_web", 0) * (1 if prof.identity.web_login else 0)),
        "substitution": (sum(len(o.subs) for o in kept), with_sub * allow),
        "out_of_stock_refund": (sum(r.reason == "out_of_stock" for r in rets), with_sub * (1 - allow) + no_sub),
        "cart_removal": (sum(any(st.event == "remove_from_cart" for st in s.steps) for u in users for s in u.sessions), buys * R.get("remove_from_cart_rate", 0)),
    }


def coverage_misses(cfg: Config, prof: Profile, users: list) -> list:
    """Cases a profile should show but does not, or shows far more often than its rates allow (keeps totals on design)."""
    out = []
    for k, (n, e) in coverage(cfg, prof, users).items():
        if e >= REQUIRED_EXPECTED and n == 0:
            out.append(f"{k}: none (expected {e:.1f})")
        elif abs(n - e) > e ** 0.5 + 1:                 # within about one standard deviation (+1) of the profile's rate
            out.append(f"{k}: {n} (expected {e:.1f})")
    return out
