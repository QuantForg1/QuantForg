# ruff: noqa: E501, RUF001
"""Extra depth for Course 5 (Candlesticks) and Course 6 (Fundamentals)."""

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

CANDLES: dict[str, list[Block | list[Block]]] = {
    "candle-story": [
        h("Candles across timeframes"),
        *p(
            "A daily candle is the sum of 24 one-hour candles. A hammer on the daily chart might be, on the 1-hour chart, a sharp sell-off in London followed by a steady recovery in New York. Looking inside a higher-timeframe candle tells you how the battle was fought, and whether the rejection happened in a liquid session or in a thin market.",
            "Candle size matters as much as shape. Compare each candle with the recent average range (ATR). A pin bar whose range is twice the ATR shows a large rejection; a tiny pin bar in a quiet session means little.",
        ),
        table(
            ["Measure", "How", "Meaning"],
            [
                [
                    "Body ratio",
                    "|close − open| ÷ (high − low)",
                    "Above 0.7 = strong conviction; below 0.3 = indecision",
                ],
                [
                    "Close location",
                    "(close − low) ÷ (high − low)",
                    "Near 1 = buyers won; near 0 = sellers won",
                ],
                ["Relative size", "Range ÷ ATR", "Above 1.5 = unusually large move"],
            ],
        ),
        example(
            "Scoring one candle",
            [
                "EUR/USD 4-hour: open 1.0842, high 1.0880, low 1.0838, close 1.0876. ATR 30 pips."
            ],
            [
                "Range = 42 pips; body = 34 pips; body ratio ≈ 0.81.",
                "Close location = 38 ÷ 42 ≈ 0.90.",
                "Relative size = 42 ÷ 30 = 1.4.",
            ],
            "A strong, large bullish candle that closed near its high: buyers clearly in control.",
        ),
        exercise(
            "Gold 1-hour: open 2,351, high 2,353, low 2,338, close 2,350. ATR $6. Describe the candle with the three measures.",
            "Range $15, body $1 → body ratio ≈ 0.07 (indecision). Close location (2,350 − 2,338) ÷ 15 = 0.8. Relative size 15 ÷ 6 = 2.5: a large candle with a long lower wick, a strong rejection of lower prices.",
        ),
    ],
    "single-candle": [
        h("Confirmation and entries for pin bars"),
        table(
            ["Entry method", "How", "Trade-off"],
            [
                [
                    "Aggressive",
                    "Enter at the close of the pin bar",
                    "Best price; more false signals",
                ],
                [
                    "Break entry",
                    "Buy stop above the pin bar high",
                    "Confirms buyers follow through; worse price",
                ],
                [
                    "Retracement",
                    "Buy limit at 50% of the pin bar range",
                    "Best R:R; often missed",
                ],
            ],
        ),
        example(
            "Three entries on one hammer",
            [
                "Hammer at support: high 1.0870, low 1.0830, close 1.0866. Stop for all at 1.0825.",
                "Target 1.0950.",
            ],
            [
                "Aggressive at 1.0866: risk 41 pips, reward 84 → 2.0R.",
                "Break at 1.0873: risk 48 pips, reward 77 → 1.6R.",
                "50% retracement at 1.0850: risk 25 pips, reward 100 → 4.0R (if filled).",
            ],
            "Same signal, very different R:R. Pick one method and test it consistently.",
        ),
        *p(
            "The doji deserves special care. After a long trend a doji shows the side in control could not push further; in the middle of a range it shows nothing. A **long-legged doji** (big wicks both sides) after a strong rally at resistance is a more meaningful warning than a tiny doji in a quiet session.",
        ),
        exercise(
            "A shooting star at resistance: high 1.2810, low 1.2760, close 1.2764. Stop 1.2815, target 1.2660. What R:R does a break entry at 1.2757 give?",
            "Risk = 1.2815 − 1.2757 = 58 pips. Reward = 1.2757 − 1.2660 = 97 pips. R:R ≈ 1.7.",
        ),
    ],
    "multi-candle": [
        h("Why engulfing patterns work"),
        *p(
            "In a bullish engulfing, the second candle opens at or below the prior close (sellers still in charge) and then closes above the prior open. Everyone who sold during the first candle is now losing. Their stop losses and new buyers together push the move. The bigger the second candle relative to ATR, and the closer it closes to its high, the stronger the signal.",
            "Inside bars show compression: the market is pausing, often before a larger move. The **mother bar** holds the information. An inside bar after a strong trend candle in the trend direction is a classic continuation setup.",
        ),
        table(
            ["Pattern quality", "Stronger", "Weaker"],
            [
                [
                    "Engulfing size",
                    "Engulfs 2+ prior candles",
                    "Barely engulfs one small body",
                ],
                ["Location", "At a higher-timeframe level", "Mid-range"],
                ["Close", "Near the extreme", "Mid-candle"],
                [
                    "Inside bar",
                    "After a trend candle, with the trend",
                    "Against the trend, in a range",
                ],
            ],
        ),
        example(
            "Morning star with numbers",
            [
                "Candle 1: open 1.0900, close 1.0850 (red). Candle 2: small body around 1.0842, low 1.0832. Candle 3: open 1.0846, close 1.0889."
            ],
            [
                "Candle 3 closes 39 pips into candle 1's 50-pip body (78%).",
                "Stop below candle 2's low: 1.0827.",
                "Entry 1.0890; risk 63 pips; first target the high at 1.0960 → 70 pips ≈ 1.1R.",
            ],
            "Valid pattern, but the R:R to the first level is thin; wait for a better entry or skip.",
        ),
        exercise(
            "An inside bar forms inside a mother bar of 1.2700–1.2760 in a downtrend. Where do you place the sell stop and the stop loss?",
            "Sell stop a few pips below 1.2700 (e.g. 1.2697) and stop loss above the mother high (e.g. 1.2763).",
        ),
    ],
    "reversal-continuation": [
        h("Triangles and wedges"),
        table(
            ["Pattern", "Shape", "Usual bias"],
            [
                [
                    "Ascending triangle",
                    "Flat top, rising lows",
                    "Bullish break more common",
                ],
                [
                    "Descending triangle",
                    "Flat bottom, falling highs",
                    "Bearish break more common",
                ],
                [
                    "Symmetrical triangle",
                    "Falling highs, rising lows",
                    "Continuation of the prior trend",
                ],
                ["Rising wedge", "Both lines rising, converging", "Often breaks down"],
                ["Falling wedge", "Both lines falling, converging", "Often breaks up"],
            ],
            "Tendencies, not rules. Wait for the break.",
        ),
        *p(
            "Patterns are easier to see after the fact. To trade them honestly, define the pattern before the break: the number of touches, the neckline or boundary, the measured target and the invalidation. Patterns that fail often produce strong moves the other way, because traders trapped on the wrong side exit together.",
        ),
        example(
            "Ascending triangle on gold",
            [
                "Flat resistance at 2,380, rising lows at 2,350, 2,360 and 2,368. Height at the start = 2,380 − 2,350 = $30.",
                "Price closes at 2,386.",
            ],
            [
                "Measured target = 2,380 + 30 = 2,410.",
                "Stop below the last higher low: 2,366.",
                "Entry on a retest near 2,382: risk $16, reward $28 → 1.75R.",
            ],
            "Projected target from the triangle height, invalidated if the rising-low structure breaks.",
        ),
        exercise(
            "A failed double top: price breaks above both peaks at 1.0950 instead of breaking the neckline. What does that often mean?",
            "Sellers who shorted the 'double top' are trapped; their stops above 1.0950 can fuel a further rise. A failed pattern is information too.",
        ),
    ],
    "price-action-plan": [
        h("Managing the trade after entry"),
        steps(
            "At +1R, decide in advance: hold, move the stop to break-even, or take partial profit. Write which one in the plan.",
            "Trail the stop behind new swing lows (for buys) on the entry timeframe, not tick by tick.",
            "Exit early only for a reason in the plan: a structure break against you or a strong opposite signal at a level.",
            "After the trade, record screenshots of entry and exit with your reasoning.",
            title="Management rules",
        ),
        example(
            "Partial profit versus holding",
            [
                "Entry 1.2630, stop 1.2590 (40 pips), size 0.25 lot ($2.50 per pip). Target 1.2730 (+100 pips = 2.5R)."
            ],
            [
                "Hold full size to target: +100 × $2.50 = +$250.",
                "Take half at +1R (1.2670): +40 × $1.25 = $50; rest to target: +100 × $1.25 = $125; total $175.",
                "If price reverses after +1R and the rest stops at break-even: half method keeps $50, full-hold gets $0.",
            ],
            "Partials smooth results but cap winners. Choose one rule and test it on your journal.",
        ),
        callout(
            "tip",
            "Price action needs reps",
            "Use market replay to practise 100 setups before trading live: mark location, trend and signal, then reveal the next candles. Speed and consistency improve quickly with deliberate practice.",
        ),
        exercise(
            "Your plan says trail behind 1-hour swing lows. Price makes a new swing low at 1.2665 after you bought at 1.2630. Where does the stop go?",
            "A few pips below 1.2665, for example 1.2660, locking in about 30 pips.",
        ),
    ],
}

