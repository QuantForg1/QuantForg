# ruff: noqa: E501, RUF001
"""Course 9: Trading Psychology & Discipline (Advanced path)."""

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
    steps,
    table,
    takeaways,
)

M1 = {
    "key": "emotions",
    "title": "Emotions and biases",
    "summary": "Fear, greed and the thinking errors that cost traders money.",
    "lessons": [
        lesson(
            "fear-greed",
            "Fear, greed and the emotional cycle",
            12,
            [
                "Recognise fear and greed in your own trading.",
                "Explain the emotional cycle and how rules break it.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a person sitting calmly with eyes closed at a desk in front of trading screens, deep breath, soft natural light. Landscape, licensed.",
                ),
                *p(
                    "Trading puts money, uncertainty and quick feedback together, the perfect mix for emotional decisions. **Fear** makes you exit winners early, skip valid setups after losses, or move stops away. **Greed** makes you oversize, chase moves, and hold past your target.",
                ),
                diagram(
                    "emotion-cycle",
                    "The emotional cycle that rules and fixed risk interrupt.",
                    "A circle of emotions: hope, excitement, greed, anxiety, fear, revenge and giving up, then hope again.",
                ),
                table(
                    ["Emotion", "Typical action", "Rule that helps"],
                    [
                        [
                            "Fear",
                            "Closing winners at +0.3R",
                            "Partial at 1R only if planned; otherwise let the target or stop decide",
                        ],
                        ["Greed", "Doubling size after wins", "Fixed % risk per trade"],
                        [
                            "Hope",
                            "Removing the stop",
                            "Stop is set before entry and never widened",
                        ],
                        [
                            "Regret",
                            "Jumping into a missed move",
                            "If the plan's entry is gone, the trade is gone",
                        ],
                    ],
                ),
                example(
                    "The cost of cutting winners",
                    [
                        "Strategy: 40% win rate, planned winners +2R, losers −1R.",
                        "Out of fear you close winners at +1R instead.",
                    ],
                    [
                        "Planned expectancy: 0.4 × 2 − 0.6 × 1 = +0.2R.",
                        "Actual: 0.4 × 1 − 0.6 × 1 = −0.2R.",
                    ],
                    "Fear alone turned a winning system into a losing one.",
                ),
                exercise(
                    "Look at your last 10 trades. How many exits followed the plan exactly?",
                    "There is no single answer. Anything below 9 out of 10 shows where discipline, not strategy, is costing you.",
                ),
                mistakes(
                    (
                        "Believing you can 'feel' when to exit.",
                        "Decide exits before entering.",
                    )
                ),
                takeaways(
                    "Fear cuts winners and skips setups; greed oversizes and chases.",
                    "Rules decided in advance break the emotional cycle.",
                ),
            ],
            [
                q(
                    "Fear often causes traders to…",
                    [
                        "Hold winners to target",
                        "Exit winners early",
                        "Use smaller stops",
                        "Trade less news",
                    ],
                    1,
                    "Classic fear behaviour.",
                ),
                q(
                    "Win 40%, winners +1R, losers −1R. Expectancy?",
                    ["+0.2R", "−0.2R", "0", "+0.4R"],
                    1,
                    "0.4 − 0.6.",
                ),
                q(
                    "Greed often shows as…",
                    [
                        "Oversizing after wins",
                        "Skipping trades",
                        "Wider stops",
                        "Journaling",
                    ],
                    0,
                    "Overconfidence.",
                ),
                q(
                    "The best defence against emotions is…",
                    [
                        "More indicators",
                        "Rules decided in advance",
                        "Bigger size",
                        "More screens",
                    ],
                    1,
                    "Pre-commitment.",
                ),
            ],
        ),
        lesson(
            "biases",
            "Thinking biases in trading",
            11,
            [
                "Name the common cognitive biases.",
                "Apply a counter-habit for each.",
            ],
            [
                table(
                    ["Bias", "In trading", "Counter-habit"],
                    [
                        [
                            "Loss aversion",
                            "Losses hurt about twice as much as gains please, so you hold losers",
                            "Hard stops; judge results in R over many trades",
                        ],
                        [
                            "Confirmation bias",
                            "Only seeing evidence for your view",
                            "Write the case against the trade before entering",
                        ],
                        [
                            "Recency bias",
                            "Last 3 trades decide how you feel about the strategy",
                            "Review samples of 50+ trades",
                        ],
                        [
                            "Overconfidence",
                            "Raising risk after a winning streak",
                            "Fixed risk; increase only by written rule",
                        ],
                        [
                            "Gambler's fallacy",
                            "'I've lost 5 in a row, the next must win'",
                            "Each trade is independent",
                        ],
                        [
                            "Sunk cost",
                            "Adding to a loser because you're already in",
                            "Never add to a losing position",
                        ],
                    ],
                ),
                example(
                    "Gambler's fallacy",
                    ["Win rate 50%. You have lost 5 in a row."],
                    [
                        "The chance the next trade wins is still about 50%.",
                        "Doubling size 'because it's due' only increases risk.",
                    ],
                    "Streaks do not change the next trade's odds; keep size fixed.",
                ),
                exercise(
                    "Before your next trade, write one reason it could fail. Did it change your plan?",
                    "Writing the opposing case often reveals a nearby level, news event or weak trend you had ignored.",
                ),
                mistakes(
                    ("Judging a strategy on the last week.", "Use large samples.")
                ),
                takeaways(
                    "Biases are normal; habits counter them.",
                    "Each trade is independent; samples matter.",
                ),
            ],
            [
                q(
                    "Loss aversion leads traders to…",
                    [
                        "Cut losers fast",
                        "Hold losers too long",
                        "Trade less",
                        "Journal more",
                    ],
                    1,
                    "Avoiding the pain of a realised loss.",
                ),
                q(
                    "After 5 losses at 50% win rate, the next trade's win chance is…",
                    ["Higher", "Lower", "About the same", "Zero"],
                    2,
                    "Independent.",
                ),
                q(
                    "A counter to confirmation bias:",
                    [
                        "Only read bullish news",
                        "Write the case against the trade",
                        "Add indicators",
                        "Trade more",
                    ],
                    1,
                    "Seek disconfirming evidence.",
                ),
                q(
                    "Recency bias means…",
                    [
                        "Judging by recent results only",
                        "Long-term thinking",
                        "Using recent data correctly",
                        "A type of order",
                    ],
                    0,
                    "Overweighting the latest outcomes.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "discipline",
    "title": "Discipline under pressure",
    "summary": "Revenge trading, FOMO, tilt and losing streaks.",
    "lessons": [
        lesson(
            "revenge-fomo",
            "Revenge trading, FOMO and tilt",
            12,
            [
                "Spot the early signs of tilt.",
                "Use circuit breakers that stop the damage.",
            ],
            [
                *p(
                    "**Revenge trading** is trading to win back a loss immediately. **FOMO** (fear of missing out) is jumping into a move after it has started. **Tilt** is the state where emotion, not your plan, is choosing trades. Most account blow-ups happen in a few tilted hours, not over months.",
                ),
                bullets(
                    "You increase size after a loss.",
                    "You enter without your checklist.",
                    "You switch pairs or timeframes looking for 'anything'.",
                    "You feel heat, a fast heartbeat or anger.",
                    title="Early warning signs",
                ),
                steps(
                    "Daily loss limit reached → platform closed for the day.",
                    "Two rule-breaks in a day → stop trading, write what happened.",
                    "After any big loss → 30-minute break away from screens before the next trade.",
                    "Missed a move → write it in the journal instead of chasing it.",
                    title="Circuit breakers",
                ),
                example(
                    "How tilt compounds",
                    [
                        "Account $5,000. Planned risk $50. After a loss you risk $150, then $300."
                    ],
                    [
                        "Planned 3 losses: 3 × $50 = $150 (3%).",
                        "Tilted 3 losses: $50 + $150 + $300 = $500 (10%).",
                    ],
                    "Same three losing trades, more than three times the damage.",
                ),
                exercise(
                    "You just lost 1R and feel angry. Write the exact next step your plan says.",
                    "For example: 'Stand up, 30-minute break, review the trade in the journal, only then check the checklist for any new setup.'",
                ),
                mistakes(
                    (
                        "Thinking you'll stop 'after one more'.",
                        "Make stopping automatic with written circuit breakers.",
                    )
                ),
                takeaways(
                    "Revenge, FOMO and tilt cause most blow-ups.",
                    "Circuit breakers stop damage before willpower runs out.",
                ),
            ],
            [
                q(
                    "Revenge trading is…",
                    [
                        "Following the plan",
                        "Trading to win back a loss immediately",
                        "Hedging",
                        "Journaling",
                    ],
                    1,
                    "Definition.",
                ),
                q(
                    "Planned risk $40; tilted trades risk $40, $120, $240. Total if all lose?",
                    ["$120", "$400", "$240", "$40"],
                    1,
                    "40 + 120 + 240.",
                ),
                q(
                    "A good response to a big loss:",
                    [
                        "Double size",
                        "Take a break before the next trade",
                        "Switch to scalping",
                        "Remove the stop",
                    ],
                    1,
                    "Circuit breaker.",
                ),
                q(
                    "FOMO usually leads to…",
                    [
                        "Good entries",
                        "Chasing late entries",
                        "Lower risk",
                        "Fewer trades",
                    ],
                    1,
                    "Chasing.",
                ),
            ],
        ),
        lesson(
            "losing-streaks-mind",
            "Surviving losing streaks",
            10,
            [
                "Separate execution errors from normal variance.",
                "Follow a streak protocol.",
            ],
            [
                *p(
                    "A losing streak is either normal variance or a sign something is wrong. The way to tell: did you **follow your rules**? If yes, and the sample is small, it is probably variance. If you broke rules, the problem is execution.",
                ),
                table(
                    ["Question", "If yes", "If no"],
                    [
                        [
                            "Did every trade follow the plan?",
                            "Likely variance: keep going at reduced risk",
                            "Fix execution first",
                        ],
                        [
                            "Is the market regime the same as when the strategy worked?",
                            "Continue",
                            "Pause that strategy",
                        ],
                        [
                            "Is the streak within your tested worst case?",
                            "Normal",
                            "Review the strategy",
                        ],
                    ],
                ),
                example(
                    "Streak protocol",
                    [
                        "7 losses in a row; journal shows all trades followed the plan.",
                        "Backtest worst streak: 9 losses.",
                    ],
                    [
                        "Within tested worst case.",
                        "Plan rule: after −6R, halve risk until a new equity high.",
                    ],
                    "Continue calmly at half risk; no strategy hopping.",
                ),
                exercise(
                    "During a streak you notice 3 of 8 trades had no checklist. What is the priority?",
                    "Execution. Fix rule-following before judging the strategy.",
                ),
                mistakes(
                    (
                        "Changing strategy after every streak.",
                        "Judge strategies on large samples and tested worst cases.",
                    )
                ),
                takeaways(
                    "Check execution first, then regime, then the strategy.",
                    "Reduce risk during streaks; never increase it to recover.",
                ),
            ],
            [
                q(
                    "First question during a streak:",
                    [
                        "Which new strategy to buy",
                        "Did I follow my rules?",
                        "How to double size",
                        "Which broker to blame",
                    ],
                    1,
                    "Execution first.",
                ),
                q(
                    "A streak within the tested worst case is…",
                    [
                        "Proof the strategy failed",
                        "Normal variance",
                        "Fraud",
                        "Impossible",
                    ],
                    1,
                    "Expected.",
                ),
                q(
                    "During streaks risk should…",
                    ["Increase", "Decrease or stay fixed", "Be removed", "Double"],
                    1,
                    "Protect capital.",
                ),
                q(
                    "Strategy hopping leads to…",
                    [
                        "Better results",
                        "Never learning what works",
                        "Lower costs",
                        "Fewer losses",
                    ],
                    1,
                    "No large samples.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "professional-mindset",
    "title": "The professional mindset",
    "summary": "Routines, process goals and thinking in probabilities.",
    "lessons": [
        lesson(
            "routines-process",
            "Routines and process goals",
            11,
            [
                "Build pre-, during- and post-session routines.",
                "Set process goals instead of money goals.",
            ],
            [
                table(
                    ["When", "Routine"],
                    [
                        [
                            "Before",
                            "Sleep and health check; calendar; mark levels; write planned setups; set alerts",
                        ],
                        [
                            "During",
                            "Only take setups from the plan; checklist before each order; log entries",
                        ],
                        [
                            "After",
                            "Journal every trade with screenshots; score rule-following; note one lesson",
                        ],
                    ],
                ),
                *p(
                    "Money goals ('make $500 this week') push you to force trades. **Process goals** are fully in your control: 'follow the checklist on 100% of trades', 'journal every trade the same day', 'no trades in the news window'.",
                ),
                example(
                    "Weekly process score",
                    [
                        "10 trades. Checklist used on 9. Journaled 10. One trade in a news window."
                    ],
                    [
                        "Checklist 9/10 = 90%.",
                        "Journal 10/10 = 100%.",
                        "News rule broken once.",
                    ],
                    "Process focus for next week: zero news-window trades.",
                ),
                exercise(
                    "Rewrite this goal as a process goal: 'Make 10% this month.'",
                    "For example: 'Risk 1% per trade, follow the checklist on every trade, and journal every trade the same day this month.'",
                ),
                mistakes(
                    (
                        "Setting daily money targets.",
                        "Set process targets; let results follow.",
                    )
                ),
                takeaways(
                    "Routines before, during and after each session.",
                    "Process goals are in your control; money goals are not.",
                ),
            ],
            [
                q(
                    "A process goal is…",
                    [
                        "Make $1,000",
                        "Follow the checklist on every trade",
                        "Win 80%",
                        "Double the account",
                    ],
                    1,
                    "Fully controllable.",
                ),
                q(
                    "Checklist used on 8 of 10 trades =",
                    ["80%", "8%", "20%", "100%"],
                    0,
                    "8 ÷ 10.",
                ),
                q(
                    "Money targets often cause…",
                    ["Patience", "Forced trades", "Lower risk", "Better sleep"],
                    1,
                    "Pressure to trade.",
                ),
                q(
                    "Post-session routine includes…",
                    [
                        "Opening new trades",
                        "Journaling and scoring rule-following",
                        "Raising leverage",
                        "Deleting history",
                    ],
                    1,
                    "Review.",
                ),
            ],
        ),
        lesson(
            "probabilistic-thinking",
            "Thinking in probabilities",
            11,
            [
                "Judge decisions by process, not single outcomes.",
                "Accept that any single trade can lose.",
            ],
            [
                photo(
                    "hero",
                    "Photo of an open notebook with handwritten trade notes and probabilities next to dice and a pen, professional desk. Landscape, licensed.",
                ),
                *p(
                    "A good trade can lose and a bad trade can win. Professionals think like a casino or an insurer: the edge shows over many trades, not in one. Your job is to take every valid setup at the same risk and let the sample play out.",
                ),
                table(
                    ["", "Followed the plan", "Broke the plan"],
                    [
                        [
                            "Won",
                            "Good decision, good outcome",
                            "Bad decision, lucky outcome (dangerous)",
                        ],
                        [
                            "Lost",
                            "Good decision, normal loss",
                            "Bad decision, deserved loss",
                        ],
                    ],
                ),
                callout(
                    "key",
                    "The most dangerous trade",
                    "A rule-break that wins teaches you to break rules. Mark it as a mistake in your journal, even though it made money.",
                ),
                example(
                    "Same edge, different outcomes",
                    [
                        "Strategy expectancy +0.3R. Next 10 trades: 3 wins at +2R, 7 losses at −1R."
                    ],
                    [
                        "Result: 3 × 2 − 7 × 1 = −1R over 10 trades.",
                        "Over 200 trades the expected result is about +60R.",
                    ],
                    "Ten trades are noise; hundreds show the edge.",
                ),
                exercise(
                    "You broke your rules, moved your stop, and the trade recovered to a profit. How do you grade it?",
                    "Bad decision, lucky outcome: log it as a rule-break and fix the cause.",
                ),
                mistakes(
                    (
                        "Judging yourself by today's P&L.",
                        "Judge by rule-following; results follow over samples.",
                    )
                ),
                takeaways(
                    "Edges show over large samples.",
                    "Grade decisions, not outcomes.",
                    "A winning rule-break is still a mistake.",
                ),
            ],
            [
                q(
                    "A rule-break that wins is…",
                    [
                        "Proof of skill",
                        "A dangerous lesson to correct",
                        "Fine",
                        "Required",
                    ],
                    1,
                    "It reinforces bad behaviour.",
                ),
                q(
                    "3 wins at +2R and 7 losses at −1R =",
                    ["−1R", "+1R", "+6R", "−7R"],
                    0,
                    "6 − 7.",
                ),
                q(
                    "Expectancy +0.3R over 200 trades ≈",
                    ["+6R", "+60R", "+600R", "−60R"],
                    1,
                    "0.3 × 200.",
                ),
                q(
                    "Professionals judge themselves mainly by…",
                    [
                        "Daily P&L",
                        "Following their process",
                        "Number of trades",
                        "Screen count",
                    ],
                    1,
                    "Process.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Trading Psychology & Discipline",
    "duration_min": 20,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers fear and greed, biases, revenge trading and tilt, losing streaks, routines, process goals and probabilistic thinking. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Remember",
            "Grade decisions by whether you followed your plan, not by the single outcome.",
        ),
    ],
    "quiz": [
        q(
            "Fear typically makes traders…",
            ["Hold winners", "Cut winners early", "Use bigger size", "Journal more"],
            1,
            "Fear behaviour.",
        ),
        q(
            "Greed typically makes traders…",
            ["Oversize", "Skip trades", "Exit early", "Use stops"],
            0,
            "Overconfidence.",
        ),
        q(
            "Win 50%, winners cut to +0.5R, losers −1R. Expectancy?",
            ["−0.25R", "+0.25R", "0", "+0.5R"],
            0,
            "0.25 − 0.5.",
        ),
        q(
            "Loss aversion causes…",
            ["Holding losers", "Cutting losers", "Trading less", "Lower spreads"],
            0,
            "Avoiding realised pain.",
        ),
        q(
            "Gambler's fallacy:",
            [
                "The next trade is 'due' to win",
                "Trades are independent",
                "Using stops",
                "Journaling",
            ],
            0,
            "False belief.",
        ),
        q(
            "Counter to recency bias:",
            [
                "Judge on the last 3 trades",
                "Review large samples",
                "Trade more",
                "Ignore results",
            ],
            1,
            "Samples.",
        ),
        q(
            "Revenge trading is…",
            [
                "Planned trading",
                "Trading to win back a loss now",
                "Hedging",
                "Scalping",
            ],
            1,
            "Definition.",
        ),
        q(
            "Tilt warning sign:",
            [
                "Following the checklist",
                "Raising size after a loss",
                "Taking breaks",
                "Journaling",
            ],
            1,
            "Classic sign.",
        ),
        q(
            "Circuit breaker example:",
            [
                "Close platform at daily limit",
                "Add to losers",
                "Move stops",
                "Trade news",
            ],
            0,
            "Automatic stop.",
        ),
        q(
            "First check in a losing streak:",
            ["Rule-following", "New strategy", "New broker", "Bigger size"],
            0,
            "Execution first.",
        ),
        q(
            "Streak within tested worst case:",
            ["Normal", "Strategy broken", "Fraud", "Impossible"],
            0,
            "Variance.",
        ),
        q(
            "Process goal:",
            [
                "Make $2,000",
                "Journal every trade same day",
                "Win 90%",
                "Double account",
            ],
            1,
            "Controllable.",
        ),
        q(
            "Money targets often lead to…",
            ["Forced trades", "Patience", "Lower risk", "Better sleep"],
            0,
            "Pressure.",
        ),
        q(
            "Bad decision, lucky win should be…",
            ["Celebrated", "Logged as a mistake", "Repeated", "Hidden"],
            1,
            "Fix the cause.",
        ),
        q(
            "Expectancy +0.25R over 400 trades ≈",
            ["+10R", "+100R", "+1,000R", "+25R"],
            1,
            "0.25 × 400.",
        ),
        q(
            "Ten trades are…",
            ["A reliable sample", "Mostly noise", "Enough to judge", "A year of data"],
            1,
            "Too small.",
        ),
    ],
}

COURSE = {
    "slug": "trading-psychology",
    "version": 1,
    "title": "Trading Psychology & Discipline",
    "subtitle": "Master the trader, not just the market",
    "summary": (
        "Understand how fear, greed and thinking biases change your decisions, "
        "stop revenge trading and tilt with circuit breakers, survive losing "
        "streaks, build professional routines and process goals, and learn to "
        "judge decisions in probabilities instead of single outcomes."
    ),
    "level": "advanced",
    "path": "advanced",
    "position": 90,
    "hours": 2.0,
    "theme": "orange",
    "audience": "Every trader who has broken their own rules, which is every trader.",
    "prerequisites": ["Professional Risk Management"],
    "outcomes": [
        "Recognise fear, greed and the emotional cycle",
        "Counter common thinking biases",
        "Use circuit breakers against revenge trading and tilt",
        "Handle losing streaks with a protocol",
        "Build routines and process goals",
        "Think in probabilities and grade decisions, not outcomes",
    ],
    "modules": [M1, M2, M3],
    "exam": EXAM,
}
