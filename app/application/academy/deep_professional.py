# ruff: noqa: E501, RUF001
"""Extra depth for Courses 10 (Systems), 11 (Gold), 12 (Algo) and 13 (Prop)."""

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

SYSTEMS: dict[str, list[Block | list[Block]]] = {
    "writing-rules": [
        h("A rule template"),
        table(
            ["Field", "Write exactly"],
            [
                ["Name and idea", "One sentence: why should this make money?"],
                [
                    "Market / timeframe / hours",
                    "Symbols, chart timeframe, allowed UTC hours",
                ],
                ["Filter", "Conditions that must be true before looking for entries"],
                ["Entry trigger", "The exact event that opens a trade"],
                ["Stop", "Exact price rule"],
                ["Exit", "Target rule, trailing rule, time exit"],
                ["Size", "Risk % and rounding rule"],
                ["Do not trade when", "News, spreads above X, daily limit hit"],
            ],
        ),
        *p(
            "The 'why should this make money' line matters. Rules that exploit a sensible behaviour (trends persisting after pullbacks, ranges holding in quiet sessions) tend to be more robust than rules found by searching many indicator combinations.",
        ),
        example(
            "Checking a rule for ambiguity",
            ["Draft: 'Buy when price bounces off the 50 EMA in an uptrend.'"],
            [
                "'Bounces' is vague; 'uptrend' is undefined.",
                "Rewrite: 'Daily close above a rising 50 EMA; on 1-hour, low touches the 50 EMA and the candle closes above it; buy at next open.'",
            ],
            "Now the rule can be coded or followed identically by anyone.",
        ),
        exercise(
            "Rewrite 'Avoid trading when the market is choppy' as a testable filter.",
            "For example: 'Skip if the 1-hour ATR is below 0.8 × its 20-day average and the 50 EMA slope over 20 candles is under 5 pips.'",
        ),
    ],
    "manual-auto-backtest": [
        h("A trade log for backtests"),
        table(
            ["Column", "Example"],
            [
                ["Date/time (UTC)", "2025-03-12 08:15"],
                ["Direction", "Long"],
                ["Entry / stop / target", "1.0874 / 1.0847 / 1.0935"],
                ["Exit price and reason", "1.0935 target"],
                ["Result in R", "+2.26"],
                ["Costs in R", "0.06"],
                ["Notes", "News 2 h later, ignored"],
            ],
        ),
        *p(
            "Avoid **look-ahead bias**: using information that was not available at the time (for example, a daily high that had not happened yet). Avoid **survivorship and selection bias**: test every setup in the period, not only the ones that look clean on the chart afterwards.",
        ),
        example(
            "How selection bias inflates results",
            [
                "Full test: 100 setups, +0.15R each. A trader 'skips the ugly ones' after seeing the outcome and keeps 70 with +0.45R each."
            ],
            [
                "Honest total: 100 × 0.15 = +15R.",
                "Biased total: 70 × 0.45 = +31.5R, double the truth.",
                "Live trading cannot skip trades by their future outcome.",
            ],
            "Only record skips that your rules would have made at the time.",
        ),
        exercise(
            "Your backtest used the day's closing price to decide an entry made at 10:00 UTC. What bias is this?",
            "Look-ahead bias: the close was unknown at 10:00. Rewrite the rule to use only completed candles before the entry.",
        ),
    ],
    "overfitting": [
        h("Monte Carlo: how bad could it get?"),
        *p(
            "Your backtest produced one order of trades. A Monte Carlo test shuffles the same results thousands of times to see the range of possible drawdowns. If the worst 5% of shuffles show a drawdown you could not survive, reduce risk before trading live.",
        ),
        example(
            "Reading a Monte Carlo result",
            [
                "Backtest max drawdown −9R. Monte Carlo (10,000 shuffles): median max drawdown −11R; 95th percentile −17R. Risk 1% per trade."
            ],
            [
                "Plan for about −17R in a bad year, not −9R.",
                "−17R at 1% ≈ −16% of the account (with compounding about 1 − 0.99^17 ≈ 15.7%).",
                "If −16% is too much, lower risk to 0.5%.",
            ],
            "Size for the realistic bad case, not the one historical path.",
        ),
        bullets(
            "Fewer than about 5 tuned parameters.",
            "Works on at least two related markets or periods.",
            "Nearby parameter values give similar results.",
            "Out-of-sample expectancy at least half the in-sample value.",
            title="Robustness checklist",
        ),
        exercise(
            "In-sample +0.40R, out-of-sample +0.25R, 3 parameters, similar results on EUR/USD and GBP/USD. Pass the checklist?",
            "Yes: out-of-sample is above half of in-sample (0.25 ≥ 0.20), few parameters, works on two markets.",
        ),
    ],
    "performance-metrics": [
        h("More metrics that matter"),
        table(
            ["Metric", "Formula", "Use"],
            [
                [
                    "Average win ÷ average loss",
                    "Avg win R ÷ avg loss R",
                    "Shape of the edge",
                ],
                [
                    "Max consecutive losses",
                    "Longest losing streak",
                    "Psychological and risk planning",
                ],
                [
                    "Recovery factor",
                    "Net profit ÷ max drawdown",
                    "How well gains repay pain (above 2 is solid)",
                ],
                [
                    "Time in drawdown",
                    "Days below the previous equity peak",
                    "Patience needed",
                ],
            ],
        ),
        example(
            "Recovery factor",
            ["Net profit over the year +$4,800. Maximum drawdown $1,600."],
            ["Recovery factor = 4,800 ÷ 1,600 = 3.0."],
            "Profits were three times the worst drawdown: a healthy profile.",
        ),
        exercise(
            "Net +22R, max drawdown 11R. Recovery factor?",
            "22 ÷ 11 = 2.0.",
        ),
    ],
    "journaling": [
        h("Tagging trades to find patterns"),
        *p(
            "Add short tags to each trade: setup name, session, emotion, and any mistake ('early exit', 'late entry', 'oversized'). After a month, group by tag. Patterns jump out: maybe all 'late entry' trades lose, or Friday trades drag results down.",
        ),
        example(
            "Tag analysis",
            [
                "Month: 38 trades. Tag 'early exit' on 9 trades averaging +0.4R; their planned results would have averaged +1.3R."
            ],
            [
                "Cost of early exits = 9 × (1.3 − 0.4) = 8.1R.",
                "At $40 per R = $324 for the month.",
            ],
            "One habit, measured, is worth more than ten new indicators.",
        ),
        callout(
            "tip",
            "Screenshots",
            "Save the chart at entry and at exit with your levels drawn. Reviewing pictures is faster and more honest than reading notes.",
        ),
        exercise(
            "Which three tags will you start using this week?",
            "For example: setup name, session (Asia/London/NY), and one mistake tag (early exit, chased, oversized).",
        ),
    ],
}