FUNDAMENTALS: dict[str, list[Block | list[Block]]] = {
    "central-banks": [
        h("Reading a central bank statement"),
        *p(
            "Central bank decisions come with a statement, a press conference and, for many banks, projections. Markets read the changes in wording: dropping a phrase like 'further tightening may be appropriate' can move a currency more than the rate decision itself.",
            "Traders also follow **market pricing**: futures and swaps show the probability markets give to each move. If the market prices a 100% chance of a cut and the bank cuts, the surprise is zero; if it prices 50%, either outcome is a surprise.",
        ),
        table(
            ["Signal", "Hawkish example", "Dovish example"],
            [
                [
                    "Inflation view",
                    "'Inflation remains too high'",
                    "'Inflation is moving sustainably towards target'",
                ],
                ["Labour market", "'Very tight'", "'Has cooled'"],
                [
                    "Guidance",
                    "'Further increases may be needed'",
                    "'We can begin to reduce rates'",
                ],
                ["Votes", "Members voting for a hike", "Members voting for a cut"],
            ],
        ),
        example(
            "Rate differential and carry",
            [
                "Currency A interest rate 5.0%, currency B 1.0%. Position: long A against B worth $100,000."
            ],
            [
                "Rate gap = 4.0% per year.",
                "Rough annual interest difference ≈ $100,000 × 4% = $4,000, before broker markup.",
                "Per night ≈ 4,000 ÷ 365 ≈ $11.",
            ],
            "Rate gaps create positive or negative swap; they also attract carry trades that support the higher-yielding currency, until risk appetite drops.",
        ),
        exercise(
            "Market pricing shows a 30% chance of a Fed hike. The Fed hikes. What kind of reaction might USD have, and why?",
            "A strong positive reaction is likely, because the hike was mostly unexpected (70% surprise), not because hikes always lift the dollar.",
        ),
    ],
    "inflation-jobs-growth": [
        h("A release-day checklist"),
        steps(
            "Note the forecast, the previous reading and the range of economist estimates.",
            "Decide in advance what counts as a big surprise (for example, more than one standard deviation from consensus).",
            "Check revisions to previous months as well as the headline.",
            "Look at the details: core inflation, wages, participation, services versus goods.",
            "Watch yields first: they usually show how markets read the data fastest.",
            title="Before and after a data release",
        ),
        *p(
            "Jobs data has several parts that can disagree. Payrolls may beat forecasts while wages slow and unemployment rises. Markets weigh the parts that matter most to the central bank at that moment; when inflation is the main worry, wage growth can matter more than the headline jobs number.",
        ),
        table(
            ["Data combination", "Usual read"],
            [
                ["Hot CPI + strong wages", "Hawkish: higher yields, stronger currency"],
                [
                    "Strong jobs + soft wages",
                    "Mixed: growth fine, inflation pressure easing",
                ],
                ["Weak jobs + rising unemployment", "Dovish: rate cuts more likely"],
            ],
        ),
        example(
            "Core versus headline",
            [
                "Headline CPI 0.1% m/m (forecast 0.2%) because energy fell. Core CPI 0.4% m/m (forecast 0.3%)."
            ],
            [
                "Headline looks soft, core looks hot.",
                "Central banks focus on core for underlying trends.",
                "First move may follow the headline, then reverse as markets digest core.",
            ],
            "Read the details before trusting the first move.",
        ),
        exercise(
            "NFP beats by 60k but average hourly earnings slow from 0.4% to 0.2% m/m. How might the market read it if inflation is the main concern?",
            "Possibly dovish or mixed: strong hiring but slower wage growth eases inflation fears, so the currency's first jump may fade.",
        ),
    ],
    "calendar-news": [
        h("Managing open trades into news"),
        table(
            ["Situation", "Sensible options"],
            [
                [
                    "Trade in profit beyond 1R",
                    "Move stop to break-even or take partial profit before the release",
                ],
                [
                    "Trade near entry",
                    "Close, or reduce size; accept that stops can slip",
                ],
                [
                    "Trade in loss near stop",
                    "Do not widen the stop; consider closing early",
                ],
            ],
        ),
        *p(
            "Expect spreads to widen in the minute before and after big releases. A stop placed 5 pips from price can be triggered by the spread alone. If you hold through news, use a stop distance that allows for spikes and a size that keeps the money risk the same.",
        ),
        example(
            "Slippage on a news stop",
            [
                "Long 0.40 lot EUR/USD with stop at 1.0840. US CPI surprise; price gaps from 1.0852 to 1.0826 in one second."
            ],
            [
                "Stop fills near 1.0826 instead of 1.0840: 14 pips of slippage.",
                "Extra loss = 14 × $4 = $56.",
            ],
            "Plan for slippage or avoid holding full size through the release.",
        ),
        exercise(
            "You hold a gold buy with +$18 profit and a $10 stop distance (0.10 lot). NFP is in 5 minutes. What could you do?",
            "Move the stop to break-even (so a normal fill at the stop loses nothing), or take partial profit. Accept that slippage can still occur.",
        ),
    ],
    "yields-dollar-gold": [
        h("Nominal versus real yields"),
        *p(
            "The **real yield** is roughly the nominal yield minus expected inflation. A 10-year bond yielding 4.5% with 2.5% expected inflation has a real yield of about 2.0%. Gold competes with that real return: when real yields rise, the opportunity cost of holding a non-yielding asset rises.",
            "The US dollar index (DXY) measures the dollar against a basket dominated by the euro. When it rises broadly, most USD pairs and gold feel pressure. Checking DXY tells you whether a move in EUR/USD is about the euro or about the dollar.",
        ),
        example(
            "Separating the drivers",
            ["Today: EUR/USD −0.6%, GBP/USD −0.5%, USD/JPY +0.7%, gold −0.8%."],
            [
                "Every USD pair moved in the dollar's favour by a similar amount.",
                "This is a broad USD move, not a euro story.",
                "Trading EUR/USD on euro-specific news today would be fighting the main driver.",
            ],
            "Identify the dominant currency before choosing a pair.",
        ),
        terms(
            ("Real yield", "Nominal yield minus expected inflation."),
            ("DXY", "Index of the US dollar against a basket of major currencies."),
            ("Risk-on / risk-off", "Investors seeking returns versus seeking safety."),
        ),
        exercise(
            "The 10-year yield is 4.2% and expected inflation 2.6%. What is the approximate real yield? If expected inflation rises to 3.0% with the nominal yield unchanged, what happens to the real yield and the usual effect on gold?",
            "Real yield ≈ 1.6%. With 3.0% expected inflation it falls to about 1.2%; lower real yields usually support gold.",
        ),
    ],
    "fundamental-bias": [
        h("A one-page weekly bias sheet"),
        table(
            ["Field", "Example entry"],
            [
                ["Main theme", "Fed cut expectations rising after soft jobs data"],
                ["Strongest currency", "JPY (risk-off, falling US yields)"],
                ["Weakest currency", "USD"],
                ["Key events", "Tue CPI 13:30 UTC, Wed FOMC 19:00 UTC"],
                ["Pairs to watch", "USD/JPY (sell rallies), gold (buy dips)"],
                ["What would change my mind", "Hot CPI and hawkish FOMC"],
            ],
        ),
        *p(
            "Writing what would change your mind is the most important line. It keeps a bias from becoming a belief. When the invalidation happens, update the sheet the same day.",
        ),
        bullets(
            "Fundamentals move slowly; check the bias weekly, not hourly.",
            "Technicals decide entries and stops; fundamentals decide which side you prefer.",
            "If the chart repeatedly disagrees with the bias, the market knows something you do not.",
            title="Rules of thumb",
        ),
        example(
            "Bias meets the chart",
            [
                "Bias: USD weak. EUR/USD daily uptrend, pullback to support at 1.0850 with a bullish engulfing on 4-hour."
            ],
            [
                "Bias and structure agree.",
                "Plan a buy with normal risk; target the previous high.",
            ],
            "Agreement lets you trade with confidence; disagreement means smaller size or waiting.",
        ),
        exercise(
            "Your bias says gold up, but CPI comes in hot and yields jump. What do you do with your bias sheet?",
            "The 'what would change my mind' condition has partly happened. Downgrade the gold bias to neutral and wait for price to show direction.",
        ),
    ],
}
