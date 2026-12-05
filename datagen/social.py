"""Sprinklr social-listening export (posts: brand-owned, influencer and consumer mentions), in the client's export format.

Posts are market data: authors are never resolved to customers. The one personal link is the web: a social visit in the
clickstream names the brand or influencer post it came from (eventProperties{social_post_id}), chosen here by link().
  * Brand posts rotate over config social.owned_themes, influencers over social.influencer_themes
  * Consumer mentions follow social.consumer_mix, ramping from 'before' to 'after' over social.shift_months: balance talk
    grows and restriction talk shrinks while treats stay steady (the US HS01 conversation)
  * Hashtags come from the catalogue data_model/signal_model/social_topic_map.csv, so curated can read each post's theme
Own random stream, so generating it moves no customer data.
"""
from __future__ import annotations

import csv
import zlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np

from . import catalog
from .catalog import REPO
from .model import Config

MAP = REPO / "data_model/signal_model/social_topic_map.csv"
PREFIX = {"Instagram": "INSTAGRAM", "Facebook": "FACEBOOK", "X": "TWITTER", "YouTube": "YOUTUBE", "TikTok": "TIKTOK"}
DOMAIN = {"Instagram": "instagram.com", "Facebook": "facebook.com", "X": "x.com", "YouTube": "youtube.com", "TikTok": "tiktok.com"}
SUBTYPE = {"Instagram": ["Photo", "Reel", "Story"], "Facebook": ["Post", "Photo", "Video"], "X": ["Post", "Reply", "Retweet"],
           "YouTube": ["Video", "Short"], "TikTok": ["Video"]}
CATEGORIES = {"treat_occasion": ["chocolate", "cookies"], "balance": ["chocolate", "cookies"], "restriction": ["chocolate", "cookies"],
              "values": ["chocolate", "cookies"], "wellness": ["cookies"], "self_care": ["beauty"],
              "ritual": ["cookies", "chocolate"]}
TEXT = {   # (title, message) per theme; {product} is a sub-brand of the post's category
    "treat_occasion": [("{product}: my coffee-break companion", "A couple of {product} with my afternoon coffee feels like a proper treat."),
                       ("Movie night sorted", "{product} and a film tonight. Some evenings just need a treat."),
                       ("Gift box idea", "Picked up {product} as a little gift. Always goes down well."),
                       ("Friday treat", "End of a long week. {product} on the sofa, no apologies."),
                       ("Saturday baking break", "The kids helped bake, I had a {product} with my tea. Perfect afternoon."),
                       ("Treat yourself", "Had a rough day so I bought {product}. Enjoyed every bite."),
                       ("After-dinner ritual", "One {product} after dinner is just what we do in this house.")],
    "balance": [("Small treats, no guilt", "Just one or two {product} after dinner. Enjoying it without overdoing it."),
                ("Everything in moderation", "I stopped cutting treats out completely. A small {product} is part of my week now."),
                ("Mindful indulgence", "Savouring a piece of {product} slowly instead of the whole pack. Works for me."),
                ("Done with all-or-nothing", "Tired of all-or-nothing food rules. A {product} now and then and I feel better for it."),
                ("Guilt is off the menu", "Used to feel guilty about every {product}. Now it's a planned treat and I actually enjoy it more."),
                ("Smaller pack, same joy", "Switched to the smaller {product} pack. Still my treat, just a better fit for my week."),
                ("Allowed, not banned", "Banning sweets never worked for me. Allowing a {product} on weekends does."),
                ("Treat and balance", "Half my basket is the lighter stuff, but {product} stays. Balance, not punishment.")],
    "restriction": [("Day 10 without sugar", "No {product} for me this month. Trying to cut sugar out completely."),
                    ("Cutting back", "Swapping {product} for nothing sweet at all. It's hard."),
                    ("Sugar free or nothing", "Only buying sugar-free from now on, so goodbye {product}."),
                    ("No treats till summer", "Cleared the cupboard of {product}. Strict until summer."),
                    ("Detox week", "Week one of no snacks. Walked past the {product} aisle twice.")],
    "values": [("Where our cocoa comes from", "How the ingredients in {product} are sourced, and the farmers behind them."),
               ("Recyclable packs", "{product} packaging is now recyclable. Small steps."),
               ("Fair trade matters", "Choosing {product} because of how it's sourced."),
               ("Checked the label", "Looked up where the cocoa in {product} comes from before buying. Glad I did.")],
    "self_care": [("My evening routine", "Three steps, ten minutes: {product} is the last one before bed."),
                  ("Pamper night", "Face mask, music and {product}. Sunday sorted."),
                  ("Sun-care that sticks", "Finally a daily habit: {product} every morning.")],
    "ritual": [("Movie night isn't what it was", "We used to do {product} and a film every Friday. Nobody's home at the same time any more."),
               ("No time for the old routine", "Weekend breakfast with {product} was our thing. Now it's grab and go on the way to work."),
               ("Keeping the tradition, smaller", "Still have {product} with the kids, just a quick one on a weeknight instead of the big Friday night."),
               ("Not like it used to be", "Miss the big Sunday afternoons with {product}. We grab a pack between activities now."),
               ("Same ritual, new shape", "Party-size {product} for nobody: we do smaller get-togethers now, same snacks, smaller packs.")],
    "wellness": [("Snack swap", "Trying {product} as a lighter snack between meetings."),
                 ("Protein snack check", "Does {product} actually keep you full? Testing it this week."),
                 ("Lunchbox upgrade", "Put {product} in the lunchbox instead of crisps. No complaints so far."),
                 ("Fibre check", "Didn't expect {product} to have this much fibre. Tastes fine too.")],
}


