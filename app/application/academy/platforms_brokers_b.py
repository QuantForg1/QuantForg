# ruff: noqa: E501, RUF001
"""Trading Platforms & Brokers, modules 5-8 and the final exam."""

from __future__ import annotations

from app.application.academy.blocks import (
    bullets,
    callout,
    diagram,
    example,
    exercise,
    h,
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
from app.application.academy.platforms_brokers_a import (
    CFTC_CHECK,
    CFTC_FOREX,
    ESMA_PI,
    FCA_WARN,
    MT5_PRINCIPLES,
)

MT5_FILL = (
    "MetaTrader 5 Help: fill policy",
    "https://www.metatrader5.com/en/mobile-trading/android/help/trade/general_concept/fill_policy",
)
ESMA_QA = (
    "ESMA Q&A: margin close-out rule applies per account at 50%",
    "https://www.esma.europa.eu/publications-data/questions-answers/1986",
)

M5 = {
    "key": "orders-execution",
    "title": "Orders and execution in depth",
    "summary": "Every MT5 order type, expiry, fill policies, slippage and gaps.",
    "lessons": [
        lesson(
            "pending-orders",
            "Pending orders, including stop limit",
            14,
            [
                "Choose the right pending order for a planned entry.",
                "Know which price triggers each pending order.",
                "Use stop limit orders and expiry settings.",
            ],
            [
                *p(
                    "A **pending order** waits until price reaches a level you choose. MT5 has six: buy limit, sell limit, buy stop, sell stop, buy stop limit and sell stop limit.",
                    "The rule to remember: **limit** orders get a better price than now (buy lower, sell higher); **stop** orders follow momentum (buy higher, sell lower).",
                ),
                diagram(
                    "order-types",
                    "Where each basic pending order sits relative to the current price.",
                    "Above current price: buy stop and sell limit. Below current price: buy limit and sell stop.",
                ),
                table(
                    ["Order", "Placed", "Triggers when", "Typical use"],
                    [
                        [
                            "Buy limit",
                            "Below the ask",
                            "Ask falls to the price",
                            "Buy a pullback to support",
                        ],
                        [
                            "Sell limit",
                            "Above the bid",
                            "Bid rises to the price",
                            "Sell a rally into resistance",
                        ],
                        [
                            "Buy stop",
                            "Above the ask",
                            "Ask rises to the price",
                            "Buy a breakout",
                        ],
                        [
                            "Sell stop",
                            "Below the bid",
                            "Bid falls to the price",
                            "Sell a breakdown",
                        ],
                        [
                            "Buy stop limit",
                            "Stop above the ask; limit below the stop",
                            "Ask reaches the stop, then a buy limit is placed",
                            "Buy a breakout, but only on a retest",
                        ],
                        [
                            "Sell stop limit",
                            "Stop below the bid; limit above the stop",
                            "Bid reaches the stop, then a sell limit is placed",
                            "Sell a breakdown, but only on a retest",
                        ],
                    ],
                ),
                example(
                    "Buy stop limit",
                    [
                        "EUR/USD bid 1.08500 / ask 1.08520.",
                        "You want to buy only if price breaks 1.08800, then dips back to 1.08700.",
                    ],
                    [
                        "Set a Buy Stop Limit: stop price 1.08800, limit price 1.08700.",
                        "When the ask reaches 1.08800, MT5 places a Buy Limit at 1.08700.",
                        "If price falls back to 1.08700 the buy limit fills; if it keeps rising, you never enter.",
                    ],
                    "You enter after the breakout at a better price, or not at all.",
                ),
                h("Expiry"),
                bullets(
                    "**GTC (good till cancelled)**: stays until filled or deleted.",
                    "**Today**: deleted at the end of the trading day.",
                    "**Specified**: deleted at a date and time you set.",
                ),
                callout(
                    "tip",
                    "Attach SL and TP to the pending order",
                    "Set stop loss and take profit inside the pending order. When it fills, protection is in place immediately, even if you are asleep.",
                ),
                exercise(
                    "Gold is 2,350.00 / 2,350.30. You want to sell if price rallies to 2,365.00. Which order and which price triggers it?",
                    "A Sell Limit at 2,365.00, above the current bid. It triggers when the bid rises to 2,365.00.",
                ),
                exercise(
                    "You want to buy EUR/USD only if it breaks above 1.09000. Which order?",
                    "A Buy Stop at 1.09000 (above the current ask). It triggers when the ask reaches 1.09000.",
                ),
                mistakes(
                    (
                        "Using a buy limit to catch a breakout.",
                        "A breakout entry above price is a buy stop.",
                    ),
                    (
                        "Forgetting old pending orders.",
                        "Use expiry or review pending orders daily.",
                    ),
                ),
                takeaways(
                    "Limit = better price than now; stop = in the direction of the move.",
                    "Buy orders trigger on the ask; sell orders on the bid.",
                    "Stop limit orders enter only on a retest after a breakout.",
                ),
                sources(MT5_PRINCIPLES),
            ],
            [
                q(
                    "To buy a breakout above current price, use a…",
                    ["Buy limit", "Buy stop", "Sell limit", "Sell stop"],
                    1,
                    "Buy stops sit above the ask and trigger as price rises.",
                ),
                q(
                    "A sell limit is placed…",
                    [
                        "Below the bid",
                        "Above the bid",
                        "At the current price",
                        "Only on weekends",
                    ],
                    1,
                    "Sell limits sell higher than the current price.",
                ),
                q(
                    "A buy stop limit, when its stop is reached…",
                    [
                        "Opens at market",
                        "Places a buy limit order",
                        "Closes all trades",
                        "Turns into a sell stop",
                    ],
                    1,
                    "It becomes a buy limit at the limit price.",
                ),
                q(
                    "Which price triggers a buy limit?",
                    ["Bid", "Ask", "Mid", "The previous close"],
                    1,
                    "Buy orders are executed at the ask.",
                ),
            ],
        ),
        lesson(
            "execution-gaps",
            "Execution, fill policies, slippage and gaps",
            13,
            [
                "Explain market execution and fill policies in MT5.",
                "Understand why stops can fill worse than their price.",
                "Plan for weekend gaps and news spikes.",
            ],
            [
                *p(
                    "A stop loss is an instruction to close at the **next available price** once your level is touched. In a calm market that is very close to your level. In a fast market or a gap it can be far away. A stop limits your loss in normal conditions; it is not a guaranteed price unless your broker offers a paid **guaranteed stop**.",
                ),
                h("Fill policies in MT5"),
                table(
                    ["Policy", "Meaning"],
                    [
                        [
                            "Fill or Kill (FOK)",
                            "Fill the full volume or cancel the whole order",
                        ],
                        [
                            "Immediate or Cancel (IOC)",
                            "Fill what is available now; cancel the rest",
                        ],
                        [
                            "Return",
                            "Fill what is available; keep the rest working (exchange-style markets)",
                        ],
                    ],
                    "The broker's server decides which policies are allowed for each symbol.",
                ),
                h("Gaps"),
                *p(
                    "The market closes on Friday and reopens on Sunday evening. If important news happens over the weekend, Monday can open far from Friday's close: a **gap**. Stops inside the gap fill at the first available price.",
                ),
                example(
                    "Stop filled in a weekend gap",
                    [
                        "Long 0.20 lot EUR/USD with SL at 1.08000 ($2 per pip).",
                        "Friday close 1.08250. Monday opens at 1.07600.",
                    ],
                    [
                        "Planned loss from Friday close to stop: 25 pips × $2 = $50.",
                        "Actual fill near 1.07600: 65 pips × $2 = $130.",
                        "Extra loss from the gap: 40 pips × $2 = $80.",
                    ],
                    "The stop worked, but at a much worse price. Reduce size or close before weekends if you cannot accept gap risk.",
                ),
                bullets(
                    "Check the economic calendar before entering; high-impact releases cause spikes and wide spreads.",
                    "Use smaller size into weekends or major events.",
                    "Pending orders and stops can fill with slippage at the release minute.",
                    title="Living with gaps and spikes",
                ),
                callout(
                    "key",
                    "Gold gaps too",
                    "XAU/USD reacts sharply to US data and geopolitical news, and it also has a daily trading break at many brokers. Check its trading hours in the symbol specification.",
                ),
                exercise(
                    "Short 0.50 lot GBP/USD with SL 1.27500 ($5 per pip). News spikes price and your stop fills at 1.27580. How much slippage did you pay?",
                    "8 pips × $5 = $40 more than planned.",
                ),
                mistakes(
                    (
                        "Thinking a stop loss guarantees the exact price.",
                        "Expect slippage in fast markets; use guaranteed stops only if offered and worth the fee.",
                    ),
                    (
                        "Holding full size through high-impact news by accident.",
                        "Check the calendar every day.",
                    ),
                ),
                takeaways(
                    "Stops fill at the next available price, which can be worse in fast markets.",
                    "FOK, IOC and Return decide what happens to unfilled volume.",
                    "Weekend and news gaps can make losses larger than planned; size for it.",
                ),
                sources(MT5_FILL),
            ],
            [
                q(
                    "A normal stop loss guarantees…",
                    [
                        "The exact price",
                        "An order to exit at the next available price",
                        "No loss",
                        "A profit",
                    ],
                    1,
                    "Ordinary stops become market orders; slippage is possible.",
                ),
                q(
                    "Fill or Kill means…",
                    [
                        "Fill part and cancel the rest",
                        "Fill all the volume or nothing",
                        "Fill tomorrow",
                        "Close all trades",
                    ],
                    1,
                    "FOK requires the full volume.",
                ),
                q(
                    "A gap is…",
                    [
                        "A wide spread at noon",
                        "A jump in price with no trading in between",
                        "A broker fee",
                        "A type of order",
                    ],
                    1,
                    "Price opens away from the previous close.",
                ),
                q(
                    "Long 1.00 lot EUR/USD, SL 1.08000, filled at 1.07900. Slippage cost?",
                    ["$1", "$10", "$100", "$1,000"],
                    2,
                    "10 pips × $10 = $100.",
                ),
            ],
        ),
    ],
}

M6 = {
    "key": "margin-call",
    "title": "Margin call and stop out",
    "summary": "How margin level works and when the broker closes your trades.",
    "lessons": [
        lesson(
            "margin-stop-out",
            "Margin level, margin call and stop out",
            15,
            [
                "Calculate used margin, free margin and margin level.",
                "Explain margin call and stop out levels.",
                "See how high leverage brings stop out closer.",
            ],
            [
                *p(
                    "Your **used margin** is the deposit the broker sets aside to keep your positions open. **Equity** is your balance plus or minus open profit and loss. **Margin level** = equity ÷ used margin × 100.",
                    "As losses grow, equity falls and margin level drops. At the **margin call** level the broker warns you and usually blocks new trades. At the **stop out** level it starts closing your positions, biggest loss first, to protect itself and you. Levels differ by broker; under ESMA rules retail positions must be closed at 50% of required initial margin.",
                ),
                diagram(
                    "margin-ladder",
                    "Margin level thresholds (example values; check your broker's).",
                    "Vertical scale: 300 percent and above comfortable, 100 percent margin call, 50 percent stop out, 0 percent equity gone.",
                ),
                example(
                    "Small position, regulated leverage",
                    [
                        "Balance $1,000. Buy 0.10 lot EUR/USD at 1.0850. Leverage 1:30.",
                        "Margin call 100%, stop out 50%.",
                    ],
                    [
                        "Position value = 10,000 × 1.0850 = $10,850.",
                        "Used margin = 10,850 ÷ 30 ≈ $361.67.",
                        "Starting margin level = 1,000 ÷ 361.67 × 100 ≈ 276%.",
                        "Margin call when equity = $361.67, a loss of about $638 = 638 pips at $1 per pip.",
                        "Stop out when equity = 50% × 361.67 ≈ $180.83, a loss of about $819 = 819 pips.",
                    ],
                    "With small size, stop out is very far away. Your own stop loss should close the trade long before.",
                ),
                example(
                    "Big position, high offshore leverage",
                    [
                        "Balance $1,000. Buy 1.00 lot EUR/USD at 1.0850. Leverage 1:500. Stop out 50%.",
                    ],
                    [
                        "Used margin = 108,500 ÷ 500 = $217.",
                        "Stop out when equity = 50% × 217 = $108.50.",
                        "Loss to stop out = 1,000 − 108.50 = $891.50.",
                        "At $10 per pip: 891.50 ÷ 10 ≈ 89 pips.",
                    ],
                    "An ordinary 89-pip move wipes out 89% of the account. High leverage did not cause the loss; the oversized position did, and leverage allowed it.",
                ),
                callout(
                    "warning",
                    "Margin call is not a plan",
                    "If you are getting margin calls, your position size is too big. Size from your stop loss so a full stop costs a small, fixed share of the account (many traders use 0.5–1%).",
                ),
                exercise(
                    "Equity $2,400, used margin $800. What is the margin level? If the stop out is 50%, at what equity are positions closed?",
                    "Margin level = 2,400 ÷ 800 × 100 = 300%. Stop out at 50% × 800 = $400 equity.",
                ),
                exercise(
                    "Gold at $2,350, leverage 1:20. What margin does 0.10 lot (10 oz) need?",
                    "Position value = 10 × 2,350 = $23,500. Margin = 23,500 ÷ 20 = $1,175.",
                ),
                terms(
                    ("Used margin", "Funds set aside to hold open positions."),
                    (
                        "Free margin",
                        "Equity minus used margin; available for new trades.",
                    ),
                    ("Margin level", "Equity ÷ used margin × 100."),
                    (
                        "Stop out",
                        "The level where the broker starts closing positions.",
                    ),
                ),
                mistakes(
                    (
                        "Using all free margin.",
                        "Keep margin level high; size from your stop loss.",
                    ),
                    (
                        "Adding to a losing trade to 'average down' near margin call.",
                        "Close or reduce; never feed a margin problem.",
                    ),
                ),
                takeaways(
                    "Margin level = equity ÷ used margin × 100.",
                    "Margin call warns; stop out closes positions. Levels vary by broker.",
                    "Oversized positions, enabled by high leverage, bring stop out within normal price moves.",
                ),
                sources(ESMA_QA, ESMA_PI),
            ],
            [
                q(
                    "Equity $1,500, used margin $500. Margin level?",
                    ["30%", "300%", "150%", "50%"],
                    1,
                    "1,500 ÷ 500 × 100 = 300%.",
                ),
                q(
                    "At the stop out level the broker…",
                    [
                        "Sends a newsletter",
                        "Starts closing your positions",
                        "Raises your leverage",
                        "Deposits money",
                    ],
                    1,
                    "Stop out forces positions to close.",
                ),
                q(
                    "1.00 lot EUR/USD at 1.1000 with 1:100 leverage needs margin of about…",
                    ["$110", "$1,100", "$11,000", "$100"],
                    1,
                    "110,000 ÷ 100 = $1,100.",
                ),
                q(
                    "Getting margin calls usually means…",
                    [
                        "Your broker is bad",
                        "Your positions are too large for your account",
                        "Spreads are too low",
                        "You need more indicators",
                    ],
                    1,
                    "Margin pressure is a sizing problem.",
                ),
            ],
        ),
    ],
}

M7 = {
    "key": "workspace",
    "title": "TradingView and your trading workspace",
    "summary": "Charting with TradingView, alerts, calendars, mobile apps and keeping accounts secure.",
    "lessons": [
        lesson(
            "tradingview",
            "Charting with TradingView",
            12,
            [
                "Use TradingView for charts, drawings and alerts.",
                "Understand why its prices can differ from your broker's.",
                "Decide where to analyse and where to execute.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a laptop showing clean candlestick charts with drawn support and resistance lines, coffee and notebook beside it; generic platform, no logos. Landscape, licensed.",
                ),
                *p(
                    "TradingView is a web and mobile charting platform. Many traders analyse there because the charts, drawing tools and alerts are easy to use, and you can open the same layout on any device. Some brokers connect to TradingView so you can trade from its charts; otherwise you analyse in TradingView and execute in MT5.",
                ),
                bullets(
                    "**Drawing tools**: trendlines, horizontal levels, rectangles, Fibonacci, text notes.",
                    "**Indicators**: moving averages, RSI, MACD and thousands of community scripts written in Pine Script. Community scripts are not checked for accuracy; test before trusting.",
                    "**Alerts**: get a notification when price crosses a level or an indicator condition is met, so you do not have to watch charts all day.",
                    "**Paper trading**: practice orders with virtual money on the chart.",
                    title="Useful features",
                ),
                callout(
                    "warning",
                    "Prices are not identical everywhere",
                    "Forex has no single central price. A TradingView feed from one provider can differ by a few points from your broker's MT5 prices, especially for highs and lows and at quiet hours. Place stops and targets using your **broker's** prices.",
                ),
                example(
                    "Setting a level alert",
                    [
                        "You plan to buy gold if it breaks above 2,365.00.",
                    ],
                    [
                        "Draw a horizontal line at 2,365.00 in TradingView.",
                        "Right-click the line → Add alert → 'Crossing up'.",
                        "When the alert fires, check your broker's MT5 price and your plan before placing the order.",
                    ],
                    "Alerts let you wait for your level without staring at the screen.",
                ),
                exercise(
                    "TradingView shows yesterday's high on EUR/USD at 1.08810. Your MT5 chart shows 1.08795. Which number should your stop be based on?",
                    "Your broker's (MT5) prices, because that is where your order will be executed. Add a buffer for the spread.",
                ),
                mistakes(
                    (
                        "Copying levels from TradingView to MT5 to the exact point.",
                        "Check the level on your broker's chart and add a buffer.",
                    ),
                    (
                        "Loading many community indicators.",
                        "Use a few indicators you understand and have tested.",
                    ),
                ),
                takeaways(
                    "TradingView is strong for analysis, drawings and alerts.",
                    "Different data feeds give slightly different prices; execute on your broker's.",
                    "Alerts help you follow a plan without watching every candle.",
                ),
            ],
            [
                q(
                    "Why can TradingView and MT5 show different highs?",
                    [
                        "One is broken",
                        "Forex has no single central price; feeds differ",
                        "TradingView adds a fee",
                        "MT5 uses gold prices",
                    ],
                    1,
                    "OTC markets have many price sources.",
                ),
                q(
                    "Stops should be placed using…",
                    [
                        "Any website's price",
                        "Your broker's prices",
                        "Yesterday's news",
                        "A friend's chart",
                    ],
                    1,
                    "Your order executes on your broker's feed.",
                ),
                q(
                    "A price alert lets you…",
                    [
                        "Trade automatically with no plan",
                        "Be notified when price reaches a level",
                        "Remove the spread",
                        "Avoid all losses",
                    ],
                    1,
                    "Alerts notify you; you still decide.",
                ),
                q(
                    "Community Pine Script indicators are…",
                    [
                        "Verified by regulators",
                        "Unchecked; test before trusting",
                        "Always profitable",
                        "Required to trade",
                    ],
                    1,
                    "Anyone can publish scripts; quality varies.",
                ),
            ],
        ),
        lesson(
            "workspace-security",
            "Calendar, mobile, VPS and account security",
            12,
            [
                "Use an economic calendar in your daily routine.",
                "Know when a VPS is needed.",
                "Secure your trading and email accounts.",
            ],
            [
                *p(
                    "A professional workspace is simple: a charting platform, your broker's MT5, an **economic calendar**, a trading journal, and secure accounts.",
                ),
                h("Economic calendar"),
                *p(
                    "The calendar lists scheduled releases (interest-rate decisions, inflation, jobs data) with time and expected impact. Check it every morning. High-impact events for the currencies you trade, and for gold, US releases, are moments to avoid new entries or reduce size.",
                ),
                h("Mobile apps"),
                *p(
                    "The MT5 mobile app lets you monitor and close trades anywhere. It is good for management; full analysis is easier on a computer. Turn on push notifications for filled orders.",
                ),
                h("VPS"),
                *p(
                    "A **VPS** (virtual private server) is a computer in a data centre that runs MT5 24/5. You need one if you run an Expert Advisor (trading robot) or rely on MT5 trailing stops while your own computer is off. A VPS close to your broker's server also reduces delay.",
                ),
                h("Security"),
                steps(
                    "Use a unique, long password for your broker portal and your email.",
                    "Turn on two-factor authentication (2FA) wherever offered.",
                    "Never share your master password; give only the investor password for read-only access.",
                    "Install MT5 only from your broker's site or the official MetaQuotes site and app stores.",
                    "Be suspicious of messages asking you to 'verify' your account through a link.",
                    title="Security checklist",
                ),
                example(
                    "A morning routine (10 minutes)",
                    [
                        "You trade EUR/USD and gold.",
                    ],
                    [
                        "Calendar: note today's high-impact EUR and USD events and their times.",
                        "Charts: mark key levels on the daily and 1-hour charts.",
                        "Alerts: set alerts at your entry levels.",
                        "Plan: write entries, stops and size in your journal; skip trades near major releases.",
                    ],
                    "A short routine turns random clicking into planned trading.",
                ),
                exercise(
                    "US inflation data is released at 13:30 UTC. You want to buy gold at 13:25. What do you consider?",
                    "Spreads can widen and price can spike either way at 13:30. Many traders wait until after the release, or trade smaller size with a stop that allows for slippage.",
                ),
                mistakes(
                    (
                        "Using the same password for email and broker.",
                        "Use unique passwords and 2FA.",
                    ),
                    (
                        "Running a robot on a laptop that sleeps.",
                        "Use a VPS for anything that must run 24/5.",
                    ),
                ),
                takeaways(
                    "Check the economic calendar every trading day.",
                    "A VPS is needed for robots and terminal-based trailing stops.",
                    "Unique passwords, 2FA and the investor password keep accounts safe.",
                ),
            ],
            [
                q(
                    "A VPS is mainly needed when…",
                    [
                        "You trade manually once a week",
                        "You run a trading robot that must stay online",
                        "You use TradingView alerts",
                        "You deposit money",
                    ],
                    1,
                    "Robots need a terminal that runs continuously.",
                ),
                q(
                    "The economic calendar shows…",
                    [
                        "Broker holidays only",
                        "Scheduled economic releases and their impact",
                        "Your past trades",
                        "Swap rates",
                    ],
                    1,
                    "It lists times and importance of data releases.",
                ),
                q(
                    "Which keeps your account safest?",
                    [
                        "Sharing the master password with support",
                        "Unique passwords and 2FA",
                        "Clicking verification links in emails",
                        "Installing MT5 from any website",
                    ],
                    1,
                    "Strong unique passwords and 2FA block most account takeovers.",
                ),
                q(
                    "Around a high-impact release you should expect…",
                    [
                        "Lower spreads",
                        "Wider spreads and possible slippage",
                        "No price movement",
                        "Guaranteed fills",
                    ],
                    1,
                    "Liquidity thins and prices jump around releases.",
                ),
            ],
        ),
    ],
}