GOLD: dict[str, list[Block | list[Block]]] = {
    "what-moves-gold": [
        h("Gold's market structure"),
        *p(
            "Physical gold trades mostly in the London over-the-counter market, where large banks deal in 400-oz bars. US futures (COMEX) add a transparent, leveraged market with daily volume and open interest. Retail XAU/USD prices at brokers are derived from these markets.",
            "Big flows come from central banks adding reserves, exchange-traded funds (ETFs) buying or selling, jewellery demand in large markets such as India and China, and speculators in futures. Each moves at a different speed: central bank and jewellery demand are slow, ETF and futures positioning can change in days.",
        ),
        table(
            ["Flow", "Speed", "Where to read about it"],
            [
                [
                    "Central banks",
                    "Slow, persistent",
                    "World Gold Council demand reports",
                ],
                ["ETFs", "Days to weeks", "ETF holdings data"],
                ["Futures speculators", "Days", "CFTC Commitments of Traders report"],
                ["Jewellery and bar/coin", "Seasonal", "Quarterly demand trends"],
            ],
        ),
        example(
            "Separating dollar and gold moves",
            ["Today: DXY −0.3%, gold +1.4%."],
            [
                "A 0.3% weaker dollar explains only part of a 1.4% gold rise.",
                "Look for another driver: falling real yields, safe-haven demand or headlines.",
            ],
            "When gold moves far more than the dollar, something gold-specific is happening.",
        ),
        exercise(
            "DXY +0.8% and US real yields up sharply, but gold is flat. What might that suggest?",
            "Strong underlying demand (for example safe-haven or central bank buying) is offsetting the usual pressure. Be careful selling gold just because of the dollar.",
        ),
    ],
    "gold-sessions": [
        h("Daily rhythm and the weekly open"),
        *p(
            "Gold often builds a range in Asia, tests one side in London, and makes its biggest moves around US data and the New York morning. The Sunday open can gap after weekend news; spreads are wide in the first minutes.",
        ),
        table(
            ["Window (UTC, winter)", "Typical behaviour", "Practical rule"],
            [
                [
                    "Sunday open (~23:00)",
                    "Gaps, wide spreads",
                    "No new trades in the first 30–60 minutes",
                ],
                [
                    "07:00–09:00",
                    "London open, tests Asian range",
                    "Breakout or fade setups",
                ],
                ["13:30", "US data", "No entries 15 minutes before/after"],
                [
                    "14:30–16:00",
                    "NY morning, high volume",
                    "Trend continuation or reversal at levels",
                ],
                ["21:00–23:00", "Thin, daily break", "Avoid new trades"],
            ],
        ),
        example(
            "Asian range and ATR",
            ["Gold Asian range $9. Daily ATR $30."],
            [
                "Asian range is 9 ÷ 30 = 30% of a normal day.",
                "Plenty of room left for London and New York: breakouts more likely to extend.",
            ],
            "A small Asian range relative to ATR favours breakout plans.",
        ),
        exercise(
            "Asian range on gold is $26 and daily ATR is $30. What does that suggest for a London breakout?",
            "The range is already about 87% of a normal day: much of the move may be done, so breakouts are less likely to extend. Skip or reduce size.",
        ),
    ],
    "gold-costs": [
        h("Total cost of a gold trade"),
        example(
            "All-in cost",
            [
                "0.20 lot (20 oz). Spread $0.30. Commission $7 per lot round trip. Held 2 nights at −$14 per lot per night. Slippage $0.10 on exit."
            ],
            [
                "Spread: 0.30 × 20 = $6.",
                "Commission: 7 × 0.20 = $1.40.",
                "Swap: 14 × 0.20 × 2 = $5.60.",
                "Slippage: 0.10 × 20 = $2.",
                "Total = $15.",
            ],
            "Know the all-in cost before judging whether a target is worth it.",
        ),
        *p(
            "Compare the all-in cost with your risk. If you risk $60 and costs are $15, each trade starts 0.25R behind. Short-term gold strategies need to clear that hurdle comfortably.",
        ),
        exercise(
            "Risk $40 per trade, all-in cost $6. What share of 1R is cost?",
            "6 ÷ 40 = 0.15R per trade.",
        ),
    ],
    "gold-news": [
        h("Fed days on gold"),
        steps(
            "Morning: note the decision time and the market's expected outcome.",
            "Before the decision: reduce or protect positions; no new entries.",
            "At the decision: watch the statement changes and US 2-year yields.",
            "Press conference: expect a second wave of volatility.",
            "After: trade only clear structure, with smaller size and ATR-based stops.",
            title="Fed decision day plan",
        ),
        example(
            "Sizing for a volatile day",
            ["Normal 1-hour ATR $5; on Fed day $11. Risk $50. Stop 1.5 × ATR."],
            [
                "Normal stop $7.50 → size 50 ÷ 750 = 0.066 → 0.06 lot.",
                "Fed day stop $16.50 → size 50 ÷ 1,650 = 0.03 lot.",
            ],
            "Same risk, half the size, because the market moves twice as far.",
        ),
        exercise(
            "1-hour ATR jumps from $4 to $12 after CPI. If you keep the same 0.10 lot and a 1.5 × ATR stop, how does your risk change?",
            "Stop goes from $6 ($60 risk) to $18 ($180 risk): three times the risk. Reduce size to keep risk constant.",
        ),
    ],
    "gold-plan": [
        h("From plan to live: a 90-day path"),
        table(
            ["Days", "Step", "Pass condition"],
            [
                [
                    "1–30",
                    "Backtest 100+ trades with costs",
                    "Positive expectancy after costs",
                ],
                ["31–60", "Demo forward test", "Results within the backtest's range"],
                ["61–90", "Live at 0.25–0.5% risk", "Rule-following above 90%"],
                ["91+", "Normal risk if all passed", "Review monthly"],
            ],
        ),
        *p(
            "Gold trends strongly at times and whipsaws at others. Keep a simple regime filter in the plan, such as trading pullbacks only when the daily 50 EMA is sloping and price is on the right side of it.",
        ),
        example(
            "Plan review after 40 live trades",
            [
                "40 trades, +6.4R, max drawdown −5R, rule-following 92%. Backtest expectancy +0.20R."
            ],
            [
                "Live expectancy = 6.4 ÷ 40 = +0.16R, close to backtest.",
                "Recovery factor = 6.4 ÷ 5 ≈ 1.3.",
                "Rule-following passes 90%.",
            ],
            "On track; continue and review after 100 trades before raising risk.",
        ),
        exercise(
            "After 50 live trades your expectancy is −0.05R versus +0.25R in the backtest, and rule-following is 75%. What first?",
            "Fix rule-following first; with 25% rule-breaks the live sample does not test the strategy. Then compare again.",
        ),
    ],
}

