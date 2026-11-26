"""Google Trends (market data): the raw extract follows the client's export format and carries the market scenarios.

  * one series per keyword and market for every theme-map keyword, plus keywords outside the client's categories
  * 25 months (Nov 2024 - Nov 2026), the current month partial; each series scaled to its own peak = 100 once
  * US: balance, mindful indulgence and self-permission rise from baseline (May-Jul) to window (Aug-Oct); treats steady;
    restriction falls (the HS01 market pattern). GB, the control: restriction rises, treats fall
  * seasonality every year: treats peak in December, restriction and wellness lift in January
"""
import csv
import statistics
from collections import defaultdict

import pytest

from datagen import trends
from datagen.catalog import REPO
from datagen.model import load_config

BASE, WIN = ("May 2026", "Jun 2026", "Jul 2026"), ("Aug 2026", "Sep 2026", "Oct 2026")


@pytest.fixture(scope="module")
def ext():
    cfg = load_config()
    rows = trends.rows(cfg)
    theme = {r["keyword"]: r["primary_theme"] for r in csv.DictReader((REPO / "data_model/signal_model/keyword_theme_map.csv").open(encoding="utf-8"))}
    ser = defaultdict(dict)
    for r in rows:
        ser[(r["keyword"], r["market_code"])][r["date"]] = r
    return cfg, rows, theme, ser


def change(series):
    v = lambda ms: statistics.mean(int(series[m]["search_volume_index"]) for m in ms)
    return v(WIN) - v(BASE)


def test_every_mapped_keyword_in_every_market_with_25_months(ext):
    cfg, rows, theme, ser = ext
    for kw in theme:
        for mk in cfg.trends["markets"]:
            assert len(ser[(kw, mk)]) == 25, (kw, mk)
    assert {k for k, _ in ser} - set(theme) == set(cfg.trends["other_keywords"])     # the export also tracks other keywords


def test_scaled_like_google_and_the_current_month_partial(ext):
    _, rows, _, ser = ext
    for key, s in ser.items():
        idx = [int(r["search_volume_index"]) for r in s.values()]
        assert max(idx) == 100 and idx.count(100) == 1 and min(idx) >= 0, key
        assert [d for d, r in s.items() if r["is_partial"] == "true"] == ["Nov 2026"], key
    assert all(0 <= int(r["trend_score"]) <= 100 for r in rows)


def test_us_shows_the_hs01_market_pattern(ext):
    _, _, theme, ser = ext
    by = defaultdict(list)
    for (kw, mk), s in ser.items():
        if mk == "US" and kw in theme:
            by[theme[kw]].append(change(s))
    for th in ("balance", "mindful_indulgence", "self_permission"):
        assert statistics.mean(by[th]) >= 5, th
    assert abs(statistics.mean(by["treat_occasion"])) < 5
    assert statistics.mean(by["restriction"]) <= -5


def test_gb_is_the_negative_control(ext):
    _, _, theme, ser = ext
    by = defaultdict(list)
    for (kw, mk), s in ser.items():
        if mk == "GB" and kw in theme:
            by[theme[kw]].append(change(s))
    assert statistics.mean(by["restriction"]) >= 5 and statistics.mean(by["treat_occasion"]) <= -5
    assert all(abs(statistics.mean(by[th])) < 5 for th in ("balance", "mindful_indulgence"))


def test_seasonality_every_year(ext):
    _, _, theme, ser = ext
    for (kw, mk), s in ser.items():
        if theme.get(kw) == "treat_occasion":
            for y in ("2024", "2025"):
                dec = int(s[f"Dec {y}"]["search_volume_index"])
                assert dec > statistics.median(int(r["search_volume_index"]) for r in s.values()), (kw, mk, y)
        if theme.get(kw) in ("restriction", "wellness"):
            for y in ("2025", "2026"):
                assert int(s[f"Jan {y}"]["search_volume_index"]) > int(s[f"Nov {int(y) - 1}"]["search_volume_index"]), (kw, mk, y)


def test_generation_is_deterministic_and_independent(ext):
    cfg, rows, _, _ = ext
    assert trends.rows(cfg) == rows