@dataclass
class Post:
    at: datetime
    perspective: str
    theme: str
    category: str
    platform: str
    post_id: str
    row: dict


def _month(s) -> date:
    y, m = (int(x) for x in str(s).split("-")[:2])
    return date(y, m, 1)


def _months(cfg: Config) -> list[date]:
    a, b = (_month(x) for x in cfg.social["months"])
    out, d = [], a
    while d <= b:
        out.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def _tags() -> dict[str, list[tuple[str, str]]]:
    by = {}
    with MAP.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            by.setdefault(r["signal_theme"], []).append((r["hashtag"], r["product_category"]))
    return by


def _ramp(cfg: Config, m: date) -> float:
    """0 before shift_months, 1 after, linear in between."""
    s0, s1 = (_month(x) for x in cfg.social["shift_months"])
    span = (s1.year - s0.year) * 12 + s1.month - s0.month
    k = (m.year - s0.year) * 12 + m.month - s0.month
    return 0.0 if k <= 0 else min(k, span) / span


def _mix(cfg: Config, m: date) -> dict[str, float]:
    S = cfg.social
    f = _ramp(cfg, m)
    return {t: (1 - f) * S["consumer_mix"]["before"][t] + f * S["consumer_mix"]["after"][t] for t in S["consumer_mix"]["before"]}


def _subbrand(category: str, rng) -> tuple[str, str]:
    skus = sorted({(s["brand"], s["sub_brand"]) for s in catalog.SKUS.values() if s["category"].lower() == category})
    brand, sub = skus[int(rng.integers(len(skus)))]
    return brand, sub


