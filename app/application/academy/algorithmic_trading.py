# ruff: noqa: E501, RUF001
"""Course 12: Algorithmic Trading & Trading Bots (Professional path)."""

from __future__ import annotations

from app.application.academy.blocks import (
    bullets,
    callout,
    diagram,
    example,
    exercise,
    lesson,
    mistakes,
    p,
    photo,
    q,
    sources,
    steps,
    table,
    takeaways,
    terms,
)

MQL5_DOCS = ("MQL5 Reference", "https://www.mql5.com/en/docs")
MT5_PY = (
    "MetaTrader 5 Python integration",
    "https://www.mql5.com/en/docs/python_metatrader5",
)

M1 = {
    "key": "bots-basics",
    "title": "How trading robots work",
    "summary": "The parts of an automated system and what bots can and cannot do.",
    "lessons": [
        lesson(
            "how-bots-work",
            "Inside a trading robot",
            13,
            [
                "Describe the pipeline of an automated trading system.",
                "Separate realistic expectations from marketing.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a developer workspace with code on one monitor and trading charts on another, server lights in the background. Landscape, licensed.",
                ),
                *p(
                    "A trading robot (an **Expert Advisor**, EA, in MetaTrader) follows coded rules without emotion and without getting tired. It does exactly what it was told, including the mistakes. A bot automates a strategy; it does not create an edge that the rules do not have.",
                ),
                diagram(
                    "bot-pipeline",
                    "The pipeline of a trading robot.",
                    "Market data flows to signal logic, then risk checks, then order execution, then monitoring and logs.",
                ),
                table(
                    ["Stage", "What it does", "What can go wrong"],
                    [
                        [
                            "Market data",
                            "Reads prices, candles, spreads",
                            "Missing or delayed ticks; different feed from backtest",
                        ],
                        [
                            "Signal logic",
                            "Applies entry/exit rules",
                            "Bugs; overfitted rules",
                        ],
                        [
                            "Risk checks",
                            "Position size, max open risk, daily loss limit, news filter",
                            "Missing limits let one bug cause big losses",
                        ],
                        [
                            "Execution",
                            "Sends orders, handles rejections and slippage",
                            "Requotes, partial fills, disconnections",
                        ],
                        [
                            "Monitoring",
                            "Logs, alerts, kill switch",
                            "Nobody notices a problem for hours",
                        ],
                    ],
                ),
                callout(
                    "warning",
                    "Bot marketing red flags",
                    "Promises of fixed monthly returns, 'no losing months', martingale or grid systems that double size after losses, and backtests without costs. A martingale can look perfect for months and then lose the account in one move.",
                ),
                example(
                    "Why martingale fails",
                    [
                        "Start 0.01 lot and double after each loss: 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28.",
                        "Each trade risks 20 pips; pip value $10 per lot.",
                    ],
                    [
                        "Total lots after 8 losses = 0.01 × (2^8 − 1) = 2.55 lots.",
                        "Total loss = 2.55 × 20 × $10 = $510.",
                        "Lot 9 would be 2.56 lots: risking $512 on one trade to recover.",
                    ],
                    "A normal losing streak forces exponential size. Many accounts cannot survive it.",
                ),
                exercise(
                    "A bot seller shows 12 green months and refuses to show drawdown or a live verified account. What do you ask for?",
                    "A verified live track record with maximum drawdown, the risk per trade, whether it uses martingale/grid, and backtests with realistic costs.",
                ),
                mistakes(
                    (
                        "Believing automation removes risk.",
                        "Automation removes emotion, not market risk.",
                    )
                ),
                takeaways(
                    "Data → signal → risk → execution → monitoring.",
                    "Bots only automate an edge; they cannot create one.",
                    "Avoid martingale and unrealistic return promises.",
                ),
            ],
            [
                q(
                    "An EA is…",
                    [
                        "A broker",
                        "An automated trading program in MetaTrader",
                        "A regulator",
                        "An indicator only",
                    ],
                    1,
                    "Expert Advisor.",
                ),
                q(
                    "Risk checks belong…",
                    [
                        "After the trade",
                        "Between signal and execution",
                        "Nowhere",
                        "In marketing",
                    ],
                    1,
                    "Before orders go out.",
                ),
                q(
                    "Martingale doubles size after…",
                    ["Wins", "Losses", "News", "Weekends"],
                    1,
                    "That is the danger.",
                ),
                q(
                    "A bot can…",
                    [
                        "Guarantee profit",
                        "Execute rules without emotion",
                        "Remove market risk",
                        "Predict news",
                    ],
                    1,
                    "Discipline, not certainty.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "tools",
    "title": "MQL5 and Python",
    "summary": "The main tools for building bots on MetaTrader 5.",
    "lessons": [
        lesson(
            "mql5-python",
            "MQL5 Expert Advisors and Python",
            14,
            [
                "Describe the structure of an MQL5 EA.",
                "Know when Python with MT5 is useful.",
            ],
            [
                *p(
                    "**MQL5** is MetaTrader 5's built-in language. An EA has event functions: `OnInit` runs once at start, `OnTick` runs on every new price, `OnDeinit` runs when it stops. Trading uses the `CTrade` class or `OrderSend` with a request structure.",
                    "**Python** connects to a running MT5 terminal through the official `MetaTrader5` package (Windows). It is popular for research, data analysis and machine learning, and can also send orders.",
                ),
                table(
                    ["Task", "MQL5", "Python + MT5"],
                    [
                        ["Runs inside the terminal", "Yes", "No (separate process)"],
                        [
                            "Strategy Tester backtests",
                            "Yes, built in",
                            "Use your own or other libraries",
                        ],
                        [
                            "Data science and ML",
                            "Limited",
                            "Strong (pandas, numpy, scikit-learn)",
                        ],
                        [
                            "Deployment",
                            "Attach EA to a chart on a VPS",
                            "Script + terminal on Windows VPS",
                        ],
                    ],
                ),
                example(
                    "Risk-based lot size in code (logic)",
                    [
                        "Balance $8,000, risk 1%, stop 25 pips, tick value $10 per pip per lot."
                    ],
                    [
                        "risk_money = 8,000 × 0.01 = $80.",
                        "lots = 80 ÷ (25 × 10) = 0.32.",
                        "Round down to the symbol's volume step and check min/max volume.",
                    ],
                    "The same sizing rule you use manually, coded once and applied every time.",
                ),
                callout(
                    "tip",
                    "Start from the risk module",
                    "Write and test position sizing, daily loss limit and a kill switch before you write any entry logic.",
                ),
                exercise(
                    "Your EA calculates 0.327 lot; the volume step is 0.01. What should it send?",
                    "0.32 (round down).",
                ),
                mistakes(
                    (
                        "Hard-coding lot size.",
                        "Calculate size from stop and balance every trade.",
                    )
                ),
                takeaways(
                    "MQL5: native, tester built in; Python: research and ML.",
                    "Code the risk module first.",
                ),
                terms(
                    ("OnTick", "MQL5 function that runs on every new price tick."),
                    ("Strategy Tester", "MT5's built-in backtesting engine."),
                    ("Volume step", "Smallest lot increment the symbol accepts."),
                ),
                sources(MQL5_DOCS, MT5_PY),
            ],
            [
                q(
                    "Which MQL5 function runs on every new tick?",
                    ["OnInit", "OnTick", "OnDeinit", "OnStart"],
                    1,
                    "OnTick.",
                ),
                q(
                    "Python connects to MT5 through…",
                    ["The MetaTrader5 package", "Excel", "Email", "TradingView"],
                    0,
                    "Official package.",
                ),
                q(
                    "Balance $5,000, risk 1%, stop 20 pips, $10/pip/lot. Lots?",
                    ["0.25", "2.5", "0.05", "0.50"],
                    0,
                    "50 ÷ 200.",
                ),
                q(
                    "What should you code first?",
                    [
                        "Entry signals",
                        "Risk module and kill switch",
                        "Colours",
                        "Alerts",
                    ],
                    1,
                    "Safety first.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "live-ops",
    "title": "Running bots live",
    "summary": "Execution quality, monitoring and security.",
    "lessons": [
        lesson(
            "execution-latency",
            "Execution, slippage and latency",
            12,
            [
                "Measure slippage and its effect on results.",
                "Reduce latency with a VPS.",
            ],
            [
                *p(
                    "Backtests assume fills that live markets may not give. **Slippage** and **latency** (delay between signal and fill) reduce results, especially for strategies with small targets.",
                ),
                example(
                    "Slippage budget",
                    [
                        "Average target 8 pips, stop 8 pips. Live slippage averages 0.5 pip per side (1 pip per trade)."
                    ],
                    [
                        "Effective win: 8 − 1 = 7 pips; effective loss: 8 + 1 = 9 pips.",
                        "Break-even win rate rises from 50% to 9 ÷ (7 + 9) = 56.25%.",
                    ],
                    "Small slippage changes a scalping bot's maths completely.",
                ),
                bullets(
                    "Run the terminal on a VPS close to the broker's server.",
                    "Log requested price, filled price and time for every order.",
                    "Compare live fills with the backtest every week.",
                    "Avoid trading the seconds around high-impact news unless the strategy is built for it.",
                    title="Execution practices",
                ),
                exercise(
                    "Live expectancy is 0.05R lower than backtest, and the backtest edge was 0.08R. What remains, and what do you check?",
                    "About +0.03R. Check slippage, spreads and latency logs; the margin of safety is thin.",
                ),
                mistakes(
                    (
                        "Running a scalping bot on a home laptop over Wi-Fi.",
                        "Use a VPS and measure fills.",
                    )
                ),
                takeaways(
                    "Slippage and latency must be measured and budgeted.",
                    "VPS near the broker; log every fill.",
                ),
            ],
            [
                q(
                    "Latency is…",
                    ["The spread", "Delay between signal and fill", "Swap", "Margin"],
                    1,
                    "Definition.",
                ),
                q(
                    "Target 10 pips, stop 10 pips, 1 pip total slippage per trade. Break-even win rate?",
                    ["50%", "55%", "60%", "45%"],
                    1,
                    "11 ÷ (9 + 11) = 55%.",
                ),
                q(
                    "A VPS helps by…",
                    [
                        "Removing spreads",
                        "Running 24/5 close to the broker",
                        "Guaranteeing profit",
                        "Changing leverage",
                    ],
                    1,
                    "Uptime and lower latency.",
                ),
                q(
                    "Log for every order:",
                    [
                        "Requested and filled price, time",
                        "Only profit",
                        "Nothing",
                        "Only date",
                    ],
                    0,
                    "To measure execution.",
                ),
            ],
        ),
        lesson(
            "monitoring-security",
            "Monitoring, kill switches and security",
            11,
            [
                "Set up monitoring and alerts.",
                "Design a kill switch and secure credentials.",
            ],
            [
                steps(
                    "Heartbeat: alert if the bot has not reported for N minutes.",
                    "Equity alert: alert at −1% day, stop new trades at the daily limit.",
                    "Kill switch: one action that closes positions and disables trading.",
                    "Daily reconciliation: bot's trade log matches broker history.",
                    "Weekly review: live vs backtest metrics.",
                    title="Monitoring checklist",
                ),
                table(
                    ["Security rule", "Why"],
                    [
                        [
                            "Never put passwords or API keys in code or chats",
                            "Leaked secrets let others trade or withdraw",
                        ],
                        [
                            "Use investor (read-only) access for dashboards",
                            "Viewing does not need trading rights",
                        ],
                        ["2FA on broker and VPS accounts", "Blocks most takeovers"],
                        [
                            "Separate live and demo configurations",
                            "Prevents test settings going live",
                        ],
                        [
                            "Keep live trading off until explicitly armed",
                            "Avoids accidental real-money orders",
                        ],
                    ],
                ),
                example(
                    "Kill switch in action",
                    [
                        "A data feed error makes the bot open 6 trades in 2 minutes. Daily limit −2% on $20,000 ($400).",
                        "Equity drops $310 in 5 minutes.",
                    ],
                    [
                        "Equity alert at −1% ($200) fires; you check the logs.",
                        "You trigger the kill switch: positions closed, trading disabled.",
                    ],
                    "Loss contained at about $310 instead of compounding until someone noticed.",
                ),
                exercise(
                    "Your dashboard needs to show account equity. Which password should it use?",
                    "The investor (read-only) password, never the master password.",
                ),
                mistakes(
                    (
                        "No alerts because 'the bot is tested'.",
                        "Live systems fail in new ways; monitor everything.",
                    )
                ),
                takeaways(
                    "Heartbeat, equity alerts and a kill switch are mandatory.",
                    "Protect credentials; arm live trading deliberately.",
                ),
            ],
            [
                q(
                    "A kill switch…",
                    [
                        "Raises leverage",
                        "Closes positions and disables trading",
                        "Deletes logs",
                        "Changes broker",
                    ],
                    1,
                    "Emergency stop.",
                ),
                q(
                    "Dashboards should use…",
                    [
                        "Master password",
                        "Investor (read-only) access",
                        "No password",
                        "Shared password",
                    ],
                    1,
                    "Least privilege.",
                ),
                q(
                    "A heartbeat alert detects…",
                    [
                        "High profit",
                        "A bot that stopped reporting",
                        "Low spread",
                        "News",
                    ],
                    1,
                    "Silence is a failure sign.",
                ),
                q(
                    "Where should API keys live?",
                    [
                        "In code",
                        "In secure secrets storage, never in chats",
                        "In screenshots",
                        "In emails",
                    ],
                    1,
                    "Protect secrets.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Algorithmic Trading & Bots",
    "duration_min": 20,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers bot architecture, red flags, MQL5 and Python, sizing in code, execution, monitoring and security. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Remember",
            "Bots automate rules; they do not create an edge. Risk module and kill switch first.",
        ),
    ],
    "quiz": [
        q(
            "A bot's edge comes from…",
            ["Automation itself", "Its rules", "The VPS", "The colour scheme"],
            1,
            "Rules.",
        ),
        q(
            "Pipeline order:",
            [
                "Execution → data",
                "Data → signal → risk → execution → monitoring",
                "Monitoring first only",
                "Random",
            ],
            1,
            "As taught.",
        ),
        q(
            "Martingale:",
            [
                "Doubles after losses",
                "Halves after losses",
                "Uses stops",
                "Is risk-free",
            ],
            0,
            "Dangerous.",
        ),
        q(
            "0.01 doubled over 6 losses: total lots =",
            ["0.63", "0.32", "0.64", "1.28"],
            0,
            "0.01 × (2^6 − 1).",
        ),
        q(
            "MQL5 runs once at start:",
            ["OnTick", "OnInit", "OnDeinit", "OnTimer"],
            1,
            "OnInit.",
        ),
        q(
            "Python is strongest for…",
            [
                "Built-in MT5 testing",
                "Research and ML",
                "Chart colours",
                "Broker licences",
            ],
            1,
            "Data science.",
        ),
        q(
            "$6,000, 0.5% risk, stop 15 pips, $10/pip/lot:",
            ["0.20", "0.02", "2.0", "0.30"],
            0,
            "30 ÷ 150.",
        ),
        q(
            "Calculated 0.468, step 0.01:",
            ["0.47", "0.46", "0.50", "0.40"],
            1,
            "Round down.",
        ),
        q(
            "Slippage most hurts…",
            ["Position traders", "Scalping bots", "Nobody", "Swing traders only"],
            1,
            "Small targets.",
        ),
        q(
            "Target 6, stop 6, 1 pip slippage per trade. Break-even win rate:",
            ["50%", "58.3%", "60%", "45%"],
            1,
            "7 ÷ 12.",
        ),
        q(
            "A VPS reduces…",
            ["Spread", "Latency and downtime", "Swap", "Taxes"],
            1,
            "Uptime.",
        ),
        q(
            "Heartbeat alert catches…",
            ["Silent failures", "Profits", "Spreads", "News"],
            0,
            "Bot stopped.",
        ),
        q(
            "Kill switch should…",
            [
                "Close positions and disable trading",
                "Add trades",
                "Change pair",
                "Email marketing",
            ],
            0,
            "Emergency.",
        ),
        q(
            "Dashboard credentials:",
            ["Investor password", "Master password", "Shared publicly", "None"],
            0,
            "Read-only.",
        ),
        q(
            "Live trading should be…",
            ["On by default", "Off until explicitly armed", "Random", "Shared"],
            1,
            "Deliberate.",
        ),
        q(
            "A seller refuses to show drawdown. You…",
            ["Buy", "Treat as a red flag", "Rent it", "Ignore"],
            1,
            "Due diligence.",
        ),
    ],
}

COURSE = {
    "slug": "algorithmic-trading",
    "version": 1,
    "title": "Algorithmic Trading & Trading Bots",
    "subtitle": "How robots work, how to build them safely, and how to run them live",
    "summary": (
        "Understand the pipeline inside every trading robot, avoid martingale "
        "and marketing traps, learn the structure of MQL5 Expert Advisors and "
        "Python with MT5, code risk-based sizing, budget for slippage and "
        "latency, and run bots with monitoring, kill switches and secure "
        "credentials."
    ),
    "level": "professional",
    "path": "professional",
    "position": 120,
    "hours": 2.0,
    "theme": "slate",
    "audience": "Traders who use or want to build trading robots.",
    "prerequisites": [
        "Trading Systems, Backtesting & Journaling",
        "Professional Risk Management",
    ],
    "outcomes": [
        "Explain each stage of a trading robot",
        "Spot martingale and bot-marketing red flags",
        "Describe MQL5 EAs and Python with MT5",
        "Code risk-based position sizing",
        "Budget for slippage and latency",
        "Run bots with monitoring, kill switches and secure credentials",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
