# ruff: noqa: E501, RUF001
"""Extra depth for Course 4: Technical Analysis Masterclass."""

from __future__ import annotations

from app.application.academy.blocks import (
    Block,
    bullets,
    callout,
    example,
    exercise,
    h,
    p,
    steps,
    table,
    terms,
)

EXTRA: dict[str, list[Block | list[Block]]] = {
    "support-resistance": [
        h("Why levels exist: the order-flow view"),
        *p(
            "Think about who is waiting at a level. Traders who sold at 1.0900 and watched price fall to 1.0800 often wish they had bought instead; when price returns to 1.0800 some of them buy. Traders who bought at 1.0800 and saw a profit will add more if it comes back. Sellers who are short from higher prices take profit there. All of that creates demand at the same zone, which is why it can hold.",
            "The same logic explains breaks. Each test uses up some of the waiting orders. When the buyers at a support zone are exhausted, sellers push through, and the stop losses of buyers just below the zone turn into market sell orders. That is why clean breaks often move fast for the first few candles.",
        ),
        h("Grading a level"),
        table(
            ["Quality factor", "Weak level", "Strong level"],
            [
                ["Timeframe", "5-minute only", "Visible on daily and 4-hour"],
                ["Reaction", "Slow drift away", "Sharp rejection with long wicks"],
                [
                    "Touches",
                    "One",
                    "Two or three clean ones (many more can mean it is wearing out)",
                ],
                ["Age", "Formed last hour", "Held for weeks or months"],
                [
                    "Confluence",
                    "Nothing else there",
                    "Round number, previous high/low, Fibonacci or trendline",
                ],
            ],
        ),
        steps(
            "Open the daily chart and mark the last 3–6 months of major swing highs and lows.",
            "Merge levels closer together than about one daily ATR into one zone.",
            "Drop to 4-hour and refine the zone edges to where bodies cluster.",
            "Keep only the zones nearest to current price above and below (usually two or three each side).",
            "Repeat once a week; delete zones price has cut through without reaction.",
            title="A weekly level-drawing routine",
        ),
        example(
            "Measuring a zone's width with ATR",
            ["Gold daily ATR = $32. Two old highs at 2,412 and 2,421."],
            [
                "Gap between highs = $9, well below one daily ATR.",
                "Treat 2,412–2,421 as one resistance zone, not two lines.",
            ],
            "One zone, $9 wide, is easier to plan around than two close lines.",
        ),
        exercise(
            "EUR/USD daily ATR is 70 pips. You have marked lines at 1.0855, 1.0868 and 1.0950. How many zones should you keep?",
            "Two. 1.0855 and 1.0868 are 13 pips apart (far less than one ATR), so they merge into a 1.0855–1.0868 zone; 1.0950 stays separate.",
        ),
    ],
    "trendlines-channels": [
        h("Drawing rules that keep you honest"),
        bullets(
            "Draw on the timeframe you analyse on; a line that only works on 1-minute is noise.",
            "Use wicks or bodies consistently on one chart; do not switch to make it fit.",
            "Very steep lines (more than about 60° on a normal chart) break quickly; the move behind them is usually unsustainable.",
            "If you must cut through several candle bodies to make a line work, it is not a valid line.",
        ),
        *p(
            "A trendline is a visual summary of buyers stepping in at higher and higher prices. Its slope tells you how aggressive they are. A shallow line that holds for months shows steady demand; a steep line shows urgency that often fades. When price starts moving sideways along a steep line, the trend is losing speed even before the line breaks.",
        ),
        h("Trading the break and retest of a trendline"),
        example(
            "Downtrend line break on GBP/USD",
            [
                "Daily downtrend line connects lower highs; price closes above it at 1.2650.",
                "Two days later price pulls back to the line, now near 1.2625, and forms a bullish engulfing.",
            ],
            [
                "The close above the line shows sellers losing control.",
                "The retest holding shows buyers defending the break.",
                "Entry 1.2640, stop below the engulfing low at 1.2595 → 45 pips.",
                "First target the last lower high at 1.2760 → 120 pips ≈ 2.7R.",
            ],
            "Break, retest and a trigger candle turn a line on a chart into a planned trade.",
        ),
        callout(
            "tip",
            "Channels and position management",
            "In a rising channel, many traders take partial profit near the upper line and keep the rest only if price closes outside the channel. The channel gives a natural place to plan exits as well as entries.",
        ),
        exercise(
            "A rising channel is 90 pips wide. You buy 15 pips above the lower line with a stop 20 pips below the line. Where is a reasonable first target and what R:R does it give?",
            "Near the upper line: about 90 − 15 = 75 pips away. Risk = 15 + 20 = 35 pips. R:R ≈ 75 ÷ 35 ≈ 2.1.",
        ),
    ],
    "structure-basics": [
        h("Defining a valid swing"),
        *p(
            "Beginners often label every small wiggle as a swing high or low, then see trend changes everywhere. Use a fixed rule. A common one: a swing high is a candle with at least two lower highs on each side; a swing low is a candle with at least two higher lows on each side. Some traders also require the swing to cause a move of at least one ATR away from it.",
            "With a fixed rule, two traders looking at the same chart label the same structure, and you can test strategies that use it.",
        ),
        table(
            ["Phase", "What structure shows", "What traders usually do"],
            [
                [
                    "Accumulation (range after a fall)",
                    "Overlapping highs and lows",
                    "Wait; watch for a higher low",
                ],
                ["Markup (uptrend)", "HH and HL", "Buy pullbacks to higher lows"],
                [
                    "Distribution (range after a rise)",
                    "Failing highs, overlap",
                    "Tighten stops on buys",
                ],
                ["Markdown (downtrend)", "LH and LL", "Sell rallies to lower highs"],
            ],
            "A simplified market cycle; real markets do not always follow it in order.",
        ),
        example(
            "Using structure for the stop",
            [
                "4-hour uptrend: last HL 1.0812, current price 1.0861 after a bullish trigger."
            ],
            [
                "The idea is wrong if the uptrend structure breaks.",
                "Stop below the HL with buffer: 1.0805 → 56 pips.",
                "If 56 pips is too wide for your risk, reduce size rather than moving the stop.",
            ],
            "Structure tells you where the stop belongs; risk tells you how big to trade.",
        ),
        exercise(
            "Highs: 1.2700, 1.2740, 1.2735. Lows: 1.2650, 1.2690, 1.2660. Describe the structure.",
            "First HH and HL (1.2740, 1.2690), then a lower high (1.2735) and a lower low compared with 1.2690 (1.2660): the uptrend structure has broken and price may be starting a range or downtrend.",
        ),
        terms(
            (
                "Swing high",
                "A peak with lower highs on both sides (by your fixed rule).",
            ),
            ("Market phase", "Accumulation, markup, distribution or markdown."),
        ),
    ],
    "fibonacci-tools": [
        h("Choosing the right swing"),
        *p(
            "Fibonacci tools are only as good as the swing you draw them on. Use the most recent clear impulse on your zone timeframe: from the swing low that started the move to the highest high before the pullback (for an uptrend). Drawing from a random older low gives levels nobody else is watching.",
            "Many traders treat the 50–61.8% area as the 'golden zone' for pullbacks in healthy trends. Shallow pullbacks that stop near 23.6–38.2% often signal a strong trend; deep pullbacks beyond 78.6% often signal that the move is failing.",
        ),
        table(
            ["Pullback depth", "What it often suggests"],
            [
                ["23.6–38.2%", "Strong trend; buyers impatient"],
                ["50–61.8%", "Normal healthy pullback"],
                ["78.6%", "Weak trend; idea close to failing"],
                ["Beyond 100%", "The swing low broke: structure changed"],
            ],
        ),
        example(
            "Extension targets for a gold buy",
            [
                "Impulse from 2,300 to 2,360 ($60). Pullback to 2,330 (50%) and a buy at 2,333."
            ],
            [
                "127.2% extension of the impulse from the low: 2,300 + 1.272 × 60 = 2,376.32.",
                "161.8% extension: 2,300 + 1.618 × 60 = 2,397.08.",
                "Stop below the 61.8% level (2,322.92) with buffer at 2,320 → $13 risk.",
                "First target 2,376 → $43 ≈ 3.3R.",
            ],
            "Extensions give objective targets beyond the old high.",
        ),
        exercise(
            "An impulse runs from 1.2500 to 1.2700. Where are the 38.2% retracement and the 127.2% extension (from the low)?",
            "Range 0.0200. 38.2% retracement: 1.2700 − 0.00764 = 1.26236. 127.2% extension: 1.2500 + 1.272 × 0.0200 = 1.27544.",
        ),
    ],
    "moving-averages": [
        h("Which length and which type"),
        table(
            ["Moving average", "Common use"],
            [
                ["20 EMA", "Short-term trend and dynamic support in strong moves"],
                ["50 EMA / SMA", "Medium-term trend; popular pullback level"],
                ["200 SMA", "Long-term trend filter widely watched by institutions"],
            ],
        ),
        *p(
            "The EMA weights recent prices with a factor of 2 ÷ (N + 1). For a 20-period EMA that is 2 ÷ 21 ≈ 0.095, so each new close moves the average about 9.5% of the way towards it. That is why EMAs turn faster than SMAs of the same length.",
            "Moving averages work best as context: which side of the 200 MA is price on, is the 50 MA sloping up or down, is price stretched far from the 20 EMA? Very large distances from an average often lead to pullbacks towards it.",
        ),
        example(
            "Updating an EMA by hand",
            [
                "Previous 20 EMA = 1.0800. New close = 1.0842. Factor k = 2 ÷ 21 ≈ 0.0952."
            ],
            [
                "New EMA = previous + k × (close − previous).",
                "= 1.0800 + 0.0952 × 0.0042 ≈ 1.0800 + 0.0004 = 1.0804.",
            ],
            "One strong close moves the 20 EMA only about 4 pips; averages smooth noise.",
        ),
        callout(
            "warning",
            "Lag is the price of smoothness",
            "A longer average is smoother but reacts later. No setting removes this trade-off. Choose the length that matches your holding period and test it rather than searching for a perfect number.",
        ),
        exercise(
            "Previous 10 EMA = 2,350. New close = 2,372. With k = 2 ÷ 11, what is the new EMA?",
            "k ≈ 0.1818. New EMA = 2,350 + 0.1818 × 22 ≈ 2,350 + 4.0 = 2,354.0.",
        ),
    ],
    "rsi-macd": [
        h("Using RSI in trends, not against them"),
        *p(
            "In strong uptrends RSI often stays between 40 and 80, and pullbacks that hold above 40–50 are buying opportunities. In downtrends RSI often stays between 20 and 60. This 'range shift' use of RSI is more reliable than selling every reading above 70.",
        ),
        table(
            ["Market", "RSI behaviour", "Useful signal"],
            [
                ["Uptrend", "Mostly 40–80", "Pullback holding 40–50, then turning up"],
                [
                    "Downtrend",
                    "Mostly 20–60",
                    "Rally failing at 50–60, then turning down",
                ],
                ["Range", "Swings 30–70", "Extremes at range edges"],
            ],
        ),
        h("Reading the MACD histogram"),
        *p(
            "The histogram is MACD minus its signal line. When bars shrink towards zero, momentum is slowing even if price is still rising. A cross of the histogram through zero is the same event as MACD crossing its signal line.",
        ),
        example(
            "Divergence with structure confirmation",
            [
                "EUR/USD 4-hour: highs at 1.0920 then 1.0945; RSI highs 71 then 63 (bearish divergence).",
                "Next, price breaks the last higher low at 1.0905.",
            ],
            [
                "Divergence warned that momentum faded.",
                "The structure break confirmed sellers taking control.",
                "A sell on a retest of 1.0905 with stop above 1.0950 has a clear plan.",
            ],
            "Divergence + structure break is far stronger than divergence alone.",
        ),
        exercise(
            "In an uptrend, RSI pulls back to 46 and turns up while price holds above the 50 EMA. Is that a buy signal by the range-shift method?",
            "Yes, it is consistent with a pullback in an uptrend (RSI holding the 40–50 area). It still needs your trigger, stop and size.",
        ),
    ],
    "multi-timeframe": [
        h("When timeframes disagree"),
        *p(
            "Most of the time the timeframes do not agree perfectly. A sensible rule: the higher timeframe decides which side you trade, the middle timeframe decides where, and the lower timeframe decides when. If the higher timeframe is unclear (a range), either trade the range edges or stand aside; do not let a 5-minute trend overrule it.",
        ),
        table(
            ["Higher TF", "Lower TF", "Action"],
            [
                ["Uptrend", "Pullback ending (bullish trigger)", "Buy: best alignment"],
                ["Uptrend", "Strong downtrend", "Wait: the pullback may be deeper"],
                ["Range", "Any trend", "Trade only near range edges, or skip"],
                [
                    "Downtrend",
                    "Bullish trigger",
                    "Avoid buys; consider sells at resistance",
                ],
            ],
        ),
        example(
            "Stop and target from different timeframes",
            [
                "Daily resistance at 1.2780. 4-hour support zone 1.2640–1.2655. 1-hour trigger at 1.2662 with low 1.2646."
            ],
            [
                "Stop below the 1-hour trigger low and the 4-hour zone: 1.2635 → 27 pips.",
                "Target just below daily resistance: 1.2770 → 108 pips.",
                "R:R = 108 ÷ 27 = 4.",
            ],
            "Lower timeframe entry gives a small stop; higher timeframe level gives the target.",
        ),
        exercise(
            "Daily is ranging between 1.0800 and 1.0950. Price is at 1.0870. A 15-minute breakout appears. What does the top-down rule say?",
            "Price is in the middle of the higher-timeframe range: no edge. Skip, or wait for price to reach a range edge.",
        ),
    ],
    "confluence-checklist": [
        h("Building your own checklist"),
        steps(
            "List the tools you actually use (no more than four).",
            "For each, write the exact condition that counts as 'agrees' (e.g. 'price within the 38.2–61.8% zone of the last 4-hour impulse').",
            "Give more points to higher-timeframe factors.",
            "Set a minimum score to trade and a higher score for full size.",
            "Log the score with every trade; after 50 trades compare results by score.",
            title="Make the checklist yours",
        ),
        example(
            "Does a higher score really perform better?",
            [
                "50 logged trades. Score 7–8: 20 trades, +0.55R average. Score 5–6: 30 trades, +0.05R average."
            ],
            [
                "High-score trades: 20 × 0.55 = +11R.",
                "Low-score trades: 30 × 0.05 = +1.5R.",
                "Most of the edge sits in the high-score group.",
            ],
            "Raise the minimum score to 7, or trade score 5–6 at half size.",
        ),
        callout(
            "key",
            "Avoid hindsight scoring",
            "Fill in the score before you enter, not after the trade is closed. Scoring after the result makes every winner look like an A setup.",
        ),
        exercise(
            "Your log shows score-8 setups average +0.6R, score-6 setups −0.1R. What change do you make?",
            "Stop taking score-6 setups (or test smaller size), and keep logging to confirm the difference over more trades.",
        ),
    ],
}
