"""Spec models: a profile spec (YAML) is loaded into these classes, so a typo or an impossible range fails at load time.

A spec describes the users of one profile: who they are (identity, zero-party profile), what they do per phase
(baseline, window, current; relative months), the constraints every generated user must meet (checked after
generation, mirroring the signal catalogue rules), and what the pipeline must conclude (expect).
"""
from __future__ import annotations

import calendar
import re
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ROOT = Path(__file__).resolve().parent
Range = tuple[int, int]
CONSTRAINT = re.compile(r"^(>=|<=|==|>|<)\s*(-?\d+(\.\d+)?)$|^(true|false)$")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _range(v):
    lo, hi = v
    if lo > hi:
        raise ValueError(f"range {v}: low > high")
    return v


# ---------------------------------------------------------------- global config
class Config(Strict):
    client: str
    extract_date: date
    data_through: date
    phases: dict[str, tuple[str, str]]
    host: str
    internal_users: dict[str, str | list[str]]
    bucket_account: str
    consumer_profile: str
    internal_profile: str
    pricebook: str
    promotion_code: str
    promotion_rate: float
    seasonality: dict[str, "SeasonalEffect"] = {}
    returns: dict = {}                            # returns, refunds and cancellations (rates, reasons, delays)
    care: dict = {}                               # consumer care (Pega): reasons, channels, background rates
    trends: dict = {}                             # Google Trends extract: markets, drift by theme, seasonality
    crm: dict = {}                                # CRM realism on the Contact: bounces, extra phones, second addresses, merged duplicates
    social: dict = {}                             # Sprinklr export: posts by perspective, theme mix, platforms, the web link
    loyalty_program: str = "cpg_demo_rewards"     # Contact.Loyalty_Program__c of enrolled members
    stockouts: dict = {}                          # supply episodes: SKU out of stock, substitute, acceptance (gap G01)
    sunscreen_month_weight: dict[int, float] = {}
    email_send_weekdays: list[int] = [1, 3]

    def month(self, rel: str) -> tuple[date, date]:
        """'M-3' -> (first day, last day) of that month; M0 ends at data_through."""
        k = int(rel[1:] or 0)
        y, m = self.data_through.year, self.data_through.month + k
        while m < 1:
            y, m = y - 1, m + 12
        last = date(y, m, calendar.monthrange(y, m)[1])
        return date(y, m, 1), min(last, self.data_through)

    def months(self, phase: str) -> list[tuple[date, date]]:
        a, b = (int(x[1:] or 0) for x in self.phases[phase])
        return [self.month(f"M{k}") for k in range(a, b + 1)]

    def phase_of(self, d: date) -> Optional[str]:
        for name in self.phases:
            if any(lo <= d <= hi for lo, hi in self.months(name)):
                return name
        return None


class SeasonalEffect(Strict):
    probability: float = Field(ge=0, le=1)
    skus: list[str]
    qty: Range = (1, 1)
    households: Optional[list[str]] = None       # only these household types (None = everyone)


Config.model_rebuild()


# ---------------------------------------------------------------- profile spec
class BasketLine(Strict):
    pool: Optional[Literal["indulgent_large", "indulgent_small", "better_for_you", "sourced", "beauty", "family", "food"]] = None
    skus: Optional[list[str]] = None
    qty: Range = (1, 1)
    share_of_orders: float = Field(1.0, ge=0, le=1)

    @model_validator(mode="after")
    def one_source(self):
        if (self.pool is None) == (self.skus is None):
            raise ValueError("a basket line names exactly one of pool or skus")
        return self


