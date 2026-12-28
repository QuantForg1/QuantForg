# ruff: noqa: E501, RUF001
"""Extra depth for Course 3: Professional Risk Management."""

from __future__ import annotations

from app.application.academy.blocks import (
    Block,
    callout,
    example,
    exercise,
    h,
    p,
    steps,
    table,
)

EXTRA: dict[str, list[Block | list[Block]]] = {
    "maths-of-losses": [
        h("Volatility drag: why ups and downs cost you"),
        *p(
            "An account that gains 20% and then loses 20% does not return to the start: 1.20 × 0.80 = 0.96, a 4% loss. The bigger the swings, the bigger this drag. Two traders with the same average return can end with very different balances if one has much larger swings.",
        ),
        table(
            ["Sequence", "Result"],
            [["+10%, −10%", "−1%"], ["+20%, −20%", "−4%"], ["+50%, −50%", "−25%"]],
        ),
        example(
            "Same average, different outcome",
            ["Trader A: +5%, +5%. Trader B: +30%, −20%. Both average +5% per period."],
            ["A: 1.05 × 1.05 = 1.1025 → +10.25%.", "B: 1.30 × 0.80 = 1.04 → +4%."],
            "Lower volatility of returns compounds better. Risk control is a return booster, not just protection.",
        ),
        exercise(
            "An account gains 25% then loses 25%. What is the net result?",
            "1.25 × 0.75 = 0.9375 → −6.25%.",
        ),
    ],
    "risk-per-trade": [
        h("Choosing your number"),
        table(
            ["Situation", "Typical risk per trade"],
            [
                ["Learning, first live months", "0.25–0.5%"],
                ["Tested strategy, normal conditions", "0.5–1%"],
                ["Prop firm challenge", "0.25–0.5%"],
                ["During a drawdown beyond your limit", "Half your normal risk"],
            ],
        ),
        *p(
            "Fixed fractional risk (a percentage of current balance) is the most common method. Fixed money risk (the same dollar amount every trade) is simpler but does not shrink in a drawdown. Whatever you choose, write it down and do not change it trade by trade.",
        ),
        example(
            "Fixed fractional versus fixed money",
            ["Start $10,000. Five losses in a row."],
            [
                "Fixed 1% of balance: 10,000 × 0.99^5 ≈ $9,510 (−4.9%).",
                "Fixed $100 per trade: 10,000 − 500 = $9,500 (−5%).",
                "After 30 losses: fractional ≈ $7,397; fixed money = $7,000.",
            ],
            "Fractional risk slows losses automatically as the account falls.",
        ),
        exercise(
            "With 0.5% fixed fractional risk, what is left after 10 losses on $6,000?",
            "6,000 × 0.995^10 ≈ 6,000 × 0.9511 ≈ $5,707.",
        ),
    ],
    "position-sizing": [
        h("Sizing when the account is in another currency"),
        *p(
            "If your account is in EUR and you trade EUR/USD, the pip value is in USD and must be converted: $10 per lot ÷ EUR/USD rate. At 1.0850, one pip on 1.00 lot is about €9.22. Always express pip value in your account currency before using the formula.",
        ),
        example(
            "EUR account, EUR/USD trade",
            ["Account €4,000, risk 1% = €40. Stop 20 pips. EUR/USD 1.0850."],
            [
                "Pip value per lot = $10 ÷ 1.0850 ≈ €9.22.",
                "Lots = 40 ÷ (20 × 9.22) = 40 ÷ 184.4 ≈ 0.217 → 0.21.",
            ],
            "Trade 0.21 lot; a full stop costs about €38.70.",
        ),
        callout(
            "tip",
            "Let the calculator do the conversion",
            "The QuantForg lot size calculator handles account currency and JPY or cross pairs. Use the formula to understand it, the calculator to avoid mistakes.",
        ),
        exercise(
            "Account $3,000, risk 1%, GBP/JPY stop 40 pips, USD/JPY 150.00. Pip value per lot is ¥1,000. What size?",
            "Pip value ≈ 1,000 ÷ 150 = $6.67 per lot. Risk $30. Lots = 30 ÷ (40 × 6.67) = 30 ÷ 266.8 ≈ 0.112 → 0.11.",
        ),
    ],
    "stop-placement": [
        h("The stop must be valid at the broker"),
        *p(
            "Brokers have a minimum **stop level** (how close a stop can be to price), and the spread affects when stops trigger. MT5 charts show the bid. A buy's stop triggers on the bid, as drawn; a sell's stop triggers on the ask, which sits one spread above the chart. For sells, add the typical spread to your buffer.",
        ),
        example(
            "Adding spread to the buffer",
            [
                "Sell gold below resistance; swing high 2,392.00. Typical spread $0.30; buffer for noise $1.00."
            ],
            [
                "A sell's stop triggers on the ask, which sits above the bid shown on the chart.",
                "Stop = 2,392.00 + 1.00 + 0.30 = 2,393.30.",
            ],
            "Including the spread avoids being stopped by the spread alone.",
        ),
        steps(
            "Find the level that proves the idea wrong.",
            "Add a noise buffer (a fraction of ATR).",
            "For sells, add the typical spread.",
            "Check the broker's minimum stop level.",
            "Size the trade from the final distance.",
            title="Stop placement checklist",
        ),
        exercise(
            "Sell EUR/USD; last swing high 1.0912, buffer 3 pips, typical spread 1 pip. Where is the stop?",
            "1.0912 + 0.0003 + 0.0001 = 1.0916.",
        ),
    ],
    "expectancy": [
        h("Costs belong in expectancy"),
        *p(
            "Expectancy from charts ignores spread, commission, swap and slippage. Convert costs into R and subtract them. A strategy with small stops pays more in R for the same costs.",
        ),
        example(
            "Costs in R",
            [
                "Stop 10 pips on EUR/USD, cost 1 pip per round trip.",
                "Gross expectancy +0.15R.",
            ],
            ["Cost in R = 1 ÷ 10 = 0.10R.", "Net expectancy = 0.15 − 0.10 = +0.05R."],
            "Two-thirds of the edge disappears into costs. Wider stops with the same targets would reduce that share.",
        ),
        exercise(
            "Stop 25 pips, cost 1.25 pips. Gross expectancy +0.20R. Net?",
            "Cost = 1.25 ÷ 25 = 0.05R. Net = +0.15R.",
        ),
    ],
    "drawdown-limits": [
        h("Writing a drawdown ladder"),
        table(
            ["Drawdown from peak", "Action"],
            [
                ["−5%", "Review last 20 trades for rule breaks"],
                ["−8%", "Halve risk per trade"],
                ["−12%", "Stop trading live for one week; demo only"],
                ["−15%", "Full strategy review before resuming"],
            ],
        ),
        example(
            "Halving risk slows the damage",
            ["$10,000 account at −8% ($9,200). Next 6 trades all lose."],
            [
                "At 1%: 9,200 × 0.99^6 ≈ $8,661 (−13.4% from peak).",
                "At 0.5%: 9,200 × 0.995^6 ≈ $8,927 (−10.7% from peak).",
            ],
            "The ladder keeps a bad streak from turning into a deep hole.",
        ),
        exercise(
            "Peak $20,000; balance $18,400. Which rung of the ladder above applies?",
            "Drawdown = 1,600 ÷ 20,000 = 8%: halve risk per trade.",
        ),
    ],
    "correlation": [
        h("Measuring correlation simply"),
        *p(
            "Correlation runs from −1 (always opposite) to +1 (always together). EUR/USD and GBP/USD often show high positive correlation; EUR/USD and USD/CHF often high negative correlation, because USD is on opposite sides. Correlations change over time, so check them over the last few months rather than assuming.",
        ),
        table(
            ["Positions", "Effective exposure"],
            [
                ["Long EUR/USD + long GBP/USD", "Mostly short USD twice"],
                ["Long EUR/USD + long USD/CHF", "Largely offsetting USD exposure"],
                [
                    "Long gold + short USD/JPY",
                    "Both often benefit from a weaker dollar and risk-off",
                ],
            ],
        ),
        example(
            "A simple exposure cap",
            ["Rule: maximum 1.5% total risk on any single currency direction."],
            [
                "Long EUR/USD (0.75%) + long GBP/USD (0.75%) = 1.5% short USD: allowed.",
                "Adding long AUD/USD (0.5%) would make 2.0% short USD: not allowed.",
            ],
            "Count risk by currency, not by number of trades.",
        ),
        exercise(
            "You are long EUR/USD 1% and long USD/CHF 1%. Is your USD exposure doubled?",
            "No; long USD/CHF is long USD, long EUR/USD is short USD. They largely offset, so you hold mostly a EUR versus CHF view.",
        ),
    ],
    "losing-streaks": [
        h("Expected longest streak"),
        *p(
            "A useful rule of thumb: over N trades with loss probability q, the longest losing streak is often around log(N) ÷ log(1 ÷ q). With a 50% loss rate over 100 trades, that is about log(100) ÷ log(2) ≈ 6.6, so a 6–7 loss streak is normal. With a 60% loss rate, log(100) ÷ log(1.667) ≈ 9.",
        ),
        example(
            "Planning drawdown from streaks",
            ["Win rate 40% (loss rate 60%), 200 trades a year, risk 1%."],
            [
                "Typical longest streak ≈ log(200) ÷ log(1.667) ≈ 10.4 → about 10 losses.",
                "10 losses at 1% ≈ −9.6%.",
            ],
            "Budget for roughly a 10% drawdown from streaks alone.",
        ),
        exercise(
            "Loss rate 50%, 500 trades. Roughly how long might the longest streak be?",
            "log(500) ÷ log(2) ≈ 9.0: about 9 losses in a row.",
        ),
    ],
    "write-risk-plan": [
        h("Keeping the plan alive"),
        steps(
            "Print the plan and keep it next to your screen.",
            "Read it before the first trade each day.",
            "Change it only on weekends, never during a session.",
            "Date every change and the reason for it.",
            "Review it monthly against your journal.",
            title="Plan maintenance",
        ),
        example(
            "A dated change log",
            [
                "2026-03-01: daily limit −2% → −1.5% (three days last month ended near −2% after rule breaks)."
            ],
            ["The change is small, dated and justified by journal data."],
            "Plans improve through evidence, not mood.",
        ),
        exercise(
            "Write one change you would make to your risk plan based on last month, with the reason.",
            "Personal answer: one dated change linked to a journal observation.",
        ),
    ],
}
