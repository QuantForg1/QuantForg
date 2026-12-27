"""Course 1: Forex Fundamentals (Beginner path)."""

from __future__ import annotations

from app.application.academy.forex_fundamentals_a import M1, M2, M3, M4, M5
from app.application.academy.forex_fundamentals_b import EXAM, M6, M7, M8, M9, M10

COURSE = {
    "slug": "forex-fundamentals",
    "version": 1,
    "title": "Forex Fundamentals",
    "subtitle": "From zero to understanding how the currency market really works",
    "summary": (
        "Start here if you are new to trading. Learn what forex is, how prices are "
        "quoted, how pips, lots, leverage and margin turn price moves into money, "
        "when the market is active, who trades it, how to read your first chart, "
        "and how to start safely."
    ),
    "level": "beginner",
    "path": "beginner",
    "position": 10,
    "hours": 4.5,
    "theme": "teal",
    "audience": (
        "Complete beginners, and traders who started without learning the basics "
        "properly. No prior knowledge needed."
    ),
    "prerequisites": ["None. A calculator and curiosity are enough."],
    "outcomes": [
        "Explain how the forex market is organised and why exchange rates move",
        "Read any currency pair quote, including bid, ask and spread",
        "Count pips and calculate pip value for currency pairs and gold",
        "Choose lot sizes and calculate margin and margin level",
        "Plan your trading around the London and New York sessions",
        "Recognise uptrends, downtrends, ranges and read candlesticks",
        "Use the core order types correctly",
        "Start safely with a demo account and spot common scams",
    ],
    "modules": [M1, M2, M3, M4, M5, M6, M7, M8, M9, M10],
    "exam": EXAM,
}
