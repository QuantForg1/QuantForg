# ruff: noqa: E501, RUF001
"""Course 10: Trading Systems, Backtesting & Journaling (Advanced path)."""

from __future__ import annotations

from app.application.academy.blocks import (
    callout,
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
    terms,
)

M1 = {
    "key": "rules",
    "title": "From idea to rules",
    "summary": "Turn a trading idea into rules a computer or another person could follow.",
    "lessons": [
        lesson(
            "writing-rules",
            "Writing testable trading rules",
            12,
            [
                "Write rules with no room for interpretation.",
                "Cover market, entry, stop, exit, size and filters.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a whiteboard or notebook with a flowchart of trading rules next to a laptop showing charts. Landscape, licensed.",
                ),
                *p(
                    "A **trading system** is a set of rules complete enough that two people following it would take the same trades. If a rule needs 'feel', it cannot be tested honestly.",
                ),
                table(
                    ["Component", "Vague", "Testable"],
                    [
                        [
                            "Market & time",
                            "Trade majors",
                            "EUR/USD and GBP/USD, 07:00–16:00 UTC",
                        ],
                        [
                            "Trend filter",
                            "Trade with the trend",
                            "Daily close above the 50 EMA and 50 EMA rising over 5 days",
                        ],
                        [
                            "Entry",
                            "Buy pullbacks",
                            "Buy stop 2 pips above a 1-hour bullish engulfing that touches the 20 EMA",
                        ],
                        ["Stop", "Below support", "2 pips below the engulfing low"],
                        [
                            "Exit",
                            "Take profit when it looks good",
                            "Fixed 2R target; or close at 20:00 UTC",
                        ],
                        ["Size", "Small", "1% risk per trade"],
                        [
                            "Filters",
                            "Avoid news",
                            "No entries 30 minutes either side of high-impact USD/EUR/GBP news",
                        ],
                    ],
                ),
                example(
                    "Testing clarity",
                    ["Rule: 'Enter when RSI shows strength.'"],
                    [
                        "Two traders interpret 'strength' differently.",
                        "Rewrite: 'RSI(14) on 1-hour closes above 55 after being below 45 within the last 10 candles.'",
                    ],
                    "Now any trader or program can apply it the same way.",
                ),
                exercise(
                    "Rewrite as a testable rule: 'Exit when momentum fades.'",
                    "For example: 'Exit at the close of the first 1-hour candle that closes below the 20 EMA after the trade reaches +1R.'",
                ),
                mistakes(
                    (
                        "Leaving 'discretion' in key rules.",
                        "If you use discretion, record it and test it separately.",
                    )
                ),
                takeaways(
                    "A system is complete, unambiguous rules.",
                    "Cover market, time, filter, entry, stop, exit, size and news.",
                ),
            ],
            [
                q(
                    "A testable rule is one that…",
                    [
                        "Feels right",
                        "Two people would apply identically",
                        "Uses many indicators",
                        "Changes daily",
                    ],
                    1,
                    "No ambiguity.",
                ),
                q(
                    "Which is testable?",
                    [
                        "Buy when strong",
                        "Buy when RSI(14) closes above 55",
                        "Buy dips",
                        "Buy when ready",
                    ],
                    1,
                    "Precise.",
                ),
                q(
                    "A complete system must include…",
                    [
                        "Only entries",
                        "Entry, stop, exit, size and filters",
                        "Only indicators",
                        "A broker",
                    ],
                    1,
                    "All components.",
                ),
                q(
                    "Discretion should be…",
                    [
                        "Hidden",
                        "Recorded and tested separately",
                        "Ignored",
                        "Maximised",
                    ],
                    1,
                    "Measure it.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "backtesting",
    "title": "Backtesting",
    "summary": "Test rules on history honestly and avoid fooling yourself.",
    "lessons": [
        lesson(
            "manual-auto-backtest",
            "Manual and automated backtesting",
            13,
            [
                "Run a manual bar-by-bar backtest.",
                "Use the MT5 Strategy Tester for automated rules.",
                "Include realistic costs.",
            ],
            [
                steps(
                    "Choose a period with different conditions (trends and ranges), ideally 2+ years.",
                    "Scroll the chart so the future is hidden (bar replay).",
                    "Step forward one candle at a time; apply the rules exactly.",
                    "Record every trade: date, entry, stop, exit, R result, notes.",
                    "Subtract realistic costs (spread, commission, swap, slippage).",
                    title="Manual backtest",
                ),
                *p(
                    "For fully coded rules, MT5's **Strategy Tester** runs an Expert Advisor over history. Use the most accurate tick mode your data allows and set realistic spreads, commissions and delays. Results that only work with zero spread are not results.",
                ),
                example(
                    "Costs change the picture",
                    [
                        "Backtest: 300 trades, average +0.15R before costs. Risk per trade $100.",
                        "Average cost per trade: $9 (≈ 0.09R).",
                    ],
                    [
                        "Net expectancy = 0.15 − 0.09 = +0.06R.",
                        "Over 300 trades: +18R = +$1,800 instead of +$4,500.",
                    ],
                    "Costs removed 60% of the edge. Always include them.",
                ),
                exercise(
                    "A backtest shows +0.05R per trade before costs, and costs are 0.08R per trade. What is the real expectancy?",
                    "0.05 − 0.08 = −0.03R: a losing system after costs.",
                ),
                mistakes(
                    (
                        "Peeking at future candles in manual tests.",
                        "Hide the future; use bar replay.",
                    )
                ),
                takeaways(
                    "Test bar by bar, record every trade, include costs.",
                    "Use realistic settings in the Strategy Tester.",
                ),
            ],
            [
                q(
                    "Manual backtesting must hide…",
                    ["Past candles", "Future candles", "Indicators", "Spread"],
                    1,
                    "No look-ahead.",
                ),
                q(
                    "Expectancy +0.12R, costs 0.04R. Net?",
                    ["+0.16R", "+0.08R", "−0.08R", "+0.12R"],
                    1,
                    "0.12 − 0.04.",
                ),
                q(
                    "A good test period includes…",
                    [
                        "Only trends",
                        "Different market conditions",
                        "One week",
                        "Only wins",
                    ],
                    1,
                    "Robustness.",
                ),
                q(
                    "MT5 automated testing uses…",
                    ["Strategy Tester", "Market Watch", "Navigator only", "Journal"],
                    0,
                    "Built-in tester.",
                ),
            ],
        ),
        lesson(
            "overfitting",
            "Overfitting and honest validation",
            13,
            [
                "Recognise curve fitting.",
                "Use out-of-sample and walk-forward tests.",
            ],
            [
                *p(
                    "**Overfitting** (curve fitting) happens when you tune rules until they fit past noise. The backtest looks excellent and live results collapse. The more parameters you tune, the easier it is to fool yourself.",
                ),
                diagram(
                    "walk-forward",
                    "Walk-forward testing: build on one block, test on the next unseen block.",
                    "Repeated pairs of in-sample and out-of-sample blocks moving forward in time.",
                ),
                table(
                    ["Warning sign", "Better practice"],
                    [
                        [
                            "Many parameters (e.g. 8 indicator settings)",
                            "Few rules, few parameters",
                        ],
                        [
                            "Only one exact setting works",
                            "Nearby settings also work (robust)",
                        ],
                        [
                            "Huge returns, tiny drawdown",
                            "Be suspicious; test out of sample",
                        ],
                        ["Tested on one pair and one year", "Several pairs/periods"],
                    ],
                ),
                example(
                    "Robustness check",
                    ["EMA period 47 gives +40R; periods 40 and 55 give −5R and −8R."],
                    [
                        "The result depends on one exact number.",
                        "That is likely noise, not an edge.",
                    ],
                    "Reject it. A robust edge works across a range of reasonable settings.",
                ),
                exercise(
                    "In-sample result +0.25R per trade; out-of-sample +0.02R. What do you conclude?",
                    "Most of the in-sample edge was fitting. The system needs simplifying or rejecting.",
                ),
                mistakes(
                    (
                        "Re-optimising after every losing month.",
                        "Change rules rarely, and only after out-of-sample evidence.",
                    )
                ),
                takeaways(
                    "Fewer parameters, robust settings, out-of-sample tests.",
                    "Perfect backtests are a warning sign.",
                ),
            ],
            [
                q(
                    "Overfitting means…",
                    [
                        "Too few trades",
                        "Rules tuned to past noise",
                        "High spreads",
                        "Using stops",
                    ],
                    1,
                    "Curve fitting.",
                ),
                q(
                    "A robust setting…",
                    [
                        "Works only at one exact value",
                        "Works across nearby values",
                        "Has no rules",
                        "Uses 10 indicators",
                    ],
                    1,
                    "Stability.",
                ),
                q(
                    "Out-of-sample data is…",
                    [
                        "Data used to build rules",
                        "Unseen data used to test them",
                        "Live account",
                        "News",
                    ],
                    1,
                    "Validation.",
                ),
                q(
                    "A huge return with tiny drawdown should make you…",
                    ["Trade max size", "Suspicious", "Quit your job", "Remove stops"],
                    1,
                    "Probably fitted.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "metrics-journal",
    "title": "Performance metrics and journaling",
    "summary": "Measure a system properly and keep a journal that improves you.",
    "lessons": [
        lesson(
            "performance-metrics",
            "Expectancy, profit factor and drawdown",
            13,
            [
                "Calculate profit factor, expectancy and max drawdown.",
                "Judge whether a sample is large enough.",
            ],
            [
                table(
                    ["Metric", "Formula", "Rough guide"],
                    [
                        ["Win rate", "Wins ÷ trades", "Meaningless alone"],
                        ["Expectancy (R)", "Net R ÷ trades", "Positive after costs"],
                        [
                            "Profit factor",
                            "Gross profit ÷ gross loss",
                            "Above 1 = profitable; 1.3+ more robust",
                        ],
                        [
                            "Max drawdown",
                            "Largest peak-to-trough fall",
                            "Must be survivable for you",
                        ],
                        [
                            "Sample size",
                            "Number of trades",
                            "Aim for 100+ before trusting results",
                        ],
                    ],
                ),
                example(
                    "Calculating metrics",
                    ["100 trades: 45 wins totalling +90R, 55 losses totalling −55R."],
                    [
                        "Net = 90 − 55 = +35R.",
                        "Expectancy = 35 ÷ 100 = +0.35R.",
                        "Profit factor = 90 ÷ 55 ≈ 1.64.",
                    ],
                    "A healthy profile, if it holds out of sample and after costs.",
                ),
                exercise(
                    "Gross profit $6,000, gross loss $5,000. Profit factor?",
                    "6,000 ÷ 5,000 = 1.2.",
                ),
                mistakes(("Trusting 20 trades.", "Collect 100+ before judging.")),
                takeaways(
                    "Expectancy and profit factor beat win rate.",
                    "Drawdown decides whether you can live with a system.",
                    "Small samples mislead.",
                ),
                terms(
                    ("Profit factor", "Gross profit divided by gross loss."),
                    ("Max drawdown", "Largest fall from a peak before a new peak."),
                ),
            ],
            [
                q(
                    "Profit factor =",
                    [
                        "Wins ÷ trades",
                        "Gross profit ÷ gross loss",
                        "Net ÷ trades",
                        "Spread ÷ swap",
                    ],
                    1,
                    "Definition.",
                ),
                q(
                    "50 trades, net +10R. Expectancy?",
                    ["+0.2R", "+5R", "+0.5R", "+10R"],
                    0,
                    "10 ÷ 50.",
                ),
                q(
                    "Profit factor below 1 means…",
                    ["Profitable", "Losing", "Break-even", "Unknown"],
                    1,
                    "Losses exceed profits.",
                ),
                q(
                    "Minimum sample to start trusting results:",
                    ["10", "About 100+", "3", "1"],
                    1,
                    "Larger samples.",
                ),
            ],
        ),
        lesson(
            "journaling",
            "A trading journal that improves you",
            11,
            [
                "Record the right fields for every trade.",
                "Run a monthly review.",
            ],
            [
                table(
                    ["Field", "Why"],
                    [
                        [
                            "Date, time, pair, direction",
                            "Find time and market patterns",
                        ],
                        ["Setup name", "Compare setups"],
                        [
                            "Entry, stop, target, size, risk %",
                            "Check sizing discipline",
                        ],
                        ["Result in R and money, costs", "Measure edge after costs"],
                        ["Screenshots before and after", "See what you saw"],
                        [
                            "Followed the plan? (yes/no)",
                            "Separate execution from strategy",
                        ],
                        ["Emotion and notes", "Spot tilt and patterns"],
                    ],
                ),
                steps(
                    "Group trades by setup: which has the best expectancy?",
                    "Group by session and day: where do you lose?",
                    "Compare plan-followed vs plan-broken results.",
                    "Pick one change for next month; nothing more.",
                    title="Monthly review",
                ),
                example(
                    "What the journal revealed",
                    [
                        "Setup A (pullback): 40 trades, +0.4R avg.",
                        "Setup B (counter-trend): 25 trades, −0.3R avg.",
                        "Trades after 18:00 UTC: −0.5R avg.",
                    ],
                    ["Drop setup B.", "Stop trading after 18:00 UTC."],
                    "Two simple changes, both found only by journaling.",
                ),
                exercise(
                    "Your plan-broken trades average −0.6R and plan-followed trades +0.3R. What is the single best improvement?",
                    "Follow the plan: removing rule-breaks would lift results immediately.",
                ),
                mistakes(
                    (
                        "Journaling only losing trades.",
                        "Record every trade the same way.",
                    )
                ),
                takeaways(
                    "Journal every trade with R, screenshots and a plan-followed flag.",
                    "Monthly reviews turn data into one improvement at a time.",
                ),
            ],
            [
                q(
                    "The 'followed the plan?' field helps you…",
                    [
                        "Hide mistakes",
                        "Separate execution from strategy",
                        "Lower spreads",
                        "Raise leverage",
                    ],
                    1,
                    "Diagnosis.",
                ),
                q(
                    "A monthly review should end with…",
                    ["Ten changes", "One change", "A new broker", "No changes ever"],
                    1,
                    "Focused improvement.",
                ),
                q(
                    "Journal…",
                    ["Only losses", "Every trade", "Only wins", "Only big trades"],
                    1,
                    "Complete data.",
                ),
                q(
                    "Setup B averages −0.3R over 25 trades. Action?",
                    ["Trade it more", "Drop or rework it", "Double size", "Ignore"],
                    1,
                    "Negative expectancy.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Systems, Backtesting & Journaling",
    "duration_min": 20,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers rule writing, manual and automated testing, costs, overfitting, metrics and journaling. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Formulas",
            "Expectancy = net R ÷ trades. Profit factor = gross profit ÷ gross loss.",
        ),
    ],
    "quiz": [
        q(
            "A trading system is…",
            ["A feeling", "Complete, unambiguous rules", "An indicator", "A broker"],
            1,
            "Definition.",
        ),
        q(
            "Testable entry rule:",
            [
                "Buy when strong",
                "Buy stop 2 pips above a 1-hour engulfing high",
                "Buy dips",
                "Buy soon",
            ],
            1,
            "Precise.",
        ),
        q(
            "Manual tests must avoid…",
            ["Recording trades", "Look-ahead", "Costs", "Stops"],
            1,
            "Hide the future.",
        ),
        q(
            "Expectancy +0.1R, costs 0.06R. Net?",
            ["+0.04R", "+0.16R", "−0.04R", "0"],
            0,
            "0.1 − 0.06.",
        ),
        q(
            "Results that need zero spread are…",
            ["Realistic", "Not reliable", "Ideal", "Required"],
            1,
            "Unrealistic.",
        ),
        q(
            "Overfitting:",
            ["Tuning to noise", "Using stops", "Small size", "Journaling"],
            0,
            "Definition.",
        ),
        q(
            "Robust parameter:",
            [
                "Only one value works",
                "Nearby values also work",
                "Random",
                "Many parameters",
            ],
            1,
            "Stability.",
        ),
        q(
            "Out-of-sample test uses…",
            ["Build data", "Unseen data", "Live money", "News"],
            1,
            "Validation.",
        ),
        q(
            "In-sample +0.3R, out-of-sample −0.05R:",
            ["Great system", "Likely overfit", "Trade bigger", "Broker issue"],
            1,
            "Edge disappeared.",
        ),
        q("Profit factor 9,000 ÷ 6,000 =", ["1.5", "0.67", "3", "15"], 0, "Ratio."),
        q(
            "200 trades, net +30R. Expectancy?",
            ["+0.15R", "+1.5R", "+30R", "+0.3R"],
            0,
            "30 ÷ 200.",
        ),
        q(
            "Win rate alone is…",
            [
                "Enough",
                "Meaningless without win/loss sizes",
                "Profit factor",
                "Drawdown",
            ],
            1,
            "Need sizes.",
        ),
        q(
            "Small sample of 15 trades is…",
            ["Reliable", "Misleading", "Ideal", "Required"],
            1,
            "Too small.",
        ),
        q(
            "Journal field separating skill from discipline:",
            ["Pair", "Followed the plan?", "Time", "Colour"],
            1,
            "Execution flag.",
        ),
        q(
            "Monthly review output:",
            ["One focused change", "Many changes", "No review", "New broker"],
            0,
            "Focus.",
        ),
        q(
            "Plan-broken −0.5R, followed +0.2R. Best fix:",
            ["Follow the plan", "New indicator", "More leverage", "More pairs"],
            0,
            "Execution.",
        ),
    ],
}

COURSE = {
    "slug": "systems-backtesting",
    "version": 1,
    "title": "Trading Systems, Backtesting & Journaling",
    "subtitle": "Turn ideas into rules, test them honestly and measure yourself",
    "summary": (
        "Write rules precise enough to test, backtest manually and in the MT5 "
        "Strategy Tester with realistic costs, avoid overfitting with "
        "out-of-sample and walk-forward tests, measure expectancy, profit factor "
        "and drawdown, and keep a journal that improves you every month."
    ),
    "level": "advanced",
    "path": "advanced",
    "position": 100,
    "hours": 2.0,
    "theme": "cyan",
    "audience": "Traders who want evidence, not hope, behind their strategy.",
    "prerequisites": [
        "Professional Risk Management",
        "Forex Trading Strategies (recommended)",
    ],
    "outcomes": [
        "Write complete, testable trading rules",
        "Run manual and automated backtests with costs",
        "Detect and avoid overfitting",
        "Calculate expectancy, profit factor and drawdown",
        "Keep a journal and run monthly reviews",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