class Phase(Strict):
    orders_per_month: Range = (0, 0)
    channel_mix: dict[Literal["web", "app", "customer_care"], float] = {"web": 1.0}
    basket: list[BasketLine] = []
    promotion: bool = False
    explore_sessions_per_month: Range = (0, 0)
    browse_sessions_per_month: Range = (0, 0)
    explore_topics: dict[str, float] = {}
    pages_per_explore: Range = (2, 3)
    question_searches: Range = (0, 0)          # over the whole phase
    search_terms: str = "hs01_question"        # vocabulary the phase's searches come from (catalog.SEARCH)
    promotion_events: list[str] = []           # orders_per_month are placed inside these US events' windows, at the promo price
    off_promo_orders_per_month: Range = (0, 0) # full-price orders outside the promotion windows
    traffic: dict[Literal["organic", "cpc", "email", "none", "social"], float] = {"organic": 0.6, "none": 0.25, "email": 0.15}
    compare_sessions_per_month: Range = (0, 0) # visits that view both products of a pair and add one to the cart, no purchase
    compare_pairs: list[tuple[str, str]] = []  # (sku, sku) pairs compared in those visits
    anonymous: bool = False                    # visits in this phase are not logged in (the browser is linked later)
    order_weekdays: list[int] = []             # local weekdays orders fall on (0 = Monday), e.g. [3, 4] for Thu/Fri (empty = any)
    active_months: list[str] = []              # e.g. [M-6, M-5]: only these months of the phase have orders or visits (empty = all)
    order_hours: list[int] = []                # local hours orders are placed in, e.g. [22, 23, 0, 1] (empty = the usual rhythm)
    order_months: list[str] = []               # e.g. [M-1]: orders only in these months; visits go on in the others (a lapse, HS08)
    occasions: list[str] = []                  # explore pages are drawn from these occasions only (catalog.CONTENT occasion)
    browse_skus: list[str] = []                # browse visits view these SKUs only (default: any SKU)
    content_levels: list[str] = []             # explore pages that carry a content level are drawn from these levels only

    @field_validator("orders_per_month", "explore_sessions_per_month", "browse_sessions_per_month", "pages_per_explore",
                     "question_searches", "compare_sessions_per_month")
    @classmethod
    def ordered_range(cls, v):
        return _range(v)

    @model_validator(mode="after")
    def baskets_for_orders(self):
        if self.orders_per_month[1] and not self.basket:
            raise ValueError("a phase with orders needs a basket")
        if self.explore_sessions_per_month[1] and not self.explore_topics:
            raise ValueError("a phase with explore sessions needs explore_topics")
        return self


class Users(Strict):
    count: int = Field(10, ge=1, le=50)
    personas: list[str]
    boundary_user: Optional[int] = None

    @model_validator(mode="after")
    def personas_per_user(self):
        if len(self.personas) != self.count:
            raise ValueError(f"personas lists {len(self.personas)} entries for {self.count} users")
        if self.boundary_user is not None and not 1 <= self.boundary_user <= self.count:
            raise ValueError("boundary_user out of range")
        return self


class Loyalty(Strict):
    tiers: list[Literal["none", "bronze", "silver", "gold"]]
    status: Literal["active", "lapsed", "cancelled"] = "active"


class Identity(Strict):
    market: Literal["US", "CA"] = "US"
    web_login: bool = True
    known: bool = True                             # false: an anonymous browser - no Contact, no User, no orders, never logs in
    created_between: tuple[date, date]             # account creation (known) or first visit window (anonymous)
    loyalty: Optional[Loyalty] = None
    marketing_opt_in: bool = True
    web_advertising_consent: float = Field(0.7, ge=0, le=1)
    preferred_channel: Literal["email", "sms", "app", "none"] = "email"
    devices: list[Literal["mobile", "desktop", "tablet"]] = ["mobile", "desktop"]


class Declared(Strict):
    values: list[str]
    updated: str                                   # relative month, e.g. M-2

    @field_validator("updated")
    @classmethod
    def relative_month(cls, v):
        if not re.fullmatch(r"M(-\d+|0)", v):
            raise ValueError(f"'{v}' is not a relative month like M-2")
        return v


class LifeStageChange(Strict):
    household: tuple[str, int, str]                # (household type, size, life stage) after the transition
    updated: str                                   # relative month of the change, e.g. M-3

    @field_validator("updated")
    @classmethod
    def relative_month(cls, v):
        if not re.fullmatch(r"M(-\d+|0)", v):
            raise ValueError(f"'{v}' is not a relative month like M-3")
        return v


class ProfileAttributes(Strict):
    household: list[tuple[str, int, str]]          # (household type, size, life stage): drawn together so they agree
    life_stage_change: Optional[LifeStageChange] = None   # the Contact shows the new values, dated by Life_Stage_Updated_Date__c
    declared_preferences: Optional[Declared] = None
    preferred_category: list[str] = []
    household_updated: Optional[str] = None        # e.g. M-2: household details re-captured in that month, no life-stage change (HS07)


