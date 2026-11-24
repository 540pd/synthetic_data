"""Turn a profile spec into users: identity, devices, web sessions and orders, all in memory.

Each user is drawn from a seeded generator (profile number, user number, attempt). After drawing, the user's
metrics are computed the same way the curated signals compute them, and the spec's constraints are checked; a user
that misses a constraint is redrawn with the next attempt. Identity (name, address, ids) never changes between
attempts, only behaviour, so outputs are reproducible: same specs -> same files.
"""
from __future__ import annotations

import operator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import numpy as np
from faker import Faker

from . import catalog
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
    event: str                 # page_view | scroll | search | view_item | add_to_cart | purchase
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
    area = catalog.AREA_CODES[state]
    seq = prof.number * 10 + no                     # 555-01xx numbers are reserved for fiction
    c0, c1 = prof.identity.created_between
    created = _dt(rng, c0, c1)
    household = prof.profile_attributes.household[int(rng.integers(len(prof.profile_attributes.household)))]
    by0, by1 = catalog.LIFE_STAGE_BIRTH_YEARS.get(household[2], catalog.BIRTH_YEARS.get(persona, (1975, 1998)))
    return {
        **ids(prof, no), "persona": persona, "salutation": salutation, "first_name": first, "last_name": last,
        "middle_name": "", "suffix": "", "full_name": f"{salutation} {first} {last}", "gender": str(gender),
        "email": f"{first.lower()}.{last.lower().replace(' ', '')}.p{prof.number:02d}{no:02d}@example.com",
        "phone": f"{area}-555-01{seq % 100:02d}", "mobile_phone": f"{area}-555-02{seq % 100:02d}",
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


def _basket(rng, cfg: Config, phase: Phase) -> list:
    items = []
    for i, line in enumerate(phase.basket):
        if i and rng.random() >= line.share_of_orders:
            continue
        pool = [catalog.SKUS[s] for s in line.skus] if line.skus else catalog.POOLS[line.pool]
        sku = pool[int(rng.integers(len(pool)))]
        qty = int(rng.integers(line.qty[0], line.qty[1] + 1))
        disc = round(float(sku["list_price_usd"]) * qty * cfg.promotion_rate, 2) if phase.promotion else 0.0
        items.append((sku, qty, disc))
    return items


def _product_step(sku: dict) -> Step:
    p = catalog.PRODUCTS[sku["sub_brand"]]
    return Step("view_item", p["page_path"], {"product": p})


def draw(cfg: Config, prof: Profile, no: int, attempt: int, who: dict) -> User:
    rng = np.random.default_rng([prof.number, no, attempt + 1])
    devices = []
    for kind in prof.identity.devices[: 1 + int(rng.random() < 0.3)]:
        os_, osv, w, h = {"mobile": ("iOS", "18", 390.0, 844.0) if rng.random() < 0.5 else ("Android", "15", 412.0, 915.0),
                          "desktop": ("Windows", "11", 1920.0, 1080.0), "tablet": ("Android", "14", 820.0, 1180.0)}[kind]
        devices.append(Device(kind, os_, osv, w, h, f"{int(rng.integers(100000000, 1999999999))}.{int(rng.integers(1735000000, 1764000000))}",
                              f"RD-{int(rng.integers(10000, 99999))}"))
    sessions, orders = [], []
    for name in cfg.phases:
        phase = prof.phase_for(no, name)
        months = cfg.months(name)
        phase_sessions = []
        for m0, m1 in months:
            for _ in range(int(rng.integers(phase.orders_per_month[0], phase.orders_per_month[1] + 1))):
                o = Order(_dt(rng, m0, m1), name, _pick(rng, phase.channel_mix), _basket(rng, cfg, phase))
                orders.append(o)
                if o.channel == "web":
                    steps = [Step("page_view", "/shop")]
                    for sku, qty, disc in o.items:
                        steps += [_product_step(sku), Step("add_to_cart", catalog.PRODUCTS[sku["sub_brand"]]["page_path"],
                                                           {"product": catalog.PRODUCTS[sku["sub_brand"]], "sku": sku, "qty": qty, "discount": disc})]
                    steps.append(Step("purchase", "/checkout", {"order": o}))
                    s = Session(o.at - timedelta(minutes=int(rng.integers(3, 25))), name, "buy", devices[0], _pick(rng, phase.traffic), steps)
                    s.order, o.session = o, s
                    phase_sessions.append(s)
            for _ in range(int(rng.integers(phase.explore_sessions_per_month[0], phase.explore_sessions_per_month[1] + 1))):
                steps = []
                for _ in range(int(rng.integers(phase.pages_per_explore[0], phase.pages_per_explore[1] + 1))):
                    pages = catalog.PAGES_BY_TOPIC[_pick(rng, phase.explore_topics)]
                    path = pages[int(rng.integers(len(pages)))]
                    steps += [Step("page_view", path), Step("scroll", path, {"scroll": int(rng.choice([50, 75, 90]))})]
                if phase.basket and rng.random() < 0.6:
                    pool = phase.basket[0]
                    skus = [catalog.SKUS[s] for s in pool.skus] if pool.skus else catalog.POOLS[pool.pool]
                    steps.append(_product_step(skus[int(rng.integers(len(skus)))]))
                phase_sessions.append(Session(_dt(rng, m0, m1), name, "explore", devices[0], _pick(rng, phase.traffic), steps))
            for _ in range(int(rng.integers(phase.browse_sessions_per_month[0], phase.browse_sessions_per_month[1] + 1))):
                sku = list(catalog.SKUS.values())[int(rng.integers(len(catalog.SKUS)))]
                steps = [Step("page_view", "/shop")]
                if rng.random() < 0.4:
                    steps.append(Step("search", "/search", {"term": str(rng.choice(catalog.SEARCH["shop"]))}))
                phase_sessions.append(Session(_dt(rng, m0, m1), name, "browse", devices[0], _pick(rng, phase.traffic), steps + [_product_step(sku)]))
        # question-like searches: spread over the phase's explore sessions (else any session)
        n_q = int(rng.integers(phase.question_searches[0], phase.question_searches[1] + 1))
        hosts = [s for s in phase_sessions if s.kind == "explore"] or phase_sessions
        for _ in range(n_q if hosts else 0):
            s = hosts[int(rng.integers(len(hosts)))]
            s.steps.insert(min(2, len(s.steps)), Step("search", "/search", {"term": str(rng.choice(catalog.SEARCH["hs01_question"]))}))
        sessions += phase_sessions
    # second device gets some sessions; session numbers count per device in time order
    sessions.sort(key=lambda s: s.start)
    if len(devices) > 1:
        for s in sessions[1:]:
            if s.kind != "buy" and rng.random() < 0.25:
                s.device = devices[1]
    for s in sessions:
        s.device.sessions += 1
        s.session_number = s.device.sessions
        s.logged_in = prof.identity.web_login
    orders.sort(key=lambda o: o.at)
    return User(prof, no, who["persona"], who, devices, sessions, orders, attempt)


# ---------------------------------------------------------------- metrics (as curated signals compute them)
def metrics(cfg: Config, u: User) -> dict:
    out = {}
    for name in cfg.phases:
        ss = [s for s in u.sessions if s.phase == name]
        os_ = [o for o in u.orders if o.phase == name]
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
        }
        for th, n in themes.items():
            p[f"theme_views.{th}"] = n
        p["theme_views.balance_or_wellness"] = themes.get("balance", 0) + themes.get("wellness", 0)
        p["restriction_views"] = themes.get("restriction", 0)
        out.update({f"{name}.{k}": v for k, v in p.items()})
    for k in ("indulgent_small_pack_share", "indulgent_with_bfy_share"):
        b, w = out.get(f"baseline.{k}"), out.get(f"window.{k}")
        out[f"change.{k}"] = round(w - b, 4) if b is not None and w is not None else None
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
        v = m.get(key, 0 if (key.endswith("views") or ".theme_views." in key) else None)
        rule = str(rule).strip()
        if rule in ("true", "false"):
            ok = v is (rule == "true")
        else:
            op, num = rule.split(None, 1) if " " in rule else (rule[:2], rule[2:])
            ok = v is not None and OPS[op](v, float(num))
        if not ok:
            bad.append(f"{key}={v} (want {rule})")
    return bad


def generate(cfg: Config, prof: Profile, no: int) -> User:
    who = person(cfg, prof, no)
    last = None
    for attempt in range(MAX_ATTEMPTS):
        u = draw(cfg, prof, no, attempt, who)
        u.metrics = metrics(cfg, u)
        last = failures(prof.constraints_for(no), u.metrics)
        if not last:
            return u
    raise RuntimeError(f"{prof.profile_id} user {no}: no draw met the spec after {MAX_ATTEMPTS} attempts; last misses: {last}")
