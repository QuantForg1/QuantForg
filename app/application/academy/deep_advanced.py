# ruff: noqa: E501, RUF001
"""Extra depth for Courses 7 (Strategies), 8 (SMC/ICT) and 9 (Psychology)."""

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
)

STRATEGIES: dict[str, list[Block | list[Block]]] = {
    "trading-styles": [
        h("Matching style to personality and account size"),
        table(
            ["If you…", "Consider"],
            [
                [
                    "Can only check charts once or twice a day",
                    "Swing trading with pending orders and alerts",
                ],
                [
                    "Enjoy fast decisions and can focus for hours",
                    "Day trading in one session",
                ],
                ["Dislike holding overnight", "Day trading; close before rollover"],
                [
                    "Have a small account and high costs",
                    "Avoid scalping; longer targets dilute costs",
                ],
            ],
        ),
        *p(
            "Many beginners choose scalping because it looks exciting and fast. In practice it demands the lowest costs, the best execution and the most discipline. Most people get better results starting with swing trading, then shortening timeframes only once they have a tested edge.",
        ),
        example(
            "Trades per month and costs",
            [
                "Scalper: 200 trades a month at 0.9 pip cost on 0.5 lot ($5 per pip). Swing trader: 12 trades a month, same cost and size."
            ],
            [
                "Scalper costs = 200 × 0.9 × $5 = $900 a month.",
                "Swing costs = 12 × 0.9 × $5 = $54 a month.",
            ],
            "The scalper must out-earn $900 of monthly costs before making a cent.",
        ),
        exercise(
            "You trade 0.3 lot, 60 trades a month, total cost 1.1 pips per trade. What are your monthly costs?",
            "60 × 1.1 × $3 = $198.",
        ),
    ],
    "market-regimes": [
        h("Simple regime filters you can test"),
        table(
            ["Filter", "Trending if…", "Ranging if…"],
            [
                ["50 MA slope", "Up or down over the last 10 days", "Roughly flat"],
                ["Structure", "Clear HH/HL or LH/LL", "Overlapping swings"],
                [
                    "ATR ratio",
                    "Today's ATR ≥ 1.0 × 20-day average (expanding)",
                    "Below 0.8 × average (contracting)",
                ],
            ],
        ),
        *p(
            "Regimes change. A quiet range often ends with a volatile breakout, and strong trends often end in choppy ranges. Re-check the regime at least weekly and after any major news event, and switch strategy families only by rule, not by mood.",
        ),
        example(
            "Volatility ratio",
            ["Gold 14-day ATR today $38; 100-day average ATR $26."],
            [
                "Ratio = 38 ÷ 26 ≈ 1.46: volatility is high.",
                "Use wider stops (in dollars) and smaller lots so money risk stays fixed.",
            ],
            "Same risk %, adjusted mechanics for a volatile regime.",
        ),
        exercise(
            "EUR/USD ATR today is 48 pips, 20-day average 70 pips, and the 50 MA is flat. Regime?",
            "Ratio ≈ 0.69 (contracting) and flat MA: ranging and calm. Range strategies fit; expect a breakout eventually.",
        ),
    ],
    "trend-pullback": [
        h("Why pullback entries work"),
        *p(
            "Buying a pullback in an uptrend means buying when short-term traders are taking profit and late sellers are entering. If the larger trend is intact, those sellers run out and the trend resumes. Your stop sits below the pullback low, so you risk less than someone who chased the breakout.",
        ),
        steps(
            "Define the trend with a rule (daily close above rising 50 EMA, HH/HL).",
            "Wait for at least two candles against the trend on the 4-hour chart.",
            "Mark the zone (old resistance-turned-support, 38.2–61.8% retracement, 20/50 EMA).",
            "Enter only on a trigger candle that closes back in the trend direction.",
            "Exit half at the previous high and trail the rest behind new higher lows.",
            title="Pullback strategy, step by step",
        ),
        example(
            "Expected value of the rule set",
            [
                "Backtest of 120 trades: 46% winners averaging +2.1R, 54% losers averaging −1R, costs 0.08R per trade."
            ],
            [
                "Gross = 0.46 × 2.1 − 0.54 × 1 = 0.966 − 0.54 = +0.426R.",
                "Net = 0.426 − 0.08 = +0.346R per trade.",
            ],
            "Positive after costs; confirm out of sample before trading live.",
        ),
        exercise(
            "A pullback reaches the 78.6% retracement and breaks the last higher low. Does the setup still qualify?",
            "No. Breaking the last higher low breaks the uptrend structure; the trend rule fails, so skip.",
        ),
    ],
    "breakout-strategy": [
        h("Filtering false breakouts"),
        table(
            ["Filter", "Why it helps"],
            [
                [
                    "Close beyond the level, not just a wick",
                    "Shows acceptance outside the range",
                ],
                [
                    "Range at least 3× the average candle",
                    "Breaks from tiny ranges are often noise",
                ],
                [
                    "Breakout in the higher-timeframe trend direction",
                    "Trend supports follow-through",
                ],
                ["Breakout candle larger than average", "Shows real participation"],
                [
                    "Not in the minutes around high-impact news",
                    "News spikes often reverse",
                ],
            ],
        ),
        *p(
            "Breakout traders accept a lower win rate in exchange for occasional large moves. That makes position management important: let a portion run with a trailing stop, because a few big winners pay for many small failed breaks.",
        ),
        example(
            "Low win rate, positive expectancy",
            ["Breakout system: 38% winners averaging +2.8R, 62% losers averaging −1R."],
            ["Expectancy = 0.38 × 2.8 − 0.62 × 1 = 1.064 − 0.62 = +0.444R."],
            "Losing most trades can still be profitable if winners are large.",
        ),
        exercise(
            "A range is 18 pips high on 1-hour, where average candles are 12 pips. Does it pass the '3× average candle' filter?",
            "No: 3 × 12 = 36 pips; an 18-pip range is too small, so the breakout is more likely noise.",
        ),
    ],
    "range-strategy": [
        h("Finding ranges worth trading"),
        *p(
            "The best ranges are wide enough to pay for costs and a stop, with clear rejections at both edges. Check the width against your stop: if the stop is 15 pips and the range is 40 pips, reaching the other side is only about 1.6R after entry slippage. Ranges at least four times your stop distance give room for 2–3R trades.",
        ),
        table(
            ["Range width ÷ stop", "Quality"],
            [
                ["Below 3", "Poor: not enough room"],
                ["3–5", "Good"],
                ["Above 5", "Excellent, if edges are clean"],
            ],
        ),
        example(
            "Asian-session range fade",
            [
                "EUR/GBP range 0.8550–0.8590 (40 pips) during a quiet session. Stop 10 pips outside the edge."
            ],
            [
                "Buy near 0.8553; stop 0.8540 → 13 pips.",
                "Target near the top at 0.8585 → 32 pips ≈ 2.5R.",
                "Width ÷ stop ≈ 40 ÷ 13 ≈ 3.1: acceptable.",
            ],
            "A clean, calm range with enough room for a 2R+ trade.",
        ),
        callout(
            "warning",
            "Ranges end with breakouts",
            "Always keep the stop outside the range. The trade that turns a good range strategy into a disaster is the one where you hope a broken range comes back.",
        ),
        exercise(
            "Range 1.2700–1.2730, your stop needs 12 pips. Is it worth trading the edges?",
            "Width ÷ stop = 30 ÷ 12 = 2.5: below 3, poor quality. Skip.",
        ),
    ],
    "london-breakout": [
        h("Variations to test"),
        bullets(
            "Wait for a 15-minute close outside the range instead of using stop orders right at the edge.",
            "Trade only in the direction of the daily trend.",
            "Use the range midpoint as the stop and 1.5× range height as the target.",
            "Close any open trade at 16:00 UTC regardless of result.",
            title="London breakout variations",
        ),
        *p(
            "Each variation changes win rate, average win and number of trades. Test them one at a time over the same period and compare expectancy after costs, not win rate.",
        ),
        example(
            "Comparing two variations",
            [
                "Variation A (stop orders at the edge): 150 trades, +0.12R average after costs.",
                "Variation B (15-minute close + trend filter): 70 trades, +0.31R average after costs.",
            ],
            [
                "Total A = 150 × 0.12 = +18R.",
                "Total B = 70 × 0.31 = +21.7R with fewer trades and lower costs.",
            ],
            "Variation B earns more with less exposure; prefer it if it also holds out of sample.",
        ),
        exercise(
            "Asian range 1.0840–1.0870. Using midpoint stop and 1.5× range target for a buy above 1.0873, where are stop and target?",
            "Midpoint 1.0855 (stop, 18 pips). Range height 30 pips × 1.5 = 45 pips → target 1.0918.",
        ),
    ],
    "when-not-to-trade": [
        h("Personal no-trade conditions"),
        table(
            ["Condition", "Why"],
            [
                ["Less than 6 hours of sleep", "Reaction time and judgement fall"],
                ["After an argument or bad news", "Emotions spill into trades"],
                ["Trying to 'make back' a loss", "Revenge trading risk"],
                ["No written plan for the day", "Random trades"],
            ],
        ),
        *p(
            "Professional traders treat their own state as a market condition. A short daily check-in (sleep, mood, focus from 1 to 5) takes a minute and prevents the most expensive trades of the month.",
        ),
        example(
            "State check-in rule",
            [
                "Rule: if the total of sleep, mood and focus scores is below 9 out of 15, trade half size or not at all."
            ],
            ["Today: sleep 2, mood 3, focus 3 = 8.", "Below 9: half size or rest."],
            "A simple rule turns 'I feel off' into an objective decision.",
        ),
        exercise(
            "Write three personal no-trade conditions that apply to you.",
            "Examples: 'after two losses today', 'when I haven't checked the calendar', 'after 22:00 local time'. Write them in your plan.",
        ),
    ],
}