def posts(cfg: Config) -> list[Post]:
    S, tags = cfg.social, _tags()
    last = datetime.combine(cfg.data_through, datetime.max.time())
    plat, pw = list(S["platforms"]), list(S["platforms"].values())
    out, n, seq = [], 0, {}
    for m in _months(cfg):
        rng = np.random.default_rng([m.year, m.month, 83])
        nxt = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        days = (nxt - m).days
        plan = [("Brand", S["owned_themes"][i % len(S["owned_themes"])]) for i in range(S["per_month"]["Brand"])]
        plan += [("Influencer", S["influencer_themes"][(m.month + i) % len(S["influencer_themes"])]) for i in range(S["per_month"]["Influencer"])]
        mix = _mix(cfg, m)
        themes, w = list(mix), list(mix.values())
        plan += [("Consumer", themes[int(rng.choice(len(themes), p=[x / sum(w) for x in w]))]) for _ in range(S["per_month"]["Consumer"])]
        for persp, theme in plan:
            at = datetime.combine(m, datetime.min.time()) + timedelta(days=int(rng.integers(0, days)), hours=int(rng.integers(7, 23)),
                                                                        minutes=int(rng.integers(0, 60)), seconds=int(rng.integers(0, 60)))
            if at > last:
                continue
            n += 1
            cat = CATEGORIES[theme][int(rng.integers(len(CATEGORIES[theme])))]
            brand, sub = _subbrand(cat, rng)
            platform = plat[int(rng.choice(len(plat), p=[x / sum(pw) for x in pw]))]
            out.append(_post(cfg, rng, n, at, persp, theme, cat, brand, sub, platform, tags))
        # Theme talk on its own random stream and id range, ramping over shift_months, so the rest of the conversation
        # is drawn exactly as before: HS02 ritual (nostalgia, 'no time'), HS04 values (sourcing, fair trade)
        for theme, key, salt in (("ritual", "ritual_posts", 89), ("values", "values_posts", 97)):
            R = S.get(key)
            if not R:
                continue
            rr = np.random.default_rng([m.year, m.month, salt])
            f = _ramp(cfg, m)
            for _ in range(int(round((1 - f) * R["before"] + f * R["after"]))):
                at = datetime.combine(m, datetime.min.time()) + timedelta(days=int(rr.integers(0, days)), hours=int(rr.integers(7, 23)),
                                                                            minutes=int(rr.integers(0, 60)), seconds=int(rr.integers(0, 60)))
                if at > last:
                    continue
                seq[theme] = seq.get(theme, 0) + 1
                cat = CATEGORIES[theme][int(rr.integers(len(CATEGORIES[theme])))]
                brand, sub = _subbrand(cat, rr)
                platform = plat[int(rr.choice(len(plat), p=[x / sum(pw) for x in pw]))]
                out.append(_post(cfg, rr, R["id_start"] + seq[theme], at, "Consumer", theme, cat, brand, sub, platform, tags))
    return sorted(out, key=lambda p: (p.at, p.post_id))


