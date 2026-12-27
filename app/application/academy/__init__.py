"""QuantForg Academy: built-in courses (content as code).

Each course is versioned; bump ``version`` after editing so the seed updates
production. See ``app/application/services/academy_seed.py``.
"""

from __future__ import annotations

from typing import Any

from app.application.academy.candlesticks import COURSE as CANDLESTICKS
from app.application.academy.forex_fundamentals import COURSE as FOREX_FUNDAMENTALS
from app.application.academy.fundamental_analysis import COURSE as FUNDAMENTAL_ANALYSIS
from app.application.academy.platforms_brokers import COURSE as PLATFORMS_BROKERS
from app.application.academy.risk_management import COURSE as RISK_MANAGEMENT
from app.application.academy.technical_analysis import COURSE as TECHNICAL_ANALYSIS

COURSES: list[dict[str, Any]] = [
    FOREX_FUNDAMENTALS,
    PLATFORMS_BROKERS,
    RISK_MANAGEMENT,
    TECHNICAL_ANALYSIS,
    CANDLESTICKS,
    FUNDAMENTAL_ANALYSIS,
]
