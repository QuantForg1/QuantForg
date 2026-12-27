# ruff: noqa: E501, RUF001
"""Forex Fundamentals, modules 6-10 and the final exam."""

from __future__ import annotations

from app.application.academy.blocks import (
    bullets,
    callout,
    chart,
    diagram,
    example,
    exercise,
    h,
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

ESMA = (
    "ESMA: restrictions on CFDs for retail investors",
    "https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-CFDS-protect-retail-investors",
)

M6 = {
    "key": "lots-leverage",
    "title": "Lots, leverage and margin",
    "summary": "How big your position is, and how leverage and margin really work.",
    "lessons": [
        lesson(
            "lot-sizes",
            "Lot sizes",
            12,
            [
                "Know the four lot sizes and how many units each represents.",
                "Convert between lots and units.",
                "Connect lot size to how much each pip is worth.",
            ],
            [
                *p(
                    "Forex is traded in standard amounts called **lots**. A lot tells you how many units of the base currency you are buying or selling. Choosing the lot size is the single most important decision in a trade, because it decides how much money each pip is worth.",
                ),
                diagram(
                    "lot-sizes",
                    "The four lot sizes compared (units of the base currency).",
                    "Four bars of very different length: standard lot 100,000 units, mini lot 10,000, micro lot 1,000, nano lot 100.",
                ),
                table(
                    ["Lot", "Units", "MT5 volume", "Pip value (USD-quoted pair)"],
                    [
                        ["Standard", "100,000", "1.00", "$10.00"],
                        ["Mini", "10,000", "0.10", "$1.00"],
                        ["Micro", "1,000", "0.01", "$0.10"],
                        ["Nano", "100", "0.001 (few brokers)", "$0.01"],
                    ],
                    caption="Gold usually uses 100 oz per 1.00 lot, so 0.01 lot = 1 oz.",
                ),
                *p(
                    "In MetaTrader you type the volume in lots: 0.01 is a micro lot, 0.10 a mini lot, 1.00 a standard lot. Most brokers' smallest step is 0.01.",
                ),
                example(
                    "How lot size changes what a move costs",
                    ["EUR/USD moves 30 pips against you."],
                    [
                        "With 1.00 lot: 30 × $10 = $300.",
                        "With 0.10 lot: 30 × $1 = $30.",
                        "With 0.01 lot: 30 × $0.10 = $3.",
                    ],
                    "Same market move, losses from $3 to $300, decided entirely by your lot size.",
                ),
                callout(
                    "key",
                    "Lot size is your risk dial",
                    "You cannot control where the market goes. You can control how much each pip costs you. In the Risk Management course you will learn to pick the lot size from your stop loss and a fixed percentage of your account, never from how confident you feel.",
                ),
                exercise(
                    "How many units is 0.35 lot of EUR/USD, and what is one pip worth?",
                    "0.35 × 100,000 = 35,000 units. Pip value = 0.35 × $10 = $3.50.",
                ),
                exercise(
                    "How many ounces is 0.25 lot of gold on a 100-oz contract, and what is a $4 move worth?",
                    "0.25 × 100 = 25 oz. A $4 move = 4 × 25 = $100.",
                ),
                mistakes(
                    (
                        "Trading 1.00 lot on a small account because the platform allows it.",
                        "Size from your stop and a small percentage risk; start with 0.01 on a demo or small account.",
                    ),
                ),
                takeaways(
                    "Standard 100,000 units (1.00), mini 10,000 (0.10), micro 1,000 (0.01), nano 100.",
                    "Pip value scales directly with lot size.",
                    "Lot size is the main control you have over risk.",
                ),
            ],
            [
                q(
                    "How many units is one standard lot?",
                    ["1,000", "10,000", "100,000", "1,000,000"],
                    2,
                    "A standard lot is 100,000 units of the base currency.",
                ),
                q(
                    "What volume do you enter in MT5 for a micro lot?",
                    ["1.00", "0.10", "0.01", "10"],
                    2,
                    "A micro lot (1,000 units) is 0.01 in MT5.",
                ),
                q(
                    "0.40 lot EUR/USD: what is one pip worth?",
                    ["$0.40", "$4", "$40", "$400"],
                    1,
                    "0.40 × $10 = $4 per pip.",
                ),
                q(
                    "On a 100-oz gold contract, how many ounces is 0.03 lot?",
                    ["0.3", "3", "30", "300"],
                    1,
                    "0.03 × 100 = 3 oz.",
                ),
                q(
                    "Which decides how much money a 20-pip move costs you?",
                    [
                        "The time of day",
                        "Your lot size",
                        "The colour of the candle",
                        "The broker's logo",
                    ],
                    1,
                    "Pip value, and therefore the money at risk, scales with lot size.",
                ),
            ],
        ),
        lesson(
            "leverage-margin",
            "Leverage and margin",
            16,
            [
                "Explain leverage and margin without confusing the two.",
                "Calculate the margin needed for a position.",
                "Understand margin level, margin call and stop out.",
            ],
            [
                *p(
                    "Leverage lets you control a large position with a small deposit. If a broker offers 1:30 leverage, you need to put up only 1/30 of the position's value as **margin**. The rest is effectively provided by the broker for as long as the trade is open.",
                    "Margin is not a fee. It is part of your own money set aside as a deposit while the trade is open, and it is released when you close.",
                ),
                diagram(
                    "leverage-margin",
                    "At 1:30, a $108,500 position needs about $3,617 of margin.",
                    "Large bar for the full position value of 108,500 dollars, with a small segment of 3,617 dollars marked as margin from your account.",
                ),
                example(
                    "Margin for 1 standard lot EUR/USD",
                    [
                        "EUR/USD = 1.0850.",
                        "Position: 1 lot = 100,000 EUR.",
                        "Leverage 1:30.",
                    ],
                    [
                        "Position value in USD = 100,000 × 1.0850 = $108,500.",
                        "Margin = 108,500 ÷ 30 = $3,616.67.",
                        "At 1:100 it would be 108,500 ÷ 100 = $1,085.",
                    ],
                    "Margin required: about $3,617 at 1:30.",
                ),
                example(
                    "Margin for gold",
                    [
                        "XAU/USD = 2,350.",
                        "Position: 0.10 lot = 10 oz.",
                        "Leverage 1:20.",
                    ],
                    [
                        "Position value = 10 × 2,350 = $23,500.",
                        "Margin = 23,500 ÷ 20 = $1,175.",
                    ],
                    "Margin required: $1,175.",
                ),
                h("Leverage magnifies both directions"),
                *p(
                    "Leverage does not change how many pips the market moves. It changes how big a position you can open with your money, and so how large the gains and losses are relative to your account. With 1:30 leverage fully used, a 1% move in the pair is a 30% change in your equity.",
                ),
                callout(
                    "warning",
                    "Regulators cap leverage for a reason",
                    "EU and UK rules limit retail leverage to 30:1 on major pairs and 20:1 on gold and non-major pairs, and require a warning showing what share of a provider's retail accounts lose money. ESMA's own analysis found that 74-89% of retail CFD accounts typically lose money.",
                ),
                h("Equity, free margin and margin level"),
                table(
                    ["Term", "Meaning"],
                    [
                        ["Balance", "Account money not counting open trades"],
                        ["Equity", "Balance + profit or loss of open trades"],
                        ["Used margin", "Money set aside for open positions"],
                        [
                            "Free margin",
                            "Equity − used margin; what's left for new trades",
                        ],
                        ["Margin level", "Equity ÷ used margin × 100%"],
                    ],
                ),
                example(
                    "When things go wrong",
                    ["Balance $1,000.", "Used margin $500.", "Open loss −$600."],
                    [
                        "Equity = 1,000 − 600 = $400.",
                        "Margin level = 400 ÷ 500 × 100 = 80%.",
                        "Many brokers send a margin call around 100% and close positions (stop out) around 50%, starting with the biggest loser. EU/UK rules require close-out by 50% for retail clients.",
                    ],
                    "At 80% you are in margin-call territory; below 50% your positions may be closed automatically at a loss.",
                ),
                steps(
                    "Use far less leverage than the maximum: margin should be a small part of equity.",
                    "Size every trade from your stop loss and risk %, not from free margin.",
                    "Check your broker's margin call and stop-out levels in the account terms.",
                    "Prefer brokers with negative balance protection.",
                    title="Using leverage safely",
                ),
                exercise(
                    "GBP/USD = 1.2700, leverage 1:50. What margin does 0.20 lot need?",
                    "0.20 lot = 20,000 GBP. Value = 20,000 × 1.2700 = $25,400. Margin = 25,400 ÷ 50 = $508.",
                ),
                exercise(
                    "Equity is $900 and used margin $600. What is the margin level?",
                    "900 ÷ 600 × 100 = 150%.",
                ),
                mistakes(
                    (
                        "Thinking higher leverage means higher risk by itself.",
                        "Risk comes from position size. Leverage only allows you to open a bigger position.",
                    ),
                    (
                        "Using all free margin.",
                        "Keep most of your equity free; one bad move should never reach your stop-out level.",
                    ),
                ),
                terms(
                    (
                        "Leverage",
                        "Ratio between position value and the margin you put up (e.g. 1:30).",
                    ),
                    (
                        "Margin",
                        "Your money set aside as a deposit for an open position.",
                    ),
                    (
                        "Margin call",
                        "Warning that your equity is close to what your positions need.",
                    ),
                    (
                        "Stop out",
                        "Automatic closing of positions when margin level falls too low.",
                    ),
                    (
                        "Negative balance protection",
                        "Guarantee that you cannot lose more than your account balance.",
                    ),
                ),
                takeaways(
                    "Margin = position value ÷ leverage; it is a deposit, not a fee.",
                    "Leverage magnifies gains and losses relative to your account.",
                    "Margin level = equity ÷ used margin × 100%; low levels trigger margin calls and stop outs.",
                    "Use far less leverage than allowed and size from your stop loss.",
                ),
                sources(ESMA),
            ],
            [
                q(
                    "What is margin?",
                    [
                        "A trading fee",
                        "Your money set aside as a deposit for open positions",
                        "The broker's profit",
                        "The spread",
                    ],
                    1,
                    "Margin is a deposit that is released when the position closes.",
                ),
                q(
                    "EUR/USD 1.1000, 1 lot, 1:100 leverage. Margin?",
                    ["$110", "$1,100", "$11,000", "$110,000"],
                    1,
                    "100,000 × 1.10 = $110,000; ÷ 100 = $1,100.",
                ),
                q(
                    "Equity $600, used margin $400. Margin level?",
                    ["66%", "150%", "240%", "40%"],
                    1,
                    "600 ÷ 400 × 100 = 150%.",
                ),
                q(
                    "What does leverage change?",
                    [
                        "How many pips the market moves",
                        "How large a position you can open relative to your money",
                        "The spread",
                        "The trading hours",
                    ],
                    1,
                    "Leverage changes position size relative to capital, which magnifies gains and losses.",
                ),
                q(
                    "What is the maximum retail leverage on major pairs under EU rules?",
                    ["1:500", "1:100", "1:30", "1:2"],
                    2,
                    "ESMA set 30:1 for major currency pairs for retail clients.",
                ),
                q(
                    "Your margin level is falling towards the stop-out level. What happens if it is reached?",
                    [
                        "Nothing",
                        "The broker adds money",
                        "Positions are closed automatically, usually starting with the biggest loss",
                        "Your leverage doubles",
                    ],
                    2,
                    "Stop out closes positions to protect against further losses.",
                ),
            ],
        ),
    ],
}

M7 = {
    "key": "sessions",
    "title": "Forex trading sessions",
    "summary": "When the market is open, and when it is busiest.",
    "lessons": [
        lesson(
            "four-sessions",
            "Sydney, Tokyo, London and New York",
            13,
            [
                "Name the four main sessions and their approximate hours in UTC.",
                "Explain why the London–New York overlap is the busiest period.",
                "Adjust session times for daylight saving and your own time zone.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a city financial district at dawn or night (London, Tokyo or New York skyline with lit office towers). Landscape, licensed.",
                ),
                *p(
                    "Forex trades 24 hours a day on weekdays because it follows the sun around the world's financial centres. The trading day is usually described as four overlapping sessions named after their main city.",
                ),
                diagram(
                    "sessions",
                    "Approximate session hours in UTC during the northern winter. Shaded areas show overlaps.",
                    "24-hour timeline in UTC with Sydney about 21:00-06:00, Tokyo 00:00-09:00, London 08:00-17:00 and New York 13:00-22:00; the London-New York overlap from 13:00 to 17:00 is highlighted.",
                ),
                table(
                    ["Session", "Approx. hours (UTC, winter)", "Character"],
                    [
                        [
                            "Sydney",
                            "21:00 – 06:00",
                            "Quiet start of the week; AUD and NZD active",
                        ],
                        [
                            "Tokyo",
                            "00:00 – 09:00",
                            "JPY, AUD and NZD pairs active; ranges often modest",
                        ],
                        [
                            "London",
                            "08:00 – 17:00",
                            "Largest share of global volume; EUR, GBP, CHF very active; gold liquid",
                        ],
                        [
                            "New York",
                            "13:00 – 22:00",
                            "US data and Fed news; USD pairs and gold move strongly",
                        ],
                    ],
                    caption="Exact times vary by source and shift by one hour with daylight saving in each region.",
                ),
                h("The overlaps"),
                *p(
                    "When two sessions are open together, more participants are active, spreads are usually tighter and moves larger. The **London–New York overlap** (about 13:00–17:00 UTC in winter, 12:00–16:00 in summer) is typically the most active period of the day, and many US economic releases (13:30 UTC in winter) arrive inside it.",
                ),
                h("Daylight saving"),
                *p(
                    "The UK and the US move their clocks forward in spring and back in autumn, but not on the same dates, and Japan does not change at all. So the gap between sessions shifts slightly through the year. Rwanda (UTC+2) does not use daylight saving: in winter London opens at 10:00 Kigali time and New York at 15:00.",
                ),
                callout(
                    "tip",
                    "Make sessions personal",
                    "Write down the sessions in your own time zone and plan your trading around one active window rather than watching the screen all day. QuantForg's session reminders (Notifications) can alert you before London or New York opens.",
                ),
                bullets(
                    "Friday after the New York close: liquidity drops before the weekend.",
                    "Sunday evening open (around 21:00–22:00 UTC): prices can gap from Friday's close.",
                    "Daily rollover (around 22:00 UTC): spreads widen for a short time.",
                    "Major holidays: thin markets and unusual moves.",
                    title="Times to be careful",
                ),
                exercise(
                    "You live in Nairobi (UTC+3, no daylight saving). In January, what local time does London open and when does the London–New York overlap start?",
                    "London opens 08:00 UTC = 11:00 in Nairobi. New York opens 13:00 UTC = 16:00 in Nairobi, so the overlap runs from about 16:00 to 20:00 Nairobi time.",
                ),
                mistakes(
                    (
                        "Trading the quiet Asian hours expecting big moves on EUR/USD.",
                        "Match the pair to its active session.",
                    ),
                    (
                        "Forgetting daylight saving changes.",
                        "Check session times twice a year when clocks change.",
                    ),
                ),
                takeaways(
                    "Four main sessions: Sydney, Tokyo, London, New York.",
                    "London has the largest share of volume; the London–New York overlap is usually the busiest time.",
                    "Daylight saving shifts session times; convert to your own time zone.",
                    "Be careful at the weekly open, daily rollover, Friday close and holidays.",
                ),
            ],
            [
                q(
                    "Which session usually has the largest share of FX volume?",
                    ["Sydney", "Tokyo", "London", "None"],
                    2,
                    "London is the largest FX centre by turnover.",
                ),
                q(
                    "Which period is typically the most active of the day?",
                    [
                        "Sydney open",
                        "Tokyo lunchtime",
                        "The London–New York overlap",
                        "Saturday",
                    ],
                    2,
                    "Two major centres open at once, plus US data releases, make the overlap busiest.",
                ),
                q(
                    "In winter, when does New York open in UTC (approximately)?",
                    ["08:00", "13:00", "18:00", "00:00"],
                    1,
                    "New York opens around 13:00 UTC in winter (12:00 in summer).",
                ),
                q(
                    "Why do session times shift during the year?",
                    [
                        "Brokers change them",
                        "Daylight saving changes in some countries",
                        "The market closes in summer",
                        "They never shift",
                    ],
                    1,
                    "UK and US clock changes move session times relative to UTC.",
                ),
                q(
                    "When can prices gap from the previous close?",
                    [
                        "Mid-London session",
                        "At the Sunday evening open",
                        "Every hour",
                        "Never in forex",
                    ],
                    1,
                    "The market is closed over the weekend, so the Sunday open can gap.",
                ),
            ],
        ),
    ],
}

