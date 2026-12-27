# ruff: noqa: E501, RUF001
"""Course 8: Market Structure, SMC & ICT concepts (Advanced path).

Taught as methods to test, not as laws of the market.
"""

from __future__ import annotations

from app.application.academy.blocks import (
    callout,
    diagram,
    example,
    exercise,
    lesson,
    mistakes,
    p,
    q,
    steps,
    table,
    takeaways,
    terms,
)

M1 = {
    "key": "liquidity",
    "title": "Liquidity",
    "summary": "Where orders rest, and why price often runs through obvious levels.",
    "lessons": [
        lesson(
            "liquidity-pools",
            "Liquidity pools and sweeps",
            13,
            [
                "Identify where stop orders likely sit.",
                "Recognise a liquidity sweep.",
                "Use a sweep as one clue, not a signal by itself.",
            ],
            [
                *p(
                    "'Smart Money Concepts' (SMC) and the related ICT teachings describe price in terms of **liquidity**: clusters of resting orders. Above obvious highs sit buy stops (stop losses of sellers and breakout buy orders); below obvious lows sit sell stops.",
                    "Large participants need liquidity to fill big orders. One idea is that price is drawn to these clusters, triggers them (a **sweep** or stop hunt), and sometimes reverses once they are used up. This is a useful lens, but it is an interpretation, not proven mechanics: test it on your own data.",
                ),
                diagram(
                    "liquidity-sweep",
                    "A sweep above equal highs followed by a reversal.",
                    "Several candles make equal highs; one candle spikes above them and closes back below, then price falls.",
                ),
                table(
                    ["Liquidity area", "Where stops likely rest"],
                    [
                        ["Equal highs / equal lows", "Just beyond them"],
                        ["Previous day / week high and low", "Just beyond them"],
                        ["Trendline touches", "Just the other side of the line"],
                        ["Round numbers", "Just beyond, e.g. 1.1000"],
                    ],
                ),
                example(
                    "A sweep setup",
                    [
                        "EUR/USD equal highs at 1.0920 (three touches).",
                        "London open: price spikes to 1.0931, then the 15-minute candle closes at 1.0912.",
                    ],
                    [
                        "Buy stops above 1.0920 were triggered.",
                        "The close back below the level suggests buyers could not hold it.",
                        "A sell needs more evidence: a lower-timeframe structure break down.",
                    ],
                    "Sweep + close back inside + structure break = a testable sell idea with stop above 1.0931.",
                ),
                exercise(
                    "Price sweeps below the previous day's low and keeps falling for 80 pips without reversing. What does that tell you?",
                    "Not every sweep reverses. Sometimes the stops fuel a genuine breakdown. That is why you need confirmation and a stop.",
                ),
                mistakes(
                    (
                        "Fading every new high as a 'sweep'.",
                        "Wait for a close back inside and a structure shift.",
                    )
                ),
                takeaways(
                    "Obvious highs and lows attract stop orders.",
                    "A sweep is a run through those stops; reversal is possible, not guaranteed.",
                    "Treat SMC ideas as hypotheses to test.",
                ),
            ],
            [
                q(
                    "Buy stops usually rest…",
                    ["Below lows", "Above highs", "At the midpoint", "Nowhere"],
                    1,
                    "Sellers' stops sit above highs.",
                ),
                q(
                    "A sweep followed by a close back inside the range suggests…",
                    [
                        "Certain reversal",
                        "A possible failed break; look for confirmation",
                        "Buy more",
                        "Nothing",
                    ],
                    1,
                    "Clue, not proof.",
                ),
                q(
                    "Equal highs are…",
                    [
                        "Irrelevant",
                        "A likely liquidity pool",
                        "A fair value gap",
                        "A swap",
                    ],
                    1,
                    "Stops cluster beyond them.",
                ),
                q(
                    "SMC ideas should be treated as…",
                    ["Laws", "Methods to test", "Secrets of banks", "Guarantees"],
                    1,
                    "Test before trusting.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "zones",
    "title": "Order blocks and fair value gaps",
    "summary": "Zones where strong moves started, and imbalances price often revisits.",
    "lessons": [
        lesson(
            "order-blocks",
            "Order blocks",
            12,
            [
                "Mark a bullish or bearish order block.",
                "Define entry and stop around it.",
            ],
            [
                *p(
                    "An **order block** (OB) is usually defined as the last opposite-coloured candle before a strong move that breaks structure. A bullish OB is the last down candle before an impulsive rally; a bearish OB is the last up candle before a sharp fall. The idea is that unfilled orders remain there, so price may react on return.",
                ),
                diagram(
                    "order-block",
                    "A bullish order block: the last down candle before the impulse.",
                    "A down candle is highlighted as a zone; after it, several strong up candles follow, then price returns towards the zone.",
                ),
                table(
                    ["Quality check", "Stronger OB"],
                    [
                        [
                            "Did the move break structure?",
                            "Yes: a new higher high (bullish)",
                        ],
                        ["Did the move leave a fair value gap?", "Yes"],
                        [
                            "Has the zone been revisited already?",
                            "No: first return is cleaner",
                        ],
                        ["Does it align with higher-timeframe direction?", "Yes"],
                    ],
                ),
                example(
                    "Trading a bullish OB",
                    [
                        "Gold: last down candle before a rally, high 2,352, low 2,346. Rally broke the prior high at 2,370.",
                        "Price returns to 2,351.",
                    ],
                    [
                        "Entry inside the OB at 2,351, or on a lower-timeframe bullish trigger.",
                        "Stop below the OB low with buffer: 2,343 → $8.",
                        "Target: the recent high at 2,378 → $27 ≈ 3.4R.",
                    ],
                    "Defined zone, defined invalidation.",
                ),
                exercise(
                    "An OB has already been revisited twice and price bounced weakly. Trade a third return?",
                    "Lower quality: orders are likely used up. Skip or require extra confirmation.",
                ),
                mistakes(
                    (
                        "Marking every down candle as an OB.",
                        "Only OBs that preceded a structure-breaking move.",
                    )
                ),
                takeaways(
                    "OB = last opposite candle before an impulsive, structure-breaking move.",
                    "First returns, with trend and an FVG, are the cleaner ones.",
                ),
            ],
            [
                q(
                    "A bullish order block is…",
                    [
                        "The last up candle before a fall",
                        "The last down candle before a strong rally",
                        "Any doji",
                        "A gap",
                    ],
                    1,
                    "Definition.",
                ),
                q(
                    "A stronger OB usually…",
                    [
                        "Has been tested many times",
                        "Preceded a structure break",
                        "Is in a range",
                        "Is tiny",
                    ],
                    1,
                    "Quality check.",
                ),
                q(
                    "Entry 2,351, stop 2,343, target 2,378. R:R?",
                    ["2.4", "3.4", "4.4", "1.4"],
                    1,
                    "27 ÷ 8 ≈ 3.4.",
                ),
                q(
                    "Third revisit of an OB is…",
                    ["Best", "Lower quality", "Guaranteed", "Required"],
                    1,
                    "Orders used up.",
                ),
            ],
        ),
        lesson(
            "fair-value-gaps",
            "Fair value gaps (imbalances)",
            11,
            [
                "Identify a fair value gap from three candles.",
                "Use FVGs as entry zones or targets.",
            ],
            [
                *p(
                    "A **fair value gap** (FVG) is a three-candle pattern where a strong middle candle leaves a gap between the first candle's high and the third candle's low (bullish), or the first candle's low and the third candle's high (bearish). It shows one-sided, fast trading.",
                ),
                diagram(
                    "fair-value-gap",
                    "A bullish fair value gap between candle 1's high and candle 3's low.",
                    "Three candles; a large middle candle leaves a shaded gap that later price partly returns into.",
                ),
                example(
                    "Measuring an FVG",
                    [
                        "Candle 1 high 1.0850. Candle 2: big up candle. Candle 3 low 1.0864."
                    ],
                    [
                        "Gap = 1.0864 − 1.0850 = 14 pips.",
                        "Midpoint (often watched) = 1.0857.",
                    ],
                    "Bullish FVG 1.0850–1.0864; a buy on return could stop below 1.0850.",
                ),
                exercise(
                    "Candle 1 low 2,410, candle 3 high 2,402 after a sharp fall. What is it and how big?",
                    "Bearish FVG from 2,402 to 2,410, $8 wide.",
                ),
                mistakes(
                    (
                        "Trading every small FVG on 1-minute charts.",
                        "Prefer FVGs on your zone timeframe, aligned with structure.",
                    )
                ),
                takeaways(
                    "FVG = gap between candle 1 and candle 3 extremes.",
                    "Price often revisits FVGs; reaction must be confirmed.",
                ),
            ],
            [
                q(
                    "A bullish FVG is between…",
                    [
                        "Candle 1 low and candle 3 high",
                        "Candle 1 high and candle 3 low",
                        "Two closes",
                        "Open and close",
                    ],
                    1,
                    "Definition.",
                ),
                q(
                    "Candle 1 high 1.2000, candle 3 low 1.2012. Gap size?",
                    ["12 pips", "1.2 pips", "120 pips", "0"],
                    0,
                    "0.0012.",
                ),
                q(
                    "FVGs show…",
                    ["Balanced trading", "Fast one-sided moves", "Low volume", "Swaps"],
                    1,
                    "Imbalance.",
                ),
                q(
                    "An FVG midpoint for 1.0850–1.0864 is…",
                    ["1.0857", "1.0850", "1.0864", "1.0870"],
                    0,
                    "Average.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "structure-smc",
    "title": "BOS, CHoCH and premium/discount",
    "summary": "SMC structure labels and where to look for entries.",
    "lessons": [
        lesson(
            "bos-choch",
            "Break of structure and change of character",
            12,
            [
                "Label BOS and CHoCH.",
                "Connect them to classic market structure.",
            ],
            [
                *p(
                    "**BOS** (break of structure) is a new high in an uptrend or a new low in a downtrend: continuation. **CHoCH** (change of character) is the first break against the trend, for example breaking the last higher low in an uptrend: an early sign of reversal. These are new names for classic structure ideas.",
                ),
                diagram(
                    "bos-choch",
                    "BOS in an uptrend, then a CHoCH and a BOS down.",
                    "Price makes higher highs (BOS), then breaks the last higher low (CHoCH), then makes a lower low (BOS down).",
                ),
                table(
                    ["SMC term", "Classic equivalent"],
                    [
                        ["BOS", "New higher high / lower low: trend continues"],
                        [
                            "CHoCH",
                            "Break of the last higher low / lower high: possible change",
                        ],
                        [
                            "Internal vs swing structure",
                            "Lower-timeframe vs higher-timeframe swings",
                        ],
                    ],
                ),
                example(
                    "Reading a CHoCH",
                    ["4-hour GBP/USD: HL 1.2650, HH 1.2740. Price falls to 1.2635."],
                    [
                        "Last higher low (1.2650) broken: CHoCH bearish.",
                        "If the next rally fails below 1.2740 and a new low forms, BOS down confirms.",
                    ],
                    "Stop buying; look for sells on a lower high.",
                ),
                exercise(
                    "In a downtrend, price breaks above the last lower high. Label it.",
                    "A bullish CHoCH: the first sign the downtrend may be changing.",
                ),
                mistakes(
                    (
                        "Treating lower-timeframe CHoCH as a higher-timeframe reversal.",
                        "Always state the timeframe.",
                    )
                ),
                takeaways(
                    "BOS = continuation; CHoCH = first break against trend.",
                    "Same logic as classic HH/HL structure.",
                ),
            ],
            [
                q(
                    "BOS in an uptrend is…",
                    ["A new higher high", "A lower low", "A doji", "A gap"],
                    0,
                    "Continuation.",
                ),
                q(
                    "CHoCH is…",
                    [
                        "Trend continuation",
                        "First break against the trend",
                        "A news event",
                        "An order type",
                    ],
                    1,
                    "Change of character.",
                ),
                q(
                    "Breaking the last higher low is a…",
                    ["Bullish BOS", "Bearish CHoCH", "FVG", "OB"],
                    1,
                    "First bearish break.",
                ),
                q(
                    "SMC structure labels are…",
                    [
                        "Totally new physics",
                        "New names for classic structure",
                        "Broker data",
                        "Illegal",
                    ],
                    1,
                    "Same ideas.",
                ),
            ],
        ),
        lesson(
            "premium-discount",
            "Premium, discount and a complete SMC setup",
            13,
            [
                "Use premium and discount zones.",
                "Assemble a full SMC-style setup with risk rules.",
            ],
            [
                *p(
                    "Take the current swing range and split it at 50%. The upper half is **premium** (expensive), the lower half **discount** (cheap). The SMC idea is to buy in discount and sell in premium, in the direction of higher-timeframe structure. It is the same logic as buying pullbacks below the 50% retracement.",
                ),
                steps(
                    "Higher timeframe: identify bias from structure (BOS direction).",
                    "Mark the dealing range and the 50% level.",
                    "In discount (for buys), find an OB or FVG, ideally after a sweep of a low.",
                    "Lower timeframe: wait for a bullish CHoCH as the trigger.",
                    "Stop below the swept low; target the opposite liquidity (the range high).",
                    "Size from the stop with your normal risk.",
                    title="A complete SMC-style buy",
                ),
                example(
                    "Putting it together",
                    [
                        "EUR/USD bullish 4-hour BOS. Range 1.0800–1.0900, 50% = 1.0850.",
                        "Price sweeps 1.0820 low to 1.0815, taps a bullish FVG 1.0818–1.0828, 5-minute CHoCH at 1.0832.",
                    ],
                    [
                        "Entry 1.0832; stop 1.0811 → 21 pips.",
                        "Target range high 1.0900 → 68 pips ≈ 3.2R.",
                    ],
                    "Several SMC ideas agree, risk is fixed, and the target is the opposite liquidity.",
                ),
                callout(
                    "key",
                    "Test it honestly",
                    "Record at least 50–100 examples of your exact rules, including the ones that failed, before risking real money. Many SMC claims online use only winning examples.",
                ),
                exercise(
                    "Range 2,300–2,400 on gold. Is 2,380 premium or discount, and should an SMC trader buy there?",
                    "Premium (above 2,350). SMC rules favour selling in premium, not buying.",
                ),
                mistakes(
                    (
                        "Believing banks are 'hunting your stop' personally.",
                        "Stops cluster at obvious levels; place yours less obviously and size small.",
                    )
                ),
                takeaways(
                    "Buy in discount, sell in premium, with higher-timeframe bias.",
                    "Combine sweep, zone and lower-timeframe CHoCH; size normally.",
                    "Test with all examples, including losers.",
                ),
                terms(
                    ("Premium", "Upper half of the current range."),
                    ("Discount", "Lower half of the current range."),
                    ("Dealing range", "The swing range you are trading inside."),
                ),
            ],
            [
                q(
                    "Range 1.2000–1.2100. 1.2030 is…",
                    ["Premium", "Discount", "Equilibrium", "Gap"],
                    1,
                    "Below the 50% level of 1.2050.",
                ),
                q(
                    "SMC buys are preferred in…",
                    ["Premium", "Discount", "Any zone", "Gaps only"],
                    1,
                    "Buy cheap.",
                ),
                q(
                    "Entry 1.0832, stop 1.0811, target 1.0900. R:R?",
                    ["2.2", "3.2", "4.2", "1.2"],
                    1,
                    "68 ÷ 21 ≈ 3.2.",
                ),
                q(
                    "Before trading SMC live you should…",
                    [
                        "Trust online screenshots",
                        "Test your exact rules on many examples",
                        "Use max leverage",
                        "Skip stops",
                    ],
                    1,
                    "Honest testing.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Market Structure, SMC & ICT",
    "duration_min": 25,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers liquidity, sweeps, order blocks, fair value gaps, BOS, CHoCH, premium/discount and honest testing. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Remember",
            "Bullish FVG = candle 1 high to candle 3 low. Premium = above 50% of the range.",
        ),
    ],
    "quiz": [
        q(
            "Sell stops rest…",
            ["Above highs", "Below lows", "At 50%", "Nowhere"],
            1,
            "Buyers' stops below lows.",
        ),
        q(
            "A sweep is…",
            ["A guaranteed reversal", "A run through resting stops", "A gap", "A fee"],
            1,
            "Definition.",
        ),
        q(
            "After a sweep you want…",
            [
                "Immediate entry",
                "Close back inside and structure shift",
                "Max leverage",
                "No stop",
            ],
            1,
            "Confirmation.",
        ),
        q(
            "Bearish OB:",
            [
                "Last up candle before a sharp fall",
                "Last down candle before a rally",
                "Doji",
                "Gap",
            ],
            0,
            "Definition.",
        ),
        q(
            "OB quality improves if the move…",
            [
                "Broke structure and left an FVG",
                "Was slow",
                "Stayed in range",
                "Was on Sunday",
            ],
            0,
            "Quality checks.",
        ),
        q(
            "Bearish FVG is between…",
            [
                "Candle 1 low and candle 3 high",
                "Candle 1 high and candle 3 low",
                "Opens",
                "Closes",
            ],
            0,
            "Definition.",
        ),
        q(
            "Candle 1 low 1.1050, candle 3 high 1.1038. Gap?",
            ["12 pips", "1.2", "120", "0"],
            0,
            "0.0012.",
        ),
        q(
            "BOS means…",
            ["Continuation break", "Reversal certain", "Order block", "Gap"],
            0,
            "New HH/LL.",
        ),
        q(
            "CHoCH means…",
            ["First break against trend", "Continuation", "Doji", "Swap"],
            0,
            "Change of character.",
        ),
        q(
            "Range 2,000–2,100. 50% =",
            ["2,050", "2,000", "2,100", "2,025"],
            0,
            "Midpoint.",
        ),
        q(
            "2,080 in that range is…",
            ["Discount", "Premium", "Equilibrium", "Gap"],
            1,
            "Above 2,050.",
        ),
        q(
            "SMC sells are preferred in…",
            ["Discount", "Premium", "Anywhere", "Gaps"],
            1,
            "Sell expensive.",
        ),
        q(
            "Entry 1.2500, stop 1.2520, target 1.2440 (sell). R:R?",
            ["2", "3", "4", "1"],
            1,
            "60 ÷ 20.",
        ),
        q(
            "Classic equivalent of CHoCH:",
            ["Break of last HL/LH", "New HH", "Doji", "Spread"],
            0,
            "Structure.",
        ),
        q(
            "Online SMC examples are often…",
            ["Complete records", "Selected winners", "Regulated", "Audited"],
            1,
            "Survivorship bias.",
        ),
        q(
            "The right attitude to SMC:",
            ["Laws of the market", "Hypotheses to test", "Bank secrets", "Guarantees"],
            1,
            "Test them.",
        ),
    ],
}

COURSE = {
    "slug": "institutional-concepts",
    "version": 1,
    "title": "Market Structure, SMC & ICT",
    "subtitle": "Liquidity, order blocks and fair value gaps, taught as methods to test",
    "summary": (
        "Understand the ideas behind Smart Money Concepts and ICT: liquidity "
        "pools and sweeps, order blocks, fair value gaps, BOS and CHoCH, and "
        "premium/discount, connected to classic market structure and assembled "
        "into a complete, risk-managed setup you can test honestly."
    ),
    "level": "advanced",
    "path": "advanced",
    "position": 80,
    "hours": 2.0,
    "theme": "indigo",
    "audience": "Traders curious about SMC/ICT who want a clear, honest explanation without hype.",
    "prerequisites": ["Technical Analysis Masterclass", "Professional Risk Management"],
    "outcomes": [
        "Identify liquidity pools and sweeps",
        "Mark order blocks and fair value gaps",
        "Label BOS and CHoCH and relate them to classic structure",
        "Use premium and discount zones",
        "Build and honestly test a complete SMC-style setup",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