class Boundary(Strict):
    overrides: dict[str, dict] = {}                # phase -> fields replacing the phase spec for the boundary user
    constraints: dict[str, str] = {}               # replace / add constraints for the boundary user


class Expect(Strict):
    must_trigger: list[str] = []
    must_not: list[str] = []
    # must_not codes a single user may trip by chance (noisy order items); the share of users tripping each must stay at
    # or below the tolerance. Convergence protects the conclusion, so golden expectations still hold for every user.
    chance_tolerance: dict[str, float] = {}
    # must_trigger care codes a user may miss when the consumer gave care no identifier the CRM knows (another email and no
    # phone): the case stays unresolved, as in a real feed. The share of users missing each must stay within the tolerance.
    identity_tolerance: dict[str, float] = {}
    golden: dict[str, str] = {}                 # value, or "!value" for "anything but"; audience: "!id" = not a member


class CareCase(Strict):
    """A segment's consumer-care pattern: n cases of a Pega reason in a phase, about a chosen product."""
    phase: Literal["baseline", "window", "current"]
    reason: str                                   # key of config.care.reasons
    product: Literal["favourite", "family_pack", "ordered", "niche", "window"] = "ordered"
    cases: Range = (1, 1)
    with_credit: bool = False                     # a delivery failure: the case also gets its refund (Salesforce credit order)
    last_month: bool = False                      # only in the last month of the phase (e.g. right before a decline)
    reopened: bool = False                        # the fix fails: the consumer comes back and Pega reopens the case


class Profile(Strict):
    profile_id: str = Field(pattern=r"^P\d{2}$")
    name: str
    use_case: str
    role: Literal["positive", "negative_control", "ambiguous", "control"]
    alternative_use_case: Optional[str] = None
    understanding_need: Optional[str] = None
    brand_act: Optional[str] = None
    users: Users
    identity: Identity
    profile_attributes: ProfileAttributes
    phases: dict[Literal["baseline", "window", "current"], Phase]
    seasonal_effects: dict[str, float] = {}       # per-profile probability overrides of config.seasonality
    returns: dict = {}                            # per-profile overrides of config.returns (e.g. a higher beauty_return_rate)
    care: list[CareCase] = []                     # consumer-care patterns of the segment (Pega service requests)
    min_days_between_orders: int = Field(4, ge=0) # replenishment spacing between a customer's orders
    constraints: dict[str, str] = {}
    boundary: Optional[Boundary] = None
    expect: Expect = Expect()

    @field_validator("constraints")
    @classmethod
    def constraint_syntax(cls, v):
        for k, c in v.items():
            if not CONSTRAINT.match(str(c).strip()):
                raise ValueError(f"constraint {k}: '{c}' is not '<op> <number>' or true/false")
        return v

    @property
    def number(self) -> int:
        return int(self.profile_id[1:])

    @model_validator(mode="after")
    def anonymous_has_no_account(self):
        if not self.identity.known:
            if self.identity.web_login or self.identity.loyalty:
                raise ValueError("an anonymous profile (identity.known: false) cannot log in or hold loyalty")
            if any(ph.orders_per_month[1] or ph.off_promo_orders_per_month[1] for ph in self.phases.values()):
                raise ValueError("an anonymous profile cannot place orders (orders need a buyer)")
        return self

    def phase_for(self, user_no: int, name: str) -> Phase:
        base = self.phases.get(name, Phase())
        if self.boundary and user_no == self.users.boundary_user and name in self.boundary.overrides:
            return Phase(**{**base.model_dump(), **self.boundary.overrides[name]})
        return base

    def constraints_for(self, user_no: int) -> dict[str, str]:
        if self.boundary and user_no == self.users.boundary_user:
            return {**self.constraints, **self.boundary.constraints}
        return self.constraints


def load_config(path: Path = ROOT / "config.yaml") -> Config:
    return Config(**yaml.safe_load(path.read_text(encoding="utf-8")))


def load_profiles(spec_dir: Path = ROOT / "specs") -> list[Profile]:
    profiles = [Profile(**yaml.safe_load(p.read_text(encoding="utf-8"))) for p in sorted(spec_dir.glob("P*.yaml"))]
    ids = [p.profile_id for p in profiles]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate profile ids: {ids}")
    return profiles