SMC: dict[str, list[Block | list[Block]]] = {
    "liquidity-pools": [
        h("Types of liquidity"),
        table(
            ["Type", "Where", "Example"],
            [
                [
                    "Buy-side liquidity",
                    "Above highs",
                    "Stops of short sellers, breakout buy orders",
                ],
                [
                    "Sell-side liquidity",
                    "Below lows",
                    "Stops of buyers, breakout sell orders",
                ],
                [
                    "Session liquidity",
                    "Asian high/low, previous day high/low",
                    "Often targeted in London and New York",
                ],
            ],
        ),
        *p(
            "A practical way to use liquidity: when you plan a trade, ask where the obvious stops are. Avoid putting your own stop exactly at those places. Place it beyond the level by a buffer based on ATR, and size smaller to keep risk fixed.",
        ),
        example(
            "Stop placement beyond liquidity",
            ["Equal lows at 1.0820 under your buy. 1-hour ATR 14 pips."],
            [
                "Obvious stop at 1.0815 sits in the liquidity pool.",
                "Place it at 1.0820 − 0.5 × ATR ≈ 1.0813, or below the next structure.",
                "Reduce size to keep the money risk the same.",
            ],
            "Your stop is less likely to be taken by a routine sweep.",
        ),
        exercise(
            "Previous day high is 2,384. Gold trades at 2,381 at the London open. Where is buy-side liquidity, and what might happen?",
            "Just above 2,384. Price may run above it to trigger those orders; watch whether it holds above or closes back below.",
        ),
    ],
    "order-blocks": [
        h("Refining order block entries"),
        *p(
            "Some traders enter at the top of a bullish order block (first touch), others at its midpoint (the '50% of the OB'), and others wait for a lower-timeframe change of character inside it. Each has a different fill rate and R:R. Record which one you use and test it.",
        ),
        table(
            ["Entry", "Fill rate", "R:R"],
            [
                ["OB top", "High", "Lower"],
                ["OB midpoint", "Medium", "Higher"],
                [
                    "Lower-timeframe CHoCH inside the OB",
                    "Lower",
                    "Highest, with confirmation",
                ],
            ],
        ),
        example(
            "OB midpoint entry",
            ["Bullish OB 1.0850–1.0870. Midpoint 1.0860. Stop 1.0845. Target 1.0950."],
            [
                "Risk = 15 pips. Reward = 90 pips. R:R = 6.",
                "Top entry at 1.0870 would risk 25 pips for 80: 3.2R.",
            ],
            "Deeper entries improve R:R but fill less often.",
        ),
        exercise(
            "A bearish OB is 2,395–2,402. You sell at the midpoint with a stop $3 above the OB. Target 2,360. What is the R:R?",
            "Midpoint 2,398.50. Stop 2,405 → $6.50 risk. Reward 2,398.50 − 2,360 = $38.50. R:R ≈ 5.9.",
        ),
    ],
    "fair-value-gaps": [
        h("Partial versus full fills"),
        *p(
            "Price often returns into a fair value gap but not always all the way through it. A **partial fill** (price reaches the midpoint and reacts) is common in strong trends. A **full fill** that then continues through the gap suggests the imbalance did not matter and the move may be failing.",
        ),
        example(
            "Using an FVG as a target",
            [
                "Bearish move leaves an FVG at 1.0905–1.0920 above price. You are short from 1.0950 and price is now 1.0870."
            ],
            [
                "If you exit shorts later, price often revisits the FVG first.",
                "A buyer might target 1.0905 (gap bottom) as a conservative take-profit.",
            ],
            "FVGs can mark targets for trades in the opposite direction, too.",
        ),
        exercise(
            "A bullish FVG at 1.2650–1.2665 is fully filled and price closes at 1.2640. What does that suggest?",
            "The gap failed to hold as support; the bullish idea is weakened and structure may be turning.",
        ),
    ],
    "bos-choch": [
        h("Internal versus swing structure"),
        *p(
            "SMC traders separate **swing structure** (major highs and lows on the higher timeframe) from **internal structure** (smaller swings inside them). An internal CHoCH against a swing uptrend is often just a pullback starting; a swing CHoCH is a bigger warning.",
        ),
        table(
            ["Event", "Meaning"],
            [
                ["Internal CHoCH against swing trend", "Pullback beginning"],
                ["Swing CHoCH", "Possible trend change"],
                [
                    "Internal BOS with swing trend after a pullback",
                    "Pullback likely over",
                ],
            ],
        ),
        example(
            "Timing a pullback entry",
            [
                "4-hour swing uptrend. 15-minute internal structure turned down during a pullback, then breaks its last lower high (bullish internal CHoCH) inside a 4-hour demand zone."
            ],
            [
                "Swing trend up + pullback ending on the lower timeframe = aligned buy.",
                "Stop below the pullback low; target the swing high.",
            ],
            "Combining both levels of structure gives precise timing.",
        ),
        exercise(
            "On 15-minute you see a bearish CHoCH, but the 4-hour is in a strong uptrend at support. How do you read it?",
            "Most likely an internal pullback inside the swing uptrend, not a reversal. Look for the next bullish internal shift instead of selling.",
        ),
    ],
    "premium-discount": [
        h("Optimal trade entry (OTE)"),
        *p(
            "ICT material often describes an 'optimal trade entry' between the 62% and 79% retracement of a swing. It is the same idea as buying deep pullbacks in classic analysis, combined with discount pricing. Deeper entries give better R:R but more missed trades.",
        ),
        example(
            "OTE zone on EUR/USD",
            ["Swing 1.0800 to 1.0900 (100 pips)."],
            [
                "62% retracement: 1.0900 − 0.062 = 1.0838.",
                "79% retracement: 1.0900 − 0.079 = 1.0821.",
                "OTE zone for buys: 1.0821–1.0838, inside discount (below 1.0850).",
            ],
            "A tight zone to wait for, with a stop below the swing low at 1.0800.",
        ),
        callout(
            "key",
            "The honest test",
            "Write your exact SMC rules, then record 100 consecutive setups from history without skipping any. Measure win rate, average R and maximum losing streak. Many traders find their rules work better than random only after simplification.",
        ),
        exercise(
            "Swing 2,300–2,360. Where is the OTE zone (62–79%) for buys?",
            "62%: 2,360 − 37.20 = 2,322.80. 79%: 2,360 − 47.40 = 2,312.60. Zone 2,312.60–2,322.80.",
        ),
    ],
}

