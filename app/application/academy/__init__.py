"""QuantForg Academy: built-in courses (content as code).

Each course is versioned; bump ``version`` after editing so the seed updates
production. See ``app/application/services/academy_seed.py``.
"""

from __future__ import annotations

from typing import Any

from app.application.academy.algorithmic_trading import COURSE as ALGO
from app.application.academy.candlesticks import COURSE as CANDLESTICKS
from app.application.academy.forex_fundamentals import COURSE as FOREX_FUNDAMENTALS
from app.application.academy.fundamental_analysis import COURSE as FUNDAMENTAL_ANALYSIS
from app.application.academy.gold_masterclass import COURSE as GOLD
from app.application.academy.institutional_concepts import COURSE as INSTITUTIONAL
from app.application.academy.platforms_brokers import COURSE as PLATFORMS_BROKERS
from app.application.academy.prop_professional import COURSE as PROP
from app.application.academy.risk_management import COURSE as RISK_MANAGEMENT
from app.application.academy.systems_backtesting import COURSE as SYSTEMS
from app.application.academy.technical_analysis import COURSE as TECHNICAL_ANALYSIS
from app.application.academy.trading_psychology import COURSE as PSYCHOLOGY
from app.application.academy.trading_strategies import COURSE as TRADING_STRATEGIES

COURSES: list[dict[str, Any]] = [
    FOREX_FUNDAMENTALS,
    PLATFORMS_BROKERS,
    RISK_MANAGEMENT,
    TECHNICAL_ANALYSIS,
    CANDLESTICKS,
    FUNDAMENTAL_ANALYSIS,
    TRADING_STRATEGIES,
    INSTITUTIONAL,
    PSYCHOLOGY,
    SYSTEMS,
    GOLD,
    ALGO,
    PROP,
]
