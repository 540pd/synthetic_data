"""Google Trends extract (market data, no person in it), in the client's export format.

One series per keyword and market: the keywords of the keyword theme map (data_model/signal_model/keyword_theme_map.csv)
plus a few the export tracks outside the client's categories. Each series has its own level, the theme's seasonality
(every year), a drift that ramps over config trends.shift_months (US: the HS01 pattern - balance, mindful indulgence and
self-permission rising, treats steady, restriction falling; GB: the negative control) and a little noise. Like Google,
every series is scaled to its own peak = 100. The current month is marked partial.
Own random stream per series, so generating it moves nothing else.
"""
from __future__ import annotations

import csv
import zlib
from datetime import date

import numpy as np

from .catalog import REPO
from .model import Config

MAP = REPO / "data_model/signal_model/keyword_theme_map.csv"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _month(s: str) -> date:
    y, m = (int(x) for x in str(s).split("-")[:2])
    return date(y, m, 1)


def months(cfg: Config) -> list[date]:
    a, b = (_month(x) for x in cfg.trends["months"])
    out, d = [], a
    while d <= b:
        out.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def keywords(cfg: Config) -> list[tuple[str, str | None, str]]:
    """(keyword, primary theme or None, Google category) for every tracked keyword."""
    T = cfg.trends
    with MAP.open(encoding="utf-8", newline="") as f:
        mapped = [(r["keyword"], r["primary_theme"], T["categories"][r["product_category"]]) for r in csv.DictReader(f) if r["is_active"] == "true"]
    return mapped + [(k, None, c) for k, c in T["other_keywords"].items()]


def series(cfg: Config, keyword: str, theme: str | None, market: str, ms: list[date]) -> list[float]:
    T = cfg.trends
    rng = np.random.default_rng([zlib.crc32(f"{market}:{keyword}".encode()), 61])
    base = rng.uniform(*T["base"])
    s0, s1 = (_month(x) for x in T["shift_months"])
    span = (s1.year - s0.year) * 12 + s1.month - s0.month
    total = T["drift"][market].get(theme, 0) if theme else 0
    season = T["seasonality"].get(theme, {}) if theme else {}
    out = []
    for m in ms:
        k = (m.year - s0.year) * 12 + m.month - s0.month
        ramp = 0.0 if k <= 0 else total * min(k, span) / span
        out.append(max(1.0, base + ramp + season.get(m.month, 0) + rng.normal(0, T["noise_sd"])))
    return out


def rows(cfg: Config) -> list[dict]:
    T, ms = cfg.trends, months(cfg)
    out = []
    for market in T["markets"]:
        for kw, theme, cat in keywords(cfg):
            raw = series(cfg, kw, theme, market, ms)
            peak = max(raw)
            idx = [round(100 * v / peak) for v in raw]
            top = raw.index(peak)
            idx = [100 if i == top else min(v, 99) for i, v in enumerate(idx)]          # one peak at 100, as Google scales
            for i, m in enumerate(ms):
                prev3, last3 = idx[max(0, i - 5):max(0, i - 2)], idx[max(0, i - 2):i + 1]
                momentum = (sum(last3) / len(last3) - sum(prev3) / len(prev3)) if prev3 else 0
                out.append({"keyword": kw, "market_code": market, "magnitude": idx[i] - idx[i - 12] if i >= 12 else 0,
                            "category": cat, "data_source": T["data_source"], "date": f"{MON[m.month - 1]} {m.year}",
                            "trend_score": max(0, min(100, round(50 + 2 * momentum))), "search_volume_index": idx[i],
                            "is_partial": "true" if i == len(ms) - 1 else "false"})
    return out
