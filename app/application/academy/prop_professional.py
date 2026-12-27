# ruff: noqa: E501, RUF001
"""Course 13: Prop Trading & the Professional Trader (Professional path)."""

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

CFTC_FOREX = (
    "CFTC: Eight things you should know before trading forex",
    "https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/CustomerAdvisory_MustKnowForex.html",
)

M1 = {
    "key": "prop-firms",
    "title": "Prop firm evaluations",
    "summary": "How funded-trader programmes work and how to pass them without breaking rules.",
    "lessons": [
        lesson(
            "prop-rules",
            "How prop firm challenges work",
            14,
            [
                "Explain profit targets, daily loss and maximum loss rules.",
                "Calculate the limits for an account.",
                "Understand the business model and its risks.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a professional trading office with several traders at multi-monitor desks, modern and bright. Landscape, licensed, no logos.",
                ),
                *p(
                    "A **prop (proprietary) trading firm** challenge lets you pay a fee to trade a simulated or funded account. Pass the rules and you may receive a share of profits. Many retail prop firms earn most of their revenue from challenge fees, and most traders do not pass.",
                ),
                diagram(
                    "prop-drawdown",
                    "Example prop rules on a $100,000 account.",
                    "Profit target at plus 10 percent, daily loss limit at minus 5 percent of the day's start, and maximum loss at minus 10 percent.",
                ),
                table(
                    ["Rule", "Common example", "Meaning"],
                    [
                        [
                            "Profit target",
                            "+8–10% phase 1, +5% phase 2",
                            "Reach it to pass the phase",
                        ],
                        [
                            "Daily loss limit",
                            "−5% of the day's starting balance or equity",
                            "Breach ends the account",
                        ],
                        [
                            "Maximum loss",
                            "−10% of the starting balance (static) or of the high-water mark (trailing)",
                            "Breach ends the account",
                        ],
                        [
                            "Minimum trading days",
                            "e.g. 4 days",
                            "Must trade at least this many days",
                        ],
                        [
                            "Restrictions",
                            "News trading, holding over weekends, copy trading, some EAs",
                            "Read the rules before paying",
                        ],
                    ],
                    "Rules differ by firm and change; always read the current terms.",
                ),
                example(
                    "Limits on a $50,000 challenge",
                    [
                        "Profit target 8%, daily loss 5%, max loss 10% (static).",
                        "Yesterday's close $51,200.",
                    ],
                    [
                        "Target = 50,000 × 1.08 = $54,000.",
                        "Today's daily limit = 51,200 × 0.95 = $48,640.",
                        "Max loss floor = 50,000 × 0.90 = $45,000.",
                    ],
                    "Today you must stay above $48,640; overall above $45,000.",
                ),
                callout(
                    "warning",
                    "Firm risk",
                    "Many prop firms are not regulated as brokers. Some have changed rules suddenly, delayed payouts or closed. Check reputation, payout history and terms, and never pay more than you can afford to lose.",
                ),
                exercise(
                    "Trailing max loss 6% on a $100,000 account. Equity peaks at $104,000. Where is the floor now?",
                    "104,000 × 0.94 = $97,760 (for a trailing rule measured from the peak). Read the firm's exact definition.",
                ),
                mistakes(
                    (
                        "Not knowing whether the daily limit uses balance or equity.",
                        "Read the definition; open trades count against equity.",
                    )
                ),
                takeaways(
                    "Challenges set a profit target and strict daily and total loss limits.",
                    "Trailing and static drawdowns behave differently.",
                    "Assess the firm itself as carefully as the rules.",
                ),
                sources(CFTC_FOREX),
            ],
            [
                q(
                    "$100,000 account, daily limit 5% of yesterday's $102,000 close. Today's floor?",
                    ["$95,000", "$96,900", "$97,000", "$102,000"],
                    1,
                    "102,000 × 0.95.",
                ),
                q(
                    "A trailing max loss moves…",
                    ["Down", "Up with new equity highs", "Never", "Randomly"],
                    1,
                    "From the high-water mark.",
                ),
                q(
                    "Most retail prop firm revenue often comes from…",
                    ["Bank loans", "Challenge fees", "Government", "Swaps"],
                    1,
                    "Business model.",
                ),
                q(
                    "Before paying for a challenge you should…",
                    [
                        "Skip reading the rules",
                        "Read rules and check the firm's reputation",
                        "Use max leverage",
                        "Ask a stranger",
                    ],
                    1,
                    "Due diligence.",
                ),
            ],
        ),
        lesson(
            "passing-challenges",
            "Passing a challenge: risk sizing for prop rules",
            12,
            [
                "Size risk so the daily limit cannot be hit by a normal bad day.",
                "Plan the challenge week by week.",
            ],
            [
                *p(
                    "Most failures come from one bad day, not a bad strategy. Size risk so that your worst normal day stays well inside the daily limit.",
                ),
                table(
                    [
                        "Risk per trade",
                        "Losses to hit a 5% daily limit",
                        "Losses to hit a 10% max loss",
                    ],
                    [["0.5%", "10", "20"], ["1%", "5", "10"], ["2%", "2–3", "5"]],
                    "Approximate, ignoring compounding.",
                ),
                steps(
                    "Risk 0.5% per trade; max 3 trades per day.",
                    "Personal daily stop at −1.5% (well inside the firm's −5%).",
                    "No trading in news windows if the firm restricts them.",
                    "Once halfway to target, keep the same risk; don't rush.",
                    "Near the target, reduce risk to 0.25% to avoid giving it back.",
                    title="A conservative challenge plan",
                ),
                example(
                    "Time to target",
                    [
                        "Expectancy +0.3R per trade, risk 0.5%, about 10 trades a week. Target +8%."
                    ],
                    [
                        "Expected gain per trade = 0.3 × 0.5% = 0.15%.",
                        "Per week ≈ 10 × 0.15% = 1.5%.",
                        "Weeks to 8% ≈ 8 ÷ 1.5 ≈ 5.3 weeks (with variance).",
                    ],
                    "Choose firms without short time limits, or accept that a realistic pace takes weeks.",
                ),
                exercise(
                    "You are at +6% with a 10% target, and you lose two trades. Should you double risk to finish faster?",
                    "No. Keep risk fixed; doubling risk is how passed challenges become failed ones.",
                ),
                mistakes(
                    ("Gambling the last days of a challenge.", "Same risk to the end.")
                ),
                takeaways(
                    "Small risk keeps daily limits out of reach.",
                    "Use a personal daily stop tighter than the firm's.",
                    "A realistic pace takes weeks.",
                ),
            ],
            [
                q(
                    "At 1% risk, how many losses hit a 5% daily limit (approx.)?",
                    ["2", "5", "10", "20"],
                    1,
                    "5 × 1%.",
                ),
                q(
                    "Personal daily stop should be…",
                    [
                        "Wider than the firm's",
                        "Tighter than the firm's",
                        "Removed",
                        "Random",
                    ],
                    1,
                    "Margin of safety.",
                ),
                q(
                    "Expectancy 0.2R, risk 1%, 10 trades a week: expected weekly gain ≈",
                    ["0.2%", "2%", "10%", "20%"],
                    1,
                    "10 × 0.2 × 1%.",
                ),
                q(
                    "Near the target, risk should…",
                    ["Increase", "Stay the same or reduce", "Double", "Be removed"],
                    1,
                    "Protect progress.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "trading-business",
    "title": "Trading as a business",
    "summary": "Plans, records, reports and regulation.",
    "lessons": [
        lesson(
            "business-plan",
            "Your trading business plan and records",
            12,
            [
                "Write a trading business plan.",
                "Keep records for performance and taxes.",
            ],
            [
                table(
                    ["Section", "Contents"],
                    [
                        [
                            "Goals",
                            "Process goals and realistic return ranges, not promises",
                        ],
                        ["Markets and style", "Instruments, sessions, timeframes"],
                        ["Strategies", "Rule sets with tested metrics"],
                        ["Risk", "Per trade, daily, weekly, drawdown actions"],
                        [
                            "Capital",
                            "Starting capital, withdrawals, what is never at risk",
                        ],
                        ["Costs", "Spreads, commissions, data, VPS, software"],
                        ["Review", "Weekly and monthly review schedule"],
                    ],
                ),
                bullets(
                    "Monthly broker statements and trade history exports.",
                    "Deposits and withdrawals with dates.",
                    "Business expenses (VPS, data, education).",
                    "Your journal and monthly reviews.",
                    title="Records to keep",
                ),
                example(
                    "Monthly report",
                    [
                        "Start equity $12,000; end $12,540. No deposits or withdrawals. 42 trades, +9.5R. Costs $210."
                    ],
                    [
                        "Return = 540 ÷ 12,000 = 4.5%.",
                        "Average per trade = 9.5 ÷ 42 ≈ +0.23R.",
                        "Costs were 210 ÷ (540 + 210) = 28% of gross profit.",
                    ],
                    "Good month; costs are a large share, worth reviewing.",
                ),
                callout(
                    "tip",
                    "Taxes",
                    "Trading profits may be taxable where you live. Keep full records and ask a qualified local tax adviser.",
                ),
                exercise(
                    "Start $8,000, end $7,600, deposit $500 during the month. What was the trading result?",
                    "Trading P/L = 7,600 − 8,000 − 500 = −$900 (−11.25% of starting equity).",
                ),
                mistakes(
                    (
                        "Counting deposits as profit.",
                        "Separate cash flows from trading results.",
                    )
                ),
                takeaways(
                    "A written business plan covers goals, strategies, risk, capital, costs and reviews.",
                    "Keep statements, cash flows and expenses for performance and taxes.",
                ),
            ],
            [
                q(
                    "Start $10,000, end $10,300, no flows. Return?",
                    ["3%", "30%", "0.3%", "13%"],
                    0,
                    "300 ÷ 10,000.",
                ),
                q(
                    "Deposits during the month should be…",
                    [
                        "Counted as profit",
                        "Separated from trading P/L",
                        "Ignored",
                        "Hidden",
                    ],
                    1,
                    "Cash flow, not profit.",
                ),
                q(
                    "A business plan's goals should be…",
                    [
                        "Promised returns",
                        "Process goals and realistic ranges",
                        "Double every month",
                        "Secret",
                    ],
                    1,
                    "Realistic.",
                ),
                q(
                    "For taxes you should…",
                    [
                        "Guess",
                        "Keep records and ask a local adviser",
                        "Ignore",
                        "Ask on forums",
                    ],
                    1,
                    "Professional advice.",
                ),
            ],
        ),
        lesson(
            "regulation-fraud",
            "Regulation, managing others' money and fraud prevention",
            12,
            [
                "Know when managing money for others needs a licence.",
                "Protect yourself and others from fraud.",
            ],
            [
                *p(
                    "Trading your own money is one thing. Managing other people's money, selling signals with guarantees, or pooling funds usually requires a licence in most countries. Doing it without one can be illegal even with good intentions.",
                ),
                table(
                    ["Activity", "Usually"],
                    [
                        [
                            "Trading your own account",
                            "No licence needed (broker rules apply)",
                        ],
                        [
                            "Managing others' accounts or pooled funds",
                            "Licence or registration required",
                        ],
                        [
                            "Selling education",
                            "Generally allowed; no performance guarantees",
                        ],
                        [
                            "Selling signals or copy trading",
                            "May require registration in some countries; check locally",
                        ],
                    ],
                    "General guide only. Check with your national regulator.",
                ),
                bullets(
                    "Never promise returns; show verified records with drawdowns.",
                    "Never take custody of other people's money for trading without a licence.",
                    "Use read-only access for performance verification.",
                    "Report suspicious 'investment managers' to your regulator.",
                    title="Professional standards",
                ),
                example(
                    "A friend's offer",
                    [
                        "A friend wants to send you $5,000 to trade for a 50% profit share."
                    ],
                    [
                        "This is managing someone else's money for a fee.",
                        "In many countries it needs a licence; losses can also damage the relationship.",
                    ],
                    "Decline, or teach them to trade their own account instead.",
                ),
                exercise(
                    "Someone asks for your master password so they can 'pass your challenge for you'. What risks are involved?",
                    "Breaching the firm's rules (account cancelled), losing control of your account, and possible fraud. Never share master passwords.",
                ),
                mistakes(
                    (
                        "Running an unlicensed 'investment group'.",
                        "Trade your own money; refer others to licensed services.",
                    )
                ),
                takeaways(
                    "Managing other people's money usually needs a licence.",
                    "No promised returns; verified records only.",
                    "Protect credentials and report fraud.",
                ),
                sources(CFTC_FOREX),
            ],
            [
                q(
                    "Managing pooled funds for others usually requires…",
                    ["Nothing", "A licence or registration", "A VPS", "A bonus"],
                    1,
                    "Regulated activity.",
                ),
                q(
                    "Selling education should never include…",
                    ["Lessons", "Performance guarantees", "Exercises", "Risk warnings"],
                    1,
                    "No guarantees.",
                ),
                q(
                    "Someone asks for your master password to pass a challenge. You…",
                    [
                        "Share it",
                        "Refuse",
                        "Share the investor password with them to trade",
                        "Post it",
                    ],
                    1,
                    "Never share.",
                ),
                q(
                    "Verified performance is best shown with…",
                    [
                        "Screenshots",
                        "Read-only access or verified statements with drawdowns",
                        "Testimonials",
                        "Promises",
                    ],
                    1,
                    "Verification.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Prop Trading & the Professional Trader",
    "duration_min": 20,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers prop rules and maths, challenge risk planning, business plans, records, regulation and fraud prevention. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Prop maths",
            "Daily floor = day start × (1 − daily %). Static max floor = start × (1 − max %). Trailing floor follows the equity peak.",
        ),
    ],
    "quiz": [
        q(
            "$200,000 account, 10% target. Target equity?",
            ["$210,000", "$220,000", "$202,000", "$300,000"],
            1,
            "200,000 × 1.10.",
        ),
        q(
            "Day start $98,000, daily limit 5%. Floor?",
            ["$93,100", "$95,000", "$93,000", "$98,000"],
            0,
            "98,000 × 0.95.",
        ),
        q(
            "Static 10% max loss on $50,000. Floor?",
            ["$45,000", "$40,000", "$49,000", "$55,000"],
            0,
            "50,000 × 0.90.",
        ),
        q(
            "Trailing 5% from a $110,000 peak. Floor?",
            ["$104,500", "$105,000", "$100,000", "$110,000"],
            0,
            "110,000 × 0.95.",
        ),
        q(
            "Retail prop firms are often…",
            [
                "Always regulated brokers",
                "Not regulated as brokers",
                "Government agencies",
                "Banks",
            ],
            1,
            "Check reputation.",
        ),
        q(
            "At 0.5% risk, losses to hit −5% daily (approx.):",
            ["5", "10", "20", "2"],
            1,
            "10 × 0.5%.",
        ),
        q(
            "Personal daily stop vs firm's:",
            ["Wider", "Tighter", "Same always", "None"],
            1,
            "Safety margin.",
        ),
        q(
            "Expectancy 0.25R, risk 0.5%, 12 trades a week ≈",
            ["1.5%", "3%", "0.5%", "6%"],
            0,
            "12 × 0.25 × 0.5%.",
        ),
        q(
            "Near target you should…",
            ["Double risk", "Keep or reduce risk", "Remove stops", "Trade news"],
            1,
            "Protect.",
        ),
        q(
            "Start $5,000, end $5,250, no flows:",
            ["5%", "25%", "2.5%", "0.5%"],
            0,
            "250 ÷ 5,000.",
        ),
        q(
            "Start $6,000, end $6,200, deposit $500:",
            ["+$200", "−$300", "+$700", "$0"],
            1,
            "6,200 − 6,000 − 500.",
        ),
        q(
            "Records to keep:",
            [
                "Statements, flows, expenses, journal",
                "Nothing",
                "Only wins",
                "Only screenshots",
            ],
            0,
            "Complete records.",
        ),
        q(
            "Taxes:",
            ["Ignore", "Ask a qualified local adviser", "Forums decide", "Never apply"],
            1,
            "Professional advice.",
        ),
        q(
            "Managing a friend's money for a profit share:",
            ["Always fine", "Often needs a licence", "Required", "Risk-free"],
            1,
            "Regulated.",
        ),
        q(
            "Promising returns when selling education is…",
            ["Good marketing", "Misleading and often illegal", "Required", "Fine"],
            1,
            "No guarantees.",
        ),
        q(
            "Sharing your master password:",
            ["Never", "Only with friends", "With prop firms", "Online"],
            0,
            "Never.",
        ),
    ],
}

COURSE = {
    "slug": "prop-and-professional",
    "version": 1,
    "title": "Prop Trading & the Professional Trader",
    "subtitle": "Pass evaluations safely and run your trading like a business",
    "summary": (
        "Understand how prop firm challenges work and the maths of their "
        "daily and maximum loss rules, plan a challenge with conservative risk, "
        "write a trading business plan, keep proper records and reports, and "
        "know the regulatory and fraud risks of managing or marketing trading."
    ),
    "level": "professional",
    "path": "professional",
    "position": 130,
    "hours": 2.0,
    "theme": "lime",
    "audience": "Traders considering prop firm challenges or treating trading as a business.",
    "prerequisites": [
        "Professional Risk Management",
        "Trading Psychology & Discipline",
    ],
    "outcomes": [
        "Calculate prop firm profit targets and loss floors",
        "Plan a challenge with conservative risk",
        "Write a trading business plan",
        "Keep records and produce monthly reports",
        "Understand licensing rules and prevent fraud",
    ],
    "modules": [M1, M2],
    "exam": EXAM,
}
