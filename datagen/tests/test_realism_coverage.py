"""Realism at profile (segment) level: every profile shows each realism case its volume and segment rates make likely
(expected count >= 0.5), within about one standard deviation (+1) of that expectation, so totals stay on design."""
import pytest

from datagen.build import build
from datagen.simulate import REQUIRED_EXPECTED, coverage


@pytest.fixture(scope="module")
def built():
    cfg, profiles, users, _, _ = build(None, quiet=True)
    return cfg, profiles, users


def test_every_profile_shows_its_realism_cases(built):
    cfg, profiles, users = built
    problems = {}
    for p in profiles:
        for case, (n, e) in coverage(cfg, p, [u for u in users if u.profile is p]).items():
            if (e >= REQUIRED_EXPECTED and n == 0) or abs(n - e) > e ** 0.5 + 1:
                problems[(p.profile_id, case)] = (n, round(e, 1))
    assert not problems, problems


def test_segment_rates_apply(built):
    cfg, profiles, users = built
    rate = {p.profile_id: {**cfg.returns, **p.returns} for p in profiles}
    assert rate["P17"]["cancel_rate"] > cfg.returns["cancel_rate"]            # impulse promotion orders
    assert rate["P13"]["remove_from_cart_rate"] > cfg.returns["remove_from_cart_rate"]   # comparers
    assert rate["P11"]["beauty_return_rate"] > cfg.returns["beauty_return_rate"]         # beauty triers
    assert all(u.metrics.get("window.preference_returned_units", 0) <= 1 for u in users if u.profile.profile_id == "P11")


def test_stockouts_reach_the_segments_that_buy_the_sku(built):
    cfg, profiles, users = built
    hit = {u.profile.profile_id for u in users for o in u.orders if o.exposed}
    assert {"P17", "P19"} <= hit                                                # family-pack buyers meet the family stock-out
