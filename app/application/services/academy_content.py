# ruff: noqa: E501, RUF001
"""QuantForg Academy: built-in courses seeded once (see academy_seed.py).

Plain text bodies (paragraphs separated by a blank line; lines starting with
"• " read as bullets). Quizzes use the studio format: question line, options,
the correct option starts with "*". Education only: no promises of profit.
"""

from __future__ import annotations

from typing import Any

Lesson = dict[str, Any]
Course = dict[str, Any]

COURSES: list[Course] = [
    {
        "slug": "risk-management-basics",
        "title": "Risk management that keeps you in the game",
        "summary": "Why most traders lose, how to size every trade, and the daily limits that survive a losing streak.",
        "level": "beginner",
        "lessons": [
            {
                "title": "Why most retail traders lose money",
                "duration_min": 6,
                "body": """Regulators that publish broker data report that roughly 70% to 89% of retail accounts trading forex and CFDs lose money. The reasons repeat: trades that are too large, no plan, and decisions made in the heat of the moment.

Leverage is the main amplifier. With 1:100 leverage, a 1% move against a fully used account wipes out the account. Leverage itself is not the problem; position size is.

The traders who last focus on three things:
• Survival first: a small, fixed risk on every trade.
• A repeatable method with a positive expectancy.
• A record of every trade, reviewed honestly.

This course covers the first point in detail, because without it the other two never get a chance.""",
                "quiz": """What usually decides how much a trade can lose?
The leverage the broker offers
*The position size (lot size) you choose
The time of day

Which habit do surviving traders share?
Doubling the size after a loss
*A small, fixed risk on every trade
Trading every news release""",
            },
            {
                "title": "Risk per trade and lot size",
                "duration_min": 7,
                "body": """Decide the money you accept to lose before you decide anything else. Most professionals risk 0.5% to 1% of the account per trade.

The lot size follows from three numbers: the money at risk, the stop distance, and the value of a price move.

For gold (XAUUSD), one lot is 100 ounces, so a $1.00 move is $100 per lot. With a $1,000 account, 1% risk is $10. If your stop is $5 away, one lot would lose $500, so the right size is $10 ÷ $500 = 0.02 lot.

If the result is smaller than your broker's minimum (usually 0.01 lot), even the smallest trade risks more than you planned. The honest choices are a tighter stop, a larger account, or no trade.

Use the free lot size calculator at quantforg.com/tools/lot-size to check any trade in seconds.""",
                "quiz": """You have $2,000 and risk 1% with a $5 stop on gold. What is the lot size?
0.4 lot
*0.04 lot
0.004 lot

What should you do if the right size is below the 0.01 minimum?
Trade 0.01 anyway
*Use a tighter stop, a larger account, or skip the trade
Remove the stop loss""",
            },
            {
                "title": "Stop loss and reward-to-risk",
                "duration_min": 6,
                "body": """A stop loss is the price where your idea is proven wrong. Place it where the market structure says you are wrong, not where the loss feels comfortable, then size the trade to that stop.

Reward-to-risk (R) compares the target to the stop. A trade that risks $10 to make $20 is a 2R trade.

Expectancy tells you whether a method makes money over many trades: win rate × average win − loss rate × average loss, in R. With a 40% win rate and 2R targets: 0.4 × 2 − 0.6 × 1 = +0.2R per trade. A positive number is what you need; a high win rate is not.

Never move a stop further away to avoid a loss. That turns a planned 1R loss into an unplanned large one.""",
                "quiz": """A method wins 40% of trades with 2R targets and 1R losses. What is its expectancy?
-0.2R
*+0.2R
+0.8R

When is it acceptable to move the stop further away?
When the price gets close to it
*Never; it turns a planned loss into a larger one
When news is coming""",
            },
            {
                "title": "Daily stops and losing streaks",
                "duration_min": 6,
                "body": """Every method has losing streaks. With a 45% win rate, a run of 8 losses in a row is normal over a few hundred trades.

Losses compound. At 1% risk, ten losses in a row cost about 9.6% of the account. At 3% they cost about 26%; at 5% about 40%. A 40% drawdown needs a 67% gain just to get back to the start.

A daily stop limits the damage of a bad day. Many traders stop for the day after a 2% to 3% loss, and pause after three losses in a row. The QuantForg robot uses the same idea: a daily stop and a pause after consecutive losses.

Run your own numbers with the risk of ruin calculator at quantforg.com/tools/risk-of-ruin.""",
                "quiz": """At 1% risk per trade, roughly how much do ten losses in a row cost?
About 1%
*About 10%
About 50%

What does a daily stop protect you from?
Small losses
*One bad day turning into a large drawdown
Spreads widening""",
            },
        ],
    },
    {
        "slug": "trading-gold-xauusd",
        "title": "Trading gold (XAUUSD)",
        "summary": "What moves gold, the best hours to trade it, news days, and how contract size and costs work.",
        "level": "beginner",
        "lessons": [
            {
                "title": "What moves the price of gold",
                "duration_min": 6,
                "body": """Gold is priced in US dollars, so the dollar and US interest rates matter most. When markets expect lower US rates, gold usually rises; when they expect higher rates, gold often falls.

Other drivers:
• Inflation data and Federal Reserve decisions.
• Fear and uncertainty: gold is a traditional safe haven.
• Central bank buying and large fund flows.

These forces explain big trends. Day to day, price also moves on positioning and liquidity, so a good story never replaces a stop loss.""",
                "quiz": """Which factor usually matters most for gold?
The price of oil
*US interest rate expectations and the dollar
The euro area weather""",
            },
            {
                "title": "Sessions, liquidity and spreads",
                "duration_min": 5,
                "body": """Gold trades almost 24 hours from Monday to Friday, but not every hour is equal.

The London morning and the London–New York overlap bring the most volume. Spreads are usually tightest then.

The hour around the daily close (17:00 New York time) and the Monday open often have wide spreads and gaps. Many traders avoid opening trades then.

See which sessions are open in your own time zone at quantforg.com/tools/sessions.""",
                "quiz": """When are gold spreads usually widest?
During the London–New York overlap
*Around the daily close and the Monday open
At 10:00 London time""",
            },
            {
                "title": "News days: NFP, CPI and FOMC",
                "duration_min": 6,
                "body": """Some US releases can move gold by tens of dollars in minutes: Non-Farm Payrolls (first Friday of the month), CPI inflation, and Federal Reserve (FOMC) decisions.

Around these releases spreads widen, prices jump, and stop losses can be filled at a worse price than set (slippage).

Practical rules many traders use:
• No new trades 15 to 30 minutes before a high-impact release.
• Reduce size or stay flat when several releases come together.
• Check the economic calendar every morning.

QuantForg customers can turn on an alert before each high-impact event on the Notifications page.""",
                "quiz": """What can happen to a stop loss during a high-impact release?
It is always filled exactly at its price
*It can be filled at a worse price (slippage)
It is cancelled by the broker""",
            },
            {
                "title": "Contract size, pips and trading costs",
                "duration_min": 6,
                "body": """One standard lot of XAUUSD is 100 ounces. A $1.00 move is worth $100 per lot, $10 per 0.10 lot and $1 per 0.01 lot.

Brokers describe a gold \"pip\" differently (some use $0.10, some $0.01), so it is clearer to think in price distance: a stop from 4,000.00 to 3,995.00 is a $5 stop.

Your costs are the spread, any commission, and swap for trades held overnight. On a short-term strategy, costs can be a large share of the profit, so compare your broker's typical spread before you start.""",
                "quiz": """What is a $1.00 move on 0.10 lot of gold worth?
$1
*$10
$100""",
            },
        ],
    },
    {
        "slug": "trading-psychology-discipline",
        "title": "Trading psychology and discipline",
        "summary": "Stop revenge trading and overtrading, follow a written plan, and use a journal to improve.",
        "level": "intermediate",
        "lessons": [
            {
                "title": "Revenge trading and overtrading",
                "duration_min": 5,
                "body": """After a loss, the urge to win it back quickly is strong. Revenge trades are usually larger, rushed and outside the plan, and they turn a small loss into a bad day.

Overtrading is the quieter version: taking trades because you are watching the screen, not because your setup appeared.

Two simple defences:
• A maximum number of trades per day.
• A rule to stop after a set loss or after three losses in a row.

Write the rules down before the day starts, when you are calm.""",
                "quiz": """What best describes a revenge trade?
A planned trade after a win
*A rushed, larger trade to win back a loss
A trade closed at the target""",
            },
            {
                "title": "Your written trading plan",
                "duration_min": 6,
                "body": """A trading plan is a short list of rules you can check in seconds: risk per trade, maximum trades a day, daily stop, minimum reward-to-risk, distance from news, and the conditions of your setup.

Before each trade, run through the list. If any rule fails, there is no trade. That single habit removes most impulsive trades.

Build your plan and a pre-trade checklist with the free tool at quantforg.com/tools/trading-plan.""",
                "quiz": """What should happen if one rule in your checklist fails?
Take the trade with a smaller size
*Skip the trade
Move the stop""",
            },
            {
                "title": "Using a journal to improve",
                "duration_min": 6,
                "body": """A journal turns trading from guessing into learning. Record every trade: date, instrument, direction, size, entry, stop, target, result and a one-line reason.

Every week, look for patterns:
• Which sessions and days make or lose money.
• Whether losses come from the setup or from breaking rules.
• Whether winners are cut short and losers left to run.

QuantForg's journal reads your MT5 history automatically and its AI coach points out patterns in your own trades.""",
                "quiz": """What is the main purpose of a trading journal?
To prove you were right
*To find patterns that show what to change
To share screenshots""",
            },
            {
                "title": "Getting through a drawdown",
                "duration_min": 5,
                "body": """Drawdowns are part of every method. The aim is to survive them without changing the rules in panic.

Check first whether the losses are normal for the method (compare with its history and expected losing streaks) or come from rule breaks.

If they are normal: keep the same risk or reduce it, and keep following the plan. If they come from rule breaks: stop, review the journal, and restart smaller.

Never increase size to recover faster. That is how drawdowns become blown accounts.""",
                "quiz": """What should you never do to recover a drawdown faster?
Review your journal
*Increase your position size
Reduce your risk""",
            },
        ],
    },
    {
        "slug": "prop-firm-challenge",
        "title": "Passing a prop firm challenge",
        "summary": "How challenges work, the rules that end them, and a risk plan built to pass.",
        "level": "intermediate",
        "lessons": [
            {
                "title": "How prop firm challenges work",
                "duration_min": 5,
                "body": """A prop firm sells an evaluation (a challenge). You trade a simulated account and must reach a profit target, often 8% to 10%, without breaking a daily loss limit (often 5%) or a maximum loss (often 10%).

If you pass, you trade a funded account and keep a share of the profit, often 80% to 90%.

Industry figures put pass rates at roughly 5% to 14%. Most failures come from breaking the loss rules, not from missing the target.""",
                "quiz": """What ends most failed challenges?
Missing the profit target by a little
*Breaking the daily or maximum loss rule
Trading the wrong instrument""",
            },
            {
                "title": "The rules that end challenges",
                "duration_min": 6,
                "body": """Read the exact rules of your firm:
• Daily loss: measured from the start-of-day balance or equity? Does it include open trades?
• Maximum loss: static from the starting balance, or trailing the highest balance?
• News trading, weekend holding and minimum trading days.

A trailing drawdown moves up as you make profit, so the room you have can shrink after a good week. Know the numbers in money terms every morning.""",
                "quiz": """What is special about a trailing maximum drawdown?
It never changes
*It moves up as your balance reaches new highs
It only applies on Fridays""",
            },
            {
                "title": "A risk plan built to pass",
                "duration_min": 6,
                "body": """Keep at least three full losses between you and the daily limit. With a 5% daily limit that means no more than about 1.6% per trade; many funded traders use 0.5% to 1%.

Stop for the day one loss before the daily limit. A day that ends early is better than a challenge that ends.

The target usually arrives over weeks, not days. Plan the number of trades your expectancy needs and give it time.

Test your numbers with the free planner at quantforg.com/tools/prop-firm.""",
                "quiz": """With a 5% daily limit, what is a sensible maximum risk per trade?
5%
3%
*About 1.6% or less""",
            },
            {
                "title": "After you pass",
                "duration_min": 4,
                "body": """The funded account has the same rules. Many traders lose it in the first weeks by increasing size after passing.

Keep the risk that got you funded, take the first payout as soon as you can, and only scale up through the firm's scaling plan.

Use the QuantForg prop firm companion to watch the daily and maximum loss on your live account and get warnings before you reach them.""",
                "quiz": """What is a common mistake after passing a challenge?
Keeping the same risk
*Increasing size straight away
Taking an early payout""",
            },
        ],
    },
    {
        "slug": "avoid-forex-scams",
        "title": "Avoid forex scams",
        "summary": "The scams that target traders on WhatsApp and Telegram, how to check a broker, and what to do if you were scammed.",
        "level": "beginner",
        "lessons": [
            {
                "title": "The most common scams",
                "duration_min": 5,
                "body": """Surveys of traders show scams cluster on social media and messaging apps. On Telegram and WhatsApp, around 60% of traders who were targeted lost money.

The common forms:
• Clone firms that copy a real broker's name and licence number.
• \"Account managers\" who trade your money and ask for more before you can withdraw.
• Signal groups that show fake profit screenshots.
• Fake investment platforms that show growing balances you can never withdraw.""",
                "quiz": """Where are traders most often scammed?
On regulators' websites
*On social media and messaging apps
At their bank branch""",
            },
            {
                "title": "Checking a broker",
                "duration_min": 5,
                "body": """Open the regulator's register yourself (never through a link you were sent) and search the company name. Check that the website, email and phone listed there match the ones you were given.

In Rwanda, the Capital Market Authority has stated that it has not yet licensed any online forex broker, so dealings are at the investor's own risk. In Kenya, the Capital Markets Authority publishes its list of licensed online forex brokers.

Links to the official registers are on quantforg.com/tools/broker-check.""",
                "quiz": """How should you open a regulator's register?
Through the link the broker sent you
*Yourself, by typing the regulator's address
Through a Telegram channel""",
            },
            {
                "title": "Signal sellers and account managers",
                "duration_min": 5,
                "body": """Red flags:
• Guaranteed or fixed returns, such as \"10% a week\".
• Requests for your trading password or for money sent to a personal number or wallet.
• Pressure to deposit quickly, or to pay a \"fee\" before a withdrawal.
• Proof made of screenshots instead of an independently verified record.

A real track record is verified by a third party such as Myfxbook or FXBlue, linked to the actual trading account.""",
                "quiz": """Which of these is a red flag?
A verified Myfxbook record
*A request to pay a fee before you can withdraw
A risk warning on the website""",
            },
            {
                "title": "If you were scammed",
                "duration_min": 4,
                "body": """Stop sending money immediately, including any \"recovery\" or \"tax\" fees: recovery offers are often a second scam.

Keep every message, receipt and transaction ID. Report it to the police, to your country's capital markets regulator and to your bank or mobile money provider as quickly as possible.

Warn others without sharing personal details, and change any password you shared.""",
                "quiz": """Someone offers to recover your lost money for a fee. What is it most likely to be?
A government service
*Another scam
A refund from the broker""",
            },
        ],
    },
    {
        "slug": "using-the-quantforg-robot",
        "title": "Using the QuantForg robot safely",
        "summary": "How the robot trades gold, its protections, how to start on demo, and how to read your results.",
        "level": "beginner",
        "lessons": [
            {
                "title": "How the robot trades",
                "duration_min": 5,
                "body": """The QuantForg robot trades gold (XAUUSD) on MT5. It follows the trend: it looks for a clear direction on a higher timeframe and enters with a defined stop loss and a target, so every trade's risk is known before it opens.

It does not average down, does not use martingale, and does not trade without a stop.

Results vary and losses happen. Past results, including the public track record, do not promise future results.""",
                "quiz": """What does the robot always use?
Martingale sizing
*A defined stop loss on every trade
Averaging down""",
            },
            {
                "title": "Risk settings and protections",
                "duration_min": 6,
                "body": """Each trade is sized to a fixed percentage of your account (1% by default). Several protections work together:
• A daily stop that ends trading for the day after a set loss.
• A pause after several losses in a row.
• Risk is reduced when recent results fall below their average.
• Entries wait when the spread is unusually wide.

If one 0.01 lot would risk more than your limit, the trade is skipped instead of taking more risk than you set.""",
                "quiz": """What happens if the smallest lot would risk more than your limit?
The robot takes it anyway
*The trade is skipped
The stop is removed""",
            },
            {
                "title": "Start on a demo account",
                "duration_min": 4,
                "body": """Connect a demo MT5 account first. Watch the robot for several weeks: the number of trades, the size of losses and how the protections behave.

Move to a live account only with money you can afford to lose, and keep the default risk until you understand the results.

Connect accounts on the Broker page. Your money always stays with your own broker.""",
                "quiz": """Where does your trading money stay when you use QuantForg?
In a QuantForg wallet
*With your own broker, in your own account
With the robot developer""",
            },
            {
                "title": "Reading your journal and track record",
                "duration_min": 5,
                "body": """The journal lists every trade with its reason, size, result in money and in R. Check the win rate, the average win and loss, and the largest losing streak, not only the total.

Compare your results with the public track record over the same period. Differences usually come from spreads, the broker or start dates.

Ask the AI coach on the journal page to review your trades in plain language.""",
                "quiz": """Besides the total profit, what should you check?
Only the number of trades
*Win rate, average win and loss, and the largest losing streak
The colour of the chart""",
            },
        ],
    },
    {
        "slug": "ibanze-rya-forex-ikinyarwanda",
        "title": "Ibanze rya forex na zahabu (Ikinyarwanda)",
        "summary": "Amasomo magufi mu Kinyarwanda: gucunga risk, kubara lot, amakuru akomeye no kwirinda uburiganya.",
        "level": "beginner",
        "lessons": [
            {
                "title": "Kuki abacuruzi benshi bahomba",
                "duration_min": 5,
                "body": """Imibare y'abagenzuzi igaragaza ko hagati ya 70% na 89% by'abacuruzi basanzwe ba forex bahomba. Impamvu nyamukuru ni eshatu: gucuruza amafaranga menshi kuri trade imwe, kudagira gahunda, no gufata ibyemezo bitewe n'amarangamutima.

Leverage ntabwo ari yo kibazo ubwayo; ikibazo ni ingano ya trade (lot size). Iyo trade ari nini cyane, ihindagurika rito rishobora kurangiza konti.

Abacuruzi bamara igihe kirekire bibanda kuri ibi:
• Gutakaza igice gito kandi kidahinduka kuri buri trade.
• Uburyo bwizewe bwunguka mu gihe kirekire.
• Kwandika buri trade no kuyisuzuma.""",
                "quiz": """Ni iki ahanini kigena amafaranga trade ishobora gutakaza?
Leverage broker atanga
*Ingano ya trade (lot size) uhitamo
Isaha ucururizaho""",
            },
            {
                "title": "Kubara lot size",
                "duration_min": 6,
                "body": """Banza uhitemo amafaranga wemera gutakaza kuri trade. Abahanga benshi bemera 0.5% kugeza 1% bya konti.

Kuri zahabu (XAUUSD), lot imwe ni ounces 100. Bivuze ko ihinduka rya $1.00 ringana na $100 kuri lot imwe.

Urugero: konti ya $1,000, risk ya 1% ni $10. Niba stop loss iri kuri $5, lot imwe yatakaza $500. Lot ikwiye ni $10 ÷ $500 = 0.02 lot.

Niba igisubizo kiri munsi ya 0.01 lot, ntugafate trade: gabanya stop, ongera konti, cyangwa ureke iyo trade. Koresha calculator y'ubuntu kuri quantforg.com/tools/lot-size.""",
                "quiz": """Konti ya $2,000, risk 1%, stop $5 kuri zahabu. Lot ikwiye ni iyihe?
0.4 lot
*0.04 lot
0.004 lot""",
            },
            {
                "title": "Amakuru akomeye: NFP, CPI na FOMC",
                "duration_min": 5,
                "body": """Hari amakuru yo muri Amerika ashobora guhindura igiciro cya zahabu amadolari menshi mu minota mike: NFP (ku wa Gatanu wa mbere w'ukwezi), CPI (izamuka ry'ibiciro) n'ibyemezo bya Banki Nkuru ya Amerika (FOMC).

Muri ako kanya spread iriyongera, kandi stop loss ishobora gufatwa ku giciro kibi kurusha icyo washyizeho.

Abacuruzi benshi ntibafungura trade nshya iminota 15 kugeza 30 mbere y'amakuru akomeye. Reba economic calendar buri gitondo kuri quantforg.com/tools/economic-calendar.""",
                "quiz": """Ni ryari abacuruzi benshi birinda gufungura trade nshya?
Ku wa Mbere mu gitondo
*Iminota 15 kugeza 30 mbere y'amakuru akomeye
Iyo isoko rituje""",
            },
            {
                "title": "Kwirinda uburiganya",
                "duration_min": 5,
                "body": """Uburiganya bwinshi bukorerwa kuri WhatsApp, Telegram na Facebook. Ibimenyetso byabwo:
• Kugusezeranya inyungu idahinduka, nka \"10% buri cyumweru\".
• Kugusaba ijambo ry'ibanga rya konti yawe, cyangwa kohereza amafaranga kuri nimero cyangwa wallet y'umuntu ku giti cye.
• Kugusaba kwishyura \"umusoro\" cyangwa \"amafaranga\" mbere yo kubikuza.

Mu Rwanda, Ikigo gishinzwe isoko ry'imari n'imigabane (CMA) cyatangaje ko kitarasubiza uruhushya broker n'umwe wa forex kuri internet. Mbere yo kohereza amafaranga, genzura kuri quantforg.com/tools/broker-check.""",
                "quiz": """Ni ikihe kimenyetso cy'uburiganya?
Track record yemejwe na Myfxbook
*Kugusaba kwishyura amafaranga mbere yo kubikuza
Umuburo wa risk ku rubuga""",
            },
        ],
    },
]
