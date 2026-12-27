# ruff: noqa: E501, RUF001
"""Course 7: Forex Trading Strategies (Advanced path)."""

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
    "key": "styles",
    "title": "Trading styles and market regimes",
    "summary": "Pick a style that fits your time, and a strategy that fits the market.",
    "lessons": [
        lesson(
            "trading-styles",
            "Scalping, day, swing and position trading",
            12,
            [
                "Compare trading styles by time, holding period and costs.",
                "Choose a style that fits your life.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a focused trader at a home office desk at dawn with charts on screens and a written plan; realistic, calm. Landscape, licensed.",
                ),
                table(
                    [
                        "Style",
                        "Holding time",
                        "Chart timeframes",
                        "Screen time",
                        "Cost sensitivity",
                    ],
                    [
                        [
                            "Scalping",
                            "Seconds to minutes",
                            "1–5 minute",
                            "Very high",
                            "Very high: spreads eat small targets",
                        ],
                        [
                            "Day trading",
                            "Minutes to hours, flat by day end",
                            "5–60 minute",
                            "High",
                            "High",
                        ],
                        [
                            "Swing trading",
                            "Days to weeks",
                            "1-hour to daily",
                            "Moderate",
                            "Moderate; swaps matter",
                        ],
                        [
                            "Position trading",
                            "Weeks to months",
                            "Daily to weekly",
                            "Low",
                            "Low per trade; swaps matter a lot",
                        ],
                    ],
                ),
                example(
                    "Why costs matter more for scalpers",
                    [
                        "Spread + commission = 0.9 pip per round trip.",
                        "Scalper target 5 pips; swing target 150 pips.",
                    ],
                    [
                        "Scalper: 0.9 ÷ 5 = 18% of the target goes to costs.",
                        "Swing: 0.9 ÷ 150 = 0.6%.",
                    ],
                    "The same cost is a huge hurdle for scalping and almost nothing for swing trading.",
                ),
                exercise(
                    "You work 9 to 5 and can check charts in the evening. Which style suits you?",
                    "Swing or position trading on 4-hour and daily charts, with pending orders and alerts.",
                ),
                mistakes(
                    (
                        "Scalping with a full-time job and a phone.",
                        "Pick a style your schedule supports.",
                    ),
                ),
                takeaways(
                    "Shorter styles need more screen time and are far more cost-sensitive.",
                    "Swing trading suits most people with jobs.",
                ),
            ],
            [
                q(
                    "Which style is most sensitive to spreads?",
                    ["Position", "Swing", "Scalping", "All equal"],
                    2,
                    "Small targets make costs large.",
                ),
                q(
                    "Day traders usually…",
                    [
                        "Hold for months",
                        "Close by the end of the day",
                        "Never use stops",
                        "Trade weekly charts",
                    ],
                    1,
                    "Flat by day end.",
                ),
                q(
                    "Costs 1 pip, target 10 pips. Cost share?",
                    ["1%", "10%", "50%", "0.1%"],
                    1,
                    "1 ÷ 10 = 10%.",
                ),
                q(
                    "Swaps matter most for…",
                    [
                        "Scalpers",
                        "Swing and position traders",
                        "Nobody",
                        "Day traders only",
                    ],
                    1,
                    "Overnight holds.",
                ),
            ],
        ),
        lesson(
            "market-regimes",
            "Matching strategy to market regime",
            11,
            [
                "Classify the market as trending or ranging, calm or volatile.",
                "Choose the strategy family that fits.",
            ],
            [
                *p(
                    "No strategy works in every market. Trend strategies lose money in ranges; range strategies get run over in trends. Before choosing a setup, classify the **regime**.",
                ),
                diagram(
                    "regime-map",
                    "Four market regimes and suitable approaches.",
                    "Grid of trending calm, trending volatile, ranging calm and ranging volatile with suggested approaches.",
                ),
                table(
                    ["Question", "Simple check"],
                    [
                        [
                            "Trending or ranging?",
                            "Clear HH/HL or LH/LL on your direction timeframe; price on one side of a sloping 50 MA",
                        ],
                        [
                            "Calm or volatile?",
                            "Compare today's ATR with its 20-day average",
                        ],
                    ],
                ),
                example(
                    "Classifying EUR/USD",
                    [
                        "Daily: overlapping highs and lows between 1.0800 and 1.0900; 50 MA flat.",
                        "ATR 55 pips vs 20-day average 70.",
                    ],
                    ["Ranging (flat structure and MA).", "Calm (ATR below average)."],
                    "Ranging + calm: range strategies at the edges suit best.",
                ),
                exercise(
                    "Gold: clear higher highs, ATR double its average after big news. Regime and approach?",
                    "Trending + volatile: smaller size, wider stops, pullback or breakout entries with the trend.",
                ),
                mistakes(
                    (
                        "Using one strategy in every condition.",
                        "Classify first; sit out when nothing fits.",
                    ),
                ),
                takeaways(
                    "Classify trend/range and calm/volatile first.",
                    "Strategy must match the regime; standing aside is a valid choice.",
                ),
            ],
            [
                q(
                    "Trend strategies usually struggle in…",
                    ["Trends", "Ranges", "London session", "High liquidity"],
                    1,
                    "They get whipsawed.",
                ),
                q(
                    "A simple volatility check compares…",
                    [
                        "Spread to swap",
                        "Today's ATR to its average",
                        "RSI to MACD",
                        "Lots to leverage",
                    ],
                    1,
                    "ATR versus average.",
                ),
                q(
                    "Ranging + volatile often means…",
                    ["Trade bigger", "Stand aside", "Scalp news", "Add leverage"],
                    1,
                    "Hard to trade.",
                ),
                q(
                    "Flat 50 MA and overlapping swings suggest…",
                    ["Strong trend", "Range", "Gap", "Breakout certain"],
                    1,
                    "Sideways.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "core-strategies",
    "title": "Core strategies",
    "summary": "Trend pullbacks, breakouts and range trading, with full rules.",
    "lessons": [
        lesson(
            "trend-pullback",
            "Trend-following pullback strategy",
            14,
            [
                "Apply a complete rule set for trend pullbacks.",
                "Manage the trade to target.",
            ],
            [
                chart(
                    "uptrend",
                    "Illustrative chart: buying pullbacks to higher lows in an uptrend.",
                    "Rising candles with pullbacks forming higher lows.",
                ),
                table(
                    ["Rule", "Example (buy side)"],
                    [
                        ["Direction", "Daily HH/HL and price above a rising 50 EMA"],
                        [
                            "Zone",
                            "4-hour pullback into support, previous breakout level or 38.2–61.8% retracement",
                        ],
                        [
                            "Trigger",
                            "1-hour bullish engulfing, pin bar, or break of the pullback's last lower high",
                        ],
                        ["Stop", "Below the pullback low plus buffer"],
                        [
                            "Target",
                            "Previous high first (≥ 2R); trail the rest behind new higher lows",
                        ],
                        ["Skip if", "High-impact news within the hour, or R:R below 2"],
                    ],
                ),
                example(
                    "Full trade",
                    [
                        "EUR/USD daily uptrend. 4-hour pullback to 1.0860 (old resistance, 50% retracement).",
                        "1-hour engulfing closes at 1.0872, pullback low 1.0852. Previous high 1.0935.",
                        "Risk $60.",
                    ],
                    [
                        "Entry 1.0874; stop 1.0847 → 27 pips.",
                        "Size: 60 ÷ (27 × 10) = 0.222 → 0.22 lot.",
                        "Target 1.0935 → 61 pips ≈ 2.3R.",
                    ],
                    "A planned trade with fixed risk and a target at structure.",
                ),
                exercise(
                    "Same setup but the previous high is only 30 pips away and stop is 27 pips. Take it?",
                    "R:R ≈ 1.1, below the 2R rule: skip, or wait for a better entry.",
                ),
                mistakes(
                    (
                        "Buying before the pullback ends.",
                        "Wait for the trigger candle to close.",
                    )
                ),
                takeaways(
                    "Direction from the higher timeframe, zone from the middle, trigger from the lower.",
                    "Stops below the pullback low; targets at structure with at least 2R.",
                ),
            ],
            [
                q(
                    "A trend pullback buy needs the higher timeframe to be…",
                    ["Ranging", "In an uptrend", "In a downtrend", "Closed"],
                    1,
                    "Trade with the trend.",
                ),
                q(
                    "Stop for a pullback buy goes…",
                    [
                        "Above the entry",
                        "Below the pullback low plus buffer",
                        "At the target",
                        "Nowhere",
                    ],
                    1,
                    "Invalidation.",
                ),
                q(
                    "Risk $40, stop 20 pips EUR/USD. Size?",
                    ["0.20", "0.02", "2.0", "0.40"],
                    0,
                    "40 ÷ 200.",
                ),
                q(
                    "Minimum R:R in the rule set:",
                    ["1", "2", "5", "0.5"],
                    1,
                    "At least 2R.",
                ),
            ],
        ),
        lesson(
            "breakout-strategy",
            "Breakout and retest strategy",
            13,
            [
                "Trade breakouts with confirmation.",
                "Avoid false breakouts.",
            ],
            [
                *p(
                    "A breakout happens when price leaves a range or pattern. Many breakouts fail (false breakouts), so a common rule is to wait for a **close** outside the level and then a **retest** before entering.",
                ),
                steps(
                    "Mark a clear range or pattern with at least two touches on each side.",
                    "Wait for a candle to close outside the level on your entry timeframe.",
                    "Wait for price to come back to the broken level (retest).",
                    "Enter on a rejection candle at the retest; stop back inside the range.",
                    "Target the range height projected from the breakout, or the next level.",
                    title="Breakout and retest",
                ),
                example(
                    "Range breakout",
                    [
                        "GBP/USD range 1.2600–1.2680 (80 pips). 1-hour closes at 1.2695.",
                        "Retest to 1.2683 with a bullish pin bar.",
                    ],
                    [
                        "Entry 1.2688; stop 1.2660 (inside the range) → 28 pips.",
                        "Target 1.2680 + 0.0080 = 1.2760 → 72 pips ≈ 2.6R.",
                    ],
                    "Waiting for the retest avoided chasing the first spike.",
                ),
                exercise(
                    "Price closes above resistance but never retests and runs 100 pips. What happened to your plan?",
                    "You missed it, and that is fine. Retest rules trade some missed moves for fewer false breakouts.",
                ),
                mistakes(
                    (
                        "Entering on the first wick through a level.",
                        "Wait for a close and a retest.",
                    )
                ),
                takeaways(
                    "Close outside, retest, rejection, enter.",
                    "Stop back inside the range; target the measured move.",
                ),
            ],
            [
                q(
                    "A false breakout is…",
                    [
                        "A breakout that continues",
                        "A break that quickly returns inside the range",
                        "A news event",
                        "A gap",
                    ],
                    1,
                    "It fails.",
                ),
                q(
                    "Retest entry means…",
                    [
                        "Buying the first spike",
                        "Waiting for price to return to the broken level",
                        "Never trading",
                        "Market order at news",
                    ],
                    1,
                    "Patience.",
                ),
                q(
                    "Range 1.1000–1.1050, break up. Measured target?",
                    ["1.1100", "1.1050", "1.1150", "1.1025"],
                    0,
                    "50 pips projected from 1.1050.",
                ),
                q(
                    "Missing a move without a retest is…",
                    [
                        "A disaster",
                        "An accepted cost of the rule",
                        "A broker error",
                        "Illegal",
                    ],
                    1,
                    "Rules filter trades.",
                ),
            ],
        ),
        lesson(
            "range-strategy",
            "Range trading strategy",
            11,
            [
                "Trade between support and resistance.",
                "Know when a range is ending.",
            ],
            [
                chart(
                    "range",
                    "Illustrative chart: a range with clear support and resistance.",
                    "Price oscillating between a horizontal floor and ceiling.",
                ),
                table(
                    ["Rule", "Detail"],
                    [
                        [
                            "Qualify the range",
                            "At least two touches on each side, flat MA, ATR calm",
                        ],
                        ["Entry", "Rejection candle at the edge (pin bar, engulfing)"],
                        ["Stop", "Just outside the range edge plus buffer"],
                        ["Target", "Middle of the range first, then the opposite edge"],
                        ["Exit rule", "A close outside the range ends the range idea"],
                    ],
                ),
                example(
                    "Selling the top",
                    ["Range 1.0800–1.0880. Shooting star at 1.0876."],
                    [
                        "Entry 1.0870; stop 1.0892 → 22 pips.",
                        "Midpoint 1.0840 → 30 pips; bottom 1.0805 → 65 pips.",
                    ],
                    "Take partial profit at the midpoint (1.4R) and hold the rest towards the bottom (≈ 3R).",
                ),
                exercise(
                    "The range has been tested six times at the top and each bounce is smaller. What might that mean?",
                    "Sellers are weakening; a breakout higher becomes more likely. Reduce range sells.",
                ),
                mistakes(
                    ("Trading the middle of the range.", "Trade only at the edges.")
                ),
                takeaways(
                    "Buy support, sell resistance, stop outside.",
                    "Repeated tests with weaker reactions warn of a break.",
                ),
            ],
            [
                q(
                    "Range trades are taken…",
                    ["In the middle", "At the edges", "On news", "At random"],
                    1,
                    "Best R:R at the edges.",
                ),
                q(
                    "A close outside the range means…",
                    [
                        "Add to the range trade",
                        "The range idea is invalid",
                        "Nothing",
                        "Double size",
                    ],
                    1,
                    "Exit rule.",
                ),
                q(
                    "Sell 1.0870, stop 1.0892, target 1.0805. R:R?",
                    ["About 3", "1", "2", "5"],
                    0,
                    "65 ÷ 22 ≈ 3.",
                ),
                q(
                    "Weaker and weaker bounces at resistance suggest…",
                    [
                        "Range will last",
                        "A breakout is more likely",
                        "Lower volatility",
                        "Nothing",
                    ],
                    1,
                    "Sellers weakening.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "session-news",
    "title": "Session and news strategies",
    "summary": "London breakout, session timing and when not to trade.",
    "lessons": [
        lesson(
            "london-breakout",
            "The Asian range and London breakout",
            12,
            [
                "Measure the Asian range.",
                "Apply a London breakout plan with filters.",
            ],
            [
                diagram(
                    "asian-range",
                    "The Asian session range and a breakout at the London open.",
                    "A box marks the quiet Asian range; after the London open price breaks above the box.",
                ),
                steps(
                    "Mark the high and low from about 00:00 to 07:00 UTC (Asian session).",
                    "Skip the day if the range is unusually wide (e.g. above 60% of the daily ATR).",
                    "Place a buy stop a few pips above the high and a sell stop a few pips below the low.",
                    "When one fills, cancel the other. Stop on the opposite side or at the range middle.",
                    "Target 1–2× the range height; close by the end of the London/New York overlap.",
                    title="London breakout plan",
                ),
                example(
                    "Sizing a London breakout",
                    [
                        "GBP/USD Asian range 1.2700–1.2730 (30 pips). Buy stop 1.2733, stop at midpoint 1.2715 → 18 pips.",
                        "Risk $45.",
                    ],
                    [
                        "Size = 45 ÷ (18 × 10) = 0.25 lot.",
                        "Target 1.2733 + 0.0036 (2 × 18) = 1.2769.",
                    ],
                    "2R target with a stop at the range middle.",
                ),
                callout(
                    "warning",
                    "Test before trusting",
                    "Session breakouts are popular, and markets change. Backtest the exact rules on your pair before trading them live.",
                ),
                exercise(
                    "Asian range is 90 pips and daily ATR is 110. Trade the breakout?",
                    "90 ÷ 110 ≈ 82% of ATR: the day's move may already be done. Skip by the filter.",
                ),
                mistakes(
                    (
                        "Leaving both orders active after one fills.",
                        "Cancel the opposite order (OCO).",
                    )
                ),
                takeaways(
                    "Mark the Asian range; filter wide ranges.",
                    "Two pending orders, cancel the other on fill, fixed risk.",
                ),
            ],
            [
                q(
                    "The Asian range is roughly…",
                    ["00:00–07:00 UTC", "13:00–17:00 UTC", "Friday only", "Weekend"],
                    0,
                    "Before London.",
                ),
                q(
                    "If one breakout order fills you…",
                    ["Keep both", "Cancel the other", "Double it", "Remove the stop"],
                    1,
                    "Avoid both sides filling.",
                ),
                q(
                    "Risk $30, stop 15 pips. Size?",
                    ["0.20", "0.02", "2.0", "0.15"],
                    0,
                    "30 ÷ 150.",
                ),
                q(
                    "A very wide Asian range should…",
                    [
                        "Be traded bigger",
                        "Be skipped by filter",
                        "Be ignored",
                        "Mean news",
                    ],
                    1,
                    "Move may be done.",
                ),
            ],
        ),
        lesson(
            "when-not-to-trade",
            "News, holidays and when not to trade",
            10,
            [
                "List conditions that lower trade quality.",
                "Build a 'no trade' list into your plan.",
            ],
            [
                table(
                    ["Condition", "Why it hurts", "Rule"],
                    [
                        [
                            "Minutes around high-impact news",
                            "Spikes, wide spreads, slippage",
                            "No new entries 15 minutes before/after",
                        ],
                        [
                            "Bank holidays in a currency's country",
                            "Thin liquidity, odd moves",
                            "Reduce size or skip that pair",
                        ],
                        [
                            "Friday afternoon / Sunday open",
                            "Weekend gaps, thin markets",
                            "No new swing trades late Friday",
                        ],
                        [
                            "Daily rollover (~5 pm New York)",
                            "Widest spreads",
                            "No entries in that hour",
                        ],
                        [
                            "After hitting your daily loss limit",
                            "Emotional trading",
                            "Stop for the day",
                        ],
                        ["Tired, sick or upset", "Poor decisions", "No trading"],
                    ],
                ),
                example(
                    "Reading the day",
                    [
                        "Monday: US holiday. Your setup triggers on EUR/USD at 15:00 UTC."
                    ],
                    [
                        "US banks closed: thin USD liquidity.",
                        "Plan says reduce size or skip on holidays.",
                    ],
                    "Trade at half size or skip.",
                ),
                exercise(
                    "You lost 2% (your daily limit) by 10:00 UTC and see a 'perfect' setup at 11:00. What do you do?",
                    "Nothing. The daily limit exists for exactly this moment.",
                ),
                mistakes(
                    ("Feeling you must trade every day.", "No trade is a position too.")
                ),
                takeaways(
                    "A written 'no trade' list protects your edge.",
                    "News, holidays, rollover, weekends and your own state all matter.",
                ),
            ],
            [
                q(
                    "Spreads are widest around…",
                    ["London midday", "The daily rollover", "Tuesday 10:00", "Never"],
                    1,
                    "Rollover.",
                ),
                q(
                    "After the daily loss limit you…",
                    [
                        "Trade bigger",
                        "Stop for the day",
                        "Switch pairs",
                        "Remove stops",
                    ],
                    1,
                    "Rule.",
                ),
                q(
                    "Holidays usually mean…",
                    [
                        "Higher liquidity",
                        "Thinner liquidity",
                        "No change",
                        "Free trades",
                    ],
                    1,
                    "Banks closed.",
                ),
                q(
                    "Not trading is…",
                    ["A failure", "A valid decision", "Illegal", "Lazy"],
                    1,
                    "Protects capital.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Trading Strategies",
    "duration_min": 25,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers styles, regimes, trend pullbacks, breakouts, ranges, the London breakout and when not to trade. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Formulas",
            "Size = risk ÷ (stop pips × pip value). R:R = target ÷ stop. Measured move = range height.",
        ),
    ],
    "quiz": [
        q(
            "Most spread-sensitive style:",
            ["Position", "Scalping", "Swing", "None"],
            1,
            "Small targets.",
        ),
        q(
            "Cost 0.8 pip, target 4 pips. Share?",
            ["8%", "20%", "40%", "2%"],
            1,
            "0.8 ÷ 4.",
        ),
        q(
            "Busy 9-to-5 trader best fits…",
            ["Scalping", "Swing trading", "News second", "Tick charts"],
            1,
            "Less screen time.",
        ),
        q(
            "Trend strategies suffer in…",
            ["Trends", "Ranges", "London", "Liquidity"],
            1,
            "Whipsaws.",
        ),
        q(
            "Volatility check:",
            ["ATR vs average", "Spread vs swap", "RSI", "Lots"],
            0,
            "ATR.",
        ),
        q(
            "Pullback buy stop placement:",
            ["Above entry", "Below pullback low + buffer", "At target", "None"],
            1,
            "Invalidation.",
        ),
        q(
            "Risk $90, stop 30 pips EUR/USD:",
            ["0.30", "0.03", "3.0", "0.90"],
            0,
            "90 ÷ 300.",
        ),
        q(
            "Breakout confirmation:",
            ["First wick", "Close outside + retest", "RSI 50", "Monday"],
            1,
            "Reduces false breaks.",
        ),
        q(
            "Range 1.2500–1.2560 breaks up. Target?",
            ["1.2620", "1.2560", "1.2590", "1.2680"],
            0,
            "60 pips projected.",
        ),
        q(
            "Range trades happen…",
            ["Mid-range", "At edges", "On news", "On gaps"],
            1,
            "Edges.",
        ),
        q(
            "Close outside the range during a range trade:",
            ["Hold", "Exit/invalid", "Add", "Ignore"],
            1,
            "Idea broken.",
        ),
        q(
            "Asian range timing:",
            ["00:00–07:00 UTC", "12:00–16:00 UTC", "20:00–23:00 UTC", "Weekends"],
            0,
            "Before London.",
        ),
        q(
            "London breakout: one order fills, you…",
            ["Cancel the other", "Keep both", "Add a third", "Remove stop"],
            0,
            "OCO.",
        ),
        q(
            "Asian range 80, ATR 100:",
            ["Trade bigger", "Skip (too wide)", "Double orders", "Ignore filter"],
            1,
            "80% of ATR.",
        ),
        q(
            "Late Friday new swing trade:",
            ["Ideal", "Avoid (gap risk)", "Required", "Risk-free"],
            1,
            "Weekend gaps.",
        ),
        q(
            "After daily loss limit, perfect setup:",
            ["Take it", "Skip", "Double it", "Ask a friend"],
            1,
            "Rules first.",
        ),
    ],
}

COURSE = {
    "slug": "trading-strategies",
    "version": 1,
    "title": "Forex Trading Strategies",
    "subtitle": "Complete rule sets for trends, breakouts, ranges and sessions",
    "summary": (
        "Choose a trading style that fits your life, classify the market "
        "regime, and trade complete rule sets: trend pullbacks, breakout and "
        "retest, range trading and the London breakout, with clear entries, "
        "stops, targets, sizing and a list of times when not to trade."
    ),
    "level": "advanced",
    "path": "advanced",
    "position": 70,
    "hours": 2.5,
    "theme": "rose",
    "audience": "Traders who can read charts and manage risk and now want complete, testable strategies.",
    "prerequisites": ["Technical Analysis Masterclass", "Professional Risk Management"],
    "outcomes": [
        "Choose a style that fits your time and costs",
        "Classify market regimes",
        "Trade trend pullbacks with full rules",
        "Trade breakouts and retests",
        "Trade ranges at the edges",
        "Run a London breakout plan with filters",
        "Keep a 'no trade' list",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
