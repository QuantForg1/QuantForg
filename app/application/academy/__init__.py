"""QuantForg Academy: built-in courses (content as code).

Each course is versioned; bump ``version`` after editing so the seed updates
production. See ``app/application/services/academy_seed.py``.
"""

from __future__ import annotations

from typing import Any

from app.application.academy.algorithmic_trading import COURSE as ALGO
from app.application.academy.candlesticks import COURSE as CANDLESTICKS
from app.application.academy.deep_advanced import (
    PSYCHOLOGY as DEEP_PSYCHOLOGY,
    SMC as DEEP_SMC,
    STRATEGIES as DEEP_STRATEGIES,
)
from app.application.academy.deep_candles_fundamentals import (
    CANDLES as DEEP_CANDLES,
    FUNDAMENTALS as DEEP_FUNDAMENTALS,
)
from app.application.academy.deep_professional import (
    ALGO as DEEP_ALGO,
    GOLD as DEEP_GOLD,
    PROP as DEEP_PROP,
    SYSTEMS as DEEP_SYSTEMS,
)
from app.application.academy.deep_risk import EXTRA as DEEP_RISK
from app.application.academy.deep_technical import EXTRA as DEEP_TECHNICAL
from app.application.academy.depth import deepen
from app.application.academy.forex_fundamentals import COURSE as FOREX_FUNDAMENTALS
from app.application.academy.fundamental_analysis import COURSE as FUNDAMENTAL_ANALYSIS
from app.application.academy.gold_masterclass import COURSE as GOLD
from app.application.academy.institutional_concepts import COURSE as INSTITUTIONAL
from app.application.academy.photos import attach_photos
from app.application.academy.platforms_brokers import COURSE as PLATFORMS_BROKERS
from app.application.academy.prop_professional import COURSE as PROP
from app.application.academy.risk_management import COURSE as RISK_MANAGEMENT
from app.application.academy.systems_backtesting import COURSE as SYSTEMS
from app.application.academy.technical_analysis import COURSE as TECHNICAL_ANALYSIS
from app.application.academy.trading_psychology import COURSE as PSYCHOLOGY
from app.application.academy.trading_strategies import COURSE as TRADING_STRATEGIES

# Courses 3-13 v2: deeper explanations, worked examples and exercises.
_BASE_COURSES: list[dict[str, Any]] = [
    {**FOREX_FUNDAMENTALS, "version": 2},
    {**PLATFORMS_BROKERS, "version": 2},
    deepen(RISK_MANAGEMENT, DEEP_RISK, version=2),
    deepen(TECHNICAL_ANALYSIS, DEEP_TECHNICAL, version=2),
    deepen(CANDLESTICKS, DEEP_CANDLES, version=2),
    deepen(FUNDAMENTAL_ANALYSIS, DEEP_FUNDAMENTALS, version=2),
    deepen(TRADING_STRATEGIES, DEEP_STRATEGIES, version=2),
    deepen(INSTITUTIONAL, DEEP_SMC, version=2),
    deepen(PSYCHOLOGY, DEEP_PSYCHOLOGY, version=2),
    deepen(SYSTEMS, DEEP_SYSTEMS, version=2),
    deepen(GOLD, DEEP_GOLD, version=2),
    deepen(ALGO, DEEP_ALGO, version=2),
    deepen(PROP, DEEP_PROP, version=2),
]

# Every course carries its hosted lesson photos (v2 for all).
COURSES: list[dict[str, Any]] = [attach_photos(c) for c in _BASE_COURSES]
