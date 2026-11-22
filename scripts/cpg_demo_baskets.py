"""Shared basket rules for the cpg_demo synthetic samples (imported by the clickstream and orders generators).

A basket is a list of (sku_row, quantity, discount_amount). What a person buys depends on their HS01 role
(and negative-control variant), the period (baseline Jan-Mar vs signal window Apr-Jun 2026) and persona.

HS01 purchase evidence (brief: "continued treat-category purchasing with changing frequency, pack mix or
co-purchase patterns rather than simple category exit"):
  positive          baseline: indulgent sharing / family packs
                    window:   still buys treats, but mini / single packs, and adds better-for-you in the same basket
  restriction_only  baseline: indulgent packs; window: better-for-you only (the simple category exit)
  treats_only       indulgent sharing / family packs throughout (no change)
  balance_treats_old same mixed shopping throughout (no change)
  ambiguous         window: responsibly-sourced classic chocolate (+ sometimes better-for-you): values-led (HS04-like)
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKUS = list(csv.DictReader((ROOT / "data/seed/cpg_demo_skus.csv").open(encoding="utf-8")))
FOOD = [s for s in SKUS if s["category"] != "Beauty"]
BEAUTY = [s for s in SKUS if s["category"] == "Beauty"]
INDULGENT_BIG = [s for s in SKUS if s["indulgence_tier"] == "indulgent" and s["pack_size"] in ("sharing", "family")]
INDULGENT_SMALL = [s for s in SKUS if s["indulgence_tier"] == "indulgent" and s["pack_size"] in ("mini", "single")]
WELLNESS = [s for s in SKUS if s["indulgence_tier"] == "better_for_you"]
SOURCED = [s for s in SKUS if s["sourcing_claims"]]
FAMILY = [s for s in FOOD if s["pack_size"] == "family"]
PROMO_CODE, PROMO_RATE = "FAMILY20", 0.20


def basket(rng, role, variant, persona, window, beauty=False):
    """Return [(sku_row, qty, discount)] for one purchase."""
    one = lambda pool, q=(1, 1, 2): (rng.choice(pool), rng.choice(q), 0.0)
    if role == "positive":
        if not window:
            return [one(INDULGENT_BIG)]
        items = [one(INDULGENT_SMALL, (1, 2))]
        if rng.random() < 0.85:
            items.append(one(WELLNESS, (1,)))
        return items
    if role == "negative_control":
        if variant == "restriction_only":
            return [one(WELLNESS)] if window else [one(INDULGENT_BIG)]
        if variant == "treats_only":
            return [one(INDULGENT_BIG)]
        return [one(FOOD)]
    if role == "ambiguous":
        if not window:
            return [one(INDULGENT_BIG)]
        items = [one(SOURCED, (1,))]
        if rng.random() < 0.5:
            items.append(one(WELLNESS, (1,)))
        return items
    if beauty and rng.random() < 0.6:
        return [one(BEAUTY, (1,))]
    if persona == "promotion_driven_family_shopper":
        items = [one(FAMILY, (1, 2))]
        return [(s, q, round(float(s["list_price_usd"]) * q * PROMO_RATE, 2)) for s, q, _ in items]
    if persona == "health_and_wellness_seeker":
        return [one(WELLNESS)]
    if persona in ("indulgence_seeker", "loyal_premium_buyer", "brand_advocate"):
        return [one(INDULGENT_BIG + SOURCED)] + ([one(FOOD, (1,))] if rng.random() < 0.3 else [])
    return [one(FOOD)]


def promo_code(items):
    return PROMO_CODE if any(d > 0 for _, _, d in items) else None
