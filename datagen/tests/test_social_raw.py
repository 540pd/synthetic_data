"""Sprinklr (social listening): the raw export follows the client's format, and social web visits name their post.

  * brand, influencer and consumer posts every month (Nov 2025 - Nov 2026), on Instagram, Facebook, X and YouTube
  * hashtags come from the social topic map, so curated can read each post's theme and category
  * consumer talk: balance grows and restriction shrinks from the first half of the year to the window; treats stay steady
  * a social web visit names a brand or influencer post published before it, on the visit's theme (eventProperties)
  * engagement of 1000 and more is written with a thousands separator, as the client's export does
"""
import csv
import json
from collections import Counter, defaultdict

import pytest

from datagen import social
from datagen.build import build
from datagen.catalog import REPO


@pytest.fixture(scope="module")
def ext():
    cfg, _, users, written, problems = build(["P05", "P11", "P12"], quiet=True)
    posts = list(csv.DictReader(written["social_interactions"][0].open(encoding="utf-8")))
    events = [json.loads(line) for line in written["clickstream_events"][0].open(encoding="utf-8")]
    topic = {r["hashtag"]: r for r in csv.DictReader((REPO / "data_model/signal_model/social_topic_map.csv").open(encoding="utf-8"))}
    return cfg, posts, events, topic, problems


def test_contract_and_volumes(ext):
    cfg, posts, _, _, problems = ext
    assert not problems["social_interactions"] and not problems["clickstream_events"]
    by = Counter(p["perspective"] for p in posts)
    assert by["Consumer"] > by["Brand"] > 0 and by["Influencer"] > 0
    assert {p["platform"] for p in posts} == set(cfg.social["platforms"])
    assert all((p["post_type"] == "Owned Content") == (p["perspective"] == "Brand") for p in posts)
    assert any("," in p["earned_engagement"] for p in posts)                  # the export's thousands separator


def test_every_post_has_a_themed_and_a_brand_hashtag(ext):
    _, posts, _, topic, _ = ext
    for p in posts:
        tags = [h.lower() for h in p["hashtags"].split(",")]
        assert all(h in topic for h in tags), p["post_id"]
        assert any(topic[h]["signal_theme"] for h in tags) and any(not topic[h]["signal_theme"] for h in tags), p["post_id"]


def test_consumer_talk_moves_towards_balance(ext):
    _, posts, _, topic, _ = ext
    share = defaultdict(Counter)
    for p in posts:
        if p["perspective"] == "Consumer":
            th = next(topic[h.lower()]["signal_theme"] for h in p["hashtags"].split(",") if topic[h.lower()]["signal_theme"])
            share["before" if p["created_at"] < "2026-04" else "window" if "2026-08" <= p["created_at"] < "2026-11" else "-"][th] += 1
    pct = lambda k, th: share[k][th] / sum(share[k].values())
    assert pct("window", "balance") - pct("before", "balance") >= 0.08
    assert pct("window", "restriction") < pct("before", "restriction")
    assert abs(pct("window", "treat_occasion") - pct("before", "treat_occasion")) < 0.08


def test_social_visits_name_an_earlier_brand_or_influencer_post(ext):
    _, posts, events, _, _ = ext
    by_id = {p["post_id"]: p for p in posts}
    kv = lambda e: {x["key"]: x["value"] for x in e["eventProperties"]}
    first = {}
    for e in sorted(events, key=lambda e: e["eventId"]):
        first.setdefault(e["visitId"], e)
    social_visits = [e for e in first.values() if e["session"]["medium"] == "social"]
    assert social_visits
    for e in social_visits:
        pid = kv(e).get("social_post_id")
        assert pid in by_id, e["visitId"]
        p = by_id[pid]
        assert p["perspective"] in ("Brand", "Influencer") and p["platform"] == kv(e)["social_platform"]
        assert p["created_at"][:19].replace(" ", "T") < e["event_ts"]
    other = [e for e in events if e["session"]["medium"] != "social"]
    assert not any("social_post_id" in kv(e) for e in other)                 # only social visits carry a post


def test_generation_is_deterministic(ext):
    cfg, posts, _, _, _ = ext
    assert social.rows(social.posts(cfg)) == posts