PSYCHOLOGY: dict[str, list[Block | list[Block]]] = {
    "fear-greed": [
        h("Body signals and a reset routine"),
        *p(
            "Emotions show up in the body before they show up in decisions: fast heartbeat, tight shoulders, shallow breathing, staring at P&L. Noticing them early gives you a chance to pause before acting.",
        ),
        steps(
            "Stop: take your hand off the mouse.",
            "Breathe slowly for one minute (for example, in for 4 seconds, out for 6).",
            "Name the emotion: fear, greed, frustration, excitement.",
            "Read your plan for this trade out loud.",
            "Act only if the plan says so.",
            title="A 2-minute reset",
        ),
        example(
            "Fear-driven exits in numbers",
            [
                "Plan: target 2R. Journal shows 20 winners closed early at an average +0.9R."
            ],
            [
                "Lost potential = 20 × (2 − 0.9) = 22R.",
                "At $50 risk per trade, that is $1,100 left on the table.",
            ],
            "Measuring the cost of fear makes the habit easier to change.",
        ),
        exercise(
            "Count how many trades in your last 20 you exited before the plan said to. What did that cost in R?",
            "Personal answer: list each early exit, its result in R and the planned result, then sum the difference.",
        ),
    ],
    "biases": [
        h("A pre-trade bias check"),
        bullets(
            "Am I taking this because of my last trade (recency)?",
            "Have I looked for reasons it could fail (confirmation)?",
            "Is my size bigger than usual because I feel confident (overconfidence)?",
            "Am I adding to a loser (sunk cost)?",
            title="Four questions before every entry",
        ),
        *p(
            "**Anchoring** is another common trap: fixing on an old price ('it was 1.1000 last month, it must go back'). Markets do not remember where you think they should be. Use current structure and levels, not old hopes.",
        ),
        example(
            "Anchoring cost",
            [
                "You held a EUR/USD buy from 1.0950 waiting for 'back to 1.0950'. It fell to 1.0800 before you closed at 1.0790 with 0.5 lot."
            ],
            [
                "Loss = 160 pips × $5 = $800.",
                "Your plan's stop at 1.0920 would have lost 30 × $5 = $150.",
            ],
            "The anchor cost $650 more than the plan.",
        ),
        exercise(
            "Name the bias: 'This setup lost three times in a row, so it's definitely going to win now.'",
            "Gambler's fallacy. Trades are independent; keep size fixed.",
        ),
    ],
    "revenge-fomo": [
        h("Designing your environment"),
        *p(
            "Willpower is weakest exactly when you need it. Change the environment instead: hide P&L in the platform during trades, set the broker's daily loss limit if available, use alerts instead of staring at charts, and keep the plan visible next to the screen.",
        ),
        table(
            ["Trigger", "Environment fix"],
            [
                ["Watching every tick", "Alerts and pending orders; close the chart"],
                ["Seeing money P&L", "Display results in R or hide P&L"],
                ["Social media hype", "Mute trading feeds during sessions"],
                ["Loss streak in one day", "Hard daily limit, platform closed"],
            ],
        ),
        example(
            "FOMO entry versus planned entry",
            [
                "Planned buy at the pullback 1.2650 with stop 1.2625 (25 pips). FOMO entry after a spike at 1.2690, same stop."
            ],
            [
                "Planned risk 25 pips; FOMO risk 65 pips.",
                "With the same $50 risk, FOMO forces 0.07 lot instead of 0.20 lot, or a much bigger loss if size is not adjusted.",
            ],
            "Chasing makes either the size tiny or the risk huge.",
        ),
        exercise(
            "List two environment changes you will make this week.",
            "For example: hide P&L and set alerts; turn off trading app notifications outside sessions.",
        ),
    ],
    "losing-streaks-mind": [
        h("A streak review template"),
        table(
            ["Question", "Your answer"],
            [
                ["How many losses, and total R?", "e.g. 6 losses, −6.3R"],
                ["Were all trades valid setups?", "Yes / no (list exceptions)"],
                ["Any losses bigger than 1R? Why?", "Slippage, moved stop, news"],
                ["Is the regime different from the backtest?", "Trend vs range"],
                ["Within tested worst streak?", "Compare with backtest"],
                ["Decision", "Continue / reduce risk / pause"],
            ],
        ),
        *p(
            "Writing the answers turns a painful week into data. If the review shows rule-breaks, fix them before anything else; if everything was valid and the streak is within the tested range, keep going at the planned (often reduced) risk.",
        ),
        example(
            "Losses larger than 1R",
            ["Streak of 6 losses totalled −8.4R."],
            [
                "Expected for 6 full stops: −6R.",
                "Extra −2.4R came from slippage or rule-breaks.",
                "That is 2.4 ÷ 6 = 0.4R per loss beyond plan: investigate.",
            ],
            "The size of losses can reveal execution problems even when the strategy is fine.",
        ),
        exercise(
            "Your 8-loss streak cost −8.1R and all trades were valid. Your backtest's worst streak was 10. What do you do?",
            "Within normal range, losses at about 1R each: continue following the plan, at reduced risk if your rules say so.",
        ),
    ],
    "routines-process": [
        h("A sample daily schedule"),
        table(
            ["Time (local)", "Activity"],
            [
                ["Before session (20 min)", "Check-in, calendar, levels, plan, alerts"],
                ["Session", "Execute only planned setups; log each trade"],
                [
                    "After session (15 min)",
                    "Journal, screenshots, rule score, one lesson",
                ],
                [
                    "Weekly (60 min)",
                    "Review stats in R, rule-breaks, regime, next week's bias",
                ],
            ],
        ),
        *p(
            "Consistency matters more than length. A 35-minute daily routine done every day beats a 3-hour review done once a month. Put the routine in your calendar like a meeting.",
        ),
        example(
            "Process score over a month",
            [
                "20 trading days. Routine completed on 17. Journal complete on 19. Two news-window trades."
            ],
            ["Routine 17 ÷ 20 = 85%.", "Journal 19 ÷ 20 = 95%.", "Rule breaks: 2."],
            "Next month's goal: routine 95%, zero news-window trades.",
        ),
        exercise(
            "Write your own 'before session' checklist of five items.",
            "Example: sleep/mood check, calendar, mark levels, write setups, set alerts.",
        ),
    ],
    "probabilistic-thinking": [
        h("How long until an edge shows?"),
        *p(
            "Small edges need many trades to show. With a +0.2R expectancy and results that vary by about ±1.5R per trade, the average over 20 trades can easily be negative. Over 200 trades, a negative total becomes much less likely. Thinking this way makes losing weeks less frightening and winning weeks less intoxicating.",
        ),
        example(
            "Expected total versus noise",
            ["Expectancy +0.2R; typical variation per trade about ±1.5R."],
            [
                "After 20 trades: expected +4R; noise ≈ 1.5 × √20 ≈ ±6.7R, so a negative result is common.",
                "After 200 trades: expected +40R; noise ≈ 1.5 × √200 ≈ ±21R, so the edge usually shows.",
            ],
            "Judge strategies over hundreds of trades, not dozens.",
        ),
        callout(
            "tip",
            "Think in batches",
            "Look at results in batches of 20 trades. Ask whether you followed the plan in each batch; let the edge play out over many batches.",
        ),
        exercise(
            "Expectancy +0.3R, variation ±1.2R per trade. Roughly what is the noise after 100 trades, and the expected result?",
            "Noise ≈ 1.2 × √100 = ±12R. Expected +30R. The edge is likely visible after 100 trades.",
        ),
    ],
}
