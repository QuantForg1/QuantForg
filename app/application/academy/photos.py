"""Lesson photos hosted on QuantForg's Cloudinary (AI-generated, original).

An owner-uploaded photo for the same slot (Admin > Course Studio) always wins.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

_BASE = "https://res.cloudinary.com/emzotavx/image/upload/f_auto,q_auto"
CREDIT = "QuantForg (AI-generated image)"


def _url(version: int, slug: str, key: str) -> str:
    return f"{_BASE}/v{version}/quantforg/academy/{slug}/{key}-hero.jpg"


# (course slug, lesson key) -> (version, alt text)
PHOTOS: dict[tuple[str, str], tuple[int, str]] = {
    ("forex-fundamentals", "what-is-forex"): (
        1798450195,
        "A bank foreign exchange dealing room with dealers at multi-screen desks",
    ),
    ("forex-fundamentals", "market-structure"): (
        1798450218,
        "A bank trading floor with rows of monitors showing currency prices",
    ),
    ("forex-fundamentals", "four-sessions"): (
        1798450222,
        "A financial district skyline at dawn",
    ),
    ("forex-fundamentals", "who-trades"): (
        1798450225,
        "A neoclassical central bank building",
    ),
    ("forex-fundamentals", "starting-safely"): (
        1798450228,
        "A learner studying charts on a laptop with a trading journal",
    ),
    ("platforms-and-brokers", "broker-role"): (
        1798450232,
        "A broker's operations and client support desk",
    ),
    ("platforms-and-brokers", "regulation"): (
        1798450234,
        "Compliance documents with a magnifying glass and a pen",
    ),
    ("platforms-and-brokers", "funding"): (
        1798450238,
        "A phone banking app next to a laptop and a bank card",
    ),
    ("platforms-and-brokers", "mt5-tour"): (
        1798450244,
        "A trader's desk with two monitors showing a trading platform",
    ),
    ("platforms-and-brokers", "tradingview"): (
        1798450248,
        "A laptop showing candlestick charts with support and resistance lines",
    ),
    ("platforms-and-brokers", "scam-patterns"): (
        1798450251,
        "A phone showing an unknown chat message beside a laptop",
    ),
    ("risk-management", "maths-of-losses"): (
        1798450254,
        "A trader reviewing a written risk plan with a calculator",
    ),
    ("technical-analysis", "support-resistance"): (
        1798450258,
        "A monitor showing a candlestick chart with horizontal levels",
    ),
    ("candlesticks-price-action", "candle-story"): (
        1798450261,
        "Close-up of green and red candlesticks on a screen",
    ),
    ("fundamental-analysis", "central-banks"): (
        1798450264,
        "An empty press conference room with a podium",
    ),
    ("trading-strategies", "trading-styles"): (
        1798450269,
        "A trader at a home office desk at dawn with charts and a plan",
    ),
    ("institutional-concepts", "liquidity-pools"): (
        1798450328,
        "A chart with marked zones above a cluster of equal highs",
    ),
    ("trading-psychology", "fear-greed"): (
        1798450275,
        "A trader breathing calmly in front of trading screens",
    ),
    ("trading-psychology", "probabilistic-thinking"): (
        1798450279,
        "A notebook with probability notes next to two dice",
    ),
    ("systems-backtesting", "writing-rules"): (
        1798450325,
        "A whiteboard flowchart of trading rules next to a laptop",
    ),
    ("gold-trading-masterclass", "what-moves-gold"): (
        1798450285,
        "Gold bullion bars stacked in a vault",
    ),
    ("algorithmic-trading", "how-bots-work"): (
        1798450288,
        "A developer workspace with code and trading charts",
    ),
    ("prop-and-professional", "prop-rules"): (
        1798450292,
        "A professional trading office with multi-monitor desks",
    ),
}


def photo_url(slug: str, key: str) -> str | None:
    hit = PHOTOS.get((slug, key))
    return _url(hit[0], slug, key) if hit else None


def attach_photos(
    course: dict[str, Any], *, version: int | None = None
) -> dict[str, Any]:
    """Fill each lesson's 'hero' photo block with its hosted image; add one at
    the top of a lesson that has a photo but no slot yet."""
    c = deepcopy(course)
    if version is not None:
        c["version"] = version
    slug = c["slug"]
    for m in c["modules"]:
        for lesson in m["lessons"]:
            hit = PHOTOS.get((slug, lesson["key"]))
            if not hit:
                continue
            src = _url(hit[0], slug, lesson["key"])
            blocks = lesson["blocks"]
            slot = next(
                (b for b in blocks if b["type"] == "photo" and b.get("slot") == "hero"),
                None,
            )
            if slot is None:
                slot = {"type": "photo", "slot": "hero", "brief": hit[1]}
                blocks.insert(0, slot)
            slot.update({"src": src, "alt": hit[1], "caption": "", "credit": CREDIT})
    return c