M8 = {
    "key": "participants",
    "title": "Market participants",
    "summary": "Who is on the other side of your trade, and why they trade.",
    "lessons": [
        lesson(
            "who-trades",
            "Who trades forex and why",
            12,
            [
                "Name the main groups of market participants.",
                "Explain what each group wants from the market.",
                "Understand why retail traders are price takers.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a central bank building (for example the Bank of England or European Central Bank) or a press conference room. Landscape, licensed.",
                ),
                diagram(
                    "participants",
                    "Main groups in the FX market and what drives them.",
                    "Diagram with six groups around the market: central banks, dealing banks, asset managers and hedge funds, corporations, brokers, and retail traders, each with its main motive.",
                ),
                table(
                    ["Participant", "Main motive", "Impact"],
                    [
                        [
                            "Central banks",
                            "Price stability, managing reserves, policy",
                            "Interest-rate decisions and interventions can move currencies sharply",
                        ],
                        [
                            "Dealing banks",
                            "Making markets, serving clients",
                            "Provide most liquidity and prices",
                        ],
                        [
                            "Asset managers, pension funds",
                            "Investing abroad, hedging",
                            "Large, steady flows",
                        ],
                        [
                            "Hedge funds",
                            "Profit from views on economies and markets",
                            "Can drive fast moves",
                        ],
                        [
                            "Corporations",
                            "Paying and receiving foreign currency, hedging",
                            "Business-driven flows",
                        ],
                        [
                            "Retail brokers and traders",
                            "Speculation",
                            "A small share of total volume; price takers",
                        ],
                    ],
                ),
                *p(
                    "As a retail trader you are a **price taker**: you accept the prices offered to you and your orders are too small to move the market. Large institutions can move prices, especially when liquidity is thin. Understanding this keeps your expectations realistic: your edge will not come from size or speed, but from patience, discipline and risk control.",
                ),
                callout(
                    "pro",
                    "Central banks are the biggest single influence",
                    "Interest-rate decisions from the US Federal Reserve, the European Central Bank, the Bank of England and the Bank of Japan are among the most important events on the economic calendar. Even a change of wording in their statements can move currencies and gold.",
                ),
                exercise(
                    "Why might a large Japanese exporter be a big seller of USD/JPY at the end of the month, regardless of what the charts show?",
                    "It earns dollars from foreign sales and must convert them into yen to pay wages and costs in Japan. That is a business flow (selling USD, buying JPY), not a market view.",
                ),
                mistakes(
                    (
                        "Believing 'smart money' is always right and always hunting your stop.",
                        "Institutions have many motives, including hedging and business needs. Focus on your own risk, not on stories about who is against you.",
                    ),
                ),
                takeaways(
                    "Central banks, dealing banks, investors, hedge funds, companies and retail traders all trade FX for different reasons.",
                    "Most volume has a business or investment purpose.",
                    "Retail traders are price takers; their edge comes from discipline and risk control.",
                ),
            ],
            [
                q(
                    "Which participant sets interest rates?",
                    ["Retail brokers", "Central banks", "Hedge funds", "Exporters"],
                    1,
                    "Monetary policy is set by central banks.",
                ),
                q(
                    "What does 'price taker' mean?",
                    [
                        "You set the market price",
                        "You accept offered prices and your orders don't move the market",
                        "You never pay spreads",
                        "You only trade at night",
                    ],
                    1,
                    "Retail orders are small relative to the market.",
                ),
                q(
                    "A company hedging future payments in euros is mainly motivated by…",
                    [
                        "Speculation",
                        "Business risk management",
                        "Central bank policy",
                        "Social media",
                    ],
                    1,
                    "Hedging protects business margins from currency moves.",
                ),
                q(
                    "Who provides most of the liquidity in FX?",
                    [
                        "Retail traders",
                        "Large dealing banks",
                        "Tourists",
                        "Governments only",
                    ],
                    1,
                    "Dealing banks quote prices and make markets.",
                ),
            ],
        ),
    ],
}

