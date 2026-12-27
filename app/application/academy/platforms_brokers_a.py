# ruff: noqa: E501, RUF001
"""Trading Platforms & Brokers, modules 1-4."""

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

CFTC_CHECK = ("CFTC: check registration before you trade", "https://www.cftc.gov/check")
CFTC_FOREX = (
    "CFTC: Eight things you should know before trading forex",
    "https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/CustomerAdvisory_MustKnowForex.html",
)
FCA_WARN = (
    "FCA Warning List of unauthorised firms",
    "https://www.fca.org.uk/consumers/warning-list-unauthorised-firms",
)
ESMA_PI = (
    "ESMA: product intervention measures on CFDs",
    "https://www.esma.europa.eu/press-news/esma-news/esma-adopts-final-product-intervention-measures-cfds-and-binary-options",
)
MT5_PRINCIPLES = (
    "MetaTrader 5 Help: basic principles (orders, deals, positions)",
    "https://www.metatrader5.com/en/terminal/help/trading/general_concept",
)

M1 = {
    "key": "brokers",
    "title": "What a broker does",
    "summary": "How retail brokers execute your trades, and how to tell a regulated broker from a risky one.",
    "lessons": [
        lesson(
            "broker-role",
            "Brokers and execution models",
            13,
            [
                "Explain what a retail forex broker provides.",
                "Describe market maker, STP and ECN execution in plain words.",
                "Understand why execution quality and conflicts of interest matter.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a broker's client-support or operations desk: people at monitors with charts and order tickets, modern office. Landscape, licensed.",
                ),
                *p(
                    "You cannot phone a big bank and ask it to buy EUR/USD for $500. Retail traders reach the currency market through a **broker**: a firm that gives you an account, a trading platform, prices to trade on, leverage, and a way to deposit and withdraw money.",
                    "With most retail brokers you do not buy real euros and hold them. You open a **contract** that follows the exchange rate (a CFD or a rolling spot contract). When the rate moves in your favour the contract gains value; when it moves against you it loses. The broker is your counterparty or your route to a counterparty, so the way it handles your orders matters.",
                ),
                h("Three execution models"),
                diagram(
                    "broker-models",
                    "Simplified broker execution models. Many brokers combine them.",
                    "Three panels: market maker where the broker takes the other side of your trade; STP where the broker passes your order to liquidity providers; ECN where your order meets prices from many participants on a network.",
                ),
                table(
                    ["Model", "How it works", "Typical pricing", "What to watch"],
                    [
                        [
                            "Market maker (dealing desk)",
                            "The broker quotes prices and takes the other side of your trade, often hedging its overall risk",
                            "Spread only, sometimes fixed",
                            "Conflict of interest is real: your loss can be the broker's gain. Regulation, a clear execution policy and fair requotes matter",
                        ],
                        [
                            "STP / agency",
                            "Your order is passed straight through to one or more liquidity providers (banks, non-bank market makers)",
                            "Marked-up variable spread",
                            "Quality depends on the providers and on the markup",
                        ],
                        [
                            "ECN",
                            "Your order is matched on a network where many participants post prices",
                            "Raw spread plus commission",
                            "Lowest spreads in liquid hours, but commission and minimum deposits are often higher",
                        ],
                    ],
                    "Labels are marketing words; the execution policy document tells you what really happens.",
                ),
                callout(
                    "key",
                    "A label is not a guarantee",
                    "Many brokers run a hybrid: some clients' trades are kept in-house, others are passed on. What protects you is not the word 'ECN' on the website but regulation, a published **order execution policy**, and how the broker actually fills orders when markets move fast.",
                ),
                h("What good execution looks like"),
                bullets(
                    "Fills close to the price you saw, with slippage that goes **both ways** (sometimes better, sometimes worse).",
                    "Few requotes or rejections in normal conditions.",
                    "Spreads that widen at news and at the daily rollover, but return to normal quickly.",
                    "Stop-loss orders that are honoured, even if a fast market fills them at a worse price.",
                    "Withdrawals processed in the time the broker promises.",
                ),
                example(
                    "Slippage both ways",
                    [
                        "You click Buy EUR/USD at 1.08520 during a fast move.",
                        "Trade A fills at 1.08525; trade B fills at 1.08515.",
                        "Position size: 1.00 lot ($10 per pip).",
                    ],
                    [
                        "Trade A: 0.5 pip worse = 0.5 × $10 = $5 extra cost.",
                        "Trade B: 0.5 pip better = $5 saved.",
                        "Over many trades, fair execution shows both kinds of slippage.",
                    ],
                    "Positive and negative slippage should both appear in your history. Only negative slippage is a warning sign.",
                ),
                exercise(
                    "Over 50 trades your journal shows 14 fills worse than the price you clicked and 0 fills better. What does that suggest and what would you do?",
                    "Slippage only in one direction suggests asymmetric execution. Compare fills on a demo and live account at the same moment, read the broker's execution policy, ask support for an explanation in writing, and consider moving to a better-regulated broker.",
                    "Fair markets move both ways.",
                ),
                terms(
                    ("Counterparty", "The party on the other side of your trade."),
                    (
                        "Liquidity provider",
                        "A bank or firm that supplies buy and sell prices to brokers.",
                    ),
                    (
                        "Execution policy",
                        "The broker's document that explains how your orders are filled.",
                    ),
                    (
                        "Slippage",
                        "The difference between the price you requested and the price you got.",
                    ),
                    (
                        "Requote",
                        "When the broker rejects your price and offers a new one.",
                    ),
                ),
                mistakes(
                    (
                        "Choosing a broker because it says 'ECN' or 'no dealing desk'.",
                        "Check regulation and read the execution policy instead.",
                    ),
                    (
                        "Treating all slippage as cheating.",
                        "Fast markets cause slippage. Watch whether it goes both ways.",
                    ),
                ),
                takeaways(
                    "A broker gives you access, prices, leverage and a platform; you usually trade contracts, not physical currency.",
                    "Market maker, STP and ECN describe how orders are handled; most brokers mix them.",
                    "Regulation and a clear execution policy matter more than marketing labels.",
                ),
            ],
            [
                q(
                    "In a market maker (dealing desk) model…",
                    [
                        "Your order always goes to a bank",
                        "The broker can take the other side of your trade",
                        "There is never a spread",
                        "Commission is always charged",
                    ],
                    1,
                    "A dealing-desk broker quotes prices and can be your counterparty, which creates a potential conflict of interest.",
                ),
                q(
                    "ECN accounts usually charge…",
                    [
                        "Only a wide fixed spread",
                        "A raw spread plus commission",
                        "Nothing at all",
                        "A monthly profit share",
                    ],
                    1,
                    "ECN-style pricing is a tight raw spread with a separate commission per lot.",
                ),
                q(
                    "Which is a warning sign about execution?",
                    [
                        "Spreads widen at major news",
                        "Slippage that is only ever negative",
                        "A stop filled a little worse in a fast market",
                        "Prices change every second",
                    ],
                    1,
                    "Fair execution produces slippage in both directions; one-way slippage is suspicious.",
                ),
                q(
                    "Where do you learn how a broker really fills orders?",
                    [
                        "Its homepage slogan",
                        "Its order execution policy",
                        "Social media reviews",
                        "The colour of its platform",
                    ],
                    1,
                    "The execution policy is the document that explains order handling.",
                ),
            ],
        ),
        lesson(
            "regulation",
            "Regulation and choosing a safe broker",
            15,
            [
                "Explain what regulation protects and what it does not.",
                "Check a broker's licence on the regulator's own website.",
                "Use a checklist to compare brokers and spot clone firms.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a financial regulator's building or a formal compliance setting (documents, signature, magnifying glass on a contract). Landscape, licensed, no readable personal data.",
                ),
                *p(
                    "A regulated broker must hold client money apart from its own, keep enough capital, report to a supervisor, treat clients fairly and follow rules on advertising and leverage. If something goes wrong you have someone to complain to. An unregulated firm can simply refuse your withdrawal and disappear.",
                    "Regulation does **not** protect you from trading losses. It protects you from some kinds of misconduct and failure. You can lose all your deposit with the best-regulated broker in the world if you trade badly.",
                ),
                h("Examples of regulators"),
                table(
                    ["Region", "Regulator", "Notes"],
                    [
                        [
                            "United Kingdom",
                            "FCA (Financial Conduct Authority)",
                            "Public register and a Warning List of unauthorised firms",
                        ],
                        [
                            "European Union",
                            "National regulators, e.g. CySEC (Cyprus), BaFin (Germany)",
                            "EU-wide retail CFD rules from ESMA",
                        ],
                        ["Australia", "ASIC", "Leverage limits for retail clients"],
                        [
                            "United States",
                            "CFTC and NFA",
                            "Retail forex dealers must be registered; check NFA BASIC",
                        ],
                        [
                            "South Africa",
                            "FSCA",
                            "Licenses financial service providers",
                        ],
                        [
                            "Kenya",
                            "CMA (Capital Markets Authority)",
                            "Licenses online forex brokers",
                        ],
                        [
                            "Rwanda",
                            "CMA (Capital Market Authority)",
                            "Ask it directly whether a firm is licensed to serve you",
                        ],
                    ],
                    "Not a complete list. Always check the regulator that covers the entity you actually sign with.",
                ),
                callout(
                    "warning",
                    "Group name versus legal entity",
                    "A well-known brand may own a regulated company in one country and an offshore company elsewhere. Your account is opened with **one specific legal entity**, named in the client agreement. That entity's licence is the one that protects you.",
                ),
                h("How to verify a licence"),
                steps(
                    "Find the exact legal company name and licence number in the broker's website footer and client agreement.",
                    "Open the regulator's website yourself (type the address; do not click a link sent by the broker).",
                    "Search the register for that name and number. Check status (authorised, not revoked), permitted activities and the registered website addresses.",
                    "Make sure the website and phone number you are using match the ones on the register. Fraudsters create **clone firms** that copy a real firm's name and number.",
                    "Search the regulator's warning list and a web search for the name plus 'scam' or 'withdrawal'.",
                    title="Five-minute licence check",
                ),
                *p(
                    "In the US, the CFTC advises checking a firm's registration in the NFA BASIC database before dealing with it, and notes that most frauds involve unregistered firms. In the UK, the FCA keeps a Warning List and flags clone firms that pretend to be authorised companies.",
                ),
                h("Protections to look for"),
                bullets(
                    "**Segregated client money**: your deposit is held in separate bank accounts from the broker's own money.",
                    "**Negative balance protection**: you cannot lose more than the money in your account. ESMA made this mandatory for retail CFD clients in the EU.",
                    "**Margin close-out rule**: under ESMA rules, brokers must start closing a retail client's positions when account equity falls to 50% of the required initial margin.",
                    "**Compensation scheme**: some countries cover clients if a regulated firm fails (for example, the UK FSCS for eligible claims, up to a limit).",
                    "**Complaints route**: an ombudsman or regulator you can escalate to.",
                ),
                h("A broker checklist"),
                table(
                    ["Check", "Good sign", "Red flag"],
                    [
                        [
                            "Licence",
                            "Entity found on the regulator's register",
                            "Only a company registration, or 'regulated' with no number",
                        ],
                        [
                            "Withdrawals",
                            "Clear process and stated timescale",
                            "Bonus terms that lock your money; unexplained fees",
                        ],
                        [
                            "Costs",
                            "Spreads, commission and swaps published",
                            "Costs hidden until after you deposit",
                        ],
                        [
                            "Support",
                            "Official email, phone and ticket system",
                            "Only WhatsApp or Telegram contact",
                        ],
                        [
                            "Marketing",
                            "Risk warning and realistic language",
                            "Promised returns, 'account managers' who trade for you",
                        ],
                    ],
                ),
                example(
                    "Spotting a clone",
                    [
                        "An email from 'Atlas Markets Ltd' quotes licence number 123456.",
                        "The regulator's register shows Atlas Markets Ltd, 123456, website atlasmarkets.co.uk.",
                        "The email links to atlas-markets-trade.com and a WhatsApp number.",
                    ],
                    [
                        "The name and number match a real firm.",
                        "The website and contact details do not match the register.",
                        "Contact the real firm using the details on the register and ask.",
                    ],
                    "Likely a clone firm. Do not deposit; report it to the regulator.",
                ),
                exercise(
                    "A broker's website says 'Regulated' and shows a company registration certificate from an offshore island, but no financial licence number. Is that enough?",
                    "No. A company registration only shows the company exists. You need a financial services or forex licence from a regulator that supervises that activity, found on the regulator's own register. Some offshore company registries do not supervise forex at all.",
                ),
                mistakes(
                    (
                        "Trusting a licence number shown on the broker's own site.",
                        "Verify it on the regulator's website you opened yourself.",
                    ),
                    (
                        "Assuming regulation protects you from losses.",
                        "Regulation protects against misconduct and failure, not bad trades.",
                    ),
                    (
                        "Depositing a large amount first.",
                        "Start small and test a withdrawal before adding more.",
                    ),
                ),
                takeaways(
                    "Always verify the exact legal entity's licence on the regulator's own website.",
                    "Look for segregated funds, negative balance protection and a complaints route.",
                    "Clone firms copy real names and numbers; check the website and phone match the register.",
                    "Test a small withdrawal before you trust a broker with more money.",
                ),
                sources(CFTC_CHECK, CFTC_FOREX, FCA_WARN, ESMA_PI),
            ],
            [
                q(
                    "What does regulation NOT protect you from?",
                    [
                        "Misuse of client money",
                        "Losses from your own trades",
                        "Misleading advertising",
                        "A firm refusing to follow rules",
                    ],
                    1,
                    "Regulation sets conduct and safety rules; it cannot stop trading losses.",
                ),
                q(
                    "The safest way to check a broker's licence is…",
                    [
                        "Click the regulator link on the broker's site",
                        "Open the regulator's website yourself and search its register",
                        "Ask in a Telegram group",
                        "Look for a badge image",
                    ],
                    1,
                    "Links and badges can be faked. Go to the regulator directly.",
                ),
                q(
                    "A clone firm is…",
                    [
                        "A broker's backup server",
                        "A fraud that copies a real firm's name and details",
                        "A broker with two licences",
                        "A demo account",
                    ],
                    1,
                    "Clone firms impersonate authorised companies.",
                ),
                q(
                    "Negative balance protection means…",
                    [
                        "You cannot lose money",
                        "You cannot lose more than the funds in your account",
                        "Your trades always close in profit",
                        "The broker pays your losses",
                    ],
                    1,
                    "It limits retail losses to the funds in the account.",
                ),
                q(
                    "Under ESMA rules, the retail margin close-out happens when equity falls to…",
                    [
                        "100% of required margin",
                        "50% of required initial margin",
                        "10%",
                        "0%",
                    ],
                    1,
                    "ESMA set a per-account close-out at 50% of the minimum required initial margin.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "accounts",
    "title": "Trading accounts",
    "summary": "Demo and live accounts, account types, leverage settings, and moving money in and out safely.",
    "lessons": [
        lesson(
            "account-types",
            "Account types and settings",
            12,
            [
                "Choose between demo, standard and raw-spread accounts.",
                "Understand base currency, leverage setting and hedging versus netting.",
                "Know what to check before opening a live account.",
            ],
            [
                *p(
                    "Brokers offer several account types. The differences are mostly about **how you pay** (spread or spread plus commission), the minimum deposit, and which instruments and leverage you get. The account's settings also change how positions are counted.",
                ),
                table(
                    ["Account", "Pricing", "Best for"],
                    [
                        [
                            "Demo",
                            "Virtual money, live-like prices",
                            "Learning the platform and testing a plan; no real risk",
                        ],
                        [
                            "Standard",
                            "Wider spread, no commission",
                            "Small accounts and simple cost tracking",
                        ],
                        [
                            "Raw / ECN / Pro",
                            "Tight spread plus commission per lot",
                            "Frequent traders and automated systems where small costs add up",
                        ],
                        [
                            "Islamic (swap-free)",
                            "No overnight swap; other fees may apply",
                            "Traders who need swap-free terms; read the fee rules",
                        ],
                    ],
                ),
                h("Settings that matter"),
                bullets(
                    "**Base currency**: the currency your balance is held in (USD, EUR…). If you deposit in another currency the broker converts it, often with a fee.",
                    "**Leverage**: the maximum leverage on the account. Higher leverage does not make trades bigger by itself; it lets you open bigger positions with less margin, which makes over-sizing easier.",
                    "**Position accounting (MT5)**: on a **netting** account you can have only one position per symbol; a new trade adds to, reduces or reverses it. On a **hedging** account each trade is a separate position, and you can hold a buy and a sell on the same symbol at once. The broker sets this per account.",
                    "**Server**: the name you use to log in to MT5 (for example 'Broker-Live03'). Demo and live servers are different.",
                ),
                example(
                    "Netting versus hedging",
                    [
                        "You buy 0.10 lot EUR/USD, then later sell 0.05 lot EUR/USD.",
                    ],
                    [
                        "Netting account: the sell reduces your position. You now hold one position: long 0.05 lot.",
                        "Hedging account: you now hold two positions: long 0.10 and short 0.05. Your net exposure is still long 0.05, but both positions remain open and both can pay swap.",
                    ],
                    "Same net exposure, different bookkeeping. Know which one your account uses, especially for trading robots.",
                ),
                callout(
                    "tip",
                    "Demo first, but not forever",
                    "Use a demo until you can place, modify and close every order type without mistakes, and you have followed a written plan for a few weeks. Then move to a small live account: real fills, real emotions and real costs teach things a demo cannot.",
                ),
                exercise(
                    "Your account is in USD. You deposit 100,000 RWF and the broker converts it at a rate 2% worse than the market rate. How much value do you lose on conversion, in RWF?",
                    "2% of 100,000 RWF = 2,000 RWF of value lost before you place a trade. If you can, deposit in the account's base currency or choose a base currency that matches your deposits.",
                ),
                mistakes(
                    (
                        "Picking the highest leverage because it is offered.",
                        "Choose leverage you need for your planned position sizes, not the maximum.",
                    ),
                    (
                        "Running a hedging robot on a netting account.",
                        "Check the account's position accounting before attaching an Expert Advisor.",
                    ),
                ),
                takeaways(
                    "Account types differ mainly in pricing, minimums and instruments.",
                    "Base currency, leverage and netting/hedging settings change how your account behaves.",
                    "Use demo to learn, then trade small live before scaling.",
                ),
                sources(MT5_PRINCIPLES),
            ],
            [
                q(
                    "A raw-spread account usually…",
                    [
                        "Has no costs",
                        "Charges a tight spread plus commission",
                        "Has the widest spreads",
                        "Cannot be used with MT5",
                    ],
                    1,
                    "Raw/ECN accounts separate the cost into a small spread and a commission.",
                ),
                q(
                    "On an MT5 netting account, buying 0.10 lot then selling 0.10 lot of the same symbol…",
                    [
                        "Opens two positions",
                        "Closes the position",
                        "Doubles the position",
                        "Is not allowed",
                    ],
                    1,
                    "Netting keeps one position per symbol; an equal opposite trade closes it.",
                ),
                q(
                    "Higher maximum leverage on an account mainly…",
                    [
                        "Increases your profits",
                        "Lets you open bigger positions with less margin",
                        "Lowers spreads",
                        "Protects you from stop out",
                    ],
                    1,
                    "Leverage reduces required margin; it does not improve results.",
                ),
                q(
                    "Why does base currency matter?",
                    [
                        "It sets your spread",
                        "Deposits in other currencies are converted, often with a fee",
                        "It decides your leverage",
                        "It has no effect",
                    ],
                    1,
                    "Conversion fees reduce your balance before you trade.",
                ),
            ],
        ),
        lesson(
            "funding",
            "Deposits, withdrawals and verification",
            11,
            [
                "Understand why brokers verify identity (KYC).",
                "Follow safe habits for deposits and withdrawals.",
                "Recognise withdrawal-related warning signs.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a person at a desk with a laptop and a bank card or phone banking app, calm and secure setting; no readable numbers. Landscape, licensed.",
                ),
                *p(
                    "Regulated brokers must know who their clients are and where money comes from. Expect to upload an identity document and proof of address before you can trade or withdraw. This is called **KYC** (know your customer) and is part of anti-money-laundering rules.",
                    "Most brokers send withdrawals back to the method you deposited with, up to the amount deposited, before paying profits to another method. This blocks money laundering and protects you if your account is hacked.",
                ),
                steps(
                    "Complete verification before depositing large amounts, so a withdrawal is not delayed later.",
                    "Deposit a small amount first.",
                    "Place a few small trades, then request a small withdrawal.",
                    "Note how long it takes and whether any fee was charged.",
                    "Only then decide whether to add more money.",
                    title="Test the money path",
                ),
                callout(
                    "warning",
                    "Bonuses with strings",
                    "Some brokers offer a deposit bonus that blocks withdrawals until you trade a very large volume. EU retail rules ban such incentives for CFDs. Read bonus terms before accepting, or decline the bonus.",
                ),
                h("Warning signs"),
                bullets(
                    "You are asked to pay a 'tax', 'unlock fee' or 'insurance' before you can withdraw.",
                    "Support only talks to you on WhatsApp or Telegram and pushes you to deposit more.",
                    "Your withdrawal is cancelled repeatedly without a written reason.",
                    "Someone offers to 'recover' lost money for an upfront fee. These recovery offers are a common second scam.",
                ),
                example(
                    "Cost of a slow, expensive withdrawal",
                    [
                        "Withdrawal: $500. Broker fee: $25. Bank receiving fee: $10.",
                    ],
                    [
                        "Total fees = $25 + $10 = $35.",
                        "As a share of the withdrawal: 35 ÷ 500 = 7%.",
                    ],
                    "Fees of 7% would need to be earned back by trading. Compare withdrawal costs before choosing a broker.",
                ),
                exercise(
                    "A 'broker' says your $2,000 profit is ready but you must first send $300 to cover tax. What do you do?",
                    "Do not pay. Legitimate brokers deduct any fees from your account balance and do not collect tax in advance by separate transfer. Stop sending money, keep all records, and report it to your regulator and the police.",
                ),
                mistakes(
                    (
                        "Depositing your whole budget on day one.",
                        "Deposit small, test a withdrawal, then decide.",
                    ),
                    (
                        "Paying fees to release a withdrawal.",
                        "Treat it as a scam sign and stop.",
                    ),
                ),
                takeaways(
                    "Identity verification is normal with regulated brokers.",
                    "Withdrawals usually return to the deposit method first.",
                    "Test a small withdrawal before trusting a broker with more money.",
                    "Upfront 'release fees' and recovery offers are scam signs.",
                ),
                sources(CFTC_FOREX),
            ],
            [
                q(
                    "KYC means…",
                    [
                        "Keep your capital",
                        "Know your customer identity checks",
                        "Key yield calculation",
                        "A type of order",
                    ],
                    1,
                    "KYC is identity and source-of-funds verification.",
                ),
                q(
                    "Before depositing more money, you should…",
                    [
                        "Ask a friend",
                        "Test a small withdrawal",
                        "Turn on maximum leverage",
                        "Accept every bonus",
                    ],
                    1,
                    "A successful small withdrawal shows the money path works.",
                ),
                q(
                    "A broker asks for a separate payment to 'unlock' your withdrawal. This is…",
                    ["Normal", "A common scam sign", "Required by law", "A tax refund"],
                    1,
                    "Upfront release fees are a classic scam pattern.",
                ),
                q(
                    "Withdrawals often go first to…",
                    [
                        "Any wallet you choose",
                        "The same method you deposited with",
                        "The broker's partner",
                        "A random bank",
                    ],
                    1,
                    "Returning funds to the source method is an anti-money-laundering control.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "costs",
    "title": "Trading costs",
    "summary": "Spread, commission, swap and hidden costs, and how to calculate each one.",
    "lessons": [
        lesson(
            "spread-commission",
            "Spread and commission",
            13,
            [
                "Calculate spread cost for any lot size.",
                "Compare a standard account with a raw-spread account.",
                "Know when spreads widen.",
            ],
            [
                *p(
                    "Every trade starts slightly negative because you buy at the ask and sell at the bid. That gap, the **spread**, is a cost you pay on every trade. Raw-spread accounts add a **commission** instead of a wider spread.",
                    "Spread cost = spread in pips × pip value. For USD-quoted pairs a standard lot (1.00) is worth about $10 per pip, a mini lot (0.10) $1, a micro lot (0.01) $0.10.",
                ),
                diagram(
                    "cost-stack",
                    "Cost of a 1.00-lot EUR/USD round trip on two account types (illustrative).",
                    "Two bars: standard account spread 1.2 pips costs 12 dollars; raw account spread 0.2 pips costs 2 dollars plus 7 dollars commission, 9 dollars in total.",
                ),
                example(
                    "Standard versus raw account",
                    [
                        "Standard account: EUR/USD spread 1.2 pips, no commission.",
                        "Raw account: spread 0.2 pips, commission $3.50 per lot per side ($7 round trip).",
                        "Trade size: 1.00 lot.",
                    ],
                    [
                        "Standard: 1.2 × $10 = $12.",
                        "Raw: 0.2 × $10 = $2 spread + $7 commission = $9.",
                        "Difference: $12 − $9 = $3 per lot.",
                    ],
                    "The raw account is cheaper here by $3 per round-trip lot. On 100 lots a month that is $300.",
                ),
                h("When spreads widen"),
                bullets(
                    "Around major news (central bank decisions, US jobs report).",
                    "At the daily rollover, around 5 pm New York time, when liquidity is thin.",
                    "In the Asian session for European pairs, and on Monday opens and Friday closes.",
                    "On exotic pairs, all the time.",
                ),
                callout(
                    "pro",
                    "Check costs in points, not words",
                    "In MT5, right-click Market Watch → **Specification** to see contract size, digits and commission terms. Add the **Spread** column in Market Watch to watch live spreads during the hours you trade.",
                ),
                exercise(
                    "GBP/USD spread is 1.8 pips. You trade 0.30 lot on a standard account. What is the spread cost?",
                    "Pip value for 0.30 lot = 0.30 × $10 = $3. Cost = 1.8 × $3 = $5.40.",
                    "Find pip value for your lot size first.",
                ),
                exercise(
                    "Commission is $3.50 per lot per side. You open and close 0.50 lot. What is the commission?",
                    "Round trip = 2 sides × $3.50 × 0.50 lot = $3.50.",
                ),
                terms(
                    ("Spread", "Ask minus bid; paid on every trade."),
                    (
                        "Commission",
                        "A fee per lot charged on raw-spread accounts, usually per side.",
                    ),
                    ("Round trip", "Opening and closing a trade: both sides."),
                    (
                        "Markup",
                        "Extra spread a broker adds on top of the raw market spread.",
                    ),
                ),
                mistakes(
                    (
                        "Comparing brokers by spread only.",
                        "Compare total cost: spread plus commission plus swap.",
                    ),
                    (
                        "Scalping during news or rollover.",
                        "Avoid the hours when spreads are widest.",
                    ),
                ),
                takeaways(
                    "Spread cost = spread pips × pip value for your size.",
                    "Raw accounts: small spread plus commission; compare the total.",
                    "Spreads widen at news, rollover and quiet hours.",
                ),
            ],
            [
                q(
                    "EUR/USD spread 1.0 pip, size 1.00 lot. Spread cost?",
                    ["$1", "$10", "$100", "$0.10"],
                    1,
                    "1.0 pip × $10 per pip = $10.",
                ),
                q(
                    "Commission $3 per lot per side, 2.00 lots round trip. Total?",
                    ["$3", "$6", "$12", "$24"],
                    2,
                    "2 sides × $3 × 2 lots = $12.",
                ),
                q(
                    "Spreads are usually widest…",
                    [
                        "During the London-New York overlap",
                        "Around major news and the daily rollover",
                        "On Tuesday afternoons only",
                        "Never",
                    ],
                    1,
                    "Liquidity is thin at rollover and around big news.",
                ),
                q(
                    "Which comparison is fair between two brokers?",
                    [
                        "Spread only",
                        "Total cost: spread + commission + swap",
                        "Bonus size",
                        "Number of instruments",
                    ],
                    1,
                    "Total cost decides what you actually pay.",
                ),
            ],
        ),
        lesson(
            "swap-other-costs",
            "Swaps and other costs",
            12,
            [
                "Explain what a swap (rollover) is and why it can be a charge or a credit.",
                "Calculate swap for several nights, including the triple Wednesday.",
                "List other costs: slippage, conversion and inactivity fees.",
            ],
            [
                *p(
                    "If you hold a position past the daily rollover (around 5 pm New York time), the broker applies a **swap**, also called rollover or overnight financing. It reflects the interest-rate difference between the two currencies plus the broker's markup. Depending on direction and rates it can be a charge or, less often, a credit.",
                    "Spot forex settles two business days after the trade date (**T+2**). A position held through Wednesday's rollover would settle over the weekend, so most brokers apply **three days** of swap on Wednesday night to cover Saturday and Sunday. Some instruments use a different day; check your broker's specification.",
                ),
                example(
                    "Swap over a week",
                    [
                        "Swap long EUR/USD: −$6.50 per lot per night (example figure).",
                        "You hold 0.50 lot long from Monday to Friday's close, passing rollovers on Mon, Tue, Wed and Thu.",
                    ],
                    [
                        "Nights charged: Mon 1 + Tue 1 + Wed 3 + Thu 1 = 6.",
                        "Swap = 6 × $6.50 × 0.50 = $19.50.",
                    ],
                    "Holding this position for the week costs $19.50 in swap, on top of spread and commission.",
                ),
                table(
                    ["Cost", "When it hits", "How to reduce it"],
                    [
                        [
                            "Swap",
                            "Every rollover you hold through; triple on (usually) Wednesday",
                            "Check swap rates in the symbol specification; avoid holding expensive swaps for long",
                        ],
                        [
                            "Slippage",
                            "Fast markets, news, gaps",
                            "Avoid trading the minute of major releases; use limit orders where suitable",
                        ],
                        [
                            "Currency conversion",
                            "Deposits, withdrawals, profits in another currency",
                            "Match account currency to your deposits",
                        ],
                        [
                            "Inactivity fee",
                            "No trading for months",
                            "Read the fee schedule; close unused accounts",
                        ],
                        [
                            "Withdrawal fee",
                            "Each withdrawal",
                            "Compare methods and withdraw less often",
                        ],
                    ],
                ),
                callout(
                    "key",
                    "Swap matters more for gold and long holds",
                    "Swing traders who hold for days or weeks can pay more in swap than in spread. Always check the swap on the instruments you hold overnight, including XAU/USD.",
                ),
                exercise(
                    "Swap short GBP/JPY is −$4.20 per lot per night. You hold 0.20 lot short through Wednesday's rollover only. What do you pay?",
                    "Wednesday counts 3 nights: 3 × $4.20 × 0.20 = $2.52.",
                ),
                mistakes(
                    (
                        "Ignoring swap on long holds.",
                        "Add expected swap to your cost estimate before you enter.",
                    ),
                    (
                        "Forgetting the triple swap day.",
                        "Check which day your broker applies 3× swap.",
                    ),
                ),
                takeaways(
                    "Swap is overnight financing; it can be a charge or a credit.",
                    "Because of T+2 settlement, most brokers apply triple swap on Wednesday.",
                    "Total cost includes spread, commission, swap, slippage and account fees.",
                ),
            ],
            [
                q(
                    "A swap is charged or credited when you…",
                    [
                        "Open any trade",
                        "Hold a position through the daily rollover",
                        "Use a stop loss",
                        "Log in",
                    ],
                    1,
                    "Swap applies to positions held past the rollover time.",
                ),
                q(
                    "Why do many brokers apply triple swap on Wednesday?",
                    [
                        "It is a penalty",
                        "T+2 settlement pushes Wednesday trades over the weekend",
                        "Markets are busiest",
                        "Random choice",
                    ],
                    1,
                    "Wednesday rollover covers the weekend days.",
                ),
                q(
                    "Swap −$5 per lot per night, 1.00 lot held through Mon, Tue and Wed rollovers. Total?",
                    ["$15", "$25", "$10", "$5"],
                    1,
                    "1 + 1 + 3 = 5 nights × $5 = $25.",
                ),
                q(
                    "Which is NOT a trading or account cost?",
                    ["Inactivity fee", "Slippage", "Currency conversion", "The pip"],
                    3,
                    "A pip is a unit of price movement, not a cost.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "metatrader5",
    "title": "MetaTrader 5 essentials",
    "summary": "Find your way around MT5 and place, modify and close trades correctly.",
    "lessons": [
        lesson(
            "mt5-tour",
            "A tour of MetaTrader 5",
            13,
            [
                "Name the main MT5 windows and what each shows.",
                "Read a symbol's specification.",
                "Log in to the right account and server.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a trader's desk with two monitors showing a trading platform with candlestick charts (generic, no visible logos), keyboard and notebook. Landscape, licensed.",
                ),
                *p(
                    "MetaTrader 5 (MT5) is a trading platform made by MetaQuotes and offered by many brokers. It runs on Windows, Mac, the web, iPhone and Android. The broker provides the prices and holds your account; MT5 is the window you trade through.",
                ),
                diagram(
                    "mt5-layout",
                    "The main parts of the MT5 desktop window.",
                    "Layout: toolbar on top, Market Watch top-left, Navigator below it, the chart in the centre, and the Toolbox along the bottom with Trade, History and Journal tabs.",
                ),
                table(
                    ["Window", "Shortcut", "What it is for"],
                    [
                        [
                            "Market Watch",
                            "Ctrl+M",
                            "List of symbols with bid and ask. Right-click to show more symbols, the spread column, or the Specification",
                        ],
                        [
                            "Navigator",
                            "Ctrl+N",
                            "Your accounts, indicators, Expert Advisors (robots) and scripts",
                        ],
                        [
                            "Toolbox",
                            "Ctrl+T",
                            "Trade tab: open positions, balance, equity, margin. History: closed trades. Journal: platform messages",
                        ],
                        [
                            "New Order",
                            "F9",
                            "Opens the order window for market and pending orders",
                        ],
                    ],
                ),
                h("Read the specification before trading a symbol"),
                *p(
                    "Right-click a symbol in Market Watch and choose **Specification**. It shows contract size (100,000 units for a standard FX lot, often 100 oz for gold), digits, minimum and step volume, stop level, swap values and trading hours. Two brokers can define the same symbol differently, so check it with every new broker.",
                ),
                example(
                    "Reading gold's specification",
                    [
                        "Specification shows: contract size 100, digits 2, volume step 0.01.",
                    ],
                    [
                        "1.00 lot = 100 oz; 0.01 lot = 1 oz.",
                        "Price shown to 2 decimals, e.g. 2,350.25.",
                        "A $1 move on 0.10 lot (10 oz) = $10.",
                    ],
                    "Knowing contract size lets you calculate risk correctly for gold.",
                ),
                h("Logging in"),
                steps(
                    "File → Login to Trade Account.",
                    "Enter your account number and the master (trading) password.",
                    "Select the exact server name the broker gave you (demo and live servers differ).",
                    "Check the bottom-right corner for a connection bar and the account number in the Navigator.",
                    title="Connect to your account",
                ),
                callout(
                    "warning",
                    "Two passwords",
                    "MT5 accounts have a **master** password (can trade) and an **investor** password (read-only: can view but not trade). Share only the investor password with anyone who needs to see your results, and never share the master password.",
                ),
                exercise(
                    "A symbol's specification shows contract size 100,000 and volume step 0.01. What is the smallest position in units, and what is its pip value on EUR/USD?",
                    "0.01 lot × 100,000 = 1,000 units (a micro lot). Pip value ≈ $0.10.",
                ),
                mistakes(
                    (
                        "Trading a new symbol without reading its specification.",
                        "Check contract size, digits and swaps first.",
                    ),
                    (
                        "Sharing the master password with a 'manager'.",
                        "Share only the investor password, and only with people you trust.",
                    ),
                ),
                takeaways(
                    "Market Watch, Navigator, Chart and Toolbox are the core MT5 windows.",
                    "The Specification tells you contract size, digits, volumes and swaps.",
                    "Use the investor password for read-only access; protect the master password.",
                ),
                sources(MT5_PRINCIPLES),
            ],
            [
                q(
                    "Where do you see open positions, equity and margin in MT5?",
                    [
                        "Market Watch",
                        "Toolbox → Trade tab",
                        "Navigator",
                        "Strategy Tester",
                    ],
                    1,
                    "The Trade tab of the Toolbox shows positions and account figures.",
                ),
                q(
                    "Which shortcut opens a new order window?",
                    ["F1", "F9", "Ctrl+S", "Alt+F4"],
                    1,
                    "F9 opens the New Order window.",
                ),
                q(
                    "The investor password lets someone…",
                    [
                        "Trade your account",
                        "View your account without trading",
                        "Withdraw money",
                        "Change leverage",
                    ],
                    1,
                    "Investor access is read-only.",
                ),
                q(
                    "Gold contract size 100. What is 0.05 lot in ounces?",
                    ["0.5 oz", "5 oz", "50 oz", "500 oz"],
                    1,
                    "0.05 × 100 = 5 oz.",
                ),
            ],
        ),
        lesson(
            "mt5-trading",
            "Placing and managing trades in MT5",
            14,
            [
                "Open a market order with stop loss and take profit.",
                "Modify and partially close a position.",
                "Understand which price (bid or ask) triggers each action.",
            ],
            [
                *p(
                    "A **market order** opens immediately at the best available price. In the order window you choose the symbol, volume (lots), and optionally a **stop loss** (SL) and **take profit** (TP). Set both before you click, so you are never in a trade without a planned exit.",
                ),
                steps(
                    "Press F9 (or double-click a symbol in Market Watch).",
                    "Choose the symbol and type the volume, for example 0.10.",
                    "Type the stop loss and take profit prices.",
                    "Leave Type as 'Market Execution' and click Buy by Market or Sell by Market.",
                    "Check the Trade tab: the position, SL and TP should appear.",
                    title="Open a market order",
                ),
                h("Bid, ask and what triggers what"),
                table(
                    ["Action", "Price used"],
                    [
                        ["Open a buy", "Ask"],
                        ["Close a buy (and its SL/TP)", "Bid"],
                        ["Open a sell", "Bid"],
                        ["Close a sell (and its SL/TP)", "Ask"],
                    ],
                    "Charts in MT5 show the bid by default. A sell's stop can trigger even if the bid line never touched it, because sells close at the ask. Turn on the Ask line in chart properties to see both.",
                ),
                example(
                    "Why a sell stop loss was hit early",
                    [
                        "You sell EUR/USD at 1.08500 with SL 1.08600.",
                        "At the rollover the spread widens to 1.5 pips: bid 1.08590, ask 1.08605.",
                    ],
                    [
                        "Your sell closes at the ask.",
                        "Ask 1.08605 is above your SL 1.08600, so the stop triggers.",
                        "On the bid-only chart, price never reached 1.08600.",
                    ],
                    "The stop was correctly triggered by the ask. Leave room for the spread, especially at rollover.",
                ),
                h("Managing an open trade"),
                bullets(
                    "**Modify**: double-click the position in the Trade tab (or drag the SL/TP lines on the chart) to change SL and TP.",
                    "**Partial close**: in the modify window, enter a smaller volume than the position and click Close. On a netting account you can also send an opposite order for part of the volume.",
                    "**Close**: click the X next to the position or use Close in the modify window.",
                    "**Trailing stop**: right-click a position → Trailing Stop. It moves your SL as price moves in your favour, but only while your MT5 terminal is running and connected.",
                ),
                callout(
                    "tip",
                    "Check the Journal",
                    "If an order fails, the Journal tab says why (for example 'invalid stops' when SL is too close to price, or 'not enough money'). Read it before trying again.",
                ),
                exercise(
                    "You buy 0.20 lot EUR/USD at 1.08520 with SL 1.08320. How many pips do you risk and how much money?",
                    "Distance = 1.08520 − 1.08320 = 0.00200 = 20 pips. Pip value for 0.20 lot = $2. Risk = 20 × $2 = $40 (plus spread effects).",
                ),
                mistakes(
                    (
                        "Opening a trade, then deciding the stop loss later.",
                        "Set SL and TP in the order window before you click.",
                    ),
                    (
                        "Relying on a trailing stop with the platform closed.",
                        "Trailing stops in MT5 run in your terminal; use a VPS or manual management.",
                    ),
                ),
                takeaways(
                    "Buys open at ask and close at bid; sells open at bid and close at ask.",
                    "Set stop loss and take profit before you open a position.",
                    "Use the Journal to understand rejected orders.",
                ),
                sources(MT5_PRINCIPLES),
            ],
            [
                q(
                    "A buy position's stop loss is triggered by…",
                    [
                        "The ask price",
                        "The bid price",
                        "The mid price",
                        "The open of the candle",
                    ],
                    1,
                    "Buys close at the bid, so their SL and TP trigger on the bid.",
                ),
                q(
                    "MT5 charts show which price by default?",
                    ["Ask", "Bid", "Mid", "Last trade on an exchange"],
                    1,
                    "MT5 charts are drawn from the bid unless you add the ask line.",
                ),
                q(
                    "Where does MT5 explain why an order was rejected?",
                    [
                        "Market Watch",
                        "The Journal tab",
                        "The Navigator",
                        "The chart title",
                    ],
                    1,
                    "The Journal logs platform and order messages.",
                ),
                q(
                    "Buy 0.10 lot EUR/USD at 1.08500, SL 1.08350. Money at risk (ignoring spread)?",
                    ["$1.50", "$15", "$150", "$0.15"],
                    1,
                    "15 pips × $1 per pip = $15.",
                ),
            ],
        ),
    ],
}