ALGO: dict[str, list[Block | list[Block]]] = {
    "how-bots-work": [
        h("Grid and averaging systems"),
        *p(
            "Grid systems open new positions at fixed intervals as price moves against them, hoping for a return to the average. They produce many small wins and smooth equity curves until a strong trend arrives. Then exposure grows with every level, and one move can erase months of gains.",
        ),
        example(
            "Exposure in a grid",
            [
                "Grid adds 0.10 lot every 50 pips against the position, up to 8 levels, on EUR/USD."
            ],
            [
                "After 8 levels: total 0.80 lot open.",
                "Average entry is 175 pips above the last level (levels at 0, 50, …, 350; average 175).",
                "A further 200-pip move: loss ≈ 0.80 × (175 + 200) × $10 = $3,000.",
            ],
            "Risk is hidden until a trend arrives; then it is very large.",
        ),
        callout(
            "key",
            "What to ask any bot",
            "Maximum open exposure? Stop loss on every trade? Behaviour in a 500-pip trend? Live, verified track record with drawdown? If the answers are vague, so is the risk.",
        ),
        exercise(
            "A bot shows +4% every month for a year with 1% drawdown, and uses averaging without stops. What is the main risk?",
            "Hidden tail risk: averaging without stops can survive many months and then lose a large part of the account in one strong trend.",
        ),
    ],
    "mql5-python": [
        h("Structure of a safe EA"),
        steps(
            "OnInit: load settings, validate symbol specifications (contract size, volume step, stop level), set magic number.",
            "OnTick: check trading allowed (time window, spread limit, news filter, daily loss limit).",
            "Compute signals on closed candles only, to avoid repainting.",
            "Size the position from risk and stop; round down; check margin.",
            "Send the order with stop loss and take profit attached; log the result.",
            "OnDeinit: log shutdown; never leave orders without stops.",
            title="EA lifecycle with safety checks",
        ),
        *p(
            "A **magic number** identifies which trades belong to which EA, so two robots on one account do not manage each other's positions. A **spread filter** blocks entries when the spread is far above normal, which protects against rollover and news spikes.",
        ),
        example(
            "Spread filter",
            [
                "Normal gold spread $0.25. Filter: skip entries when spread > 3 × normal."
            ],
            [
                "Limit = $0.75.",
                "At rollover the spread widens to $1.10: entry blocked.",
            ],
            "One line of code prevents many bad fills.",
        ),
        exercise(
            "Why should signals use closed candles only?",
            "The current candle changes until it closes; signals based on it can appear and disappear (repainting), so backtests and live trading disagree.",
        ),
    ],
    "execution-latency": [
        h("Measuring execution quality"),
        table(
            ["Metric", "How to compute", "Watch for"],
            [
                [
                    "Average slippage",
                    "Mean of (fill − requested) in pips, signed",
                    "Consistently negative",
                ],
                [
                    "Fill latency",
                    "Fill time − signal time",
                    "Spikes at news or busy hours",
                ],
                ["Rejection rate", "Rejected ÷ sent orders", "Above a few percent"],
                ["Spread at entry", "Logged spread", "Entries during abnormal spreads"],
            ],
        ),
        example(
            "Signed slippage",
            [
                "10 fills: slippage in pips (negative = worse): −0.5, +0.2, −0.3, 0, −0.4, +0.1, −0.6, −0.2, 0, −0.3."
            ],
            [
                "Sum = −2.0 pips; average = −0.2 pip per fill.",
                "At 1.00 lot that is about −$2 per fill on EUR/USD.",
            ],
            "Small but consistent; include it in backtest costs.",
        ),
        exercise(
            "Your bot trades 400 times a month at 0.5 lot with −0.3 pip average slippage. Monthly cost?",
            "400 × 0.3 × $5 = $600.",
        ),
    ],
    "monitoring-security": [
        h("An incident playbook"),
        steps(
            "Trigger the kill switch (close positions, disable trading).",
            "Save logs and broker history immediately.",
            "Identify the cause: data, code, broker, connection or settings.",
            "Fix and test on demo; add a check that would have caught it.",
            "Re-arm live trading only after review, at reduced risk.",
            title="When something goes wrong",
        ),
        bullets(
            "Run demo and live on separate terminals and configurations.",
            "Limit who can change live settings; keep a change log.",
            "Back up EA settings and code versions.",
            "Test the kill switch monthly.",
            title="Operational hygiene",
        ),
        example(
            "Daily loss limit in code",
            ["Start-of-day equity $20,000. Limit −2%."],
            [
                "Threshold = 20,000 × 0.98 = $19,600.",
                "If equity ≤ $19,600: close all EA positions, block new entries until the next day.",
            ],
            "An automatic limit works even when nobody is watching.",
        ),
        exercise(
            "Start-of-day equity $8,500 and a daily limit of −1.5%. At what equity should the bot stop?",
            "8,500 × 0.985 = $8,372.50.",
        ),
    ],
}

