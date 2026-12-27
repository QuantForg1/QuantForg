# ruff: noqa: E501, RUF001
"""Course 4: Technical Analysis Masterclass (Intermediate path)."""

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
    steps,
    table,
    takeaways,
)

M1 = {
    "key": "levels",
    "title": "Support, resistance and trendlines",
    "summary": "Draw the levels that matter and understand why they work.",
    "lessons": [
        lesson(
            "support-resistance",
            "Support and resistance",
            14,
            [
                "Identify support and resistance zones on any timeframe.",
                "Explain why levels can hold and why they break.",
                "Use role reversal (resistance becoming support).",
            ],
            [
                photo(
                    "hero",
                    "Photo of a large monitor showing a clean candlestick chart with horizontal levels marked; dark professional desk setting, no logos. Landscape, licensed.",
                ),
                *p(
                    "**Support** is a price area where falling prices have repeatedly stopped and turned up: buyers stepped in. **Resistance** is an area where rising prices have repeatedly stopped and turned down: sellers stepped in.",
                    "Levels work because many traders watch the same prices. Orders gather there: buyers waiting to buy a dip, sellers taking profit, stop losses just beyond. Those orders can turn price, or, once they are used up, let it break through quickly.",
                ),
                h("Zones, not thin lines"),
                *p(
                    "Price rarely turns at exactly the same point twice. Mark a **zone** that covers the candle bodies and most wicks of the turning points. On EUR/USD a 1-hour zone might be 5–15 pips wide; on gold it might be $3–8.",
                ),
                bullets(
                    "Several touches, especially sharp rejections.",
                    "Visible on higher timeframes (daily and 4-hour beat 5-minute).",
                    "Round numbers such as 1.1000 or 2,400.00.",
                    "Previous day, week and month highs and lows.",
                    title="What makes a level stronger",
                ),
                diagram(
                    "sr-flip",
                    "Role reversal: a broken resistance level often acts as support on the retest.",
                    "Price is rejected twice at a level, breaks above it, then pulls back to the same level and bounces, using it as support.",
                ),
                chart(
                    "range",
                    "Illustrative chart: a range between support and resistance.",
                    "Price moves sideways between a floor and a ceiling several times.",
                ),
                example(
                    "Planning a trade at support",
                    [
                        "EUR/USD support zone 1.08350–1.08420, touched three times.",
                        "Price falls back to 1.08430 and forms a bullish rejection candle.",
                    ],
                    [
                        "Entry: buy at 1.08450 after the rejection candle closes.",
                        "Stop: below the zone plus buffer at 1.08320 → 13 pips.",
                        "Target: the range top at 1.08750 → 30 pips.",
                        "Reward-to-risk = 30 ÷ 13 ≈ 2.3.",
                    ],
                    "A defined level gives a clear entry, invalidation and target.",
                ),
                exercise(
                    "Resistance at 2,380–2,384 on gold has rejected price three times. Price breaks above and closes at 2,392, then pulls back to 2,385. What might the old resistance zone now act as, and where would a buy's stop go?",
                    "It may act as support (role reversal). A stop could go below the zone with a buffer, e.g. around 2,377–2,378.",
                ),
                mistakes(
                    (
                        "Drawing dozens of lines on every small turn.",
                        "Keep the few levels that are clear on higher timeframes.",
                    ),
                    (
                        "Expecting a level to hold forever.",
                        "Every touch uses up orders; repeated tests often end in a break.",
                    ),
                ),
                takeaways(
                    "Support and resistance are zones where orders gather.",
                    "Higher timeframe levels, round numbers and old highs/lows matter most.",
                    "Broken levels often switch roles on a retest.",
                ),
            ],
            [
                q(
                    "Support is where…",
                    [
                        "Sellers repeatedly stopped a rise",
                        "Buyers repeatedly stopped a fall",
                        "Spreads widen",
                        "Volume is zero",
                    ],
                    1,
                    "Support is where falling prices found buyers.",
                ),
                q(
                    "Levels are better drawn as…",
                    ["Exact single-pip lines", "Zones", "Diagonal only", "Random"],
                    1,
                    "Turning points vary; zones capture them.",
                ),
                q(
                    "After resistance breaks, it often…",
                    [
                        "Disappears",
                        "Acts as support on a retest",
                        "Becomes a trendline",
                        "Doubles",
                    ],
                    1,
                    "Role reversal is common.",
                ),
                q(
                    "Stop 15 pips, target 45 pips. Reward-to-risk?",
                    ["1:1", "2:1", "3:1", "45:1"],
                    2,
                    "45 ÷ 15 = 3.",
                ),
            ],
        ),
        lesson(
            "trendlines-channels",
            "Trendlines and channels",
            12,
            [
                "Draw valid trendlines and channels.",
                "Use trendline breaks as information, not automatic signals.",
            ],
            [
                *p(
                    "An uptrend line connects two or more **higher lows**; a downtrend line connects **lower highs**. The more touches and the longer the line, the more traders watch it. A parallel line through the opposite swings creates a **channel**.",
                ),
                steps(
                    "Start from a clear swing low (uptrend) or swing high (downtrend).",
                    "Connect to the next valid swing; do not cut through candle bodies.",
                    "Wait for a third touch before treating the line as confirmed.",
                    "Draw a parallel line through the opposite swing to form a channel.",
                    title="Drawing a trendline",
                ),
                chart(
                    "uptrend",
                    "Illustrative chart: an uptrend with a rising trendline under the higher lows.",
                    "Candles rising with higher lows connected by a dashed line.",
                ),
                callout(
                    "key",
                    "A break is a warning, not a reversal",
                    "When price closes through a trendline, the trend may be slowing or turning, or it may just be going sideways. Look for a change in structure (a lower low in an uptrend) before calling a reversal.",
                ),
                example(
                    "Channel targets",
                    [
                        "GBP/USD uptrend channel: lower line now at 1.2650, upper line at 1.2760.",
                        "Price bounces from the lower line at 1.2655.",
                    ],
                    [
                        "Channel width ≈ 1.2760 − 1.2650 = 110 pips.",
                        "A buy near 1.2660 with stop below the line at 1.2630 risks 30 pips.",
                        "Target near the upper line, about 1.2750 → 90 pips.",
                    ],
                    "Reward-to-risk about 3:1, if the channel continues to hold.",
                ),
                exercise(
                    "An uptrend line has three touches. Price closes below it but makes no lower low yet. What do you conclude?",
                    "The trend may be weakening, but structure is not broken. Reduce new buying or wait; a lower low would confirm a change.",
                ),
                mistakes(
                    (
                        "Redrawing the line every time price breaks it.",
                        "Accept the break; draw a new line only from new swings.",
                    ),
                ),
                takeaways(
                    "Uptrend lines join higher lows; downtrend lines join lower highs.",
                    "Three touches confirm a line; channels add a target.",
                    "Breaks warn of change; structure confirms it.",
                ),
            ],
            [
                q(
                    "An uptrend line connects…",
                    [
                        "Lower highs",
                        "Higher lows",
                        "Closing prices only",
                        "Random points",
                    ],
                    1,
                    "Higher lows define an uptrend line.",
                ),
                q(
                    "A trendline is usually considered confirmed after…",
                    ["1 touch", "3 touches", "10 touches", "A news event"],
                    1,
                    "Two points draw a line; the third confirms it.",
                ),
                q(
                    "A close through an uptrend line means…",
                    [
                        "Certain reversal",
                        "A warning; check structure",
                        "Buy more",
                        "Nothing",
                    ],
                    1,
                    "Confirmation comes from structure.",
                ),
                q(
                    "A channel adds…",
                    [
                        "Leverage",
                        "A parallel line as a possible target",
                        "A swap",
                        "A spread",
                    ],
                    1,
                    "The opposite line gives a target zone.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "structure",
    "title": "Market structure",
    "summary": "Read trends from swing highs and lows.",
    "lessons": [
        lesson(
            "structure-basics",
            "Swing highs, swing lows and trend changes",
            13,
            [
                "Label swing highs and lows.",
                "Define uptrend, downtrend and range from structure.",
                "Recognise a break of structure.",
            ],
            [
                *p(
                    "A **swing high** is a peak with lower highs on both sides; a **swing low** is a trough with higher lows on both sides. Read them in sequence: higher highs and higher lows (HH, HL) = uptrend; lower highs and lower lows (LH, LL) = downtrend; overlapping highs and lows = range.",
                ),
                diagram(
                    "trend-types",
                    "Uptrend, downtrend and range drawn with swing points.",
                    "Three panels with labels HH, HL, LH and LL and a sideways range.",
                ),
                table(
                    ["Event", "Meaning"],
                    [
                        ["New higher high in an uptrend", "Trend continues"],
                        [
                            "Price breaks below the last higher low",
                            "Uptrend structure broken; possible change",
                        ],
                        ["Lower high then lower low", "Downtrend confirmed"],
                    ],
                ),
                example(
                    "Spotting a change",
                    [
                        "EUR/USD 4-hour: HL 1.0810, HH 1.0890, HL 1.0845, HH 1.0920.",
                        "Price then falls to 1.0830, below the last HL (1.0845).",
                    ],
                    [
                        "The uptrend's last higher low (1.0845) has broken.",
                        "If the next rally fails below 1.0920 (a lower high), the trend has likely turned.",
                    ],
                    "Stop looking for buys; wait for a lower high to consider sells.",
                ),
                callout(
                    "tip",
                    "Timeframe matters",
                    "A 15-minute downtrend can be a pullback inside a daily uptrend. Always state which timeframe's structure you are reading.",
                ),
                exercise(
                    "Highs: 1.2700, 1.2680, 1.2650. Lows: 1.2600, 1.2570, 1.2540. What is the trend?",
                    "Lower highs and lower lows: a downtrend.",
                ),
                mistakes(
                    (
                        "Calling a reversal after one red candle.",
                        "Wait for a structure break and a lower high.",
                    ),
                ),
                takeaways(
                    "HH + HL = uptrend; LH + LL = downtrend; overlap = range.",
                    "Breaking the last swing low/high is the first sign of change.",
                    "Always name the timeframe.",
                ),
            ],
            [
                q(
                    "Higher highs and higher lows describe…",
                    ["A downtrend", "An uptrend", "A range", "A gap"],
                    1,
                    "That is the definition of an uptrend.",
                ),
                q(
                    "An uptrend's structure breaks when price…",
                    [
                        "Makes a higher high",
                        "Breaks below the last higher low",
                        "Touches a moving average",
                        "Has a doji",
                    ],
                    1,
                    "Losing the last HL is the break.",
                ),
                q(
                    "Overlapping highs and lows suggest…",
                    ["Strong trend", "A range", "A gap", "Low spread"],
                    1,
                    "Sideways structure is a range.",
                ),
                q(
                    "A 15-minute downtrend inside a daily uptrend is often…",
                    ["A reversal", "A pullback", "Impossible", "A gap"],
                    1,
                    "Lower timeframe moves can be higher timeframe pullbacks.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "fibonacci",
    "title": "Fibonacci",
    "summary": "Retracements and extensions to plan entries and targets.",
    "lessons": [
        lesson(
            "fibonacci-tools",
            "Fibonacci retracements and extensions",
            13,
            [
                "Draw a retracement from swing low to swing high.",
                "Calculate retracement prices by hand.",
                "Use extensions for targets.",
            ],
            [
                *p(
                    "Fibonacci retracement levels (23.6%, 38.2%, 50%, 61.8%, 78.6%) mark how much of a move has been given back. Traders use them to find pullback zones in a trend. 50% is not a Fibonacci ratio but is widely watched.",
                    "Fibonacci levels have no magic. They work best when they line up with something else: a support level, a trendline, a round number.",
                ),
                diagram(
                    "fib-levels",
                    "Retracement levels for a move from 1.0800 to 1.1000.",
                    "A rally from 1.0800 to 1.1000 with lines at 38.2 percent 1.09236, 50 percent 1.0900 and 61.8 percent 1.08764.",
                ),
                example(
                    "Calculating retracements",
                    ["Swing low 1.0800, swing high 1.1000. Range = 0.0200 (200 pips)."],
                    [
                        "38.2%: 1.1000 − 0.382 × 0.0200 = 1.1000 − 0.00764 = 1.09236.",
                        "50%: 1.1000 − 0.0100 = 1.0900.",
                        "61.8%: 1.1000 − 0.01236 = 1.08764.",
                    ],
                    "A pullback into 1.0876–1.0924 is the zone many traders watch.",
                ),
                *p(
                    "**Extensions** project beyond the swing for targets. The 127.2% and 161.8% levels are common. For the move above: 161.8% extension of the 200-pip swing measured from the low = 1.0800 + 1.618 × 0.0200 = 1.11236.",
                ),
                exercise(
                    "Gold rallies from 2,300 to 2,400. Where is the 61.8% retracement?",
                    "Range $100. 2,400 − 61.8 = 2,338.20.",
                ),
                mistakes(
                    (
                        "Drawing Fibonacci from random points.",
                        "Use clear swing lows and highs on the timeframe you trade.",
                    ),
                    (
                        "Entering only because price touched 61.8%.",
                        "Wait for confluence and a trigger.",
                    ),
                ),
                takeaways(
                    "Retracement = high − ratio × range (in an uptrend).",
                    "38.2–61.8% is the common pullback zone.",
                    "Fibonacci is strongest when it agrees with other levels.",
                ),
            ],
            [
                q(
                    "Swing 1.2000 to 1.2100. The 50% retracement is…",
                    ["1.2050", "1.2010", "1.2090", "1.2000"],
                    0,
                    "Half of 100 pips below the high.",
                ),
                q(
                    "Swing 1.1000 to 1.1200. 38.2% retracement?",
                    ["1.11236", "1.12764", "1.10764", "1.11000"],
                    0,
                    "1.1200 − 0.382 × 0.0200 = 1.11236.",
                ),
                q(
                    "Fibonacci levels work best…",
                    [
                        "Alone",
                        "With confluence from other levels",
                        "On news only",
                        "On weekends",
                    ],
                    1,
                    "Agreement with other tools adds weight.",
                ),
                q(
                    "Extensions are mainly used for…",
                    ["Stops", "Targets beyond the swing", "Spreads", "Margin"],
                    1,
                    "They project possible targets.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "indicators",
    "title": "Indicators",
    "summary": "Moving averages, RSI and MACD: what they measure and how to use them.",
    "lessons": [
        lesson(
            "moving-averages",
            "Moving averages",
            12,
            [
                "Calculate a simple moving average.",
                "Compare SMA and EMA.",
                "Use MAs for trend direction and dynamic support.",
            ],
            [
                *p(
                    "A **simple moving average (SMA)** is the average close over the last N candles. An **exponential moving average (EMA)** gives more weight to recent closes, so it reacts faster. Common settings: 20, 50 and 200.",
                ),
                example(
                    "5-period SMA",
                    ["Closes: 1.0810, 1.0820, 1.0830, 1.0825, 1.0840."],
                    ["Sum = 5.4125.", "SMA = 5.4125 ÷ 5 = 1.0825."],
                    "The 5-period SMA is 1.0825.",
                ),
                diagram(
                    "ma-cross",
                    "A fast moving average crossing above a slow one as a trend develops.",
                    "Price rising; a fast blue average crosses above a slower orange average and both slope up.",
                ),
                table(
                    ["Use", "How"],
                    [
                        [
                            "Trend filter",
                            "Only buy when price is above a rising 200 MA; only sell below a falling one",
                        ],
                        [
                            "Dynamic support",
                            "In strong trends pullbacks often pause near the 20 or 50 EMA",
                        ],
                        [
                            "Crossovers",
                            "Fast crossing slow signals a possible trend change; lags and whipsaws in ranges",
                        ],
                    ],
                ),
                exercise(
                    "Closes: 2,350, 2,356, 2,348, 2,362. What is the 4-period SMA?",
                    "Sum = 9,416. SMA = 9,416 ÷ 4 = 2,354.",
                ),
                mistakes(
                    (
                        "Trading every crossover.",
                        "Use crossovers only in trending conditions, with structure.",
                    ),
                ),
                takeaways(
                    "SMA = average of N closes; EMA reacts faster.",
                    "Use MAs as a trend filter and dynamic zone, not as a stand-alone system.",
                ),
            ],
            [
                q(
                    "An EMA compared with an SMA of the same length…",
                    [
                        "Reacts more slowly",
                        "Reacts faster to recent prices",
                        "Is identical",
                        "Uses volume",
                    ],
                    1,
                    "Recent prices get more weight.",
                ),
                q(
                    "Closes 10, 12, 14. 3-period SMA?",
                    ["11", "12", "13", "36"],
                    1,
                    "36 ÷ 3 = 12.",
                ),
                q(
                    "A common trend filter is…",
                    [
                        "Buy only above a rising 200 MA",
                        "Buy only on Mondays",
                        "Ignore MAs",
                        "Sell above the MA",
                    ],
                    0,
                    "Trade with the long-term average's direction.",
                ),
                q(
                    "MA crossovers perform worst in…",
                    ["Strong trends", "Ranges", "High volume", "London session"],
                    1,
                    "Ranges create repeated false crosses.",
                ),
            ],
        ),
        lesson(
            "rsi-macd",
            "RSI and MACD",
            14,
            [
                "Read RSI levels and divergence.",
                "Read MACD lines and histogram.",
                "Avoid the classic oscillator mistakes.",
            ],
            [
                *p(
                    "**RSI** (Relative Strength Index, usually 14 periods) measures the speed of recent gains versus losses on a 0–100 scale. RSI = 100 − 100 ÷ (1 + RS), where RS = average gain ÷ average loss. Above 70 is called overbought, below 30 oversold.",
                ),
                diagram(
                    "rsi-zones",
                    "RSI with overbought (70) and oversold (30) zones.",
                    "RSI line rising into the zone above 70, then falling into the zone below 30.",
                ),
                example(
                    "RSI calculation",
                    ["Average gain 0.6, average loss 0.3 over 14 periods."],
                    ["RS = 0.6 ÷ 0.3 = 2.", "RSI = 100 − 100 ÷ 3 = 100 − 33.3 = 66.7."],
                    "RSI 66.7: strong, not yet above 70.",
                ),
                *p(
                    "**Divergence**: price makes a higher high but RSI makes a lower high (bearish divergence), or price makes a lower low while RSI makes a higher low (bullish). It shows momentum fading; it is not a timing signal by itself.",
                    "**MACD** = 12-period EMA minus 26-period EMA. The **signal line** is a 9-period EMA of MACD, and the **histogram** is MACD minus signal. MACD above zero means the faster average is above the slower one (upward momentum).",
                ),
                callout(
                    "warning",
                    "Overbought is not a sell signal",
                    "In a strong uptrend RSI can stay above 70 for a long time. Selling just because RSI is high is one of the most common beginner losses.",
                ),
                exercise(
                    "Price makes a new high at 1.0950 (previous 1.0920); RSI peaks at 64 (previous 72). What is this, and what would you do?",
                    "Bearish divergence. Momentum is fading; tighten management of buys or wait for a structure break before considering sells.",
                ),
                mistakes(
                    (
                        "Selling every RSI reading above 70.",
                        "Use RSI with trend and structure.",
                    ),
                    (
                        "Stacking RSI, Stochastic and MACD.",
                        "They measure similar things; pick one.",
                    ),
                ),
                takeaways(
                    "RSI = 100 − 100 ÷ (1 + RS); 70/30 are common zones.",
                    "Divergence shows fading momentum, not exact timing.",
                    "MACD = EMA12 − EMA26, with a 9-period signal line.",
                ),
            ],
            [
                q("RS = 3. RSI?", ["25", "66.7", "75", "33"], 2, "100 − 100 ÷ 4 = 75."),
                q(
                    "Bearish divergence is…",
                    [
                        "Price higher high, RSI lower high",
                        "Price lower low, RSI lower low",
                        "RSI above 70",
                        "MACD above zero",
                    ],
                    0,
                    "Momentum fails to confirm the new high.",
                ),
                q(
                    "MACD is calculated as…",
                    ["EMA12 − EMA26", "SMA50 − SMA200", "RSI − 50", "High − Low"],
                    0,
                    "Standard MACD settings.",
                ),
                q(
                    "RSI above 70 in a strong uptrend means…",
                    [
                        "Sell now",
                        "Strong momentum; not automatically a sell",
                        "Trend has ended",
                        "Broker error",
                    ],
                    1,
                    "Overbought can persist.",
                ),
            ],
        ),
    ],
}

M5 = {
    "key": "putting-together",
    "title": "Putting it together",
    "summary": "Multi-timeframe analysis and a confluence checklist.",
    "lessons": [
        lesson(
            "multi-timeframe",
            "Multi-timeframe analysis",
            12,
            [
                "Use a higher timeframe for direction and a lower one for timing.",
                "Choose a timeframe set that fits your style.",
            ],
            [
                *p(
                    "Top-down analysis means reading the market from the higher timeframe down: the higher timeframe gives **direction** and major levels, the middle one the **zone**, the lower one the **trigger**. A common ratio is about 4–6 times between timeframes.",
                ),
                diagram(
                    "mtf-stack",
                    "Top-down analysis: direction, zone, trigger.",
                    "Daily chart sets direction, 4-hour chart finds the zone, 1-hour chart gives the entry trigger.",
                ),
                table(
                    ["Style", "Direction", "Zone", "Trigger"],
                    [
                        [
                            "Swing",
                            "Weekly / daily",
                            "Daily / 4-hour",
                            "4-hour / 1-hour",
                        ],
                        [
                            "Day trading",
                            "Daily / 4-hour",
                            "1-hour",
                            "15-minute / 5-minute",
                        ],
                        ["Scalping", "1-hour", "15-minute", "1-minute / 5-minute"],
                    ],
                ),
                example(
                    "A top-down buy",
                    [
                        "Daily: gold in an uptrend (HH, HL), above the rising 50 EMA.",
                        "4-hour: pullback into old resistance-turned-support at 2,340–2,345, also near 50% retracement.",
                        "1-hour: bullish engulfing closes at 2,348.",
                    ],
                    [
                        "Entry 2,348; stop below the zone at 2,337 ($11).",
                        "Target the recent high at 2,381 ($33).",
                        "Reward-to-risk = 33 ÷ 11 = 3.",
                    ],
                    "All three timeframes agree: a high-quality setup.",
                ),
                exercise(
                    "The daily chart is in a downtrend, but the 15-minute chart shows a strong rally. A day trader wants to buy. What is the risk?",
                    "Buying against the higher-timeframe trend: the rally may be a pullback that ends at a 4-hour or daily level. Better to wait for the rally to stall and look for sells, or skip.",
                ),
                mistakes(
                    (
                        "Looking at too many timeframes.",
                        "Use three and give each a job.",
                    ),
                ),
                takeaways(
                    "Higher timeframe = direction; middle = zone; lower = trigger.",
                    "Trade with the higher timeframe unless you have a clear reason not to.",
                ),
            ],
            [
                q(
                    "In top-down analysis the highest timeframe gives…",
                    ["Entry trigger", "Direction", "Spread", "Lot size"],
                    1,
                    "It sets the bias.",
                ),
                q(
                    "A swing trader's trigger timeframe is often…",
                    ["1-minute", "4-hour or 1-hour", "Monthly", "Tick"],
                    1,
                    "See the table.",
                ),
                q(
                    "Daily downtrend, 15-minute rally. A buy is…",
                    [
                        "With the trend",
                        "Against the higher-timeframe trend",
                        "Risk-free",
                        "Required",
                    ],
                    1,
                    "It fights the bigger picture.",
                ),
                q(
                    "Entry 2,348, stop 2,337, target 2,381. R:R?",
                    ["2", "3", "4", "1"],
                    1,
                    "33 ÷ 11 = 3.",
                ),
            ],
        ),
        lesson(
            "confluence-checklist",
            "Confluence and your analysis checklist",
            11,
            [
                "Combine tools into confluence without overloading charts.",
                "Use a written checklist to grade setups.",
            ],
            [
                *p(
                    "**Confluence** means several independent reasons point to the same zone: a higher-timeframe level, a trendline, a Fibonacci level, a moving average. More independent reasons usually mean more traders watching the same area.",
                ),
                table(
                    ["Checklist item", "Points"],
                    [
                        ["Higher-timeframe trend agrees", "2"],
                        ["Price at a clear support/resistance zone", "2"],
                        [
                            "Second tool agrees (Fib 38.2–61.8, trendline or 50 EMA)",
                            "1",
                        ],
                        [
                            "Trigger candle or structure break on the lower timeframe",
                            "1",
                        ],
                        ["Reward-to-risk at least 2:1 to the next level", "1"],
                        ["No high-impact news in the next hour", "1"],
                    ],
                    "Example grading: 7–8 A setup, 5–6 B setup (smaller size), below 5 skip.",
                ),
                example(
                    "Grading a setup",
                    [
                        "Trend agrees (2), at support (2), Fib 61.8% agrees (1), trigger candle (1), R:R 1.5 (0), no news (1)."
                    ],
                    ["Total = 2 + 2 + 1 + 1 + 0 + 1 = 7."],
                    "Score 7: an A setup, though the target could be checked again for R:R.",
                ),
                callout(
                    "tip",
                    "Keep charts clean",
                    "Two or three tools you understand beat ten indicators. Every tool should answer a specific question: direction, location or timing.",
                ),
                exercise(
                    "Score: trend against you (0), at resistance (2), no second tool (0), trigger (1), R:R 3 (1), news in 20 minutes (0). Trade?",
                    "Total 4: below 5, skip it.",
                ),
                mistakes(
                    (
                        "Counting the same idea twice (e.g. two similar oscillators).",
                        "Confluence must come from independent tools.",
                    ),
                ),
                takeaways(
                    "Confluence = independent reasons at the same zone.",
                    "A written checklist keeps grading consistent.",
                    "Clean charts, clear questions.",
                ),
            ],
            [
                q(
                    "Confluence means…",
                    [
                        "Many indicators of the same type",
                        "Independent reasons agreeing on a zone",
                        "High leverage",
                        "Trading every signal",
                    ],
                    1,
                    "Independent agreement adds weight.",
                ),
                q(
                    "A checklist score below your minimum means…",
                    [
                        "Trade bigger",
                        "Skip the trade",
                        "Remove the stop",
                        "Change timeframe until it fits",
                    ],
                    1,
                    "Discipline is skipping weak setups.",
                ),
                q(
                    "Which pair is NOT independent?",
                    [
                        "Support + Fibonacci",
                        "RSI + Stochastic",
                        "Trend + level",
                        "Level + trigger candle",
                    ],
                    1,
                    "Two momentum oscillators measure similar things.",
                ),
                q(
                    "Each tool on your chart should…",
                    [
                        "Look nice",
                        "Answer a specific question",
                        "Be changed daily",
                        "Be hidden",
                    ],
                    1,
                    "Direction, location or timing.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Technical Analysis",
    "duration_min": 30,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers levels, trendlines, structure, Fibonacci, moving averages, RSI, MACD, multi-timeframe analysis and confluence. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Formulas",
            "Retracement = high − ratio × range. SMA = sum ÷ N. RSI = 100 − 100 ÷ (1 + RS). R:R = target distance ÷ stop distance.",
        ),
    ],
    "quiz": [
        q(
            "Resistance is where…",
            [
                "Buyers stop falls",
                "Sellers stop rises",
                "Spreads are zero",
                "News is released",
            ],
            1,
            "Sellers appear at resistance.",
        ),
        q(
            "Levels should be drawn as…",
            ["Zones", "Single exact pips", "Only diagonals", "Moving lines"],
            0,
            "Zones capture real turning areas.",
        ),
        q(
            "Broken resistance often becomes…",
            ["Support", "A gap", "Irrelevant", "A trendline"],
            0,
            "Role reversal.",
        ),
        q(
            "A downtrend line connects…",
            ["Higher lows", "Lower highs", "Closes", "Volumes"],
            1,
            "Lower highs.",
        ),
        q(
            "LH and LL describe…",
            ["Uptrend", "Downtrend", "Range", "Gap"],
            1,
            "Downtrend structure.",
        ),
        q(
            "Uptrend structure breaks when price…",
            ["Makes HH", "Breaks the last HL", "Touches 50 EMA", "Forms a doji"],
            1,
            "Losing the last higher low.",
        ),
        q(
            "Swing 1.3000 to 1.3200. 61.8% retracement?",
            ["1.31236", "1.30764", "1.32000", "1.31000"],
            1,
            "0.618 × 0.0200 = 0.01236; 1.3200 − 0.01236 = 1.30764.",
        ),
        q(
            "Gold 2,200 to 2,300. 50% level?",
            ["2,250", "2,238.20", "2,261.80", "2,200"],
            0,
            "Midpoint.",
        ),
        q("Closes 4, 6, 8, 10. 4-period SMA?", ["6", "7", "8", "28"], 1, "28 ÷ 4 = 7."),
        q(
            "EMA versus SMA:",
            ["EMA slower", "EMA faster", "Same", "EMA uses volume"],
            1,
            "More weight on recent data.",
        ),
        q("RS = 1. RSI?", ["25", "50", "75", "100"], 1, "100 − 100 ÷ 2 = 50."),
        q(
            "Bullish divergence:",
            [
                "Price lower low, RSI higher low",
                "Price higher high, RSI higher high",
                "RSI below 30 only",
                "MACD below zero",
            ],
            0,
            "Momentum improves while price falls.",
        ),
        q(
            "MACD signal line is…",
            ["9-period EMA of MACD", "200 SMA", "RSI 50", "EMA26"],
            0,
            "Standard setting.",
        ),
        q(
            "Higher timeframe's job in top-down analysis:",
            ["Trigger", "Direction", "Spread", "Lot size"],
            1,
            "Direction and major levels.",
        ),
        q(
            "Entry 1.0850, stop 1.0830, target 1.0910. R:R?",
            ["2", "3", "4", "1.5"],
            1,
            "60 ÷ 20 = 3.",
        ),
        q(
            "Confluence needs tools that are…",
            ["Identical", "Independent", "Random", "Hidden"],
            1,
            "Independent agreement.",
        ),
    ],
}

COURSE = {
    "slug": "technical-analysis",
    "version": 1,
    "title": "Technical Analysis Masterclass",
    "subtitle": "Read any chart with levels, structure, Fibonacci and indicators",
    "summary": (
        "Learn to draw the support and resistance that matters, read trend "
        "structure, use trendlines, Fibonacci, moving averages, RSI and MACD "
        "correctly, and combine them with multi-timeframe analysis and a "
        "confluence checklist into a repeatable way of reading charts."
    ),
    "level": "intermediate",
    "path": "intermediate",
    "position": 40,
    "hours": 3.5,
    "theme": "violet",
    "audience": "Traders who know the basics and want a structured, honest way to read charts.",
    "prerequisites": [
        "Forex Fundamentals",
        "Professional Risk Management (recommended)",
    ],
    "outcomes": [
        "Draw support and resistance zones and use role reversal",
        "Draw trendlines and channels correctly",
        "Read market structure and spot trend changes",
        "Calculate Fibonacci retracements and extensions",
        "Use moving averages, RSI and MACD without common mistakes",
        "Run top-down multi-timeframe analysis",
        "Grade setups with a confluence checklist",
    ],
    "modules": [M1, M2, M3, M4, M5],
    "exam": EXAM,
}
