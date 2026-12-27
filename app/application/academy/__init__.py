"""QuantForg Academy: built-in courses (content as code).

Each course is versioned; bump ``version`` after editing so the seed updates
production. See ``app/application/services/academy_seed.py``.
"""

from __future__ import annotations

from typing import Any

from app.application.academy.forex_fundamentals import COURSE as FOREX_FUNDAMENTALS

COURSES: list[dict[str, Any]] = [FOREX_FUNDAMENTALS]