def _post(cfg, rng, n, at, persp, theme, cat, brand, sub, platform, tags) -> Post:
    S = cfg.social
    product = f"{brand} {sub}"                         # e.g. Oreo Zero Sugar, Cadbury Roast Almond
    title, msg = TEXT[theme][int(rng.integers(len(TEXT[theme])))]
    theme_tags = [h for h, c in tags[theme] if not c or c == cat]
    brand_tag = "".join(ch for ch in brand.lower() if ch.isalnum())     # the brand's own hashtag: #Oreo, #Cadbury
    chosen = [theme_tags[int(rng.integers(len(theme_tags)))], brand_tag]
    hashtags = ",".join("".join(w.capitalize() for w in _split(h)) for h in chosen)
    sn = f"CPG_{n:06d}"
    post_id = f"{PREFIX[platform]}_{sn}"
    sent = S["sentiment"][theme]
    label = ["Positive", "Neutral", "Negative"][int(rng.choice(3, p=sent))]
    score = {"Positive": rng.uniform(0.4, 0.95), "Neutral": rng.uniform(-0.15, 0.15), "Negative": rng.uniform(-0.9, -0.3)}[label]
    scale = {"Brand": 9.0, "Influencer": 8.5, "Consumer": 4.5}[persp]
    likes = int(rng.lognormal(scale - 2.5, 0.8))
    comments, shares, saves = int(likes * rng.uniform(0.02, 0.12)), int(likes * rng.uniform(0.01, 0.08)), int(likes * rng.uniform(0.0, 0.1))
    reach = int(likes * rng.uniform(8, 25)) + 1
    earned = likes + comments + shares
    if persp == "Brand":
        author, snid, followers, verified = f"{brand.replace('_', ' ')} Official", f"AUTH_{zlib.crc32(brand.encode()) % 10**6:06d}", int(rng.integers(80000, 400000)), "true"
    elif persp == "Influencer":
        name = S["influencers"][int(rng.integers(len(S["influencers"])))]
        author, snid, followers, verified = name, f"AUTH_{zlib.crc32(name.encode()) % 10**6:06d}", int(rng.integers(20000, 250000)), "true"
    else:
        author, snid, followers, verified = f"user{int(rng.integers(1000, 99999))}", f"AUTH_{int(rng.integers(10**5, 10**6))}", int(rng.integers(40, 3000)), "false"
    city = catalog.PLACES["US"][int(rng.integers(len(catalog.PLACES["US"])))]
    ts = lambda d: d.strftime("%Y-%m-%d %H:%M:%S.000000 UTC")
    row = {"run_id": S["run_id"], "source_mode": "owned" if persp == "Brand" else "topic", "scope_label": "", "perspective": persp,
           "post_id": post_id, "sn_msg_id": sn, "permalink": f"https://www.{DOMAIN[platform]}/{snid.lower()}/{sn.lower()}", "platform": platform,
           "post_type": "Owned Content" if persp == "Brand" else "Earned Mentions",
           "source_subtype": SUBTYPE[platform][int(rng.integers(len(SUBTYPE[platform])))], "sentiment_label": label,
           "country": "United States", "city": f"{city[0]}, {city[1]}",
           "gender": "Unknown" if persp == "Brand" else ["Female", "Male", "Non-binary", "Unknown"][int(rng.choice(4, p=[0.4, 0.3, 0.05, 0.25]))],
           "hashtags": hashtags, "author_name": author, "author_snid": snid, "title": (lambda t: t if t.startswith(product) or persp != "Brand" else f"{product}: {t}")(title.format(product=product)),
           "message": msg.format(product=product), "created_at": ts(at), "ingested_at": ts(at + timedelta(minutes=int(rng.integers(1, 40)))),
           "author_followers": str(followers), "author_verified": verified, "mentions": str(int(rng.integers(0, 4))),
           "earned_engagement": f"{earned:,}", "likes": str(likes), "comments": str(comments), "shares": str(shares),
           "replies": str(int(comments * 0.6)), "retweets": str(shares if platform == "X" else 0), "saves": str(saves),
           "total_reactions": str(likes + comments), "views": str(reach * 2 if platform in ("YouTube", "Instagram") else 0), "reach": str(reach),
           "overall_reach": str(int(reach * 1.3)), "potential_reach": str(followers + shares * 300), "distinct_users": str(int((likes + comments) * 0.9)),
           "snt_score": f"{score:.2f}", "followers": str(followers) if persp == "Brand" else ""}
    return Post(at, persp, theme, cat, platform, post_id, row)


def _split(h: str) -> list[str]:
    """'mindfulindulgence' -> ['mindful', 'indulgence'] for display (CamelCase hashtags, as people write them)."""
    words = {"treat", "yourself", "coffee", "break", "movie", "night", "gift", "ideas", "baking", "with", "kids", "mindful", "indulgence",
             "everything", "in", "moderation", "small", "treats", "sugar", "free", "cutting", "back", "no", "challenge", "sustainably",
             "sourced", "fair", "trade", "recyclable", "packaging", "self", "care", "skincare", "routine", "pamper", "sun", "healthy",
             "snacks", "high", "protein", "brand", "chocolate", "cookies", "serum", "sunscreen"}
    out, i = [], 0
    while i < len(h):
        for j in range(len(h), i, -1):
            if h[i:j] in words:
                out.append(h[i:j])
                i = j
                break
        else:
            out.append(h[i:])
            break
    return out


def link(cfg: Config, all_posts: list[Post], start: datetime, theme: str | None, key: list[int]) -> Post | None:
    """The brand or influencer post a social visit came from: on the visit's theme, published up to link_days before it."""
    pub = [p for p in all_posts if p.perspective in ("Brand", "Influencer") and p.at < start]
    if not pub:
        return None
    near = [p for p in pub if start - p.at <= timedelta(days=cfg.social["link_days"])]
    pool = [p for p in near if p.theme == theme] or [p for p in pub if p.theme == theme][-3:] or near or pub[-3:]
    return pool[int(np.random.default_rng(key + [89]).integers(len(pool)))]


def rows(all_posts: list[Post]) -> list[dict]:
    return [p.row for p in all_posts]