M9 = {
    "key": "market-direction",
    "title": "Bullish, bearish and sideways markets",
    "summary": "Reading direction on a chart for the first time.",
    "lessons": [
        lesson(
            "trends-and-ranges",
            "Uptrends, downtrends and ranges",
            14,
            [
                "Recognise an uptrend, a downtrend and a range on a chart.",
                "Use swing highs and lows to describe market direction.",
                "Explain why direction changes how you would trade.",
            ],
            [
                *p(
                    "Markets move in three basic states. In a **bullish** market (uptrend) price makes higher highs and higher lows. In a **bearish** market (downtrend) it makes lower highs and lower lows. In a **sideways** market (range) it moves between a ceiling and a floor without clear progress.",
                ),
                diagram(
                    "trend-types",
                    "The three market states, drawn with swing points.",
                    "Three small line charts: an uptrend with higher highs and higher lows labelled HH and HL, a downtrend with lower highs and lower lows labelled LH and LL, and a sideways range between two horizontal lines.",
                ),
                chart(
                    "uptrend",
                    "Illustrative chart: an uptrend. Each pullback stops above the previous low.",
                    "Candlestick chart rising from left to right with three higher lows marked and a rising trendline.",
                ),
                h("Swing highs and lows"),
                *p(
                    "A **swing high** is a peak with lower prices on both sides; a **swing low** is a trough with higher prices on both sides. Joining them shows the structure. As long as an uptrend keeps making higher lows, the structure is intact; a clear break below the last higher low is the first warning that the trend may be changing.",
                ),
                chart(
                    "range",
                    "Illustrative chart: a range. Price keeps turning near the same ceiling and floor.",
                    "Candlestick chart moving sideways between a horizontal resistance line at the top and a support line at the bottom.",
                ),
                table(
                    ["State", "Structure", "Common approach"],
                    [
                        [
                            "Uptrend",
                            "Higher highs, higher lows",
                            "Look for buying opportunities on pullbacks",
                        ],
                        [
                            "Downtrend",
                            "Lower highs, lower lows",
                            "Look for selling opportunities on rallies",
                        ],
                        [
                            "Range",
                            "Repeated highs and lows near the same levels",
                            "Buy near the floor, sell near the ceiling, or wait for a breakout",
                        ],
                    ],
                    caption="Approaches, not rules. Every method needs a stop loss and testing.",
                ),
                callout(
                    "key",
                    "Direction depends on the timeframe",
                    "A pair can be in an uptrend on the daily chart and a downtrend on the 15-minute chart. Always say which timeframe you mean. Many traders read direction on a higher timeframe and time entries on a lower one.",
                ),
                exercise(
                    "Swing lows: 1.0700, 1.0740, 1.0790. Swing highs: 1.0820, 1.0860, 1.0910. What is the trend, and what price would first warn that it might be ending?",
                    "Higher highs and higher lows: an uptrend. A break below the most recent higher low (1.0790) would be the first warning.",
                ),
                mistakes(
                    (
                        "Calling a trend from two candles.",
                        "Use swing points; a trend needs a sequence of higher or lower highs and lows.",
                    ),
                    (
                        "Fighting a strong trend because price 'looks too high'.",
                        "Price can stay high; trade with structure or wait.",
                    ),
                ),
                takeaways(
                    "Uptrend: higher highs and lows. Downtrend: lower highs and lows. Range: sideways between levels.",
                    "Swing highs and lows define structure.",
                    "Direction is timeframe-specific.",
                ),
            ],
            [
                q(
                    "An uptrend is defined by…",
                    [
                        "Lower highs and lower lows",
                        "Higher highs and higher lows",
                        "One big green candle",
                        "Price above 1.0000",
                    ],
                    1,
                    "Rising structure means higher highs and higher lows.",
                ),
                q(
                    "What is a swing low?",
                    [
                        "Any red candle",
                        "A trough with higher prices on both sides",
                        "The lowest price of the year",
                        "The spread",
                    ],
                    1,
                    "Swing points mark local turning points.",
                ),
                q(
                    "In a range, price…",
                    [
                        "Rises steadily",
                        "Moves between a ceiling and a floor",
                        "Never moves",
                        "Always breaks up",
                    ],
                    1,
                    "A range has repeated turns near the same levels.",
                ),
                q(
                    "What first warns that an uptrend may be ending?",
                    [
                        "A higher high",
                        "A clear break below the last higher low",
                        "A green candle",
                        "Monday's open",
                    ],
                    1,
                    "Losing the last higher low breaks the rising structure.",
                ),
                q(
                    "Why mention the timeframe when describing a trend?",
                    [
                        "It doesn't matter",
                        "Different timeframes can show different directions",
                        "Brokers require it",
                        "To calculate spread",
                    ],
                    1,
                    "The daily and 15-minute charts can disagree.",
                ),
            ],
        ),
        lesson(
            "first-chart",
            "Reading your first chart",
            14,
            [
                "Name the parts of a candlestick: open, high, low, close.",
                "Tell bullish from bearish candles.",
                "Choose a timeframe and understand what each candle represents.",
            ],
            [
                *p(
                    "Most traders read price with **candlestick charts**. Each candle shows four prices for one period of time: where price opened, the highest and lowest it reached, and where it closed.",
                ),
                diagram(
                    "candle-anatomy",
                    "Anatomy of bullish and bearish candles.",
                    "Two candles: a green bullish candle with the open at the bottom of the body and close at the top, and a red bearish candle with the open at the top and close at the bottom; wicks show the high and low.",
                ),
                bullets(
                    "**Body:** the range between open and close.",
                    "**Wicks (shadows):** the extremes reached above and below the body.",
                    "**Bullish candle** (often green): close above open.",
                    "**Bearish candle** (often red): close below open.",
                ),
                chart(
                    "candles-basic",
                    "Illustrative chart: each candle is one hour of price action.",
                    "A short candlestick chart with a mix of green and red candles and one long upper wick labelled 'rejected higher prices'.",
                ),
                h("Timeframes"),
                table(
                    ["Timeframe", "Each candle =", "Often used for"],
                    [
                        [
                            "M1, M5, M15",
                            "1, 5 or 15 minutes",
                            "Precise entries, scalping",
                        ],
                        ["H1, H4", "1 or 4 hours", "Day trading and swing timing"],
                        ["D1", "1 day", "Main direction, swing trading"],
                        ["W1", "1 week", "Big-picture structure"],
                    ],
                ),
                *p(
                    "Lower timeframes show more detail and more noise. Higher timeframes are slower and clearer. Beginners usually learn more from H1, H4 and D1 than from the one-minute chart.",
                ),
                callout(
                    "tip",
                    "What a long wick tells you",
                    "A long upper wick means price traded higher during the period but was pushed back down before the close: sellers rejected those prices. A long lower wick shows buyers rejecting lower prices. Wicks are clues, not signals by themselves.",
                ),
                exercise(
                    "An H1 candle opens at 2,350.00, trades up to 2,356.40, down to 2,348.80 and closes at 2,349.20. Is it bullish or bearish, and how large are the body and the upper wick?",
                    "Close (2,349.20) is below open (2,350.00): bearish. Body = $0.80. Upper wick = high − open = 2,356.40 − 2,350.00 = $6.40, a strong rejection of higher prices.",
                ),
                mistakes(
                    (
                        "Judging a candle before it closes.",
                        "A candle's shape can change completely until its period ends.",
                    ),
                    (
                        "Starting on the 1-minute chart.",
                        "Begin with H1–D1 to see structure clearly.",
                    ),
                ),
                takeaways(
                    "A candle shows open, high, low and close for one period.",
                    "Bullish: close above open. Bearish: close below open.",
                    "Wicks show prices that were reached but rejected.",
                    "Higher timeframes are clearer; lower ones are noisier.",
                ),
            ],
            [
                q(
                    "What four prices does a candle show?",
                    [
                        "Bid, ask, spread, swap",
                        "Open, high, low, close",
                        "Entry, stop, target, lot",
                        "Daily, weekly, monthly, yearly",
                    ],
                    1,
                    "OHLC: open, high, low, close.",
                ),
                q(
                    "A candle closes above where it opened. It is…",
                    ["Bearish", "Bullish", "Neutral by definition", "Invalid"],
                    1,
                    "Close above open = bullish.",
                ),
                q(
                    "What does a long upper wick suggest?",
                    [
                        "Buyers pushed price up and held it",
                        "Higher prices were reached but rejected before the close",
                        "The market was closed",
                        "A data error",
                    ],
                    1,
                    "Price traded up but was pushed back down.",
                ),
                q(
                    "On an H4 chart, each candle represents…",
                    ["4 minutes", "4 hours", "4 days", "4 trades"],
                    1,
                    "H4 = four hours per candle.",
                ),
                q(
                    "Open 1.0850, close 1.0838. The body is…",
                    ["12 pips, bearish", "12 pips, bullish", "1.2 pips", "120 pips"],
                    0,
                    "1.0850 − 1.0838 = 0.0012 = 12 pips; close below open = bearish.",
                ),
            ],
        ),
    ],
}

