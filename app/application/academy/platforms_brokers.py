"""Course 2: Trading Platforms & Brokers (Beginner path)."""

from __future__ import annotations

from app.application.academy.platforms_brokers_a import M1, M2, M3, M4
from app.application.academy.platforms_brokers_b import EXAM, M5, M6, M7, M8

COURSE = {
    "slug": "platforms-and-brokers",
    "version": 1,
    "title": "Trading Platforms & Brokers",
    "subtitle": "Choose a safe broker, understand every cost and master MetaTrader 5",
    "summary": (
        "Before you risk real money you need a broker you can trust and a platform "
        "you can use without mistakes. Learn how brokers execute orders, how to "
        "verify regulation, what every cost really is, how to place and manage "
        "every MT5 order type, how margin call and stop out work, and how to avoid "
        "the scams that target new traders."
    ),
    "level": "beginner",
    "path": "beginner",
    "position": 20,
    "hours": 4.0,
    "theme": "blue",
    "audience": (
        "New traders choosing their first broker, and anyone who uses MT5 but "
        "is not sure how orders, costs and margin really work."
    ),
    "prerequisites": [
        "Forex Fundamentals, or knowing pips, lots and leverage.",
        "A free MT5 demo account to practise along.",
    ],
    "outcomes": [
        "Explain market maker, STP and ECN execution",
        "Verify a broker's licence and spot clone firms",
        "Calculate spread, commission and swap for any trade",
        "Navigate MT5 and read a symbol's specification",
        "Place, modify and close market and pending orders correctly",
        "Calculate margin level and know when stop out will hit",
        "Use TradingView, alerts and an economic calendar in a routine",
        "Recognise and avoid common forex scams",
    ],
    "modules": [M1, M2, M3, M4, M5, M6, M7, M8],
    "exam": EXAM,
}
