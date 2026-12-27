# ruff: noqa: E501, RUF001
"""Course 3: Professional Risk Management (Beginner path)."""

from __future__ import annotations

from app.application.academy.blocks import (
    bullets,
    callout,
    chart,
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

ESMA = (
    "ESMA: CFD restrictions and retail loss rates",
    "https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-CFDS-protect-retail-investors",
)

M1 = {
    "key": "why-risk",
    "title": "Why risk decides survival",
    "summary": "The maths of losses and why protecting capital comes first.",
    "lessons": [
        lesson(
            "maths-of-losses",
            "The maths of losses",
            12,
            [
                "Calculate the gain needed to recover from a loss.",
                "Explain why large losses are so hard to repair.",
                "State the main goal of risk management.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a calm trader reviewing a written plan and a calculator beside a laptop with charts; disciplined, professional mood. Landscape, licensed.",
                ),
                *p(
                    "Most retail CFD accounts lose money; European regulators found 74–89% of retail accounts lost. The usual cause is not a bad strategy alone but **too much risk**: positions too big for the account, no stop loss, or adding to losers.",
                    "Losses and gains are not symmetrical. If you lose 50% of an account, you need a 100% gain on what is left just to get back to the start.",
                ),
                diagram(
                    "recovery-gain",
                    "Gain needed to recover from a drawdown.",
                    "Bars: a 10 percent loss needs 11.1 percent to recover, 20 needs 25, 30 needs 42.9, 50 needs 100, 75 needs 300, 90 needs 900 percent.",
                ),
                example(
                    "Recovering from a 30% loss",
                    ["Account $10,000 falls 30% to $7,000."],
                    [
                        "Needed gain = loss ÷ what is left = 3,000 ÷ 7,000.",
                        "3,000 ÷ 7,000 ≈ 0.429 = 42.9%.",
                    ],
                    "A 30% loss needs a 42.9% gain to break even. Small losses are easy to repair; big ones are not.",
                ),
                callout(
                    "key",
                    "The job of risk management",
                    "Keep every single loss, every day and every losing streak small enough that you can keep trading and learning. Profit comes from an edge repeated over many trades; risk management is what lets you reach 'many trades'.",
                ),
                exercise(
                    "An account falls from $4,000 to $3,000. What percentage gain recovers it?",
                    "Loss = $1,000, left = $3,000. Needed gain = 1,000 ÷ 3,000 ≈ 33.3%.",
                    "Divide the loss by what remains, not by the start.",
                ),
                mistakes(
                    (
                        "Trying to win back a big loss quickly with bigger trades.",
                        "Reduce size after losses; recover slowly.",
                    ),
                    ("Thinking a 50% loss needs a 50% gain.", "It needs 100%."),
                ),
                takeaways(
                    "Required recovery gain = loss ÷ remaining capital.",
                    "Large drawdowns are very hard to repair.",
                    "Risk management keeps you in the game long enough for an edge to work.",
                ),
                sources(ESMA),
            ],
            [
                q(
                    "A 50% loss needs what gain to recover?",
                    ["50%", "75%", "100%", "200%"],
                    2,
                    "Half the account must double.",
                ),
                q(
                    "A 20% loss needs about…",
                    ["20%", "25%", "40%", "15%"],
                    1,
                    "20 ÷ 80 = 25%.",
                ),
                q(
                    "The main goal of risk management is to…",
                    [
                        "Win every trade",
                        "Keep losses small enough to keep trading",
                        "Trade more often",
                        "Avoid stop losses",
                    ],
                    1,
                    "Survival comes first.",
                ),
                q(
                    "$5,000 falls to $4,000. Needed gain?",
                    ["20%", "25%", "10%", "40%"],
                    1,
                    "1,000 ÷ 4,000 = 25%.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "sizing",
    "title": "Risk per trade and position sizing",
    "summary": "Decide how much to risk, then calculate the exact lot size for any instrument.",
    "lessons": [
        lesson(
            "risk-per-trade",
            "Risk per trade",
            12,
            [
                "Choose a fixed percentage risk per trade.",
                "See how risk size changes drawdown in a losing streak.",
                "Separate risk (stop distance × size) from leverage.",
            ],
            [
                *p(
                    "**Risk per trade** is how much money you lose if your stop loss is hit. Professionals fix it as a small percentage of the account, often 0.5–1% (2% is an upper limit for many). The position size is then calculated from that amount and the stop distance.",
                    "Leverage is not risk. You can use 1:500 leverage and risk 0.5%, or 1:30 leverage and risk 20%. What matters is size multiplied by the distance to your stop.",
                ),
                table(
                    ["Risk per trade", "After 10 losses in a row", "Gain to recover"],
                    [
                        ["0.5%", "−4.9%", "+5.1%"],
                        ["1%", "−9.6%", "+10.6%"],
                        ["2%", "−18.3%", "+22.4%"],
                        ["5%", "−40.1%", "+67.0%"],
                        ["10%", "−65.1%", "+186.8%"],
                    ],
                    "Each loss is a percentage of the current balance (fixed fractional risk).",
                ),
                example(
                    "Why 1% and not 10%",
                    [
                        "Two traders each lose 10 trades in a row: one risks 1%, one risks 10%."
                    ],
                    [
                        "1% trader: 0.99^10 ≈ 0.904 → down about 9.6%.",
                        "10% trader: 0.90^10 ≈ 0.349 → down about 65.1%.",
                    ],
                    "Same strategy, same streak: one is fine, the other is close to finished.",
                ),
                callout(
                    "tip",
                    "Fixed fractional sizing adapts",
                    "Because you risk a percentage of the current balance, risk in dollars shrinks after losses and grows after wins. That automatic brake is one of the best protections against ruin.",
                ),
                exercise(
                    "Account $8,000, risk 0.75% per trade. How much do you risk per trade?",
                    "0.75% × 8,000 = $60.",
                ),
                mistakes(
                    (
                        "Risking more on 'sure' trades.",
                        "Keep risk fixed; no setup is sure.",
                    ),
                    ("Confusing leverage with risk.", "Risk = size × stop distance."),
                ),
                takeaways(
                    "Risk a small fixed percentage per trade (often 0.5–1%).",
                    "Losing streaks happen; small risk keeps drawdowns survivable.",
                    "Leverage only sets margin; your size and stop set risk.",
                ),
            ],
            [
                q(
                    "Risk per trade means…",
                    [
                        "Your leverage",
                        "What you lose if the stop is hit",
                        "Your spread",
                        "Your margin",
                    ],
                    1,
                    "Risk is the loss at your stop.",
                ),
                q(
                    "Account $20,000, risk 1%. Risk amount?",
                    ["$20", "$200", "$2,000", "$2"],
                    1,
                    "1% of 20,000 = $200.",
                ),
                q(
                    "Ten 2% losses in a row leave about…",
                    [
                        "80% of the account",
                        "81.7% of the account",
                        "98% of the account",
                        "60%",
                    ],
                    1,
                    "0.98^10 ≈ 0.817.",
                ),
                q(
                    "Which sets your risk?",
                    [
                        "Leverage only",
                        "Position size × stop distance",
                        "Broker model",
                        "Account currency",
                    ],
                    1,
                    "Size and stop distance determine the loss.",
                ),
            ],
        ),
        lesson(
            "position-sizing",
            "Position sizing for pairs and gold",
            15,
            [
                "Use the position-size formula.",
                "Size USD-quoted, JPY and cross pairs correctly.",
                "Size gold (XAU/USD) by dollar distance.",
            ],
            [
                *p(
                    "The formula: **lots = risk amount ÷ (stop distance in pips × pip value per lot)**. Always round **down** to the broker's volume step so you never risk more than planned.",
                ),
                table(
                    ["Instrument", "Pip value per 1.00 lot (USD account)"],
                    [
                        ["EUR/USD, GBP/USD, AUD/USD (USD quoted)", "$10"],
                        [
                            "USD/JPY and other JPY pairs",
                            "¥1,000 ÷ USD/JPY rate (≈ $6.67 at 150.00)",
                        ],
                        ["EUR/GBP (GBP quoted)", "£10 × GBP/USD (≈ $12.70 at 1.2700)"],
                        ["XAU/USD (100 oz lot)", "$100 per $1 move"],
                    ],
                ),
                example(
                    "EUR/USD",
                    [
                        "Account $5,000, risk 1% = $50.",
                        "Stop 25 pips. Pip value $10 per lot.",
                    ],
                    ["Lots = 50 ÷ (25 × 10) = 50 ÷ 250 = 0.20."],
                    "Trade 0.20 lot. If the stop is hit you lose about $50.",
                ),
                example(
                    "USD/JPY",
                    [
                        "Account $2,000, risk 1% = $20.",
                        "Stop 30 pips. USD/JPY = 150.00.",
                    ],
                    [
                        "Pip value per lot = 1,000 ÷ 150 ≈ $6.67.",
                        "Lots = 20 ÷ (30 × 6.67) = 20 ÷ 200 = 0.10.",
                    ],
                    "Trade 0.10 lot.",
                ),
                example(
                    "Gold",
                    [
                        "Account $3,000, risk 1% = $30.",
                        "Entry 2,350.00, stop 2,344.00 → $6 distance.",
                    ],
                    [
                        "Loss per 1.00 lot (100 oz) = 6 × 100 = $600.",
                        "Lots = 30 ÷ 600 = 0.05 (5 oz).",
                    ],
                    "Trade 0.05 lot. Gold moves several dollars quickly, so stops are usually wider in dollars and size smaller.",
                ),
                steps(
                    "Decide the stop level from the chart first (where the trade idea is wrong).",
                    "Measure the distance in pips (or dollars for gold).",
                    "Calculate risk amount = balance × risk %.",
                    "Apply the formula and round down to the volume step.",
                    "If the result is below the minimum lot, skip the trade or find a tighter valid stop. Never move the stop just to fit a bigger size.",
                    title="Sizing routine",
                ),
                exercise(
                    "Account $10,000, risk 0.5%, EUR/GBP stop 20 pips, GBP/USD = 1.2700. What size?",
                    "Risk = $50. Pip value ≈ $12.70 per lot. Lots = 50 ÷ (20 × 12.70) = 50 ÷ 254 ≈ 0.197 → round down to 0.19.",
                    "Convert the pip value to dollars first.",
                ),
                exercise(
                    "Account $1,500, risk 1%, gold stop $12. What size?",
                    "Risk = $15. Loss per lot = 12 × 100 = $1,200. Lots = 15 ÷ 1,200 = 0.0125 → round down to 0.01.",
                ),
                mistakes(
                    (
                        "Choosing lot size first, then placing the stop where the money runs out.",
                        "Stop first, size second.",
                    ),
                    ("Rounding up.", "Always round down to the volume step."),
                ),
                takeaways(
                    "Lots = risk ÷ (stop pips × pip value per lot).",
                    "Convert pip value for JPY and cross pairs; gold is $100 per $1 per lot.",
                    "Stop from the chart, size from the stop, round down.",
                ),
            ],
            [
                q(
                    "Account $4,000, risk 1%, EUR/USD stop 20 pips. Size?",
                    ["0.02", "0.20", "2.00", "0.40"],
                    1,
                    "$40 ÷ (20 × $10) = 0.20.",
                ),
                q(
                    "Gold: risk $50, stop $5. Size?",
                    ["0.01", "0.10", "1.00", "0.50"],
                    1,
                    "Loss per lot = $500; 50 ÷ 500 = 0.10.",
                ),
                q(
                    "If the formula gives 0.137 lot, you trade…",
                    ["0.14", "0.13", "0.15", "0.10"],
                    1,
                    "Round down to 0.13.",
                ),
                q(
                    "What comes first?",
                    [
                        "Lot size",
                        "Stop loss level from the chart",
                        "Take profit",
                        "Leverage",
                    ],
                    1,
                    "The stop defines risk; size follows.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "stops",
    "title": "Stop loss placement",
    "summary": "Place stops where the trade idea is wrong, not at a random number.",
    "lessons": [
        lesson(
            "stop-placement",
            "Where to put the stop",
            13,
            [
                "Place stops beyond structure, not at round numbers of pips.",
                "Use volatility (ATR) to avoid stops that are too tight.",
                "Know when to move a stop and when not to.",
            ],
            [
                *p(
                    "A stop loss marks the price at which your trade idea is **proven wrong**. For a buy at support, that is usually just below the support or the last swing low, plus a buffer for spread and noise.",
                    "**ATR** (average true range) measures how far price typically moves per candle. A stop much smaller than one ATR on your timeframe is often hit by normal noise.",
                ),
                chart(
                    "uptrend",
                    "Illustrative chart: in an uptrend, a buy's stop sits below the most recent higher low.",
                    "Uptrend with higher lows; the stop for a buy goes under the latest higher low plus a buffer.",
                ),
                callout(
                    "example",
                    "Structure-based stop",
                    "Buy EUR/USD at 1.08600 after a bounce from support at 1.08400. Last swing low 1.08350. Stop at 1.08320 (below the low plus about 3 pips buffer). Distance 28 pips.",
                ),
                table(
                    ["Method", "How", "Watch out"],
                    [
                        [
                            "Structure",
                            "Beyond the swing low/high or level that defines the setup",
                            "Obvious levels attract stop runs; add a buffer",
                        ],
                        [
                            "Volatility (ATR)",
                            "e.g. 1.5 × ATR from entry",
                            "Combine with structure; ATR changes with sessions",
                        ],
                        [
                            "Time stop",
                            "Exit if the move has not happened within N candles",
                            "Useful for breakout trades",
                        ],
                    ],
                ),
                example(
                    "ATR check",
                    ["1-hour ATR on gold = $4.20. You planned a $3 stop."],
                    [
                        "$3 is less than one normal hourly move ($4.20).",
                        "1.5 × ATR = $6.30, which gives room for normal noise.",
                        "Use the wider stop and reduce lot size so the money risk stays the same.",
                    ],
                    "Wider stop, smaller size, same risk.",
                ),
                bullets(
                    "Move the stop to break-even only after price has made a clear new structure in your favour.",
                    "Trail the stop behind new swing points, not tick by tick.",
                    "Never widen the stop to avoid taking a loss.",
                    title="Managing stops",
                ),
                exercise(
                    "You sell GBP/USD at 1.27200 below resistance at 1.27400; the last swing high is 1.27460. Where could the stop go and how many pips is it?",
                    "Above the swing high plus a buffer, e.g. 1.27500. Distance 1.27500 − 1.27200 = 30 pips.",
                ),
                mistakes(
                    (
                        "Fixed 10-pip stops on every pair and timeframe.",
                        "Base stops on structure and volatility.",
                    ),
                    (
                        "Moving the stop further away when price approaches it.",
                        "Accept the loss; that is what the stop is for.",
                    ),
                ),
                takeaways(
                    "The stop goes where the idea is wrong, plus a buffer.",
                    "Check the stop against ATR; adjust size, not risk.",
                    "Tighten stops with structure; never widen them.",
                ),
            ],
            [
                q(
                    "A good stop for a buy at support sits…",
                    [
                        "Just above entry",
                        "Below support or the last swing low plus a buffer",
                        "At a random 10 pips",
                        "Above resistance",
                    ],
                    1,
                    "Below the level that proves the idea wrong.",
                ),
                q(
                    "If the needed stop is wider, you should…",
                    [
                        "Risk more money",
                        "Reduce lot size to keep risk the same",
                        "Skip the stop",
                        "Raise leverage",
                    ],
                    1,
                    "Size adjusts; risk stays fixed.",
                ),
                q(
                    "ATR measures…",
                    [
                        "Trend direction",
                        "Typical price range per candle",
                        "Spread",
                        "Volume",
                    ],
                    1,
                    "ATR is a volatility measure.",
                ),
                q(
                    "Widening a stop to avoid a loss is…",
                    [
                        "Professional",
                        "A rule violation that increases risk",
                        "Required",
                        "A hedge",
                    ],
                    1,
                    "It turns a small loss into a bigger one.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "reward",
    "title": "Risk-reward, win rate and expectancy",
    "summary": "How win rate and reward-to-risk combine into an edge.",
    "lessons": [
        lesson(
            "expectancy",
            "Risk-reward and expectancy",
            14,
            [
                "Express trades in R (multiples of risk).",
                "Calculate the break-even win rate for a reward-to-risk ratio.",
                "Calculate expectancy.",
            ],
            [
                *p(
                    "Call the amount you risk on a trade **1R**. A trade that makes twice the risk is +2R; a full stop is −1R. Thinking in R lets you compare trades of different sizes.",
                    "**Break-even win rate** = 1 ÷ (1 + reward-to-risk). At 1:1 you need 50% winners; at 1:2, 33.3%; at 1:3, 25%. Below that you lose over time (before costs).",
                ),
                table(
                    ["Reward : risk", "Break-even win rate"],
                    [
                        ["1 : 1", "50.0%"],
                        ["1.5 : 1", "40.0%"],
                        ["2 : 1", "33.3%"],
                        ["3 : 1", "25.0%"],
                    ],
                ),
                *p(
                    "**Expectancy** (average result per trade) = win rate × average win − loss rate × average loss. In R: E = W × avg win R − (1 − W) × avg loss R.",
                ),
                example(
                    "Expectancy of a 40% strategy",
                    [
                        "Win rate 40%. Average win +2R. Average loss −1R. Risk $50 per trade."
                    ],
                    [
                        "E = 0.40 × 2 − 0.60 × 1 = 0.80 − 0.60 = +0.20R.",
                        "In money: 0.20 × $50 = +$10 per trade on average, before costs.",
                        "Over 100 trades: about +20R = +$1,000, with losing streaks along the way.",
                    ],
                    "A strategy can lose most trades and still have a positive expectancy.",
                ),
                callout(
                    "warning",
                    "High R:R is not free",
                    "A distant target lowers the win rate. Only real trade results (a journal or an honest backtest) tell you the true combination. Costs also come off every trade.",
                ),
                exercise(
                    "Win rate 55%, average win +1R, average loss −1R. What is the expectancy?",
                    "E = 0.55 × 1 − 0.45 × 1 = +0.10R per trade.",
                ),
                exercise(
                    "Your target is 1.5R. What minimum win rate do you need to break even?",
                    "1 ÷ (1 + 1.5) = 1 ÷ 2.5 = 40%.",
                ),
                terms(
                    (
                        "R",
                        "The amount risked on a trade; results are measured in multiples of it.",
                    ),
                    (
                        "Expectancy",
                        "Average profit or loss per trade over many trades.",
                    ),
                    (
                        "Break-even win rate",
                        "The win rate at which a given R:R neither makes nor loses money.",
                    ),
                ),
                mistakes(
                    (
                        "Judging a strategy by win rate alone.",
                        "Combine win rate with average win and loss.",
                    ),
                    (
                        "Moving targets closer out of fear every time.",
                        "Follow the plan, then review results in R.",
                    ),
                ),
                takeaways(
                    "Measure results in R.",
                    "Break-even win rate = 1 ÷ (1 + R:R).",
                    "Expectancy = W × avg win − (1 − W) × avg loss; it must be positive after costs.",
                ),
            ],
            [
                q(
                    "At 2:1 reward-to-risk, break-even win rate is…",
                    ["50%", "33.3%", "25%", "66.7%"],
                    1,
                    "1 ÷ 3 = 33.3%.",
                ),
                q(
                    "Win 30%, avg win 3R, avg loss 1R. Expectancy?",
                    ["−0.1R", "+0.2R", "+0.9R", "0R"],
                    1,
                    "0.3 × 3 − 0.7 × 1 = 0.2R.",
                ),
                q(
                    "Risk $40 per trade, expectancy 0.25R. Average per trade?",
                    ["$4", "$10", "$25", "$40"],
                    1,
                    "0.25 × 40 = $10.",
                ),
                q(
                    "A lower win rate can still be profitable if…",
                    [
                        "You trade more",
                        "Average wins are large enough relative to losses",
                        "You use more leverage",
                        "Spreads are wide",
                    ],
                    1,
                    "Expectancy combines both.",
                ),
            ],
        ),
    ],
}

M5 = {
    "key": "limits",
    "title": "Drawdown, limits and exposure",
    "summary": "Daily and total loss limits, and how correlated trades add up.",
    "lessons": [
        lesson(
            "drawdown-limits",
            "Drawdown and daily loss limits",
            12,
            [
                "Measure drawdown from a peak.",
                "Set daily, weekly and maximum drawdown limits.",
                "Reduce risk when drawdown grows.",
            ],
            [
                *p(
                    "**Drawdown** is the fall from the highest account value to a later low, as a percentage of that peak. It shows how painful a strategy is to trade.",
                ),
                example(
                    "Measuring drawdown",
                    ["Account peaks at $12,000, then falls to $10,800."],
                    ["Drawdown = (12,000 − 10,800) ÷ 12,000 = 1,200 ÷ 12,000 = 10%."],
                    "A 10% drawdown from the peak.",
                ),
                table(
                    ["Limit", "Example rule", "Why"],
                    [
                        [
                            "Daily loss",
                            "Stop for the day at −2% or after 3 losses",
                            "Stops tilt and revenge trading",
                        ],
                        [
                            "Weekly loss",
                            "Stop for the week at −4%",
                            "Forces a review before more damage",
                        ],
                        [
                            "Max drawdown",
                            "At −10% halve risk per trade; at −15% stop and review",
                            "Protects the account in a bad period",
                        ],
                    ],
                    "Example values. Choose limits that fit your strategy and write them down.",
                ),
                callout(
                    "pro",
                    "Prop firms work this way",
                    "Funded-trader programmes usually set a daily loss limit and a maximum drawdown. Breaking either ends the account. Practising with your own limits prepares you for that.",
                ),
                exercise(
                    "Balance at start of day $6,000. Daily limit −2%. At what balance do you stop?",
                    "2% × 6,000 = $120. Stop at $5,880.",
                ),
                mistakes(
                    (
                        "Continuing to trade after the daily limit 'to get it back'.",
                        "Close the platform; tomorrow is a new day.",
                    ),
                    (
                        "No written limits.",
                        "Write limits into your trading plan before you start.",
                    ),
                ),
                takeaways(
                    "Drawdown is measured from the peak.",
                    "Daily, weekly and max drawdown limits stop small problems becoming big ones.",
                    "Reduce risk during drawdowns; increase only after recovery.",
                ),
            ],
            [
                q(
                    "Peak $8,000, low $6,800. Drawdown?",
                    ["12%", "15%", "17.6%", "20%"],
                    1,
                    "1,200 ÷ 8,000 = 15%.",
                ),
                q(
                    "A daily loss limit mainly prevents…",
                    ["Profits", "Revenge trading after losses", "Spreads", "Swaps"],
                    1,
                    "It stops emotional trading.",
                ),
                q(
                    "In a deep drawdown, a sensible rule is to…",
                    [
                        "Double risk",
                        "Reduce risk per trade",
                        "Remove stops",
                        "Trade more pairs",
                    ],
                    1,
                    "Smaller risk slows the damage.",
                ),
                q(
                    "Start-of-day $10,000, limit −1.5%. Stop at…",
                    ["$9,850", "$9,500", "$9,985", "$8,500"],
                    0,
                    "1.5% = $150.",
                ),
            ],
        ),
        lesson(
            "correlation",
            "Correlation and total exposure",
            11,
            [
                "Recognise correlated positions.",
                "Add up total risk across open trades.",
                "Set a maximum open risk.",
            ],
            [
                *p(
                    "Some markets often move together. EUR/USD and GBP/USD both rise when the US dollar weakens broadly. Gold often rises when the dollar weakens too. Two 1% trades that depend on the same driver can act like one 2% trade.",
                ),
                example(
                    "Hidden double risk",
                    [
                        "Long EUR/USD risking 1%. Long GBP/USD risking 1%. Long gold risking 1%."
                    ],
                    [
                        "All three benefit from a weaker dollar and suffer from a stronger one.",
                        "A strong US data surprise can hit all three stops together.",
                        "Effective risk can approach 3% on one idea.",
                    ],
                    "Limit total risk on positions that share a driver, e.g. maximum 2% on 'short USD'.",
                ),
                bullets(
                    "Set a maximum total open risk (for example 3% across all trades).",
                    "Set a maximum risk per theme (for example 2% on USD direction).",
                    "Count risk as 0 only after a stop has moved to break-even.",
                    title="Exposure rules",
                ),
                exercise(
                    "You have three open trades risking 1%, 0.75% and 1%. Your maximum open risk is 3%. Can you open another 0.5% trade?",
                    "Current open risk = 2.75%. Adding 0.5% gives 3.25%, above the 3% limit. No, unless one stop moves to break-even first.",
                ),
                mistakes(
                    (
                        "Opening the same idea on several dollar pairs.",
                        "Pick the best one or split the risk.",
                    ),
                ),
                takeaways(
                    "Correlated trades add up to one bigger bet.",
                    "Cap total open risk and risk per theme.",
                ),
            ],
            [
                q(
                    "Long EUR/USD and long GBP/USD are both mainly a bet on…",
                    ["A stronger dollar", "A weaker dollar", "Japanese rates", "Oil"],
                    1,
                    "Both rise when USD weakens.",
                ),
                q(
                    "Open risks 1%, 1%, 0.5%. Total?",
                    ["1%", "2.5%", "3%", "0.5%"],
                    1,
                    "Add them: 2.5%.",
                ),
                q(
                    "A maximum open-risk rule limits…",
                    ["Spread", "Total loss if all stops hit", "Leverage", "Swap"],
                    1,
                    "It caps combined exposure.",
                ),
                q(
                    "Gold and EUR/USD often…",
                    [
                        "Never move together",
                        "Both rise when the dollar weakens",
                        "Are the same market",
                        "Have no relation to the dollar",
                    ],
                    1,
                    "Both are often inversely linked to USD.",
                ),
            ],
        ),
    ],
}

M6 = {
    "key": "streaks",
    "title": "Losing streaks and risk of ruin",
    "summary": "Expect losing streaks and size so they cannot end your trading.",
    "lessons": [
        lesson(
            "losing-streaks",
            "Losing streaks are normal",
            12,
            [
                "Estimate how likely long losing streaks are.",
                "Explain risk of ruin in plain words.",
                "Plan your response to a streak.",
            ],
            [
                *p(
                    "Even a good strategy loses several times in a row. With a 50% win rate, the chance of five losses in a row starting at any given trade is 0.5^5 ≈ 3.1%. That sounds small, but over 100 trades the chance of at least one streak of five or more is about **81%**.",
                ),
                table(
                    [
                        "Win rate",
                        "Streak length",
                        "Trades",
                        "Chance of at least one streak",
                    ],
                    [
                        ["50%", "5 losses", "100", "≈ 81%"],
                        ["50%", "8 losses", "100", "≈ 17%"],
                        ["40%", "6 losses", "100", "≈ 87%"],
                        ["40%", "8 losses", "200", "≈ 75%"],
                    ],
                    "Calculated assuming independent trades with a constant win rate.",
                ),
                *p(
                    "**Risk of ruin** is the chance of losing so much that you cannot continue. It rises sharply with risk per trade. At 1% risk a 10-loss streak costs about 9.6%; at 5% it costs about 40%.",
                ),
                example(
                    "Planning for the streak",
                    ["Win rate 40%, risk 1%, about 200 trades a year."],
                    [
                        "An 8-loss streak is likely (≈ 75%) during the year.",
                        "8 losses at 1% ≈ 0.99^8 → about −7.7%.",
                        "Write the rule now: after −8% from peak, halve risk until a new high.",
                    ],
                    "The streak is expected, so it does not cause panic or rule-breaking.",
                ),
                exercise(
                    "With a 50% win rate, what is the chance that the next 4 trades are all losses?",
                    "0.5^4 = 0.0625 = 6.25%.",
                ),
                mistakes(
                    (
                        "Changing strategy after every losing streak.",
                        "Judge a strategy on a large sample, not the last ten trades.",
                    ),
                    (
                        "Raising size to recover faster.",
                        "Lower or keep size during streaks.",
                    ),
                ),
                takeaways(
                    "Long losing streaks are likely over many trades.",
                    "Small fixed risk keeps streaks survivable.",
                    "Decide your streak rules before they happen.",
                ),
            ],
            [
                q(
                    "Win rate 50%. Chance the next 3 trades all lose?",
                    ["50%", "25%", "12.5%", "3%"],
                    2,
                    "0.5^3 = 12.5%.",
                ),
                q(
                    "Over many trades, long losing streaks are…",
                    [
                        "Impossible",
                        "Likely",
                        "Only for bad traders",
                        "Prevented by indicators",
                    ],
                    1,
                    "Probability makes them likely over large samples.",
                ),
                q(
                    "Risk of ruin increases most with…",
                    [
                        "Lower spreads",
                        "Higher risk per trade",
                        "More screens",
                        "Using alerts",
                    ],
                    1,
                    "Bigger risk per trade makes ruin more likely.",
                ),
                q(
                    "Ten losses at 1% risk leave about…",
                    ["90.4% of the account", "80%", "99%", "50%"],
                    0,
                    "0.99^10 ≈ 0.904.",
                ),
            ],
        ),
    ],
}

M7 = {
    "key": "risk-plan",
    "title": "Your risk plan",
    "summary": "Write your rules on one page and follow them every day.",
    "lessons": [
        lesson(
            "write-risk-plan",
            "Writing your risk plan",
            11,
            [
                "Write a one-page risk plan.",
                "Use a pre-trade checklist.",
                "Review risk weekly.",
            ],
            [
                *p(
                    "Rules you decide when calm protect you when you are not. A risk plan fits on one page and covers risk per trade, limits, exposure, and what you do after losses and wins.",
                ),
                table(
                    ["Rule", "Your value (example)"],
                    [
                        ["Risk per trade", "1% of balance (0.5% during drawdown)"],
                        ["Max open risk", "3% total; 2% per theme"],
                        ["Daily loss limit", "−2% or 3 losses"],
                        ["Weekly loss limit", "−4%"],
                        [
                            "Max drawdown actions",
                            "−8%: halve risk. −15%: stop and review",
                        ],
                        [
                            "News rule",
                            "No new trades 15 minutes before high-impact releases",
                        ],
                        [
                            "Weekend rule",
                            "Reduce or close gold positions before the weekend",
                        ],
                    ],
                ),
                steps(
                    "Is the stop at a level that proves the idea wrong?",
                    "Is size calculated from the stop and rounded down?",
                    "Is total open risk within the limit after this trade?",
                    "Is there high-impact news soon?",
                    "Is today's loss limit still untouched?",
                    title="Pre-trade checklist",
                ),
                example(
                    "Weekly review",
                    ["12 trades: 5 wins averaging +1.8R, 7 losses averaging −1R."],
                    [
                        "Net = 5 × 1.8 − 7 × 1 = 9.0 − 7.0 = +2.0R.",
                        "Check: did every trade follow the checklist? Were any losses bigger than 1R (slippage, moved stops)?",
                    ],
                    "+2R for the week, and a list of rule breaks to fix.",
                ),
                exercise(
                    "Write your own values for risk per trade, daily limit and max open risk.",
                    "There is no single right answer. Sensible starting values for most beginners: 0.5–1% per trade, −2% daily, 2–3% max open risk.",
                ),
                mistakes(
                    (
                        "Keeping rules in your head.",
                        "Write them down and keep them next to your platform.",
                    ),
                ),
                takeaways(
                    "A one-page plan turns good intentions into habits.",
                    "Use a checklist before every trade.",
                    "Review results in R and rule-breaks every week.",
                ),
            ],
            [
                q(
                    "Why write rules before trading?",
                    [
                        "It is required by brokers",
                        "Decisions made calmly protect you under stress",
                        "It raises profit automatically",
                        "It lowers spreads",
                    ],
                    1,
                    "Pre-commitment beats in-the-moment emotion.",
                ),
                q(
                    "5 wins at +2R and 5 losses at −1R gives…",
                    ["0R", "+5R", "+10R", "−5R"],
                    1,
                    "10 − 5 = +5R.",
                ),
                q(
                    "A pre-trade checklist includes…",
                    [
                        "Checking social media",
                        "Stop level, size, open risk, news and daily limit",
                        "Changing leverage",
                        "Adding indicators",
                    ],
                    1,
                    "These protect each trade.",
                ),
                q(
                    "During a drawdown the plan should…",
                    ["Increase risk", "Reduce risk", "Remove limits", "Ignore news"],
                    1,
                    "Risk goes down in drawdowns.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Professional Risk Management",
    "duration_min": 30,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "This exam covers the maths of losses, risk per trade, position sizing, stops, expectancy, drawdown limits, correlation, losing streaks and your risk plan. You need **80%** to pass.",
        ),
        callout(
            "tip",
            "Formulas",
            "Lots = risk ÷ (stop pips × pip value per lot). Gold: $100 per $1 per lot. Break-even win rate = 1 ÷ (1 + R:R). Expectancy = W × avg win − (1 − W) × avg loss.",
        ),
    ],
    "quiz": [
        q(
            "A 25% loss needs what gain to recover?",
            ["25%", "33.3%", "50%", "20%"],
            1,
            "25 ÷ 75 = 33.3%.",
        ),
        q(
            "Account $6,000, risk 1%. Risk amount?",
            ["$6", "$60", "$600", "$16"],
            1,
            "1% = $60.",
        ),
        q(
            "Risk $60, EUR/USD stop 30 pips. Size?",
            ["0.02", "0.20", "2.00", "0.60"],
            1,
            "60 ÷ 300 = 0.20.",
        ),
        q(
            "Risk $40, gold stop $8. Size?",
            ["0.05", "0.50", "0.08", "0.04"],
            0,
            "Loss per lot $800; 40 ÷ 800 = 0.05.",
        ),
        q(
            "USD/JPY at 125.00: pip value per lot is about…",
            ["$10", "$8", "$12.50", "$6.67"],
            1,
            "1,000 ÷ 125 = $8.",
        ),
        q(
            "The formula gives 0.348 lot. You trade…",
            ["0.35", "0.34", "0.30", "0.40"],
            1,
            "Round down.",
        ),
        q(
            "Which sets risk?",
            ["Leverage", "Size × stop distance", "Spread only", "Margin level"],
            1,
            "Leverage only affects margin.",
        ),
        q(
            "Ten 5% losses in a row leave about…",
            ["50%", "59.9%", "95%", "40%"],
            1,
            "0.95^10 ≈ 0.599.",
        ),
        q(
            "A stop for a sell at resistance sits…",
            [
                "Below entry",
                "Above resistance or the last swing high plus a buffer",
                "At the take profit",
                "Nowhere",
            ],
            1,
            "Above the level that proves the idea wrong.",
        ),
        q(
            "If ATR says your stop must be wider, you…",
            ["Raise risk %", "Reduce size", "Remove the stop", "Add leverage"],
            1,
            "Keep money risk constant.",
        ),
        q(
            "Break-even win rate at 3:1?",
            ["33%", "25%", "75%", "50%"],
            1,
            "1 ÷ 4 = 25%.",
        ),
        q(
            "Win 45%, avg win 2R, avg loss 1R. Expectancy?",
            ["+0.35R", "+0.45R", "−0.1R", "+0.9R"],
            0,
            "0.9 − 0.55 = 0.35R.",
        ),
        q(
            "Expectancy 0.2R, risk $100. Average per trade?",
            ["$2", "$20", "$200", "$0.20"],
            1,
            "0.2 × 100 = $20.",
        ),
        q(
            "Peak $15,000, low $12,000. Drawdown?",
            ["15%", "20%", "25%", "30%"],
            1,
            "3,000 ÷ 15,000 = 20%.",
        ),
        q(
            "Daily limit −2% on $5,000. Stop trading at…",
            ["$4,900", "$4,800", "$4,990", "$4,500"],
            0,
            "2% = $100.",
        ),
        q(
            "Long EUR/USD 1% + long GBP/USD 1% behaves like…",
            ["Two unrelated bets", "About 2% on one dollar idea", "0% risk", "A hedge"],
            1,
            "Same driver.",
        ),
        q(
            "Open risk 2.5%, limit 3%. Largest new trade?",
            ["1%", "0.5%", "2%", "No limit"],
            1,
            "3 − 2.5 = 0.5%.",
        ),
        q(
            "Win rate 50%: chance of 5 losses in a row from a given trade?",
            ["3.1%", "10%", "25%", "50%"],
            0,
            "0.5^5 ≈ 3.1%.",
        ),
        q(
            "Over 100 trades at 50% win rate, a 5-loss streak is…",
            ["Very unlikely", "Likely (about 81%)", "Impossible", "Certain"],
            1,
            "Over many trades streaks are common.",
        ),
        q(
            "In a drawdown your plan should…",
            [
                "Increase size",
                "Reduce risk per trade",
                "Remove stops",
                "Trade every news event",
            ],
            1,
            "Lower risk until recovery.",
        ),
    ],
}

COURSE = {
    "slug": "risk-management",
    "version": 1,
    "title": "Professional Risk Management",
    "subtitle": "The skill that decides whether you survive long enough to succeed",
    "summary": (
        "Learn the maths of losses, how much to risk per trade, how to size any "
        "position in forex and gold, where to place stops, how win rate and "
        "reward-to-risk create expectancy, how to set drawdown and exposure "
        "limits, why losing streaks are normal, and how to write a risk plan "
        "you follow every day."
    ),
    "level": "beginner",
    "path": "beginner",
    "position": 30,
    "hours": 3.0,
    "theme": "emerald",
    "audience": "Every trader. Start this before trading live money, and return to it often.",
    "prerequisites": ["Forex Fundamentals (pips, lots, pip value)."],
    "outcomes": [
        "Calculate the gain needed to recover any drawdown",
        "Choose a risk per trade and calculate exact lot sizes for pairs and gold",
        "Place stops by structure and volatility",
        "Calculate break-even win rate and expectancy",
        "Set daily, weekly and maximum drawdown limits",
        "Control correlated exposure",
        "Plan for losing streaks",
        "Write and follow a one-page risk plan",
    ],
    "modules": [M1, M2, M3, M4, M5, M6, M7],
    "exam": EXAM,
}
