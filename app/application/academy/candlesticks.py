# ruff: noqa: E501, RUF001
"""Course 5: Candlesticks & Price Action (Intermediate path)."""

from __future__ import annotations

from app.application.academy.blocks import (
    callout,
    chart,
    diagram,
    example,
    exercise,
    lesson,
    mistakes,
    p,
    photo,
    q,
    steps,
    table,
    takeaways,
)

M1 = {
    "key": "reading-candles",
    "title": "Reading candles",
    "summary": "What each candle says about buyers and sellers.",
    "lessons": [
        lesson(
            "candle-story",
            "The story inside a candle",
            11,
            [
                "Read body, wicks and close location.",
                "Measure candle strength with simple ratios.",
            ],
            [
                photo(
                    "hero",
                    "Close-up photo of a screen showing large candlestick bars with long wicks, shallow depth of field, dark background. Landscape, licensed.",
                ),
                *p(
                    "Each candle records a fight between buyers and sellers over one period. The **body** shows where price opened and closed; the **wicks** show prices that were reached but rejected. Where the candle closes within its range tells you who won.",
                ),
                diagram(
                    "candle-anatomy",
                    "Anatomy of bullish and bearish candles.",
                    "A green candle with open at the bottom and close at the top, and a red candle with open at the top and close at the bottom, each with wicks to the high and low.",
                ),
                table(
                    ["What you see", "What it suggests"],
                    [
                        ["Big body, small wicks", "One side in control (momentum)"],
                        [
                            "Long lower wick, close near the high",
                            "Sellers pushed down, buyers rejected it",
                        ],
                        [
                            "Long upper wick, close near the low",
                            "Buyers pushed up, sellers rejected it",
                        ],
                        ["Small body, wicks both sides", "Indecision"],
                    ],
                ),
                example(
                    "Measuring close location",
                    ["Gold 1-hour candle: high 2,360, low 2,340, close 2,357."],
                    [
                        "Range = 2,360 − 2,340 = $20.",
                        "Close position = (2,357 − 2,340) ÷ 20 = 17 ÷ 20 = 85% of the range.",
                    ],
                    "Closing in the top 15% of the range: buyers finished in control.",
                ),
                exercise(
                    "Candle: high 1.0880, low 1.0840, open 1.0875, close 1.0845. Who won and where did it close in its range?",
                    "Bearish (close below open). Close position = (1.0845 − 1.0840) ÷ 0.0040 = 12.5%: sellers in control.",
                ),
                mistakes(
                    (
                        "Reading a candle before it has closed.",
                        "Wait for the close; a hammer can become a red bar.",
                    ),
                ),
                takeaways(
                    "Body = net result; wicks = rejection.",
                    "Close location in the range shows who won.",
                    "Only closed candles count.",
                ),
            ],
            [
                q(
                    "A long lower wick shows…",
                    [
                        "Rejection of lower prices",
                        "Rejection of higher prices",
                        "No trading",
                        "A gap",
                    ],
                    0,
                    "Price went down and was pushed back up.",
                ),
                q(
                    "High 100, low 80, close 95. Close location?",
                    ["25%", "75%", "95%", "15%"],
                    1,
                    "(95 − 80) ÷ 20 = 75%.",
                ),
                q(
                    "A small body with long wicks on both sides suggests…",
                    ["Strong trend", "Indecision", "A gap", "News"],
                    1,
                    "Neither side won.",
                ),
                q(
                    "When can you trust a candle pattern?",
                    [
                        "Mid-candle",
                        "After the candle closes",
                        "Before it opens",
                        "Any time",
                    ],
                    1,
                    "Unclosed candles can change completely.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "patterns",
    "title": "Candlestick patterns",
    "summary": "Single, two and three-candle patterns and how to trade them.",
    "lessons": [
        lesson(
            "single-candle",
            "Single-candle patterns",
            12,
            [
                "Identify hammer, shooting star, doji and marubozu.",
                "Know where each is meaningful.",
            ],
            [
                diagram(
                    "candle-patterns",
                    "Common candlestick patterns.",
                    "Hammer with a long lower wick, shooting star with a long upper wick, doji with almost no body, bullish engulfing pair and an inside bar pair.",
                ),
                table(
                    ["Pattern", "Shape", "Where it matters"],
                    [
                        [
                            "Hammer / bullish pin bar",
                            "Small body near the top, lower wick at least 2× the body",
                            "At support or after a decline",
                        ],
                        [
                            "Shooting star / bearish pin bar",
                            "Small body near the bottom, upper wick at least 2× the body",
                            "At resistance or after a rally",
                        ],
                        [
                            "Doji",
                            "Open ≈ close",
                            "Indecision; meaningful after a strong move",
                        ],
                        [
                            "Marubozu",
                            "Large body, little or no wick",
                            "Strong momentum in its direction",
                        ],
                    ],
                ),
                example(
                    "Is it a valid hammer?",
                    ["Open 1.0850, close 1.0856, high 1.0858, low 1.0820."],
                    [
                        "Body = 6 pips. Lower wick = 1.0850 − 1.0820 = 30 pips (5× the body).",
                        "Upper wick = 1.0858 − 1.0856 = 2 pips.",
                    ],
                    "Yes: long lower wick, small body near the top. Valid if it appears at support.",
                ),
                callout(
                    "key",
                    "Location beats shape",
                    "A perfect hammer in the middle of nowhere means little. The same hammer at a daily support zone in an uptrend is a strong signal.",
                ),
                exercise(
                    "Open 2,380, close 2,378, high 2,392, low 2,376. Which pattern, and where would it be useful?",
                    "Body $2, upper wick $12 (6× body), close near the low: a shooting star. Useful at resistance or after a rally.",
                ),
                mistakes(
                    (
                        "Trading every pin bar.",
                        "Trade them only at planned levels with trend context.",
                    ),
                ),
                takeaways(
                    "Pin bars: wick at least 2× the body, pointing away from the direction you trade.",
                    "Doji = indecision; marubozu = momentum.",
                    "Location and context decide whether a pattern matters.",
                ),
            ],
            [
                q(
                    "A hammer has…",
                    [
                        "A long upper wick",
                        "A long lower wick and small body near the top",
                        "No wicks",
                        "Two candles",
                    ],
                    1,
                    "Rejection of lower prices.",
                ),
                q(
                    "A doji means…",
                    [
                        "Open ≈ close: indecision",
                        "Strong uptrend",
                        "A gap",
                        "High volume",
                    ],
                    0,
                    "Neither side won.",
                ),
                q(
                    "A marubozu shows…",
                    [
                        "Indecision",
                        "Strong momentum",
                        "A reversal for sure",
                        "Low volatility",
                    ],
                    1,
                    "Big body, little wick.",
                ),
                q(
                    "What matters most for a pattern?",
                    [
                        "Colour",
                        "Location and context",
                        "Time of day only",
                        "Size of the chart",
                    ],
                    1,
                    "Where it forms decides its value.",
                ),
            ],
        ),
        lesson(
            "multi-candle",
            "Engulfing, inside bars and star patterns",
            13,
            [
                "Identify engulfing, inside bar, morning star and evening star.",
                "Set entries and stops for each.",
            ],
            [
                table(
                    ["Pattern", "Description", "Typical entry and stop"],
                    [
                        [
                            "Bullish engulfing",
                            "Green body fully covers the previous red body",
                            "Buy above the high; stop below the pattern low",
                        ],
                        [
                            "Bearish engulfing",
                            "Red body fully covers the previous green body",
                            "Sell below the low; stop above the pattern high",
                        ],
                        [
                            "Inside bar",
                            "Second candle's range inside the first (mother bar)",
                            "Trade the break of the mother bar in the trend direction",
                        ],
                        [
                            "Morning star",
                            "Red candle, small candle, strong green candle closing into the first body",
                            "Buy after the third candle; stop below the middle low",
                        ],
                        [
                            "Evening star",
                            "Green candle, small candle, strong red candle",
                            "Sell after the third candle; stop above the middle high",
                        ],
                    ],
                ),
                example(
                    "Trading an inside bar breakout",
                    [
                        "Uptrend on EUR/USD 4-hour. Mother bar high 1.0900, low 1.0860. Inside bar follows.",
                    ],
                    [
                        "Buy stop at 1.0903 (above the mother high plus 3 pips).",
                        "Stop loss at 1.0857 (below the mother low) → 46 pips.",
                        "Target 2R → 1.0903 + 0.0092 = 1.0995.",
                    ],
                    "The pending order only fills if price breaks out with the trend.",
                ),
                exercise(
                    "A bearish engulfing at resistance: high 1.2780, low 1.2720. Where are the entry and stop for a sell?",
                    "Sell below the low, e.g. 1.2717; stop above the high, e.g. 1.2783 → 66 pips.",
                ),
                mistakes(
                    (
                        "Ignoring trend direction on inside bars.",
                        "Trade breaks with the higher-timeframe trend.",
                    ),
                ),
                takeaways(
                    "Engulfing = control changes hands.",
                    "Inside bars = compression before expansion.",
                    "Star patterns = three-candle reversals; stop beyond the middle candle.",
                ),
            ],
            [
                q(
                    "A bullish engulfing's green body…",
                    [
                        "Is inside the previous candle",
                        "Fully covers the previous red body",
                        "Has no wicks",
                        "Is smaller",
                    ],
                    1,
                    "It engulfs the prior body.",
                ),
                q(
                    "An inside bar's range is…",
                    [
                        "Larger than the mother bar",
                        "Inside the mother bar",
                        "Always red",
                        "A gap",
                    ],
                    1,
                    "By definition.",
                ),
                q(
                    "A morning star is a…",
                    [
                        "Bearish reversal",
                        "Bullish three-candle reversal",
                        "Continuation only",
                        "Single candle",
                    ],
                    1,
                    "Red, small, strong green.",
                ),
                q(
                    "Mother bar 1.0900–1.0860, stop below the low with 3-pip buffer:",
                    ["1.0857", "1.0903", "1.0860", "1.0830"],
                    0,
                    "1.0860 − 0.0003.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "chart-patterns",
    "title": "Chart patterns",
    "summary": "Double tops and bottoms, head and shoulders, triangles and flags.",
    "lessons": [
        lesson(
            "reversal-continuation",
            "Reversal and continuation patterns",
            14,
            [
                "Identify the main chart patterns.",
                "Use the neckline break for confirmation.",
                "Calculate measured-move targets.",
            ],
            [
                diagram(
                    "chart-patterns",
                    "Double top, head and shoulders, and bull flag.",
                    "Three panels: a double top with a neckline, a head and shoulders with a neckline, and a flag after a strong rally.",
                ),
                table(
                    ["Pattern", "Type", "Confirmation", "Measured move"],
                    [
                        [
                            "Double top / bottom",
                            "Reversal",
                            "Close through the neckline",
                            "Height from peaks to neckline, projected from the break",
                        ],
                        [
                            "Head and shoulders",
                            "Reversal",
                            "Close through the neckline",
                            "Head-to-neckline height, projected from the break",
                        ],
                        [
                            "Triangle",
                            "Usually continuation",
                            "Close outside the triangle",
                            "Height of the widest part",
                        ],
                        [
                            "Flag / pennant",
                            "Continuation",
                            "Break of the flag channel",
                            "Often the length of the pole",
                        ],
                    ],
                ),
                example(
                    "Head and shoulders target",
                    [
                        "Head 1.1000. Neckline 1.0900. Price closes below the neckline at 1.0895."
                    ],
                    [
                        "Height = 1.1000 − 1.0900 = 100 pips.",
                        "Target = 1.0900 − 0.0100 = 1.0800.",
                        "Stop: above the right shoulder, e.g. 1.0955.",
                    ],
                    "Target 1.0800; a sell from 1.0895 risks 60 pips for 95 pips (about 1.6R). Check R:R before trading.",
                ),
                callout(
                    "warning",
                    "No break, no pattern",
                    "Until price closes through the neckline, a 'double top' is just two highs. Many patterns fail; the stop handles that.",
                ),
                exercise(
                    "Double bottom on gold: lows at 2,300 and 2,302, neckline 2,340. Price closes at 2,344. What is the measured target?",
                    "Height ≈ 2,340 − 2,300 = $40. Target ≈ 2,340 + 40 = 2,380.",
                ),
                mistakes(
                    (
                        "Entering before the neckline breaks.",
                        "Wait for the close through the neckline or a retest.",
                    ),
                ),
                takeaways(
                    "Reversals: double tops/bottoms, head and shoulders. Continuations: flags, triangles.",
                    "Confirmation is a close through the neckline or boundary.",
                    "Measured moves give targets; always check R:R.",
                ),
            ],
            [
                q(
                    "A head and shoulders is confirmed when…",
                    [
                        "The head forms",
                        "Price closes through the neckline",
                        "RSI is 70",
                        "Volume is low",
                    ],
                    1,
                    "The neckline break confirms it.",
                ),
                q(
                    "Head 1.2000, neckline 1.1950. Measured target after the break?",
                    ["1.1900", "1.1950", "1.2050", "1.1850"],
                    0,
                    "50 pips below the neckline.",
                ),
                q(
                    "A flag is usually a…",
                    ["Reversal", "Continuation", "Gap", "News event"],
                    1,
                    "Pause in a strong move.",
                ),
                q(
                    "Before the neckline breaks, a double top is…",
                    ["Confirmed", "Just two highs", "A guaranteed sell", "A flag"],
                    1,
                    "Unconfirmed.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "price-action",
    "title": "Price action trading",
    "summary": "Combine location, trend and signal into a complete plan.",
    "lessons": [
        lesson(
            "price-action-plan",
            "A complete price action setup",
            13,
            [
                "Use the location-trend-signal framework.",
                "Write a full plan from one setup.",
            ],
            [
                *p(
                    "Price action trading means making decisions from price itself: levels, structure and candles, with few or no indicators. A reliable framework is **Location → Trend → Signal**.",
                ),
                steps(
                    "Location: is price at a level that matters (higher-timeframe zone, round number, retest)?",
                    "Trend: does the higher-timeframe structure support the direction?",
                    "Signal: is there a closed candle pattern or structure break that confirms buyers or sellers?",
                    "Plan: entry, stop beyond the signal and level, target at the next level, size from the stop.",
                    title="Location, trend, signal",
                ),
                chart(
                    "candles-basic",
                    "Illustrative chart: a rejection candle at the end of a pullback.",
                    "A series of candles with one long wick candle rejecting lower prices.",
                ),
                example(
                    "Full plan",
                    [
                        "Location: GBP/USD at daily support 1.2600–1.2615.",
                        "Trend: daily uptrend (HH, HL).",
                        "Signal: 4-hour hammer closes at 1.2625, low 1.2598.",
                        "Account $5,000, risk 1% = $50.",
                    ],
                    [
                        "Entry: buy stop 1.2630 (above the hammer).",
                        "Stop: 1.2590 (below the low with buffer) → 40 pips.",
                        "Size: 50 ÷ (40 × $10) = 0.125 → 0.12 lot.",
                        "Target: next resistance 1.2730 → 100 pips = 2.5R.",
                    ],
                    "A complete, sized plan before any click.",
                ),
                exercise(
                    "Location good, signal good, but the daily trend is down. What do you do?",
                    "One of three parts is missing. Skip, or trade only a smaller size with a quick target if your plan allows counter-trend trades.",
                ),
                mistakes(
                    (
                        "Seeing patterns everywhere.",
                        "Require all three: location, trend, signal.",
                    ),
                ),
                takeaways(
                    "Location → Trend → Signal.",
                    "Stop beyond the signal and level; target the next level.",
                    "Size from the stop every time.",
                ),
            ],
            [
                q(
                    "The three parts of the framework are…",
                    [
                        "Spread, swap, commission",
                        "Location, trend, signal",
                        "RSI, MACD, MA",
                        "Entry, exit, hope",
                    ],
                    1,
                    "As taught.",
                ),
                q(
                    "Risk $50, stop 40 pips EUR/USD. Size?",
                    ["0.125 → 0.12", "1.25", "0.50", "0.04"],
                    0,
                    "50 ÷ 400 = 0.125, round down.",
                ),
                q(
                    "Entry 1.2630, stop 1.2590, target 1.2730. R:R?",
                    ["2", "2.5", "3", "1"],
                    1,
                    "100 ÷ 40 = 2.5.",
                ),
                q(
                    "If one of the three parts is missing you should…",
                    [
                        "Trade bigger",
                        "Skip or reduce",
                        "Remove the stop",
                        "Add indicators",
                    ],
                    1,
                    "Incomplete setups deserve less or no risk.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Candlesticks & Price Action",
    "duration_min": 25,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers candle reading, single and multi-candle patterns, chart patterns and the price action framework. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Remember",
            "Close location = (close − low) ÷ range. Measured move = pattern height projected from the break.",
        ),
    ],
    "quiz": [
        q(
            "Wicks show…",
            ["Net result", "Prices reached and rejected", "Volume", "Spread"],
            1,
            "Rejection.",
        ),
        q(
            "High 50, low 40, close 42. Close location?",
            ["20%", "80%", "42%", "2%"],
            0,
            "2 ÷ 10 = 20%.",
        ),
        q(
            "A shooting star appears best at…",
            ["Support", "Resistance after a rally", "Mid-range", "Weekend"],
            1,
            "It rejects higher prices.",
        ),
        q(
            "Pin bar wick should be at least…",
            ["Equal to body", "2× the body", "Half the body", "Zero"],
            1,
            "Common rule.",
        ),
        q(
            "Doji means…",
            ["Indecision", "Momentum", "Gap", "Reversal guaranteed"],
            0,
            "Open ≈ close.",
        ),
        q(
            "Bearish engulfing:",
            [
                "Red body covers previous green body",
                "Green covers red",
                "Inside bar",
                "Three candles",
            ],
            0,
            "Definition.",
        ),
        q(
            "Inside bar entry is usually…",
            [
                "Inside the bar",
                "On the break of the mother bar",
                "At midnight",
                "On news",
            ],
            1,
            "Break of the range.",
        ),
        q(
            "Evening star is…",
            ["Bullish", "Bearish three-candle reversal", "Continuation", "A doji only"],
            1,
            "Green, small, strong red.",
        ),
        q(
            "Double top confirmation:",
            ["Second peak", "Close below neckline", "RSI 70", "A doji"],
            1,
            "Neckline break.",
        ),
        q(
            "Head 1.3050, neckline 1.3000. Target?",
            ["1.2950", "1.3100", "1.3000", "1.2900"],
            0,
            "50 pips below.",
        ),
        q(
            "Flags are usually…",
            ["Reversals", "Continuations", "Gaps", "Indicators"],
            1,
            "Pauses in trends.",
        ),
        q(
            "Triangle measured move uses…",
            ["Widest part height", "Spread", "Time", "RSI"],
            0,
            "Height at the widest part.",
        ),
        q(
            "Framework order:",
            [
                "Signal, trend, location",
                "Location, trend, signal",
                "Trend only",
                "Signal only",
            ],
            1,
            "Location first.",
        ),
        q(
            "Entry 1.1000, stop 1.0970, target 1.1075. R:R?",
            ["2", "2.5", "3", "1.5"],
            1,
            "75 ÷ 30 = 2.5.",
        ),
        q(
            "Risk $30, stop 20 pips on EUR/USD. Size?",
            ["0.15", "0.015", "1.5", "0.30"],
            0,
            "30 ÷ 200 = 0.15.",
        ),
        q(
            "Best reason to skip a perfect-looking pin bar:",
            [
                "It is green",
                "It is in the middle of nowhere against the trend",
                "It closed",
                "It is on 4-hour",
            ],
            1,
            "No location, no trend.",
        ),
    ],
}

COURSE = {
    "slug": "candlesticks-price-action",
    "version": 1,
    "title": "Candlesticks & Price Action",
    "subtitle": "Read the story each candle tells, and trade patterns in context",
    "summary": (
        "Learn what each candle says about buyers and sellers, the single and "
        "multi-candle patterns that matter, the classic chart patterns with "
        "measured-move targets, and a complete location-trend-signal "
        "framework for planning price action trades."
    ),
    "level": "intermediate",
    "path": "intermediate",
    "position": 50,
    "hours": 2.5,
    "theme": "amber",
    "audience": "Traders who want to read price directly with few indicators.",
    "prerequisites": [
        "Forex Fundamentals",
        "Technical Analysis Masterclass (recommended)",
    ],
    "outcomes": [
        "Read body, wicks and close location",
        "Identify pin bars, doji, engulfing, inside bars and star patterns",
        "Trade double tops/bottoms, head and shoulders, triangles and flags",
        "Calculate measured-move targets",
        "Build complete location-trend-signal trade plans",
    ],
    "modules": [M1, M2, M3, M4],
    "exam": EXAM,
}