M8 = {
    "key": "broker-scams",
    "title": "Avoiding scams",
    "summary": "Fake brokers, account managers, signal sellers and recovery scams.",
    "lessons": [
        lesson(
            "scam-patterns",
            "Fake brokers and common scams",
            12,
            [
                "Recognise the main forex scam patterns.",
                "Apply a simple test before sending money.",
                "Know what to do if you have been targeted.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a smartphone showing an unknown chat message next to a laptop, conveying caution (no readable names or numbers). Landscape, licensed.",
                ),
                *p(
                    "Forex is one of the areas regulators warn about most. The US CFTC reports a rise in complaints from customers who deposited with unregistered offshore dealers, often found through social media, who then refused withdrawals or demanded more payments. Its warning signs include customer service only through a WhatsApp number.",
                ),
                table(
                    ["Scam", "How it works", "Protect yourself"],
                    [
                        [
                            "Fake broker",
                            "A professional-looking site shows fake profits; withdrawals are blocked",
                            "Verify the licence on the regulator's own register; test a small withdrawal",
                        ],
                        [
                            "Account manager",
                            "Someone offers to trade your account for a share of profits",
                            "Never give trading access; licensed managers do not recruit through chats",
                        ],
                        [
                            "Signal or 'VIP' group",
                            "Paid signals with cherry-picked screenshots",
                            "Ask for a verified, long track record; screenshots prove nothing",
                        ],
                        [
                            "Romance or friendship",
                            "A new online friend introduces a 'platform' that pays well",
                            "Any investment tip from a new online contact is a red flag",
                        ],
                        [
                            "Recovery scam",
                            "After a loss, someone promises to recover money for a fee",
                            "Real regulators and police do not charge recovery fees",
                        ],
                    ],
                ),
                callout(
                    "key",
                    "The three-question test",
                    "1) Is the exact firm licensed, on the regulator's own register? 2) Am I being promised returns or rushed? 3) Is anyone asking for passwords, remote access or upfront fees? Any wrong answer: stop.",
                ),
                example(
                    "Checking a 'guaranteed 20% a month' offer",
                    [
                        "Offer: 20% per month 'guaranteed' with an account manager.",
                    ],
                    [
                        "20% a month compounded is 1.2^12 ≈ 8.9 times your money in a year (about +790%).",
                        "No legitimate firm guarantees trading returns; regulated firms must warn about losses.",
                        "The manager contacts you only on Telegram, and the firm is not on any register.",
                    ],
                    "Unrealistic promises, no licence and chat-only contact: a scam profile. Do not send money.",
                ),
                steps(
                    "Stop sending money and stop all contact.",
                    "Save evidence: messages, transaction IDs, website addresses.",
                    "Report to your bank or payment provider quickly; ask about reversing the payment.",
                    "Report to your financial regulator and the police.",
                    "Ignore anyone who contacts you offering to recover the money for a fee.",
                    title="If you have been targeted",
                ),
                exercise(
                    "A Telegram 'mentor' shows screenshots of big gold profits and asks you to open an account with a broker you cannot find on any regulator's register. List three red flags.",
                    "Contact only through a chat app; screenshots instead of a verified record; an unregistered broker. Any one is enough to stop.",
                ),
                mistakes(
                    (
                        "Trusting screenshots of profits.",
                        "Ask for verified statements over a long period, and still be careful.",
                    ),
                    (
                        "Paying a 'recovery agent'.",
                        "Go to your bank, regulator and police instead.",
                    ),
                ),
                takeaways(
                    "Most forex fraud uses unregistered firms; always check the register yourself.",
                    "Guaranteed returns, chat-only contact and upfront fees are red flags.",
                    "If targeted: stop paying, keep evidence, report quickly, ignore recovery offers.",
                ),
                sources(CFTC_FOREX, CFTC_CHECK, FCA_WARN),
            ],
            [
                q(
                    "Which is a red flag?",
                    [
                        "A published risk warning",
                        "Customer service only via WhatsApp",
                        "A licence on the regulator's register",
                        "Clear fee schedule",
                    ],
                    1,
                    "Regulators list chat-only contact as a warning sign.",
                ),
                q(
                    "Someone offers to recover your lost money for an upfront fee. This is…",
                    [
                        "A government service",
                        "A common follow-up scam",
                        "Required by law",
                        "Normal broker support",
                    ],
                    1,
                    "Recovery scams target people who already lost money.",
                ),
                q(
                    "A promise of guaranteed monthly returns means…",
                    [
                        "A safe investment",
                        "A strong red flag",
                        "A regulated product",
                        "Low risk",
                    ],
                    1,
                    "Trading returns cannot be guaranteed.",
                ),
                q(
                    "Your first step if you sent money to a scam is…",
                    [
                        "Send more to unlock it",
                        "Stop paying and contact your bank and regulator",
                        "Wait a year",
                        "Post your password publicly",
                    ],
                    1,
                    "Act fast through official channels.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Trading Platforms & Brokers",
    "duration_min": 30,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "This exam covers brokers and regulation, accounts, costs, MetaTrader 5, order types and execution, margin and stop out, your workspace and scams. You need **80%** to pass and can retake it as many times as you need.",
        ),
        callout(
            "tip",
            "Before you start",
            "Pip value: about $10 per standard lot on USD-quoted pairs. Margin = position value ÷ leverage. Margin level = equity ÷ used margin × 100.",
        ),
    ],
    "quiz": [
        q(
            "With most retail forex brokers you trade…",
            [
                "Physical banknotes",
                "Contracts that follow the exchange rate",
                "Shares",
                "Bonds",
            ],
            1,
            "Retail FX is usually CFDs or rolling spot contracts.",
        ),
        q(
            "A dealing-desk broker…",
            [
                "Never sees your orders",
                "Can take the other side of your trade",
                "Charges no spread",
                "Is always unregulated",
            ],
            1,
            "Market makers can be your counterparty.",
        ),
        q(
            "Where should you verify a broker's licence?",
            [
                "Its homepage badge",
                "The regulator's own register",
                "A review site",
                "Its Telegram group",
            ],
            1,
            "Only the regulator's register is reliable.",
        ),
        q(
            "Negative balance protection limits your loss to…",
            [
                "Zero",
                "The funds in your account",
                "Your monthly income",
                "50% of deposits",
            ],
            1,
            "Losses cannot exceed the account balance.",
        ),
        q(
            "Under ESMA rules, retail positions are closed out at…",
            ["100% of margin", "50% of required initial margin", "25%", "0%"],
            1,
            "ESMA's margin close-out rule is 50% per account.",
        ),
        q(
            "On an MT5 hedging account you can…",
            [
                "Hold only one position per symbol",
                "Hold separate buy and sell positions on the same symbol",
                "Not use stop losses",
                "Trade only gold",
            ],
            1,
            "Hedging accounts keep each trade as a separate position.",
        ),
        q(
            "Spread 1.5 pips on 0.40 lot EUR/USD costs…",
            ["$0.60", "$6", "$60", "$1.50"],
            1,
            "0.40 lot = $4 per pip; 1.5 × $4 = $6.",
        ),
        q(
            "Commission $3.50 per lot per side, 1.00 lot round trip:",
            ["$3.50", "$7", "$14", "$1.75"],
            1,
            "2 × $3.50 = $7.",
        ),
        q(
            "Swap −$8 per lot per night, 0.25 lot held through Wednesday's rollover only:",
            ["$2", "$6", "$8", "$24"],
            1,
            "3 nights × $8 × 0.25 = $6.",
        ),
        q(
            "Triple swap is usually applied on Wednesday because of…",
            [
                "Low volume",
                "T+2 settlement over the weekend",
                "Broker profit targets",
                "Holidays",
            ],
            1,
            "Wednesday positions settle over the weekend.",
        ),
        q(
            "In MT5, F9 opens…",
            ["The chart", "The New Order window", "The Strategy Tester", "Settings"],
            1,
            "F9 is the new order shortcut.",
        ),
        q(
            "A sell position closes at the…",
            ["Bid", "Ask", "Mid", "Open price"],
            1,
            "Sells are bought back at the ask.",
        ),
        q(
            "To sell if price rises to resistance above current price, use a…",
            ["Sell stop", "Sell limit", "Buy limit", "Buy stop"],
            1,
            "Sell limits sit above the bid.",
        ),
        q(
            "To buy a breakout above current price, use a…",
            ["Buy limit", "Buy stop", "Sell limit", "Sell stop"],
            1,
            "Buy stops trigger as price rises.",
        ),
        q(
            "Immediate or Cancel means…",
            [
                "Fill all or nothing",
                "Fill what is available now and cancel the rest",
                "Wait until tomorrow",
                "Close all positions",
            ],
            1,
            "IOC accepts a partial fill.",
        ),
        q(
            "Long 0.10 lot, SL 1.08000, Monday gaps to 1.07700. Extra loss beyond the stop:",
            ["$3", "$30", "$300", "$0.30"],
            1,
            "30 pips × $1 = $30.",
        ),
        q(
            "Equity $900, used margin $600. Margin level:",
            ["66.7%", "150%", "90%", "600%"],
            1,
            "900 ÷ 600 × 100 = 150%.",
        ),
        q(
            "1.00 lot EUR/USD at 1.0800 with 1:500 leverage needs margin of…",
            ["$21.60", "$216", "$2,160", "$108"],
            1,
            "108,000 ÷ 500 = $216.",
        ),
        q(
            "The MT5 investor password gives…",
            [
                "Full trading access",
                "Read-only access",
                "Withdrawal rights",
                "Admin rights",
            ],
            1,
            "Investor access cannot trade.",
        ),
        q(
            "Which is the strongest scam sign?",
            [
                "A risk warning",
                "Guaranteed monthly returns",
                "Published spreads",
                "A licence number on the register",
            ],
            1,
            "No one can guarantee trading returns.",
        ),
    ],
}