M10 = {
    "key": "terms-and-first-steps",
    "title": "Forex terminology and first steps",
    "summary": "The vocabulary you'll use every day, and how to start safely.",
    "lessons": [
        lesson(
            "glossary",
            "Essential forex vocabulary",
            12,
            [
                "Use the core trading vocabulary correctly.",
                "Know the order types you will meet in your platform.",
            ],
            [
                *p(
                    "Trading has its own language. This lesson collects the words you have met so far and adds the ones you'll see every day in your platform. Keep it open as a reference.",
                ),
                terms(
                    (
                        "Base / quote currency",
                        "First / second currency in a pair; price = quote per one base.",
                    ),
                    ("Bid / ask", "Price you sell at / price you buy at."),
                    ("Spread", "Ask − bid; a cost on each trade."),
                    ("Pip / pipette", "0.0001 (0.01 for JPY) / one tenth of a pip."),
                    ("Point", "Smallest price step in MT5 (e.g. 0.00001 or 0.01)."),
                    ("Lot", "Position size: 1.00 = 100,000 units (100 oz for gold)."),
                    ("Long / short", "Buy expecting a rise / sell expecting a fall."),
                    ("Leverage", "Position value relative to margin (e.g. 1:30)."),
                    (
                        "Margin / free margin",
                        "Deposit for open trades / what's left for new ones.",
                    ),
                    ("Equity", "Balance plus open profit or loss."),
                    (
                        "Margin call / stop out",
                        "Warning / forced closing when margin level is too low.",
                    ),
                    ("Market order", "Buy or sell now at the best available price."),
                    (
                        "Pending order",
                        "An order that triggers only if price reaches a level.",
                    ),
                    (
                        "Buy limit / sell limit",
                        "Buy below / sell above the current price.",
                    ),
                    (
                        "Buy stop / sell stop",
                        "Buy above / sell below the current price.",
                    ),
                    (
                        "Stop loss (SL)",
                        "Order that closes a losing trade at a chosen level.",
                    ),
                    (
                        "Take profit (TP)",
                        "Order that closes a winning trade at a chosen level.",
                    ),
                    ("Slippage", "Difference between expected and actual fill price."),
                    (
                        "Swap",
                        "Overnight financing charged or paid for positions held past rollover.",
                    ),
                    ("Volatility", "How much and how fast prices move."),
                    ("Liquidity", "How easily you can trade without moving the price."),
                    ("Drawdown", "Fall from a peak in account equity."),
                    (
                        "Risk-reward ratio",
                        "Potential loss compared with potential gain on a trade.",
                    ),
                ),
                diagram(
                    "order-types",
                    "Where each pending order sits relative to the current price.",
                    "Price ladder with the current price in the middle; buy stop and sell limit above it, buy limit and sell stop below it.",
                ),
                exercise(
                    "EUR/USD is at 1.0850. You want to buy only if price breaks above 1.0900. Which order do you use?",
                    "A buy stop at 1.0900 (buy above the current price).",
                ),
                exercise(
                    "Gold is at 2,360. You want to buy if it dips to 2,340. Which order?",
                    "A buy limit at 2,340 (buy below the current price).",
                ),
                callout(
                    "warning",
                    "A stop loss is not a guarantee",
                    "In fast markets or over a weekend gap, a stop loss can be filled at a worse price than you set. Guaranteed stops exist with some brokers for an extra fee.",
                ),
                takeaways(
                    "Know the vocabulary before you trade real money.",
                    "Limit orders buy lower / sell higher than the current price; stop orders buy higher / sell lower.",
                    "Stop losses can slip in fast markets and gaps.",
                ),
            ],
            [
                q(
                    "Which order buys below the current price?",
                    ["Buy stop", "Buy limit", "Sell stop", "Market order"],
                    1,
                    "A buy limit waits for a lower price.",
                ),
                q(
                    "Which order sells below the current price (e.g. on a breakdown)?",
                    ["Sell limit", "Sell stop", "Buy limit", "Take profit"],
                    1,
                    "A sell stop triggers when price falls to the level.",
                ),
                q(
                    "What is equity?",
                    [
                        "Balance only",
                        "Balance plus open profit or loss",
                        "Used margin",
                        "Leverage",
                    ],
                    1,
                    "Equity includes open trades' profit or loss.",
                ),
                q(
                    "What is a swap?",
                    [
                        "A broker bonus",
                        "Overnight financing for positions held past rollover",
                        "The spread",
                        "A type of candle",
                    ],
                    1,
                    "Swaps are charged or paid when positions are held overnight.",
                ),
                q(
                    "Is a normal stop loss always filled at exactly your price?",
                    [
                        "Yes, always",
                        "No; it can slip in fast markets and gaps",
                        "Only on Mondays",
                        "Only for gold",
                    ],
                    1,
                    "Stops become market orders when triggered and can fill at worse prices.",
                ),
            ],
        ),
        lesson(
            "starting-safely",
            "Starting safely: risk, demo and scams",
            15,
            [
                "Understand the real odds faced by retail traders.",
                "Set up a safe learning path: demo, small size, journal.",
                "Recognise the most common forex scams.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a person studying charts on a laptop with a notebook (trading journal) on a desk; calm, realistic, no visible brand logos. Landscape, licensed.",
                ),
                *p(
                    "You now understand how the market works. Before risking money, it is worth being clear about the odds. Regulators in Europe found that **74-89% of retail accounts trading CFDs, including forex, lose money**. Brokers in the EU and UK must show their own percentage on their websites. Losing is the normal outcome for unprepared traders, mainly because of oversized positions, no plan, and emotional decisions.",
                ),
                callout(
                    "warning",
                    "Only trade money you can afford to lose",
                    "Never trade with rent, school fees, borrowed money or savings you need. Leverage means you can lose your deposit quickly.",
                ),
                h("A safe learning path"),
                steps(
                    "Learn the foundations (this course) and the Risk Management course before anything else.",
                    "Open a **demo account** and practise placing orders, stops and targets until it is automatic.",
                    "Write a simple trading plan: which pairs, which session, what setup, how much you risk (for example 1% per trade).",
                    "Keep a **journal** of every trade: why you entered, where your stop was, what happened, how you felt.",
                    "Only after weeks of following your plan on demo, move to a small live account at the smallest size (0.01 lot).",
                    "Increase size slowly, and only when your journal shows you follow your rules.",
                    title="From zero to your first live trade",
                ),
                h("How to spot a scam"),
                table(
                    ["Red flag", "Why it's a problem"],
                    [
                        [
                            "Guaranteed or fixed monthly returns",
                            "No legitimate trading has guaranteed returns",
                        ],
                        [
                            "'Send me money and I'll trade for you'",
                            "Unlicensed account management; money often disappears",
                        ],
                        [
                            "Pressure to deposit quickly or recruit friends",
                            "Classic signs of Ponzi or pyramid schemes",
                        ],
                        [
                            "Unregulated broker or a licence you cannot verify",
                            "No protection if they refuse withdrawals",
                        ],
                        [
                            "Screenshots of big profits as 'proof'",
                            "Easily faked; real results come from verified broker statements",
                        ],
                        [
                            "Signal groups selling 'sure trades'",
                            "No one can know the market's next move",
                        ],
                    ],
                ),
                callout(
                    "key",
                    "Verify, then trust",
                    "Check every broker and every 'manager' on the regulator's public register. Use only official websites and apps, enable two-factor authentication, and never share your trading password. QuantForg never asks for your master (trading) password: account syncing uses a read-only investor password or a connection key you control, and the robot can be paused at any time.",
                ),
                exercise(
                    "Someone on WhatsApp offers to 'double your money in a month' if you send $500 to their account so they can trade for you. List three red flags.",
                    "A promised fixed return; sending money to a person rather than your own regulated broker account; pressure and unrealistic profits. It is very likely a scam.",
                ),
                mistakes(
                    (
                        "Going live after a few lucky demo trades.",
                        "Look for consistency in following your plan over many trades, not a few wins.",
                    ),
                    (
                        "Skipping the journal.",
                        "Without records you can't learn from mistakes.",
                    ),
                ),
                takeaways(
                    "Most retail leveraged traders lose money; preparation and risk control are essential.",
                    "Practise on demo, write a plan, journal every trade, start live small.",
                    "Guaranteed returns and 'send me money' offers are red flags.",
                    "Verify brokers on the regulator's register.",
                ),
                sources(
                    ESMA,
                    (
                        "ASIC MoneySmart: Forex trading",
                        "https://moneysmart.gov.au/complex-investment-products/forex-trading",
                    ),
                ),
            ],
            [
                q(
                    "According to ESMA's analysis, what share of retail CFD accounts typically lose money?",
                    ["5-10%", "25-30%", "74-89%", "100%"],
                    2,
                    "National regulators' data showed 74-89% of retail CFD accounts typically lose money.",
                ),
                q(
                    "What should come before trading real money?",
                    [
                        "Buying a signal group",
                        "Practising on demo with a written plan and journal",
                        "Maximum leverage",
                        "Borrowing money",
                    ],
                    1,
                    "A demo, a plan and a journal build skill without risking capital.",
                ),
                q(
                    "Which is a red flag for a scam?",
                    [
                        "A regulated broker with a verifiable licence",
                        "Guaranteed monthly returns",
                        "Negative balance protection",
                        "A demo account",
                    ],
                    1,
                    "No legitimate trading guarantees returns.",
                ),
                q(
                    "What size should a first live account start with?",
                    [
                        "1.00 lot",
                        "The maximum the platform allows",
                        "The smallest size, such as 0.01 lot",
                        "Whatever a signal group suggests",
                    ],
                    2,
                    "Start tiny; increase only when your journal shows discipline.",
                ),
                q(
                    "Where should you verify a broker's licence?",
                    [
                        "On the broker's own banner",
                        "On the regulator's public register",
                        "In a WhatsApp group",
                        "It's not necessary",
                    ],
                    1,
                    "Only the regulator's register is reliable.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Forex Fundamentals",
    "duration_min": 30,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "This exam covers every module of the course: how the market works, pairs and quotes, pips and pip value, lots, leverage and margin, sessions, participants, market direction, vocabulary and safe practice. You need **80%** to pass. You can retake it as many times as you need; read the explanations after each attempt.",
        ),
        callout(
            "tip",
            "Before you start",
            "Have a calculator ready. Pip value: $10 per standard lot for USD-quoted pairs; gold: $100 per $1 move per 100-oz lot.",
        ),
    ],
    "quiz": [
        q(
            "Forex is best described as…",
            [
                "A central exchange",
                "A global over-the-counter market",
                "A stock index",
                "A crypto platform",
            ],
            1,
            "Forex is decentralised and traded over the counter.",
        ),
        q(
            "In USD/CAD 1.3600, what does one US dollar cost?",
            [
                "1.36 Canadian dollars",
                "0.736 Canadian dollars",
                "136 Canadian dollars",
                "1.36 euros",
            ],
            0,
            "One unit of base (USD) costs 1.3600 of the quote (CAD).",
        ),
        q(
            "EUR/USD bid 1.09010, ask 1.09024. The spread is…",
            ["0.14 pip", "1.4 pips", "14 pips", "140 pips"],
            1,
            "0.00014 = 1.4 pips.",
        ),
        q(
            "You buy at the…",
            ["Bid", "Ask", "Close", "Low"],
            1,
            "Buying is at the ask.",
        ),
        q(
            "EUR/USD moves from 1.08250 to 1.08730. How many pips?",
            ["4.8", "48", "480", "0.48"],
            1,
            "0.00480 ÷ 0.0001 = 48 pips.",
        ),
        q(
            "USD/JPY moves from 148.20 to 147.55. How many pips?",
            ["6.5", "65", "650", "0.65"],
            1,
            "0.65 ÷ 0.01 = 65 pips (down).",
        ),
        q(
            "Pip value of 0.30 lot GBP/USD (USD account)?",
            ["$0.30", "$3", "$30", "$300"],
            1,
            "$10 × 0.30 = $3.",
        ),
        q(
            "You sell 0.20 lot EUR/USD at 1.0900 and close at 1.0875. Result?",
            ["−$50", "+$50", "+$5", "+$500"],
            1,
            "Short gains 25 pips × $2 = +$50.",
        ),
        q(
            "You buy 0.10 lot of gold at 2,300 and close at 2,291. Result?",
            ["−$9", "−$90", "−$900", "+$90"],
            1,
            "−$9 × 10 oz = −$90.",
        ),
        q(
            "One standard lot is…",
            ["1,000 units", "10,000 units", "100,000 units", "1,000,000 units"],
            2,
            "Standard lot = 100,000 units.",
        ),
        q(
            "EUR/USD 1.0800, 0.50 lot, leverage 1:30. Margin required?",
            ["$180", "$1,800", "$18,000", "$540"],
            1,
            "50,000 × 1.08 = $54,000; ÷ 30 = $1,800.",
        ),
        q(
            "Equity $1,200, used margin $800. Margin level?",
            ["66%", "150%", "40%", "960%"],
            1,
            "1,200 ÷ 800 × 100 = 150%.",
        ),
        q(
            "What does leverage magnify?",
            [
                "Only profits",
                "Only losses",
                "Both gains and losses relative to your account",
                "The spread",
            ],
            2,
            "Leverage scales exposure, so both directions are magnified.",
        ),
        q(
            "The busiest period of the trading day is usually…",
            ["Sydney open", "Tokyo lunch", "London–New York overlap", "Sunday evening"],
            2,
            "Two major centres overlap and US data is released.",
        ),
        q(
            "Which pair is an exotic?",
            ["EUR/USD", "GBP/JPY", "USD/ZAR", "AUD/NZD"],
            2,
            "USD/ZAR includes an emerging-market currency.",
        ),
        q(
            "A downtrend shows…",
            [
                "Higher highs and higher lows",
                "Lower highs and lower lows",
                "Flat highs and lows",
                "Only red candles",
            ],
            1,
            "Falling structure.",
        ),
        q(
            "A bearish candle…",
            [
                "Closes above its open",
                "Closes below its open",
                "Has no wicks",
                "Only appears on Fridays",
            ],
            1,
            "Close below open.",
        ),
        q(
            "Which order buys above the current price?",
            ["Buy limit", "Buy stop", "Sell stop", "Sell limit"],
            1,
            "A buy stop triggers on a rise.",
        ),
        q(
            "Which is a red flag for a scam?",
            [
                "Verifiable regulation",
                "Guaranteed returns",
                "Demo accounts",
                "Two-factor authentication",
            ],
            1,
            "No legitimate trading guarantees returns.",
        ),
        q(
            "What is the best first step before trading live?",
            [
                "Use maximum leverage",
                "Practise on demo with a plan and a journal",
                "Join a signal group",
                "Borrow money",
            ],
            1,
            "Build skill and habits without risking capital.",
        ),
    ],
}