PROP: dict[str, list[Block | list[Block]]] = {
    "prop-rules": [
        h("Reading the fine print"),
        table(
            ["Clause", "Why it matters"],
            [
                [
                    "Daily loss based on balance or equity?",
                    "Equity includes open losses; you can breach while trades are open",
                ],
                [
                    "Static or trailing maximum loss?",
                    "Trailing floors rise with profits and can trap you",
                ],
                [
                    "Consistency rules",
                    "Some firms cap how much profit one day can contribute",
                ],
                [
                    "Prohibited strategies",
                    "News trading, copy trading, some EAs or hedging across accounts",
                ],
                ["Payout terms", "Split, minimum days, frequency, refund of the fee"],
            ],
        ),
        example(
            "Equity-based daily limit catches open trades",
            [
                "Day start balance $100,000; daily limit 5% of equity at day start = floor $95,000.",
                "Closed loss −$2,000 today; open trade showing −$3,100.",
            ],
            [
                "Equity = 100,000 − 2,000 − 3,100 = $94,900.",
                "Below $95,000: the account is breached even though the open trade might recover.",
            ],
            "Count open losses against the daily limit.",
        ),
        exercise(
            "A firm's consistency rule says no single day may exceed 40% of total profit. You made $4,000 total, $2,000 on one day. Do you pass?",
            "No: $2,000 is 50% of $4,000. You would need more profit on other days (at least $5,000 total) before payout.",
        ),
    ],
    "passing-challenges": [
        h("Probability of hitting target before limit"),
        *p(
            "A useful way to think about challenges: with fixed risk per trade, the target and the loss limit are distances in R. With 0.5% risk, an 8% target is 16R away and a 10% maximum loss is 20R away. A positive-expectancy strategy has a better chance of reaching 16R before losing 20R than a gambler does, but daily limits and streaks still matter.",
        ),
        table(
            [
                "Risk per trade",
                "8% target in R",
                "5% daily limit in R",
                "10% max loss in R",
            ],
            [
                ["0.25%", "32R", "20R", "40R"],
                ["0.5%", "16R", "10R", "20R"],
                ["1%", "8R", "5R", "10R"],
            ],
        ),
        example(
            "Why 1% risk fails more challenges",
            [
                "Strategy: 45% win rate, 2R average winner. Risk 1%: five losses in a row hit the 5% daily limit."
            ],
            [
                "Probability of 5 losses in a row at any point = 0.55^5 ≈ 5% per sequence.",
                "Over hundreds of trades, such a streak on one day is plausible.",
                "At 0.5% risk, the same streak costs only 2.5%.",
            ],
            "Lower risk keeps normal streaks away from the daily limit.",
        ),
        exercise(
            "With 0.5% risk, how many R is a 6% profit target, and how many losses in a row breach a 4% daily limit?",
            "6% ÷ 0.5% = 12R. 4% ÷ 0.5% = 8 losses in a row.",
        ),
    ],
    "business-plan": [
        h("Realistic expectations"),
        *p(
            "Professional traders think in ranges, not promises. A strategy with +0.3R expectancy, 1% risk and 8 trades a month would expect about +2.4% a month before costs, with losing months along the way. Plans that need 20% a month to pay bills push traders into excessive risk.",
        ),
        example(
            "Expected monthly return",
            ["Expectancy +0.25R after costs, risk 0.75% per trade, 12 trades a month."],
            [
                "Expected R per month = 12 × 0.25 = 3R.",
                "In %: 3 × 0.75% = 2.25% a month (before compounding, with variation).",
            ],
            "Plan finances around a cautious version of this number, not the best month.",
        ),
        bullets(
            "Keep living expenses separate from trading capital.",
            "Withdraw a share of profits on a schedule.",
            "Keep an emergency fund outside trading.",
            title="Money management for the trader, not just the trade",
        ),
        exercise(
            "Expectancy +0.2R, risk 1%, 10 trades a month. Expected monthly return?",
            "10 × 0.2 = 2R = 2% a month on average, with real variation around it.",
        ),
    ],
    "regulation-fraud": [
        h("Marketing your trading responsibly"),
        table(
            ["Do", "Don't"],
            [
                [
                    "Show verified records with drawdown",
                    "Post selected winning screenshots",
                ],
                ["Explain risk clearly", "Promise or imply returns"],
                ["Teach skills", "Ask people to send you money to trade"],
                ["Disclose affiliate relationships", "Hide referral payments"],
            ],
        ),
        *p(
            "If you build a following, regulators will treat many promotional activities as financial promotions. Rules differ by country, so check with your national regulator before offering signals, copy trading or managed accounts.",
        ),
        example(
            "Spotting a misleading post",
            ["Post: '+340% this month!!! Join my VIP, limited spots.'"],
            [
                "No time frame for risk, no drawdown, no verification.",
                "Urgency ('limited spots') and big percentages are classic pressure tactics.",
            ],
            "Treat it as marketing, not evidence.",
        ),
        exercise(
            "You want to share your results online. List three things to include.",
            "A verified, read-only link or statements; maximum drawdown and time period; a clear risk warning (and any affiliate disclosure).",
        ),
    ],
}
