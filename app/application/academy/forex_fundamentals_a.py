# ruff: noqa: E501, RUF001
"""Forex Fundamentals, modules 1-5."""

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

BIS = (
    "BIS Triennial Survey 2025: OTC FX turnover",
    "https://www.bis.org/statistics/rpfx25_fx.htm",
)

M1 = {
    "key": "welcome",
    "title": "Welcome to the forex market",
    "summary": "What forex is, how big it is and why currencies are exchanged at all.",
    "lessons": [
        lesson(
            "what-is-forex",
            "What is forex?",
            14,
            [
                "Explain in one sentence what the foreign exchange market is.",
                "Name the main reasons people and institutions exchange currencies.",
                "Describe how large the market is and why that matters to a trader.",
            ],
            [
                photo(
                    "hero",
                    "Wide photo of a bank or broker dealing room with screens of currency quotes; people working, no readable personal data. Landscape, 1600px+, licensed for commercial use.",
                ),
                *p(
                    "Every time a currency is swapped for another, the foreign exchange market is at work. A Rwandan coffee exporter selling to Germany is paid in euros and converts them to Rwandan francs. A tourist buys US dollars before a trip. A pension fund in Japan buys US government bonds and first needs dollars. A central bank sells dollars to steady its own currency. All of these are foreign exchange (**forex** or **FX**) transactions.",
                    "Forex is not a building or a single exchange. It is a global network of banks, dealers, brokers, companies and individuals that quote prices to each other electronically, 24 hours a day from Monday morning in Asia to Friday evening in New York. Because there is no central exchange, it is called an **over-the-counter (OTC)** market.",
                ),
                h("Why currencies are exchanged"),
                bullets(
                    "**Trade:** importers pay suppliers abroad; exporters convert what they earn.",
                    "**Investment:** buying foreign shares, bonds, property or whole companies needs foreign currency first.",
                    "**Hedging:** companies lock in a future exchange rate so a currency move does not wipe out their profit margin.",
                    "**Central bank operations:** buying or selling currency to manage reserves or calm disorderly moves.",
                    "**Speculation:** traders buy one currency against another expecting the rate to move. This is the part this academy teaches, and it carries real risk.",
                ),
                h("How big is the market?"),
                *p(
                    "The Bank for International Settlements (BIS) surveys the market every three years. In April 2025 average daily turnover reached about **$9.6 trillion**, up 28% from 2022. For scale: one week of FX trading (about $48 trillion) is roughly twice the value of all the goods the world exports in a year.",
                ),
                diagram(
                    "fx-turnover",
                    "Average daily FX turnover (US$ trillions), BIS Triennial Surveys 2016-2025.",
                    "Bar chart rising from about 5.1 trillion dollars a day in 2016 to 6.6 in 2019, 7.5 in 2022 and 9.6 in 2025.",
                ),
                *p(
                    "Most of that volume is banks and large institutions managing money, not retail traders. FX swaps (an exchange now and a reverse exchange later) are the largest single instrument. Spot trading, the exchange of one currency for another at today's price, is what retail traders deal in through their brokers.",
                ),
                callout(
                    "key",
                    "Why size matters to you",
                    "A huge, liquid market means the major currency pairs can usually be bought and sold quickly with small price differences (spreads). It does not mean prices are predictable, and it does not protect you from losses. Liquidity also thins out at certain hours and around big news.",
                ),
                h("What a retail trader actually does"),
                *p(
                    "When you trade forex through a broker you are not carrying banknotes. You open a **position** that gains or loses value as an exchange rate moves. If you buy EUR/USD at 1.0850 and the rate rises to 1.0900, your position is worth more; if it falls, you lose. With retail brokers this is usually done through a contract (a CFD or rolling spot contract) rather than physical delivery of currency.",
                ),
                terms(
                    (
                        "Forex (FX)",
                        "The global market for exchanging one currency for another.",
                    ),
                    (
                        "OTC market",
                        "A market without a central exchange; participants trade directly or through dealers and brokers.",
                    ),
                    (
                        "Exchange rate",
                        "The price of one currency expressed in another.",
                    ),
                    (
                        "Spot",
                        "Exchange at today's price for (near) immediate settlement.",
                    ),
                    (
                        "Position",
                        "An open trade whose value changes as the price moves.",
                    ),
                ),
                mistakes(
                    (
                        "Thinking a big market means easy money.",
                        "Size brings liquidity, not predictability. Most retail accounts that trade leveraged forex and CFDs lose money.",
                    ),
                    (
                        "Believing forex is a single exchange with one official price.",
                        "Prices come from many dealers. Your broker's quote can differ slightly from another broker's.",
                    ),
                ),
                callout(
                    "pro",
                    "Professional insight",
                    "Professionals start with the question 'who is on the other side of my trade and why?'. Most FX volume has a business purpose (trade, investment, hedging). Prices often move because those large, non-speculative flows change, not because of a chart pattern.",
                ),
                exercise(
                    "A Kenyan company imports machinery from Japan and must pay ¥30 million in three months. Which of the reasons for exchanging currency apply, and what risk does the company face?",
                    "Trade (it must pay a foreign supplier) and possibly hedging. The risk is that the Kenyan shilling weakens against the yen before payment, so it would need more shillings to buy ¥30 million. It could hedge by fixing the rate today with a forward contract.",
                ),
                takeaways(
                    "Forex is the global, decentralised (OTC) market for exchanging currencies.",
                    "People exchange currencies for trade, investment, hedging, central bank operations and speculation.",
                    "Average daily turnover was about $9.6 trillion in April 2025 (BIS).",
                    "Retail traders open positions that gain or lose as an exchange rate moves; leverage magnifies both.",
                ),
                sources(BIS),
            ],
            [
                q(
                    "What best describes the forex market?",
                    [
                        "A single exchange in London",
                        "A global over-the-counter network of banks, dealers, brokers and traders",
                        "A market run by the US Federal Reserve",
                        "A market open only during New York hours",
                    ],
                    1,
                    "Forex has no central exchange. Prices are quoted electronically between participants worldwide, which is why it is called an over-the-counter market.",
                ),
                q(
                    "About how much was traded per day in the FX market in April 2025 according to the BIS?",
                    ["$960 billion", "$2.5 trillion", "$9.6 trillion", "$96 trillion"],
                    2,
                    "The BIS Triennial Survey reported average daily turnover of about $9.6 trillion in April 2025.",
                ),
                q(
                    "A pension fund buying foreign government bonds needs foreign currency. Which motive is this?",
                    [
                        "Speculation",
                        "Investment",
                        "Central bank intervention",
                        "Tourism",
                    ],
                    1,
                    "Buying foreign assets is an investment flow; the fund needs the foreign currency first.",
                ),
                q(
                    "What does a large, liquid market mainly give a trader?",
                    [
                        "Guaranteed profits",
                        "Prices that always trend",
                        "The ability to trade major pairs quickly with relatively small spreads",
                        "Protection from losses",
                    ],
                    2,
                    "Liquidity helps execution and keeps spreads small on major pairs. It does not make prices predictable or protect you from losses.",
                ),
                q(
                    "When a retail trader buys EUR/USD through a broker, what usually happens?",
                    [
                        "They receive euro banknotes",
                        "They open a position whose value changes as the exchange rate moves",
                        "They lend money to the European Central Bank",
                        "They buy shares in a bank",
                    ],
                    1,
                    "Retail forex is usually traded through contracts that track the exchange rate; there is no physical delivery of cash.",
                ),
            ],
        ),
        lesson(
            "why-prices-move",
            "Why exchange rates move",
            12,
            [
                "Explain an exchange rate as the result of supply and demand.",
                "Name the main forces that shift demand for a currency.",
                "Understand why the same news can move prices differently on different days.",
            ],
            [
                *p(
                    "An exchange rate is a price, and like any price it moves when supply and demand change. If more people want to buy euros with dollars than want to sell them, EUR/USD rises. If more want to sell, it falls. Every force you will study in this academy, from interest rates to chart levels, works by changing who wants to buy and who wants to sell.",
                ),
                diagram(
                    "supply-demand",
                    "More buyers than sellers push the price up until enough sellers appear.",
                    "Diagram with buyers on one side and sellers on the other; when buyers outnumber sellers the price arrow moves up.",
                ),
                h("The big forces behind demand"),
                table(
                    ["Force", "Why it matters", "Typical effect (not a rule)"],
                    [
                        [
                            "Interest rates",
                            "Higher rates attract money looking for a return",
                            "A currency often strengthens when its central bank raises rates or signals it will",
                        ],
                        [
                            "Inflation",
                            "High inflation erodes what the currency buys",
                            "Persistent high inflation tends to weaken a currency over time",
                        ],
                        [
                            "Economic growth",
                            "Strong growth attracts investment",
                            "Good data can support the currency",
                        ],
                        [
                            "Trade balance",
                            "Exporters sell foreign currency to buy their own",
                            "Large surpluses can support a currency",
                        ],
                        [
                            "Risk sentiment",
                            "In fear, money flows to 'safe havens'",
                            "USD, JPY, CHF and gold often gain in panics",
                        ],
                        [
                            "Politics and geopolitics",
                            "Uncertainty makes investors cautious",
                            "Can weaken the affected currency",
                        ],
                    ],
                    caption="These are tendencies. Markets react to how news compares with expectations, not to the news alone.",
                ),
                callout(
                    "key",
                    "Expectations are already in the price",
                    "If everyone expects a central bank to raise rates, the currency may already have risen before the decision. When the rise is announced, the price can even fall, because nothing new happened. Traders call this 'buy the rumour, sell the fact'. What moves price is the surprise: the difference between what happened and what was expected.",
                ),
                example(
                    "Reading a surprise",
                    [
                        "Economists expect US inflation of 3.0%.",
                        "The data comes out at 3.4%.",
                    ],
                    [
                        "Higher inflation than expected makes a Federal Reserve rate rise more likely.",
                        "Higher expected US rates make holding dollars more attractive.",
                        "Demand for dollars rises against other currencies.",
                    ],
                    "USD tends to strengthen and EUR/USD tends to fall on the surprise. If the number had been exactly 3.0%, the reaction would usually be small.",
                ),
                h("Short-term noise"),
                *p(
                    "Minute to minute, prices also move because large orders are executed, because traders take profits, or because liquidity is thin. Much of that movement is random noise. A beginner's first job is to learn which moves matter and which do not, and to size trades so that noise cannot do serious damage.",
                ),
                mistakes(
                    (
                        "Trading every headline.",
                        "Ask whether the news was a surprise compared with expectations and whether it changes interest-rate expectations.",
                    ),
                    (
                        "Treating 'typical effects' as rules.",
                        "The same news can produce opposite moves depending on positioning and expectations. Always define your risk before the news.",
                    ),
                ),
                exercise(
                    "The Bank of England raises rates by 0.25%, exactly as everyone expected, and says future rises are unlikely. GBP/USD falls. Why might that happen?",
                    "The rise was already priced in, so it was not news. The new information was the signal that rates will not rise further, which lowers expected future returns on sterling. Traders sold pounds on that surprise.",
                ),
                takeaways(
                    "Exchange rates move with supply and demand for each currency.",
                    "Interest rates, inflation, growth, trade, risk sentiment and politics shift demand.",
                    "Prices react to surprises versus expectations, not to news alone.",
                    "Short-term moves contain a lot of noise; risk control matters more than prediction.",
                ),
            ],
            [
                q(
                    "What fundamentally moves an exchange rate?",
                    [
                        "The broker's mood",
                        "Supply and demand for the two currencies",
                        "The number of candles on the chart",
                        "The time zone of the trader",
                    ],
                    1,
                    "An exchange rate is a price set by buyers and sellers. More demand for a currency than supply pushes its price up.",
                ),
                q(
                    "Economists expect a rate rise of 0.25% and the central bank raises by 0.25%. What is the usual immediate effect?",
                    [
                        "A very large move, because rates rose",
                        "Often a small move, because it was expected",
                        "The currency always falls",
                        "Trading stops",
                    ],
                    1,
                    "An expected decision is usually already in the price. Surprises move markets; confirmations usually move them less.",
                ),
                q(
                    "During a global panic, which of these often gain?",
                    [
                        "Currencies of small emerging economies",
                        "Safe havens such as USD, JPY, CHF and gold",
                        "Only the euro",
                        "Nothing moves in a panic",
                    ],
                    1,
                    "In risk-off periods money tends to flow to perceived safe havens, though this is a tendency, not a guarantee.",
                ),
                q(
                    "US inflation comes out well above expectations. What is the typical tendency?",
                    [
                        "USD weakens because inflation is bad",
                        "USD tends to strengthen because rate rises become more likely",
                        "Gold must rise by $100",
                        "Nothing happens",
                    ],
                    1,
                    "Higher-than-expected inflation raises the chance of tighter policy, which tends to support the dollar in the short term.",
                ),
                q(
                    "Why should 'typical effects' not be treated as rules?",
                    [
                        "Because markets are closed on Fridays",
                        "Because the reaction depends on expectations and positioning, and can reverse",
                        "Because brokers forbid it",
                        "Because only banks can trade news",
                    ],
                    1,
                    "The same headline can produce different reactions; that is why risk must be defined before trading news.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "how-forex-works",
    "title": "How forex trading works",
    "summary": "How the market is organised, and what buying and selling a pair really means.",
    "lessons": [
        lesson(
            "market-structure",
            "How the market is organised",
            13,
            [
                "Describe the layers of the FX market from the interbank market to retail traders.",
                "Explain what a broker does and how brokers earn money.",
                "Follow the path of a retail order from your screen to execution.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a modern trading floor or a dealer's multi-screen desk at a bank; professional and realistic, no visible personal data. Landscape, licensed.",
                ),
                *p(
                    "The FX market has layers. At the top, the largest banks trade with each other and with big institutions in enormous size; this is the **interbank** or dealer market. Below them, smaller banks, funds, companies and brokers get prices from those dealers or from electronic platforms. Retail traders sit at the edge, reaching the market through a broker.",
                ),
                diagram(
                    "market-tiers",
                    "Simplified layers of the FX market. Each layer gets prices from the one above it.",
                    "Pyramid with major dealing banks at the top, then institutions and electronic platforms, then brokers, and retail traders at the base.",
                ),
                h("What a broker does"),
                *p(
                    "A forex broker gives you a trading platform (such as MetaTrader 5), shows you buy and sell prices, holds your deposit, and either fills your order itself or passes it on to liquidity providers. Brokers earn money from the **spread** (the gap between buy and sell prices), from **commissions**, and from **overnight financing (swap)** charges.",
                ),
                table(
                    ["Model", "How your order is handled", "What to check"],
                    [
                        [
                            "Market maker (dealing desk)",
                            "The broker takes the other side of your trade",
                            "Conflicts of interest are managed by regulation; check the regulator and execution policy",
                        ],
                        [
                            "STP / agency",
                            "Orders are passed to liquidity providers",
                            "Spreads float; commissions may apply",
                        ],
                        [
                            "ECN",
                            "Orders meet many participants' prices on a network",
                            "Usually raw spreads plus a commission per lot",
                        ],
                    ],
                    caption="Many brokers combine models. Regulation and a clear execution policy matter more than the label.",
                ),
                steps(
                    "You press Buy on EUR/USD in your platform.",
                    "The platform sends the order to the broker's server.",
                    "The broker fills it from its own book or routes it to a liquidity provider.",
                    "You receive a confirmation with the price you got (which can differ slightly from the price you saw: this is **slippage**).",
                    "Your position appears in the trade tab and its profit or loss updates with every price change.",
                    title="The life of a retail order",
                ),
                diagram(
                    "order-flow",
                    "From your screen to execution and back.",
                    "Flow diagram: trader platform to broker server to liquidity providers, with the confirmation returning to the trader.",
                ),
                callout(
                    "warning",
                    "Regulation protects you",
                    "Only use brokers authorised by a recognised regulator in your region (for example the FCA in the UK, ASIC in Australia, CySEC in Cyprus, or your country's capital markets authority). Check the licence number on the regulator's own website, not just on the broker's site.",
                ),
                terms(
                    (
                        "Interbank market",
                        "Where the largest dealing banks trade currencies with each other.",
                    ),
                    (
                        "Liquidity provider",
                        "A bank or firm that supplies buy and sell prices to brokers.",
                    ),
                    (
                        "Spread",
                        "The difference between the buy (ask) and sell (bid) price.",
                    ),
                    (
                        "Slippage",
                        "The difference between the price you expected and the price you were filled at.",
                    ),
                ),
                mistakes(
                    (
                        "Choosing a broker for its bonus.",
                        "Choose for regulation, execution quality, costs and how easily you can withdraw.",
                    ),
                    (
                        "Ignoring slippage.",
                        "Fast markets and large orders can fill at worse prices. Avoid market orders at major news releases unless your plan allows for it.",
                    ),
                ),
                exercise(
                    "Broker A shows EUR/USD with a 0.2-pip spread plus a $7 commission per standard lot round trip. Broker B shows a 1.0-pip spread and no commission. For one standard lot (where 1 pip = $10), which is cheaper?",
                    "Broker A: 0.2 pip × $10 = $2, plus $7 = $9. Broker B: 1.0 pip × $10 = $10. Broker A is $1 cheaper per lot, assuming both spreads are what you actually get.",
                ),
                takeaways(
                    "The FX market is layered: dealing banks, institutions and platforms, brokers, and retail traders.",
                    "Brokers earn from spreads, commissions and swaps.",
                    "Your fill can differ from the screen price (slippage).",
                    "Regulation and clear execution policies matter more than marketing.",
                ),
                sources(
                    (
                        "ASIC MoneySmart: Forex trading",
                        "https://moneysmart.gov.au/complex-investment-products/forex-trading",
                    )
                ),
            ],
            [
                q(
                    "Where do the largest banks trade currencies with each other?",
                    [
                        "The retail market",
                        "The interbank (dealer) market",
                        "The stock exchange",
                        "The central bank's website",
                    ],
                    1,
                    "The interbank or dealer market sits at the top of the FX structure.",
                ),
                q(
                    "Which is NOT a usual way for a broker to earn money?",
                    [
                        "Spread",
                        "Commission",
                        "Swap (overnight financing)",
                        "Guaranteeing your profits",
                    ],
                    3,
                    "Brokers earn from spreads, commissions and swaps. No legitimate broker guarantees profits.",
                ),
                q(
                    "What is slippage?",
                    [
                        "A broken platform",
                        "The difference between the expected price and the fill price",
                        "A type of candlestick",
                        "A broker bonus",
                    ],
                    1,
                    "Slippage happens in fast markets or with large orders; it can be positive or negative.",
                ),
                q(
                    "Broker A: 0.5 pip spread + $5 commission per lot. Broker B: 1.2 pip spread, no commission. With 1 pip = $10 per lot, which is cheaper?",
                    [
                        "Broker A ($10 vs $12)",
                        "Broker B ($12 vs $10)",
                        "They cost the same",
                        "Cannot be compared",
                    ],
                    0,
                    "A: 0.5 × $10 + $5 = $10. B: 1.2 × $10 = $12. Broker A is cheaper by $2 per lot.",
                ),
                q(
                    "What is the best first check when choosing a broker?",
                    [
                        "Size of the welcome bonus",
                        "Authorisation by a recognised regulator, verified on the regulator's site",
                        "Number of Instagram followers",
                        "Whether it promises monthly returns",
                    ],
                    1,
                    "Regulation is the foundation of safety. Verify the licence on the regulator's own register.",
                ),
            ],
        ),
        lesson(
            "long-and-short",
            "Buying and selling: long and short",
            12,
            [
                "Explain what it means to buy (go long) and sell (go short) a currency pair.",
                "Calculate whether a trade made or lost money from entry and exit prices.",
                "Understand why you can profit (or lose) whether prices rise or fall.",
            ],
            [
                *p(
                    "In forex you always trade one currency against another. When you **buy** EUR/USD you are buying euros and selling dollars at the same time. You profit if the euro strengthens against the dollar (the price rises). When you **sell** EUR/USD you are selling euros and buying dollars; you profit if the price falls.",
                    "Buying is called going **long**; selling first is called going **short**. Unlike buying a share, you do not need to own euros to sell EUR/USD: the broker's contract lets you take either side.",
                ),
                diagram(
                    "long-short",
                    "A long position gains when price rises; a short position gains when price falls.",
                    "Two panels: on the left price rises from entry to exit and the long trade shows a gain; on the right price falls and the short trade shows a gain.",
                ),
                example(
                    "A long trade",
                    [
                        "You buy 1 mini lot (10,000 units) of EUR/USD at 1.0850.",
                        "You close at 1.0890.",
                    ],
                    [
                        "Price moved 1.0890 − 1.0850 = 0.0040, which is 40 pips.",
                        "For 10,000 units of a pair quoted in USD, 1 pip = $1.",
                        "Profit = 40 pips × $1 = $40 (before costs).",
                    ],
                    "+$40 before spread and commission.",
                ),
                example(
                    "A short trade that goes wrong",
                    [
                        "You sell 1 mini lot of GBP/USD at 1.2700.",
                        "Price rises and you close at 1.2730.",
                    ],
                    [
                        "You sold at 1.2700 and bought back at 1.2730: the price went against you by 30 pips.",
                        "1 pip = $1 for 10,000 units.",
                        "Loss = 30 × $1 = $30.",
                    ],
                    "−$30 before costs.",
                ),
                callout(
                    "key",
                    "The rule to remember",
                    "Long: profit = (exit − entry). Short: profit = (entry − exit). Then convert the price difference into money using pip value and position size, which you will learn in module 5.",
                ),
                mistakes(
                    (
                        "Thinking you can only make money when prices go up.",
                        "You can go short. But a short has the same risk as a long; prices can rise sharply against you.",
                    ),
                    (
                        "Forgetting that you are trading two currencies.",
                        "EUR/USD can rise because the euro is strong or because the dollar is weak. Ask which side is moving.",
                    ),
                ),
                exercise(
                    "You sell USD/JPY at 151.20 and close at 150.70. Did you make or lose money, and how many pips? (For JPY pairs, 1 pip = 0.01.)",
                    "Short profit = entry − exit = 151.20 − 150.70 = 0.50 = 50 pips. Price fell, so the short made money: +50 pips.",
                ),
                exercise(
                    "You buy XAU/USD (gold) at 2,350.00 and close at 2,343.50. What happened?",
                    "Long result = exit − entry = 2,343.50 − 2,350.00 = −6.50. Gold fell $6.50 per ounce, so the long lost money. On 1 lot of 100 oz that is −$650.",
                ),
                takeaways(
                    "Buying a pair = long the first currency; selling = short the first currency.",
                    "Long profits when price rises; short profits when price falls.",
                    "Profit for a long is exit − entry; for a short it is entry − exit.",
                    "Both directions carry the same risk of loss.",
                ),
            ],
            [
                q(
                    "You buy EUR/USD. What are you doing?",
                    [
                        "Buying euros and selling dollars",
                        "Buying dollars and selling euros",
                        "Buying both currencies",
                        "Lending euros",
                    ],
                    0,
                    "The first currency in the pair is the one you buy when you buy the pair.",
                ),
                q(
                    "You sell GBP/USD at 1.2650 and close at 1.2600. Result?",
                    ["−50 pips", "+50 pips", "+5 pips", "0"],
                    1,
                    "Short profit = entry − exit = 1.2650 − 1.2600 = 0.0050 = +50 pips.",
                ),
                q(
                    "What is another name for selling a pair first?",
                    ["Going long", "Going short", "Hedging", "Scalping"],
                    1,
                    "Opening with a sell is a short position.",
                ),
                q(
                    "You buy USD/JPY at 149.80 and close at 150.30. How many pips?",
                    ["+5", "+50", "+500", "−50"],
                    1,
                    "For JPY pairs 1 pip = 0.01. 150.30 − 149.80 = 0.50 = 50 pips gained.",
                ),
                q(
                    "Which statement is true?",
                    [
                        "Short trades cannot lose money",
                        "Long and short positions both carry risk of loss",
                        "You must own euros to sell EUR/USD",
                        "Only banks can go short",
                    ],
                    1,
                    "Either direction loses if price moves against you; a broker contract lets you go short without owning the currency.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "currency-pairs",
    "title": "Currency pairs",
    "summary": "Base and quote currencies, and the major, minor and exotic groups.",
    "lessons": [
        lesson(
            "base-and-quote",
            "Base and quote currency",
            11,
            [
                "Identify the base and quote currency in any pair.",
                "Read what a quote like EUR/USD 1.0850 means in plain words.",
                "Know the common three-letter currency codes.",
            ],
            [
                *p(
                    "A currency pair shows the price of one currency in terms of another. The first currency is the **base**; the second is the **quote** (or counter) currency. The number tells you how many units of the quote currency one unit of the base costs.",
                ),
                diagram(
                    "currency-pair",
                    "EUR/USD = 1.0850 means 1 euro costs 1.0850 US dollars.",
                    "The pair EUR slash USD with EUR labelled base currency, USD labelled quote currency, and the price 1.0850 labelled 'US dollars per 1 euro'.",
                    base="EUR",
                    quote="USD",
                    price="1.0850",
                ),
                *p(
                    "If EUR/USD rises from 1.0850 to 1.0900, one euro now buys more dollars: the euro has strengthened and the dollar weakened. If USD/JPY rises from 150.00 to 151.00, one dollar buys more yen: the dollar strengthened against the yen.",
                ),
                table(
                    ["Code", "Currency", "Nickname"],
                    [
                        ["USD", "US dollar", "Greenback"],
                        ["EUR", "Euro", "Fiber (EUR/USD)"],
                        ["JPY", "Japanese yen", "Yen"],
                        ["GBP", "British pound", "Cable (GBP/USD)"],
                        ["CHF", "Swiss franc", "Swissy"],
                        ["AUD", "Australian dollar", "Aussie"],
                        ["CAD", "Canadian dollar", "Loonie"],
                        ["NZD", "New Zealand dollar", "Kiwi"],
                        ["XAU", "Gold (one troy ounce)", "Gold"],
                    ],
                    caption="ISO 4217 codes. XAU is gold: XAU/USD is the price of one troy ounce in dollars.",
                ),
                callout(
                    "tip",
                    "A quick way to read any pair",
                    "Say it out loud: 'One [base] costs [price] [quote]'. GBP/JPY 190.40 → 'One pound costs 190.40 yen.'",
                ),
                exercise(
                    "AUD/USD moves from 0.6600 to 0.6550. Which currency strengthened?",
                    "One Australian dollar now buys fewer US dollars (0.6550 instead of 0.6600), so the AUD weakened and the USD strengthened.",
                ),
                exercise(
                    "XAU/USD is quoted at 2,375.40. What does that mean?",
                    "One troy ounce of gold costs 2,375.40 US dollars.",
                ),
                mistakes(
                    (
                        "Mixing up which currency is moving.",
                        "Always say the pair as 'one base costs X quote' before deciding who strengthened.",
                    ),
                ),
                takeaways(
                    "The first currency is the base; the second is the quote.",
                    "The price is how much quote currency buys one unit of base.",
                    "A rising pair means the base is strengthening against the quote.",
                ),
            ],
            [
                q(
                    "In GBP/USD, which is the base currency?",
                    ["USD", "GBP", "Both", "Neither"],
                    1,
                    "The first currency listed is always the base.",
                ),
                q(
                    "USD/CHF = 0.8800 means…",
                    [
                        "1 franc costs 0.88 dollars",
                        "1 dollar costs 0.88 francs",
                        "1 dollar costs 88 francs",
                        "The pair is closed",
                    ],
                    1,
                    "One unit of the base (USD) costs 0.8800 units of the quote (CHF).",
                ),
                q(
                    "EUR/USD rises from 1.0800 to 1.0850. What happened?",
                    [
                        "The euro weakened",
                        "The euro strengthened against the dollar",
                        "The dollar strengthened",
                        "Nothing changed",
                    ],
                    1,
                    "A higher price means one euro buys more dollars.",
                ),
                q(
                    "What does XAU stand for?",
                    ["Australian dollar", "Gold (one troy ounce)", "Silver", "Euro"],
                    1,
                    "XAU is the ISO code for gold; XAU/USD is the dollar price of one troy ounce.",
                ),
                q(
                    "USD/JPY falls from 151.00 to 149.50. Which strengthened?",
                    ["USD", "JPY", "Both", "Neither"],
                    1,
                    "One dollar buys fewer yen, so the yen strengthened.",
                ),
            ],
        ),
        lesson(
            "pair-groups",
            "Majors, minors, exotics and gold",
            12,
            [
                "Classify a pair as major, minor (cross) or exotic.",
                "Explain why spreads and volatility differ between groups.",
                "Understand where XAU/USD fits and why it behaves differently.",
            ],
            [
                *p(
                    "Pairs are grouped by how much they trade. The groups matter because they tell you, before you trade, roughly how expensive and how jumpy a pair will be.",
                ),
                diagram(
                    "pair-groups",
                    "The three groups of currency pairs, from most to least traded.",
                    "Three columns: majors such as EUR/USD, USD/JPY, GBP/USD; minors such as EUR/GBP, EUR/JPY, GBP/JPY; exotics such as USD/ZAR, USD/TRY, USD/KES.",
                ),
                h("Majors"),
                *p(
                    "Majors all include the US dollar paired with another large economy's currency: EUR/USD, USD/JPY, GBP/USD, USD/CHF, AUD/USD, USD/CAD and NZD/USD. They have the most volume, the tightest spreads and the most analysis available. EUR/USD is the single most traded pair.",
                ),
                h("Minors (crosses)"),
                *p(
                    "Crosses pair two major currencies without the dollar, such as EUR/GBP, EUR/JPY, GBP/JPY or AUD/NZD. Spreads are a little wider. Some, like GBP/JPY, move a lot each day.",
                ),
                h("Exotics"),
                *p(
                    "Exotics pair a major currency with the currency of a smaller or emerging economy: USD/ZAR (South African rand), USD/TRY (Turkish lira), USD/MXN, USD/KES (Kenyan shilling). Spreads and swap costs can be much higher, liquidity thinner and moves sudden, especially around local political or economic news.",
                ),
                h("Gold: XAU/USD"),
                *p(
                    "Gold is a metal, not a currency, but it trades in the FX world with the code XAU. It reacts strongly to US interest rates, the dollar, inflation fears and geopolitical stress, and it often moves several dollars in minutes. QuantForg's robot trades XAU/USD only; course 11 of this academy is dedicated to it.",
                ),
                table(
                    ["Group", "Example", "Typical spread", "Character"],
                    [
                        ["Major", "EUR/USD", "Lowest", "Deep liquidity, smoother"],
                        ["Minor", "GBP/JPY", "Low to moderate", "Can be very volatile"],
                        [
                            "Exotic",
                            "USD/TRY",
                            "High",
                            "Thin liquidity, gaps, high swaps",
                        ],
                        [
                            "Metal",
                            "XAU/USD",
                            "Moderate",
                            "Fast, news-driven, large daily ranges",
                        ],
                    ],
                    caption="Spreads vary by broker, account type and time of day; check your broker's live quotes.",
                ),
                mistakes(
                    (
                        "Starting with exotics because they 'move more'.",
                        "Bigger moves come with higher costs and risk. Learn on majors first.",
                    ),
                    (
                        "Treating gold like EUR/USD.",
                        "Gold's moves per lot are far larger. Check the contract size and pip value before sizing a gold trade.",
                    ),
                ),
                exercise(
                    "Classify: EUR/JPY, USD/CAD, USD/ZAR, AUD/NZD, XAU/USD.",
                    "EUR/JPY: minor (cross). USD/CAD: major. USD/ZAR: exotic. AUD/NZD: minor. XAU/USD: metal (gold), quoted in dollars.",
                ),
                takeaways(
                    "Majors include USD and have the tightest spreads.",
                    "Minors (crosses) pair two majors without USD.",
                    "Exotics include an emerging-market currency: higher costs and gap risk.",
                    "XAU/USD is gold; it moves fast and needs its own sizing.",
                ),
            ],
            [
                q(
                    "Which is a major pair?",
                    ["EUR/GBP", "USD/JPY", "USD/ZAR", "AUD/NZD"],
                    1,
                    "Majors pair USD with another major currency; USD/JPY is one of them.",
                ),
                q(
                    "EUR/GBP is…",
                    ["A major", "A minor (cross)", "An exotic", "A metal"],
                    1,
                    "It pairs two major currencies without the dollar.",
                ),
                q(
                    "Why are exotic pairs riskier for beginners?",
                    [
                        "They are always closed",
                        "Wider spreads, higher swaps, thinner liquidity and gaps",
                        "They cannot be shorted",
                        "They have no charts",
                    ],
                    1,
                    "Costs and sudden moves are larger in exotic pairs.",
                ),
                q(
                    "What is XAU/USD?",
                    [
                        "A currency pair of two countries",
                        "The dollar price of one troy ounce of gold",
                        "A crypto token",
                        "A stock index",
                    ],
                    1,
                    "XAU is the code for gold.",
                ),
                q(
                    "Which pair is the most traded in the world?",
                    ["GBP/JPY", "EUR/USD", "USD/TRY", "NZD/USD"],
                    1,
                    "EUR/USD is consistently the most traded currency pair.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "quotes",
    "title": "Reading forex quotes",
    "summary": "Bid, ask and the spread you pay on every trade.",
    "lessons": [
        lesson(
            "bid-ask-spread",
            "Bid, ask and spread",
            13,
            [
                "Explain bid and ask prices and which one you trade at.",
                "Calculate the spread in pips and in money.",
                "Know when spreads widen and how that affects you.",
            ],
            [
                *p(
                    "Every quote has two prices. The **bid** is the price at which the broker will buy the base currency from you, so it is the price you **sell** at. The **ask** (or offer) is the price at which the broker will sell to you, so it is the price you **buy** at. The ask is always higher than the bid; the gap is the **spread**.",
                ),
                diagram(
                    "bid-ask",
                    "You sell at the bid and buy at the ask. The gap is the spread, a cost on every trade.",
                    "Quote box showing EUR/USD bid 1.08500 on the left labelled 'you sell here' and ask 1.08512 on the right labelled 'you buy here', with the 1.2-pip spread between them.",
                    bid="1.08500",
                    ask="1.08512",
                ),
                example(
                    "Spread in pips and money",
                    [
                        "EUR/USD bid 1.08500, ask 1.08512.",
                        "You trade 1 standard lot (100,000 units); 1 pip = $10.",
                    ],
                    [
                        "Spread = 1.08512 − 1.08500 = 0.00012.",
                        "0.00012 = 1.2 pips (1 pip = 0.0001).",
                        "Cost = 1.2 × $10 = $12.",
                    ],
                    "You start the trade $12 behind; price must move 1.2 pips in your favour just to break even.",
                ),
                h("Why your new trade shows a small loss"),
                *p(
                    "When you buy, you pay the ask. Your platform values the open position at the bid (the price you could sell at right now). So a brand-new long immediately shows a loss equal to the spread. This is normal; it is the cost of entry.",
                ),
                h("When spreads widen"),
                bullets(
                    "Around major news (central bank decisions, US jobs data, inflation releases).",
                    "During the daily rollover around 22:00 UTC, when liquidity is lowest.",
                    "On Monday open and Friday close, and around holidays.",
                    "In exotic pairs and in fast-moving markets.",
                ),
                callout(
                    "warning",
                    "Wide spreads can hit your stop",
                    "A sell stop is triggered by the bid and a buy stop by the ask. If the spread suddenly widens, a stop placed close to the price can be hit even though the chart line barely moved.",
                ),
                exercise(
                    "GBP/USD bid 1.27045, ask 1.27063. What is the spread in pips, and the cost on 0.5 lot (1 pip = $5 for 0.5 lot)?",
                    "Spread = 0.00018 = 1.8 pips. Cost = 1.8 × $5 = $9.",
                ),
                exercise(
                    "XAU/USD bid 2,350.10, ask 2,350.40. What is the spread in dollars per ounce, and the cost on 1 lot of 100 oz?",
                    "Spread = $0.30 per ounce. On 100 oz the cost is 0.30 × 100 = $30.",
                ),
                mistakes(
                    (
                        "Trading tiny targets with a wide spread.",
                        "If your target is 5 pips and the spread is 2, the spread eats 40% of your profit. Compare spread with your target.",
                    ),
                    (
                        "Placing stops right next to price before news.",
                        "Spreads can widen sharply; give your stop room or stay out.",
                    ),
                ),
                takeaways(
                    "Bid = price you sell at; ask = price you buy at.",
                    "Spread = ask − bid, a cost on every trade.",
                    "Spreads widen around news, rollover, weekends and in exotics.",
                    "A new position starts at a small loss equal to the spread.",
                ),
            ],
            [
                q(
                    "At which price do you buy?",
                    ["Bid", "Ask", "Mid", "Close"],
                    1,
                    "You buy at the ask (offer).",
                ),
                q(
                    "EUR/USD bid 1.07320, ask 1.07335. What is the spread?",
                    ["0.15 pip", "1.5 pips", "15 pips", "150 pips"],
                    1,
                    "1.07335 − 1.07320 = 0.00015 = 1.5 pips.",
                ),
                q(
                    "Why does a new long position immediately show a small loss?",
                    [
                        "The broker made an error",
                        "It is valued at the bid while you paid the ask",
                        "Prices always fall after you buy",
                        "Commission is charged daily",
                    ],
                    1,
                    "Open positions are valued at the price you could close at; the gap is the spread.",
                ),
                q(
                    "When are spreads usually widest?",
                    [
                        "Mid-London session on a quiet day",
                        "Around major news and the daily rollover",
                        "Never",
                        "Only on Wednesdays",
                    ],
                    1,
                    "Liquidity drops at rollover and around news, so spreads widen.",
                ),
                q(
                    "Gold bid 2,401.20, ask 2,401.55. Spread cost on 0.10 lot (10 oz)?",
                    ["$0.35", "$3.50", "$35", "$350"],
                    1,
                    "Spread = $0.35 per ounce × 10 oz = $3.50.",
                ),
            ],
        ),
    ],
}

M5 = {
    "key": "pips",
    "title": "Pips, points and pip value",
    "summary": "How price changes are measured and turned into money.",
    "lessons": [
        lesson(
            "what-is-a-pip",
            "What is a pip?",
            13,
            [
                "Identify the pip position in four- and two-decimal pairs.",
                "Count pips between two prices, including pipettes.",
                "Understand how gold price changes are measured.",
            ],
            [
                *p(
                    "A **pip** (percentage in point) is the standard unit for measuring how much an exchange rate moves. For most pairs a pip is the **fourth decimal place**: 0.0001. For pairs quoted against the Japanese yen it is the **second decimal place**: 0.01.",
                    "Most brokers show one extra digit. That fifth decimal (or third for JPY) is a **pipette**, one tenth of a pip.",
                ),
                diagram(
                    "pip-digits",
                    "In 1.08503 the 0 in the fourth decimal place is the pip digit; the final 3 is a pipette.",
                    "The price 1.08503 with the fourth decimal highlighted as the pip and the fifth decimal highlighted as the pipette; below, USD/JPY 150.123 with the second decimal highlighted as the pip.",
                ),
                table(
                    ["Pair", "Price", "1 pip", "Pipette"],
                    [
                        ["EUR/USD", "1.08503", "0.0001", "0.00001"],
                        ["GBP/USD", "1.27045", "0.0001", "0.00001"],
                        ["USD/JPY", "150.123", "0.01", "0.001"],
                        ["EUR/JPY", "162.457", "0.01", "0.001"],
                    ],
                ),
                example(
                    "Counting pips",
                    ["EUR/USD moves from 1.08503 to 1.08768."],
                    [
                        "Difference = 1.08768 − 1.08503 = 0.00265.",
                        "Divide by one pip: 0.00265 ÷ 0.0001 = 26.5.",
                    ],
                    "The move is 26.5 pips (26 pips and 5 pipettes).",
                ),
                example(
                    "Counting pips on a yen pair",
                    ["USD/JPY moves from 150.120 to 149.385."],
                    [
                        "Difference = 149.385 − 150.120 = −0.735.",
                        "Divide by one pip: −0.735 ÷ 0.01 = −73.5.",
                    ],
                    "The pair fell 73.5 pips.",
                ),
                h("Gold is measured differently"),
                *p(
                    "There is no single agreed 'pip' for gold. Most MT5 brokers quote XAU/USD with two decimals (2,350.25), and traders usually talk in **dollars of price movement**: 'gold moved $12'. Some call $0.10 a pip, others $0.01, and MT5 calls the smallest price step a **point**. To avoid confusion, measure gold moves in dollars per ounce and always check your broker's contract specification (right-click the symbol → Specification in MT5).",
                ),
                callout(
                    "tip",
                    "Points in MT5",
                    "MetaTrader settings such as stop distance and slippage are in **points**, the smallest price step. On a 5-digit EUR/USD, 10 points = 1 pip. On gold with two decimals, 100 points = $1.00.",
                ),
                exercise(
                    "GBP/USD moves from 1.26890 to 1.27215. How many pips?",
                    "1.27215 − 1.26890 = 0.00325 → 32.5 pips up.",
                ),
                exercise(
                    "EUR/JPY moves from 162.840 to 163.105. How many pips?",
                    "163.105 − 162.840 = 0.265 → 0.265 ÷ 0.01 = 26.5 pips up.",
                ),
                exercise(
                    "In MT5 your gold stop is 350 points away. How far is that in dollars per ounce on a two-decimal quote?",
                    "One point = $0.01, so 350 points = $3.50 per ounce.",
                ),
                mistakes(
                    (
                        "Counting the pipette as a pip.",
                        "On 5-digit quotes the last digit is a tenth of a pip.",
                    ),
                    (
                        "Using the EUR/USD pip size on JPY pairs.",
                        "Yen pairs use 0.01 as the pip.",
                    ),
                ),
                takeaways(
                    "A pip is 0.0001 for most pairs and 0.01 for yen pairs.",
                    "The extra digit is a pipette (one tenth of a pip).",
                    "Measure gold in dollars per ounce; MT5 uses points.",
                ),
            ],
            [
                q(
                    "What is one pip on EUR/USD?",
                    ["0.01", "0.001", "0.0001", "1.0"],
                    2,
                    "For most pairs a pip is the fourth decimal place.",
                ),
                q(
                    "What is one pip on USD/JPY?",
                    ["0.0001", "0.01", "1", "0.1"],
                    1,
                    "Yen pairs use the second decimal place.",
                ),
                q(
                    "EUR/USD moves from 1.09120 to 1.09485. How many pips?",
                    ["3.65", "36.5", "365", "0.365"],
                    1,
                    "0.00365 ÷ 0.0001 = 36.5 pips.",
                ),
                q(
                    "In 1.27046, what is the final 6?",
                    ["A pip", "A pipette (1/10 pip)", "A point of 1 pip", "The spread"],
                    1,
                    "The fifth decimal is a pipette.",
                ),
                q(
                    "On a two-decimal gold quote in MT5, how many points is a $2.00 move?",
                    ["2", "20", "200", "2,000"],
                    2,
                    "One point is $0.01, so $2.00 = 200 points.",
                ),
            ],
        ),
        lesson(
            "pip-value",
            "Pip value: turning pips into money",
            15,
            [
                "Calculate pip value for pairs quoted in USD, for yen pairs and for gold.",
                "Use pip value to turn a price move into profit or loss.",
                "Understand why pip value changes with position size and exchange rate.",
            ],
            [
                *p(
                    "Pips tell you how far price moved. **Pip value** tells you how much that move is worth for your position. It depends on three things: the size of your position, the pip size and the exchange rate needed to convert into your account currency.",
                ),
                callout(
                    "key",
                    "The formula",
                    "Pip value (in the quote currency) = pip size × number of units. Then convert to your account currency if the quote currency is different.",
                ),
                example(
                    "Pairs quoted in USD (EUR/USD, GBP/USD, AUD/USD…)",
                    [
                        "Account in USD.",
                        "1 standard lot = 100,000 units.",
                        "Pip size 0.0001.",
                    ],
                    [
                        "Pip value = 0.0001 × 100,000 = 10 USD.",
                        "The quote currency is already USD, so no conversion is needed.",
                    ],
                    "1 pip = $10 per standard lot, $1 per mini lot, $0.10 per micro lot.",
                ),
                example(
                    "A yen pair (USD/JPY at 150.00)",
                    [
                        "Account in USD.",
                        "1 standard lot = 100,000 USD.",
                        "Pip size 0.01.",
                    ],
                    [
                        "Pip value in yen = 0.01 × 100,000 = ¥1,000.",
                        "Convert to USD: ¥1,000 ÷ 150.00 = $6.67.",
                    ],
                    "1 pip ≈ $6.67 per standard lot at 150.00. If USD/JPY rose to 160, it would be $6.25.",
                ),
                example(
                    "Gold (XAU/USD)",
                    [
                        "Contract size 100 troy ounces per lot (check your broker).",
                        "Quote currency USD.",
                    ],
                    [
                        "A $1.00 move × 100 oz = $100 per lot.",
                        "For 0.10 lot (10 oz) a $1.00 move = $10.",
                        "For 0.01 lot (1 oz) a $1.00 move = $1.",
                    ],
                    "Gold: every $1 of price movement is worth $100 per standard lot.",
                ),
                diagram(
                    "pip-value-table",
                    "Value of one pip (or $1 on gold) for different position sizes, USD account.",
                    "Table-like graphic: EUR/USD $10, $1, $0.10 per standard, mini and micro lot; gold $100, $10, $1 per $1 move for 1, 0.1 and 0.01 lots.",
                ),
                h("From pips to profit and loss"),
                steps(
                    "Count the pips (or dollars for gold) between entry and exit.",
                    "Find the pip value for your position size.",
                    "Multiply. Put a minus sign if the move went against you.",
                    "Subtract costs (spread, commission, swap).",
                ),
                example(
                    "A complete calculation",
                    ["Sell 0.30 lot GBP/USD at 1.27200.", "Close at 1.26850."],
                    [
                        "Short result = 1.27200 − 1.26850 = 0.00350 = 35 pips in your favour.",
                        "Pip value for 0.30 lot = $10 × 0.30 = $3.",
                        "Profit = 35 × $3 = $105.",
                    ],
                    "+$105 before costs.",
                ),
                exercise(
                    "You buy 0.20 lot EUR/USD and the price moves 18 pips against you. What is the loss?",
                    "Pip value = $10 × 0.20 = $2. Loss = 18 × $2 = $36.",
                ),
                exercise(
                    "You buy 0.05 lot XAU/USD at 2,340.00 and close at 2,352.40. What is the result?",
                    "Move = +$12.40 per ounce. Position = 0.05 × 100 = 5 oz. Profit = 12.40 × 5 = $62.",
                ),
                exercise(
                    "What is the pip value of 1 standard lot USD/JPY when the rate is 145.00?",
                    "¥1,000 ÷ 145.00 = $6.90 per pip.",
                ),
                mistakes(
                    (
                        "Assuming every pair has a $10 pip.",
                        "Only pairs quoted in your account currency do. Yen pairs, crosses and gold differ.",
                    ),
                    (
                        "Forgetting gold's contract size.",
                        "On 100-oz contracts, a $5 move is $500 per lot. Size gold trades carefully.",
                    ),
                ),
                takeaways(
                    "Pip value = pip size × units, converted to your account currency.",
                    "USD-quoted pairs: $10 per pip per standard lot.",
                    "Yen pairs: about ¥1,000 per pip per lot, converted at the current rate.",
                    "Gold: $100 per $1 move per 100-oz lot.",
                ),
            ],
            [
                q(
                    "Pip value of 1 standard lot EUR/USD in a USD account?",
                    ["$1", "$10", "$100", "$0.10"],
                    1,
                    "0.0001 × 100,000 = $10.",
                ),
                q(
                    "Pip value of 0.05 lot EUR/USD?",
                    ["$0.05", "$0.50", "$5", "$50"],
                    1,
                    "$10 × 0.05 = $0.50 per pip.",
                ),
                q(
                    "USD/JPY at 125.00: pip value for 1 standard lot?",
                    ["$10", "$8", "$12.50", "$1,000"],
                    1,
                    "¥1,000 ÷ 125 = $8.",
                ),
                q(
                    "You buy 0.10 lot of gold and price rises $7.00. Profit?",
                    ["$7", "$70", "$700", "$0.70"],
                    1,
                    "0.10 lot = 10 oz; $7 × 10 = $70.",
                ),
                q(
                    "Sell 0.50 lot GBP/USD, price falls 20 pips. Result?",
                    ["−$100", "+$100", "+$10", "+$1,000"],
                    1,
                    "Pip value = $5; 20 pips in favour of a short = +$100.",
                ),
            ],
        ),
    ],
}
