# ruff: noqa: E501, RUF001
"""Course 11: Gold Trading Masterclass (XAUUSD) (Professional path)."""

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
)

WGC = (
    "World Gold Council: Gold Demand Trends",
    "https://www.gold.org/goldhub/research/gold-demand-trends",
)
LBMA = (
    "LBMA: precious metal prices",
    "https://www.lbma.org.uk/prices-and-data/precious-metal-prices",
)

M1 = {
    "key": "gold-market",
    "title": "The gold market",
    "summary": "What gold is as a market and what moves it.",
    "lessons": [
        lesson(
            "what-moves-gold",
            "What moves gold",
            14,
            [
                "Explain the main drivers of the gold price.",
                "Connect gold to the dollar, real yields and risk.",
            ],
            [
                photo(
                    "hero",
                    "Photo of stacked gold bullion bars in a vault with soft lighting, realistic, no logos or serial numbers readable. Landscape, licensed.",
                ),
                *p(
                    "XAU/USD is the price of one troy ounce of gold in US dollars. It trades around the clock on weekdays through the London over-the-counter market, US futures (COMEX) and global brokers. The LBMA Gold Price, a benchmark used by the industry, is set twice a day in London.",
                ),
                diagram(
                    "gold-drivers",
                    "The main drivers of gold.",
                    "Gold in the centre linked to the US dollar, real yields, fear and geopolitics, and central bank buying.",
                ),
                table(
                    ["Driver", "Typical effect", "Watch"],
                    [
                        [
                            "US dollar",
                            "Weaker dollar → gold often higher",
                            "DXY, EUR/USD",
                        ],
                        [
                            "Real yields",
                            "Higher real yields → gold often lower (it pays no interest)",
                            "US 10-year real yield, Fed expectations",
                        ],
                        [
                            "Risk and geopolitics",
                            "Fear → safe-haven buying",
                            "Conflicts, market crashes",
                        ],
                        [
                            "Central bank buying",
                            "Steady reserve demand supports prices",
                            "World Gold Council reports",
                        ],
                        [
                            "Jewellery, bar and coin, ETF demand",
                            "Slower-moving demand",
                            "Quarterly demand data",
                        ],
                    ],
                ),
                callout(
                    "key",
                    "Relationships change",
                    "In recent years gold has sometimes risen even with high yields, helped by strong central bank buying. Use drivers to build a bias, and let price structure confirm it.",
                ),
                example(
                    "Reading a hawkish surprise",
                    ["US CPI comes in hotter than expected. Yields jump; USD rises."],
                    [
                        "Higher real yields raise the cost of holding gold.",
                        "Stronger USD makes gold more expensive for other buyers.",
                        "Typical first reaction: gold falls.",
                    ],
                    "Expect downside pressure, but wait for the post-release structure before trading.",
                ),
                exercise(
                    "The dollar falls sharply after weak US jobs data, and rate-cut expectations rise. What is gold's likely direction?",
                    "Up: weaker USD and lower expected yields both tend to support gold.",
                ),
                mistakes(
                    (
                        "Treating gold as a pure inflation hedge every day.",
                        "Short-term moves are driven more by yields, USD and risk.",
                    )
                ),
                takeaways(
                    "Gold is priced per ounce in USD and reacts to the dollar, real yields and fear.",
                    "Central bank demand is a major long-term support.",
                    "Use drivers for bias; use price for timing.",
                ),
                sources(WGC, LBMA),
            ],
            [
                q(
                    "XAU/USD is the price of…",
                    ["One gram", "One troy ounce in USD", "One kilo", "One bar"],
                    1,
                    "Per troy ounce.",
                ),
                q(
                    "Higher real yields usually…",
                    ["Support gold", "Weigh on gold", "Do nothing", "Close the market"],
                    1,
                    "Opportunity cost.",
                ),
                q(
                    "A weaker dollar usually…",
                    ["Lifts gold", "Sinks gold", "No effect", "Ends trading"],
                    0,
                    "Gold priced in USD.",
                ),
                q(
                    "Fear and geopolitical risk tend to…",
                    [
                        "Reduce gold demand",
                        "Increase safe-haven demand",
                        "Raise spreads only",
                        "Close brokers",
                    ],
                    1,
                    "Safe haven.",
                ),
            ],
        ),
        lesson(
            "gold-sessions",
            "Gold sessions and volatility",
            11,
            [
                "Know when gold is most active.",
                "Use ATR to size for gold's volatility.",
            ],
            [
                table(
                    ["Time (UTC, winter)", "Gold behaviour"],
                    [
                        ["Asia (00:00–07:00)", "Usually quieter; ranges form"],
                        [
                            "London (08:00–17:00)",
                            "Volume rises; London benchmark auctions",
                        ],
                        [
                            "New York (13:00–22:00)",
                            "Most volatile, especially 13:30 US data and the US open",
                        ],
                        [
                            "Daily break (varies by broker)",
                            "Short pause; spreads widen around it",
                        ],
                    ],
                    "Shift by an hour when daylight saving changes; check your broker's symbol hours.",
                ),
                *p(
                    "Gold often moves several dollars in minutes. Use the **ATR** on your trading timeframe to set realistic stops, then size down so the money risk stays fixed.",
                ),
                example(
                    "ATR-based stop on gold",
                    [
                        "1-hour ATR = $5.00. Stop = 1.5 × ATR = $7.50.",
                        "Account $4,000, risk 1% = $40.",
                    ],
                    [
                        "Loss per 1.00 lot over $7.50 = 7.50 × 100 = $750.",
                        "Size = 40 ÷ 750 = 0.053 → 0.05 lot.",
                    ],
                    "0.05 lot risks about $37.50.",
                ),
                exercise(
                    "15-minute ATR on gold is $2.40. Your planned stop is $1.50. Problem?",
                    "The stop is smaller than one normal 15-minute move, so noise may hit it. Widen to about $3–4 and reduce size.",
                ),
                mistakes(
                    (
                        "Using EUR/USD-sized stops on gold.",
                        "Measure gold stops in dollars with ATR.",
                    )
                ),
                takeaways(
                    "New York hours, especially 13:30 UTC data, are the most volatile.",
                    "Use ATR to set stops; size down to keep risk fixed.",
                ),
            ],
            [
                q(
                    "Gold is usually most volatile during…",
                    [
                        "Asia",
                        "New York, especially around US data",
                        "Weekend",
                        "Daily break",
                    ],
                    1,
                    "US data and open.",
                ),
                q("ATR $6, stop 1.5 × ATR =", ["$6", "$9", "$4", "$12"], 1, "1.5 × 6."),
                q(
                    "Risk $30, gold stop $10. Size?",
                    ["0.03", "0.30", "0.01", "0.10"],
                    0,
                    "Loss per lot $1,000; 30 ÷ 1,000.",
                ),
                q(
                    "Stops smaller than ATR are often…",
                    ["Ideal", "Hit by normal noise", "Required", "Free"],
                    1,
                    "Too tight.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "gold-mechanics",
    "title": "Gold trading mechanics",
    "summary": "Contract size, costs, swaps and news handling for XAU/USD.",
    "lessons": [
        lesson(
            "gold-costs",
            "Contract size, spread and swap on gold",
            12,
            [
                "Convert gold moves into money for any lot size.",
                "Calculate spread and swap costs on gold.",
            ],
            [
                table(
                    ["Lot", "Ounces (common contract)", "Value of a $1 move"],
                    [
                        ["1.00", "100 oz", "$100"],
                        ["0.10", "10 oz", "$10"],
                        ["0.01", "1 oz", "$1"],
                    ],
                    "Some brokers use different contract sizes; always check the symbol specification.",
                ),
                example(
                    "Spread cost",
                    [
                        "Gold quote 2,350.10 / 2,350.35 (spread $0.25). Trade 0.20 lot (20 oz)."
                    ],
                    ["Spread cost = 0.25 × 20 = $5."],
                    "Every 0.20-lot round trip starts $5 behind.",
                ),
                example(
                    "Swap over three nights",
                    [
                        "Swap long gold −$12 per lot per night (example). Hold 0.30 lot for 3 nights, none of them the triple day."
                    ],
                    ["Swap = 12 × 0.30 × 3 = $10.80."],
                    "Long gold holds can cost meaningful swap; check your broker's rates and its triple-swap day for metals.",
                ),
                exercise(
                    "You buy 0.15 lot gold at 2,340.00 and sell at 2,352.60. Profit before costs?",
                    "Move $12.60 × 15 oz = $189.",
                ),
                mistakes(
                    ("Assuming every broker uses 100 oz.", "Read the specification.")
                ),
                takeaways(
                    "Common contract: 1.00 lot = 100 oz; $1 move = $100 per lot.",
                    "Spread in dollars × ounces = spread cost.",
                    "Swaps on gold can be significant for multi-day holds.",
                ),
            ],
            [
                q(
                    "0.05 lot gold moves $8. P/L?",
                    ["$4", "$40", "$400", "$0.40"],
                    1,
                    "8 × 5 oz.",
                ),
                q(
                    "Spread $0.30 on 0.50 lot costs…",
                    ["$1.50", "$15", "$150", "$0.15"],
                    1,
                    "0.30 × 50.",
                ),
                q(
                    "Swap −$10 per lot per night, 0.20 lot, 2 nights:",
                    ["$2", "$4", "$20", "$40"],
                    1,
                    "10 × 0.2 × 2.",
                ),
                q(
                    "Where do you confirm gold's contract size?",
                    ["News", "Symbol specification", "Social media", "Swap table only"],
                    1,
                    "Specification.",
                ),
            ],
        ),
        lesson(
            "gold-news",
            "Trading gold around US data",
            11,
            [
                "Plan for CPI, NFP and Fed days on gold.",
                "Choose a news approach that fits your risk.",
            ],
            [
                *p(
                    "US inflation, jobs and Fed decisions move gold sharply because they change yields and the dollar. Spreads widen and price can swing both ways in the first minutes.",
                ),
                steps(
                    "Check the calendar every morning; mark US high-impact releases.",
                    "Before the release: no new entries in the 15–30 minute window; reduce or protect open positions.",
                    "After the release: wait for the first 15-minute candle to close.",
                    "Trade only if a clear structure forms (break and retest, or rejection at a key level).",
                    "Use wider ATR-based stops and smaller size on news days.",
                    title="Gold news-day plan",
                ),
                example(
                    "Post-NFP setup",
                    [
                        "NFP misses forecast; gold jumps from 2,330 to 2,348, pulls back to 2,340 (old resistance) and forms a bullish pin bar.",
                        "Risk $50, stop at 2,334.",
                    ],
                    [
                        "Entry 2,342; stop $8 → loss per lot $800.",
                        "Size = 50 ÷ 800 = 0.0625 → 0.06 lot.",
                        "Target the spike high 2,348 first ($6), then extension.",
                    ],
                    "First target is under 1R; better to wait for a higher target or skip.",
                ),
                exercise(
                    "You hold a gold buy with a $6 stop. CPI is in 10 minutes. What are your options?",
                    "Close it, take partial profit, or move the stop to protect profit, accepting possible slippage. Do not add risk before the release.",
                ),
                mistakes(
                    (
                        "Placing tight stops just before CPI.",
                        "Expect slippage; reduce size instead.",
                    )
                ),
                takeaways(
                    "US data moves gold through yields and USD.",
                    "Stay out of the release window; trade the structure afterwards.",
                ),
            ],
            [
                q(
                    "Why does US CPI move gold?",
                    [
                        "It changes gold mining",
                        "It shifts yield and USD expectations",
                        "It sets spreads",
                        "It is random",
                    ],
                    1,
                    "Rates and dollar.",
                ),
                q(
                    "Right after a release you should…",
                    [
                        "Trade the first second",
                        "Wait for the first candle and structure",
                        "Double size",
                        "Remove stops",
                    ],
                    1,
                    "Patience.",
                ),
                q(
                    "Risk $60, gold stop $12. Size?",
                    ["0.05", "0.5", "0.12", "0.06"],
                    0,
                    "60 ÷ 1,200.",
                ),
                q(
                    "On news days gold stops should be…",
                    [
                        "Tighter",
                        "Wider with smaller size",
                        "Removed",
                        "Unchanged always",
                    ],
                    1,
                    "Volatility.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "gold-system",
    "title": "Building a gold trading plan",
    "summary": "A complete, testable plan for XAU/USD.",
    "lessons": [
        lesson(
            "gold-plan",
            "A complete XAU/USD plan",
            13,
            [
                "Assemble bias, setups, risk and filters for gold.",
                "Know how to test the plan before going live.",
            ],
            [
                table(
                    ["Part", "Example rules"],
                    [
                        [
                            "Bias",
                            "Weekly: USD and real-yield direction + daily structure",
                        ],
                        [
                            "Sessions",
                            "London and New York only; no entries 21:00–00:00 UTC",
                        ],
                        [
                            "Setups",
                            "Trend pullback to 4-hour support/50% retracement; London breakout above Asian range",
                        ],
                        ["Stop", "1.5 × 1-hour ATR beyond the zone"],
                        ["Target", "2R minimum or next 4-hour level"],
                        ["Risk", "0.5–1% per trade; max 2% open on gold"],
                        ["News", "No new trades 30 minutes around US high-impact data"],
                        ["Weekend", "Close or reduce before Friday close"],
                    ],
                ),
                example(
                    "Plan in action",
                    [
                        "Weekly bias bullish (falling real yields). Daily HH/HL.",
                        "4-hour pullback to 2,360 support; 1-hour ATR $4.80. Entry 2,362 on a 1-hour engulfing.",
                        "Account $10,000, risk 0.75% = $75.",
                    ],
                    [
                        "Stop = 1.5 × 4.80 = $7.20 below 2,360 → 2,352.80; distance from entry $9.20.",
                        "Size = 75 ÷ (9.20 × 100) = 0.0815 → 0.08 lot.",
                        "Target the recent high at 2,385 → $23 ≈ 2.5R.",
                    ],
                    "A full plan with bias, structure, volatility-based stop and fixed risk.",
                ),
                callout(
                    "warning",
                    "Test before you trust",
                    "Run at least 100 historical examples of your exact rules with gold's real spreads and swaps, then trade small live. Gold punishes untested ideas quickly.",
                ),
                bullets(
                    "Backtest 100+ trades over trending and ranging years.",
                    "Forward test on demo for at least a month.",
                    "Start live at half risk; compare results with the backtest.",
                    title="Validation path",
                ),
                exercise(
                    "Your gold backtest has 30 trades and +0.5R expectancy. Go live at 1%?",
                    "Not yet: 30 trades is too small. Extend the test and start live at reduced risk.",
                ),
                mistakes(
                    (
                        "Copying someone's gold 'strategy' from social media.",
                        "Write, test and own your rules.",
                    )
                ),
                takeaways(
                    "A gold plan covers bias, sessions, setups, ATR stops, risk, news and weekends.",
                    "Validate with backtest, demo and small live size.",
                ),
            ],
            [
                q(
                    "Stop = 1.5 × ATR with ATR $4. Stop distance?",
                    ["$4", "$6", "$8", "$1.5"],
                    1,
                    "1.5 × 4.",
                ),
                q(
                    "Risk $75, distance $9.20. Size?",
                    ["0.08", "0.8", "0.75", "0.09"],
                    0,
                    "75 ÷ 920 ≈ 0.0815 → 0.08.",
                ),
                q(
                    "Minimum sample before trusting a gold system:",
                    ["30", "100+", "5", "10"],
                    1,
                    "Larger sample.",
                ),
                q(
                    "First live step after testing:",
                    ["Max risk", "Reduced risk", "No stop", "Add leverage"],
                    1,
                    "Start small.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Gold Trading Masterclass",
    "duration_min": 20,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers gold drivers, sessions, volatility, contract maths, costs, news handling and a complete plan. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Gold maths",
            "1.00 lot = 100 oz (common). P/L = $ move × ounces. Size = risk ÷ ($ stop × 100).",
        ),
    ],
    "quiz": [
        q(
            "XAU/USD quotes…",
            ["USD per troy ounce", "Grams per dollar", "Euros per bar", "Kilos"],
            0,
            "Definition.",
        ),
        q(
            "Weaker USD usually…",
            ["Lifts gold", "Sinks gold", "No effect", "Closes market"],
            0,
            "Inverse tendency.",
        ),
        q(
            "Rising real yields usually…",
            ["Lift gold", "Weigh on gold", "Nothing", "Raise swap"],
            1,
            "Opportunity cost.",
        ),
        q(
            "Safe-haven demand rises with…",
            ["Calm markets", "Fear and conflict", "Low spreads", "Weekends"],
            1,
            "Risk-off.",
        ),
        q(
            "Most volatile gold time:",
            ["Asia", "US data / New York", "Daily break", "Sunday"],
            1,
            "US releases.",
        ),
        q("ATR $8, stop 1.5 × ATR:", ["$8", "$12", "$16", "$4"], 1, "1.5 × 8."),
        q(
            "0.10 lot gold moves $15. P/L:",
            ["$15", "$150", "$1,500", "$1.50"],
            1,
            "15 × 10 oz.",
        ),
        q(
            "Spread $0.20 on 1.00 lot:",
            ["$2", "$20", "$200", "$0.20"],
            1,
            "0.20 × 100.",
        ),
        q("Risk $50, stop $5. Size:", ["0.10", "0.05", "1.00", "0.50"], 0, "50 ÷ 500."),
        q(
            "Risk $40, stop $16. Size (round down):",
            ["0.02", "0.025", "0.03", "0.25"],
            0,
            "40 ÷ 1,600 = 0.025 → 0.02.",
        ),
        q(
            "Swap −$8 per lot/night, 0.5 lot, 4 nights:",
            ["$16", "$32", "$8", "$4"],
            0,
            "8 × 0.5 × 4.",
        ),
        q(
            "Before CPI you should…",
            [
                "Open new trades",
                "Avoid new entries and protect positions",
                "Double size",
                "Remove stops",
            ],
            1,
            "Plan.",
        ),
        q(
            "Hot US CPI typical first reaction in gold:",
            ["Up", "Down", "Flat", "Closed"],
            1,
            "Yields and USD up.",
        ),
        q(
            "Gold contract size should be checked in…",
            ["Specification", "News", "Chat", "Swap only"],
            0,
            "Specification.",
        ),
        q(
            "Backtest of 30 trades is…",
            ["Enough", "Too small", "Perfect", "Required"],
            1,
            "Need 100+.",
        ),
        q(
            "Late Friday gold position:",
            ["Hold bigger", "Close or reduce (gap risk)", "Remove stop", "Add"],
            1,
            "Weekend rule.",
        ),
    ],
}

COURSE = {
    "slug": "gold-trading-masterclass",
    "version": 1,
    "title": "Gold Trading Masterclass (XAUUSD)",
    "subtitle": "Everything specific to trading gold, from drivers to a complete plan",
    "summary": (
        "Understand what moves gold (the dollar, real yields, fear and central "
        "bank demand), when it is most volatile, how to size it with ATR and "
        "contract maths, what spreads and swaps cost, how to handle US data, "
        "and how to build and validate a complete XAU/USD trading plan."
    ),
    "level": "professional",
    "path": "professional",
    "position": 110,
    "hours": 2.0,
    "theme": "gold",
    "audience": "Traders who focus on, or want to add, XAU/USD.",
    "prerequisites": ["Professional Risk Management", "Technical Analysis Masterclass"],
    "outcomes": [
        "Explain gold's main drivers",
        "Trade gold in the right sessions",
        "Size gold positions with ATR and contract maths",
        "Calculate gold spread and swap costs",
        "Handle US data days safely",
        "Build and validate a complete gold plan",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
