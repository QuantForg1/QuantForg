# ruff: noqa: E501, RUF001
"""Course 6: Fundamental Analysis & Macroeconomics (Intermediate path)."""

from __future__ import annotations

from app.application.academy.blocks import (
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
    terms,
)

FED = (
    "Federal Reserve: FOMC meeting calendars",
    "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
)
BLS = (
    "US Bureau of Labor Statistics: release calendar",
    "https://www.bls.gov/schedule/news_release/",
)
ECB = (
    "ECB: monetary policy decisions",
    "https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html",
)

M1 = {
    "key": "rates",
    "title": "Interest rates and central banks",
    "summary": "The biggest long-term driver of currencies.",
    "lessons": [
        lesson(
            "central-banks",
            "Central banks and interest rates",
            14,
            [
                "Explain why interest rates move currencies.",
                "Name the major central banks and how often they meet.",
                "Read hawkish and dovish language.",
            ],
            [
                photo(
                    "hero",
                    "Photo of a central bank building facade with columns, or an empty press-conference podium with microphones. Landscape, licensed, no readable logos.",
                ),
                *p(
                    "Money flows towards higher, safer returns. When a central bank raises its policy rate, or convinces markets it will, deposits and bonds in that currency pay more, attracting capital. That demand tends to strengthen the currency.",
                    "The key word is **expectations**. Markets price future rate moves in advance. If everyone already expects a hike, the hike itself may barely move the currency; the surprise is in the guidance about what comes next.",
                ),
                diagram(
                    "rate-flow",
                    "The usual chain from rate decisions to currency moves.",
                    "Central bank raises rates, yields rise, capital flows in, currency tends to strengthen if the move was not already expected.",
                ),
                table(
                    ["Central bank", "Currency", "Meetings", "Inflation goal"],
                    [
                        [
                            "Federal Reserve (FOMC)",
                            "USD",
                            "8 scheduled per year",
                            "2% (PCE inflation)",
                        ],
                        [
                            "European Central Bank",
                            "EUR",
                            "About every six weeks",
                            "2% over the medium term",
                        ],
                        ["Bank of England (MPC)", "GBP", "8 per year", "2% (CPI)"],
                        ["Bank of Japan", "JPY", "8 per year", "2%"],
                    ],
                    "Check each bank's official calendar for exact dates.",
                ),
                terms(
                    (
                        "Hawkish",
                        "Leaning towards higher rates to fight inflation; usually supports the currency.",
                    ),
                    (
                        "Dovish",
                        "Leaning towards lower rates to support growth; usually weakens the currency.",
                    ),
                    (
                        "Forward guidance",
                        "What the central bank says about future policy.",
                    ),
                    (
                        "Rate differential",
                        "The gap between two countries' interest rates.",
                    ),
                ),
                example(
                    "Expectations versus outcome",
                    [
                        "Markets price a 90% chance the Fed holds rates.",
                        "The Fed holds, but says more hikes are likely this year.",
                    ],
                    [
                        "The decision matched expectations: little surprise.",
                        "The guidance was hawkish: a surprise.",
                        "USD may strengthen on the statement, not the decision.",
                    ],
                    "Trade the surprise in guidance, not the headline decision.",
                ),
                exercise(
                    "The ECB cuts rates by 0.25% as fully expected and signals no more cuts soon. What might EUR do, and why?",
                    "EUR could rise: the cut was priced in, and 'no more cuts' is less dovish than markets may have feared.",
                ),
                mistakes(
                    (
                        "Assuming a rate hike always strengthens a currency.",
                        "Compare the decision and guidance with expectations.",
                    ),
                ),
                takeaways(
                    "Rates and rate expectations drive capital flows.",
                    "Hawkish tends to support a currency; dovish tends to weaken it.",
                    "Markets move on surprises versus expectations.",
                ),
                sources(FED, ECB),
            ],
            [
                q(
                    "Higher expected rates usually make a currency…",
                    ["Weaker", "Stronger", "Unchanged", "Illegal"],
                    1,
                    "Capital seeks higher returns.",
                ),
                q(
                    "'Hawkish' means…",
                    [
                        "Leaning to lower rates",
                        "Leaning to higher rates",
                        "Neutral",
                        "Closed",
                    ],
                    1,
                    "Fighting inflation with higher rates.",
                ),
                q(
                    "How many scheduled FOMC meetings per year?",
                    ["4", "8", "12", "6"],
                    1,
                    "Eight.",
                ),
                q(
                    "Markets mainly react to…",
                    [
                        "The decision alone",
                        "Surprise versus expectations",
                        "Weather",
                        "Weekdays",
                    ],
                    1,
                    "Priced-in news has little effect.",
                ),
            ],
        ),
    ],
}

M2 = {
    "key": "data",
    "title": "Economic data",
    "summary": "Inflation, jobs and growth: what each release means.",
    "lessons": [
        lesson(
            "inflation-jobs-growth",
            "Inflation, jobs and growth data",
            14,
            [
                "Explain CPI, NFP, GDP and PMI.",
                "Link each release to rate expectations.",
            ],
            [
                table(
                    ["Release", "Measures", "Why it moves markets"],
                    [
                        [
                            "CPI (consumer price index)",
                            "Change in consumer prices",
                            "Higher-than-expected inflation raises rate-hike odds",
                        ],
                        [
                            "NFP (US non-farm payrolls)",
                            "Jobs added in the US; usually first Friday, 8:30 a.m. New York time",
                            "Strong jobs support hikes; weak jobs support cuts",
                        ],
                        [
                            "Unemployment rate",
                            "Share of the labour force without a job",
                            "Released with NFP",
                        ],
                        [
                            "GDP",
                            "Total output growth",
                            "Confirms the economy's direction; often less surprising",
                        ],
                        [
                            "PMI (purchasing managers' index)",
                            "Business survey; above 50 = expansion",
                            "Early signal of growth",
                        ],
                        [
                            "Retail sales",
                            "Consumer spending",
                            "Consumption drives much of growth",
                        ],
                    ],
                ),
                *p(
                    "Most of these feed into one question: **will the central bank raise, hold or cut?** Hot inflation and strong jobs push towards higher rates; cooling data towards cuts.",
                ),
                example(
                    "Reading a CPI release",
                    ["US CPI forecast +0.2% month on month. Actual +0.4%."],
                    [
                        "Inflation came in hotter than expected.",
                        "Rate-cut expectations fall (or hike expectations rise).",
                        "USD tends to strengthen; gold often weakens as yields rise.",
                    ],
                    "A hot surprise: typically USD up, gold down. The first move can reverse, so wait for structure.",
                ),
                callout(
                    "tip",
                    "Core versus headline",
                    "Core inflation removes food and energy. Central banks watch core closely because it shows underlying trends.",
                ),
                exercise(
                    "NFP forecast 180k, actual 95k, unemployment rises. Likely USD reaction?",
                    "Weaker USD: soft jobs increase the chance of rate cuts.",
                ),
                mistakes(
                    (
                        "Trading the first second of a release.",
                        "Spreads widen and price whipsaws; wait or trade small.",
                    ),
                ),
                takeaways(
                    "CPI and NFP are the biggest scheduled US releases for FX and gold.",
                    "Data matters through its effect on rate expectations.",
                    "Watch core inflation.",
                ),
                sources(BLS),
            ],
            [
                q(
                    "CPI measures…",
                    ["Jobs", "Consumer prices", "Output", "Business surveys"],
                    1,
                    "Consumer price inflation.",
                ),
                q(
                    "A PMI above 50 indicates…",
                    ["Contraction", "Expansion", "Recession", "Nothing"],
                    1,
                    "50 is the dividing line.",
                ),
                q(
                    "Hotter-than-expected US CPI usually…",
                    [
                        "Weakens USD",
                        "Strengthens USD",
                        "Has no effect",
                        "Closes markets",
                    ],
                    1,
                    "Rate expectations rise.",
                ),
                q(
                    "NFP is usually released…",
                    [
                        "Every Monday",
                        "First Friday of the month",
                        "Quarterly",
                        "Yearly",
                    ],
                    1,
                    "Monthly, usually first Friday.",
                ),
            ],
        ),
        lesson(
            "calendar-news",
            "The economic calendar and trading the news",
            12,
            [
                "Read forecast, previous and actual columns.",
                "Choose a safe approach to high-impact news.",
            ],
            [
                *p(
                    "The economic calendar lists each release with the time, the expected impact, the **forecast** (consensus), the **previous** reading, and the **actual** once published. The market reaction depends on the **surprise**: actual minus forecast.",
                ),
                diagram(
                    "news-surprise",
                    "The reaction depends on the surprise versus forecast.",
                    "Forecast 180 thousand jobs; a beat at 250 thousand and a miss at 110 thousand.",
                ),
                table(
                    ["Approach", "How", "Risk"],
                    [
                        [
                            "Stay out",
                            "No new trades 15–30 minutes before and after; reduce size on open trades",
                            "Lowest",
                        ],
                        [
                            "Trade the reaction",
                            "Wait for the first 15–60 minutes, then trade the structure that forms",
                            "Moderate",
                        ],
                        [
                            "Trade the release second",
                            "Orders placed right at the release",
                            "Highest: wide spreads and slippage",
                        ],
                    ],
                ),
                example(
                    "Revisions matter",
                    [
                        "NFP actual 200k (forecast 180k), but the previous month is revised down by 70k."
                    ],
                    [
                        "Headline beat by 20k.",
                        "Net change versus what was known: 20 − 70 = −50k.",
                    ],
                    "The report is weaker than the headline; the initial USD jump may reverse.",
                ),
                exercise(
                    "Your setup triggers 5 minutes before US CPI. What do you do?",
                    "Following a 'stay out' rule: skip or wait until after the release and the first reaction settles.",
                ),
                mistakes(
                    (
                        "Holding full size through high-impact news by accident.",
                        "Check the calendar every morning.",
                    ),
                ),
                takeaways(
                    "Surprise = actual − forecast; revisions matter too.",
                    "Most traders do better avoiding the release minute.",
                ),
            ],
            [
                q(
                    "The market reacts mostly to…",
                    [
                        "Previous value",
                        "Actual minus forecast",
                        "Release time",
                        "Colour of the icon",
                    ],
                    1,
                    "The surprise.",
                ),
                q(
                    "The safest news approach:",
                    [
                        "Trade the release second",
                        "Stay out around the release",
                        "Double size",
                        "Remove stops",
                    ],
                    1,
                    "Lowest risk.",
                ),
                q(
                    "A big negative revision to last month…",
                    [
                        "Never matters",
                        "Can weaken a headline beat",
                        "Raises spreads",
                        "Is illegal",
                    ],
                    1,
                    "Net information matters.",
                ),
                q(
                    "During releases, spreads usually…",
                    ["Narrow", "Widen", "Stay fixed", "Disappear"],
                    1,
                    "Liquidity thins.",
                ),
            ],
        ),
    ],
}

M3 = {
    "key": "intermarket",
    "title": "Bond yields, the dollar and risk sentiment",
    "summary": "How bonds, the dollar, risk appetite and gold connect.",
    "lessons": [
        lesson(
            "yields-dollar-gold",
            "Yields, the dollar, risk sentiment and gold",
            14,
            [
                "Link bond yields to currencies.",
                "Explain risk-on and risk-off flows.",
                "Understand why gold reacts to yields and the dollar.",
            ],
            [
                *p(
                    "Government bond **yields** reflect expected interest rates. Rising US 2-year yields usually mean markets expect a tighter Fed, which tends to support USD. The **gap** between two countries' yields often tracks their currency pair.",
                    "**Risk sentiment**: in calm, optimistic markets (risk-on), money flows to higher-yielding and growth-linked currencies (AUD, NZD). In fear (risk-off), it flows to safe havens such as USD, JPY, CHF and often gold.",
                    "**Gold** pays no interest. When real (inflation-adjusted) yields rise, holding gold costs more in missed interest, which often weighs on its price. A weaker dollar also often lifts gold, because gold is priced in dollars. These are tendencies, not fixed rules; geopolitical fear and central bank buying can dominate.",
                ),
                table(
                    ["Scenario", "Typical tendency"],
                    [
                        ["US yields rise on hawkish Fed", "USD up, gold down"],
                        [
                            "Global panic (risk-off)",
                            "JPY, CHF, often USD and gold up; AUD, NZD down",
                        ],
                        [
                            "Strong global growth (risk-on)",
                            "AUD, NZD up; safe havens weaker",
                        ],
                        ["Dollar falls broadly", "EUR/USD, GBP/USD and gold often up"],
                    ],
                ),
                example(
                    "Rate differential",
                    [
                        "US 2-year yield rises from 4.0% to 4.4%. German 2-year stays at 2.5%."
                    ],
                    [
                        "Differential widens from 1.5 to 1.9 percentage points in favour of USD."
                    ],
                    "A wider USD advantage tends to pressure EUR/USD lower.",
                ),
                exercise(
                    "A sudden geopolitical shock hits markets. Which way might USD/JPY and gold move?",
                    "Risk-off: JPY often strengthens (USD/JPY down) and gold often rises.",
                ),
                mistakes(
                    (
                        "Treating correlations as laws.",
                        "They shift; confirm with price.",
                    ),
                ),
                takeaways(
                    "Yields reflect rate expectations; yield gaps drive pairs.",
                    "Risk-off favours safe havens; risk-on favours growth currencies.",
                    "Gold often moves against real yields and the dollar.",
                ),
            ],
            [
                q(
                    "Rising US yields on a hawkish Fed usually…",
                    ["Weaken USD", "Support USD", "Lift gold always", "Do nothing"],
                    1,
                    "Higher expected returns.",
                ),
                q(
                    "Classic safe-haven currencies include…",
                    ["AUD and NZD", "JPY and CHF", "TRY and ZAR", "MXN"],
                    1,
                    "They gain in risk-off.",
                ),
                q(
                    "Gold often falls when…",
                    [
                        "Real yields rise",
                        "The dollar falls",
                        "Panic hits",
                        "Rates are cut",
                    ],
                    0,
                    "Opportunity cost rises.",
                ),
                q(
                    "A wider US-German yield gap tends to push EUR/USD…",
                    ["Up", "Down", "Nowhere", "To parity always"],
                    1,
                    "USD gains the advantage.",
                ),
            ],
        ),
    ],
}

M4 = {
    "key": "fundamental-plan",
    "title": "Using fundamentals in your trading",
    "summary": "Combine a fundamental bias with technical timing.",
    "lessons": [
        lesson(
            "fundamental-bias",
            "Building a weekly fundamental bias",
            12,
            [
                "Build a simple weekly bias for each currency.",
                "Combine bias with technical entries.",
            ],
            [
                steps(
                    "List this week's high-impact events for the currencies you trade.",
                    "Note each central bank's stance: hawkish, neutral or dovish.",
                    "Check the latest inflation and jobs surprises.",
                    "Rate each currency strong, neutral or weak.",
                    "Trade strong against weak, timed with your technical setups.",
                    title="Weekly bias routine",
                ),
                table(
                    ["Currency", "Central bank", "Recent data", "Bias"],
                    [
                        ["USD", "Hawkish hold", "CPI above forecast", "Strong"],
                        ["EUR", "Dovish, cutting", "PMI below 50", "Weak"],
                        ["JPY", "Neutral", "Mixed", "Neutral"],
                    ],
                    "Example only.",
                ),
                example(
                    "Bias plus timing",
                    [
                        "Bias: USD strong, EUR weak.",
                        "EUR/USD daily downtrend; 4-hour rally into resistance with a bearish engulfing.",
                    ],
                    [
                        "Fundamental bias (sell EUR/USD) agrees with technical setup.",
                        "Plan the sell with a stop above resistance and normal risk.",
                    ],
                    "Fundamentals choose the direction; technicals choose the moment.",
                ),
                exercise(
                    "Your bias is gold bearish (hawkish Fed), but gold is in a strong daily uptrend. What do you do?",
                    "Conflict: avoid selling into a strong uptrend. Wait for structure to turn, or stand aside on gold.",
                ),
                mistakes(
                    (
                        "Fighting a strong trend because of a news opinion.",
                        "Let price confirm your bias.",
                    ),
                ),
                takeaways(
                    "A weekly bias keeps you on the right side of big flows.",
                    "Pair strong with weak; time entries technically.",
                    "When bias and price disagree, wait.",
                ),
            ],
            [
                q(
                    "A good fundamental pair idea is…",
                    ["Strong vs strong", "Strong vs weak", "Weak vs weak", "Random"],
                    1,
                    "Maximise the divergence.",
                ),
                q(
                    "Fundamentals mainly decide…",
                    ["Exact entry", "Direction bias", "Lot size", "Spread"],
                    1,
                    "Technicals time entries.",
                ),
                q(
                    "If bias and trend disagree…",
                    [
                        "Trade bigger",
                        "Wait for alignment",
                        "Remove stops",
                        "Trade both ways",
                    ],
                    1,
                    "Patience.",
                ),
                q(
                    "Weekly bias routine starts with…",
                    [
                        "Indicators",
                        "This week's high-impact events",
                        "Leverage",
                        "Broker choice",
                    ],
                    1,
                    "Know the calendar.",
                ),
            ],
        ),
    ],
}

EXAM = {
    "key": "final-exam",
    "title": "Final exam: Fundamental Analysis",
    "duration_min": 25,
    "objectives": ["Pass with 80% or more to earn your certificate."],
    "blocks": [
        *p(
            "Covers central banks, rates, inflation, jobs, growth, the calendar, yields, risk sentiment and building a bias. You need **80%** to pass."
        ),
        callout(
            "tip",
            "Key idea",
            "Markets move on surprises versus expectations, mostly through their effect on interest-rate expectations.",
        ),
    ],
    "quiz": [
        q(
            "Higher rate expectations usually…",
            [
                "Weaken the currency",
                "Support the currency",
                "Do nothing",
                "Close the market",
            ],
            1,
            "Capital inflows.",
        ),
        q(
            "Dovish means…",
            ["Leaning to cuts", "Leaning to hikes", "Neutral", "Closed"],
            0,
            "Supporting growth.",
        ),
        q("Fed inflation target:", ["1%", "2%", "3%", "5%"], 1, "2% PCE."),
        q(
            "A fully expected hike usually causes…",
            [
                "A big surprise move",
                "Little reaction; guidance matters more",
                "A crash",
                "A holiday",
            ],
            1,
            "Priced in.",
        ),
        q(
            "CPI hotter than forecast → USD usually…",
            ["Down", "Up", "Flat", "Closed"],
            1,
            "Higher rate odds.",
        ),
        q("NFP measures…", ["Prices", "US jobs added", "GDP", "PMI"], 1, "Payrolls."),
        q(
            "PMI 47 means…",
            ["Expansion", "Contraction", "Neutral", "Error"],
            1,
            "Below 50.",
        ),
        q(
            "Core inflation excludes…",
            ["Rent", "Food and energy", "Services", "Wages"],
            1,
            "Volatile items.",
        ),
        q(
            "Surprise =",
            [
                "Actual − forecast",
                "Previous − forecast",
                "Actual + forecast",
                "Time of release",
            ],
            0,
            "Definition.",
        ),
        q(
            "Safest news approach:",
            [
                "Trade the release second",
                "Stay out around it",
                "Double size",
                "Remove stops",
            ],
            1,
            "Lowest risk.",
        ),
        q(
            "Risk-off usually favours…",
            ["AUD", "JPY and CHF", "Exotics", "NZD"],
            1,
            "Safe havens.",
        ),
        q(
            "Gold often weakens when…",
            ["Real yields rise", "Dollar falls", "Fear rises", "Rates fall"],
            0,
            "Opportunity cost.",
        ),
        q(
            "US 2y yield up, German 2y flat → EUR/USD tends…",
            ["Up", "Down", "Flat", "Random"],
            1,
            "Wider USD advantage.",
        ),
        q(
            "Best pairing from bias:",
            ["Strong vs weak", "Weak vs weak", "Strong vs strong", "Any"],
            0,
            "Biggest divergence.",
        ),
        q(
            "Fundamentals decide ___; technicals decide ___.",
            ["Timing; direction", "Direction; timing", "Spread; swap", "Lot; leverage"],
            1,
            "Bias then timing.",
        ),
        q(
            "NFP headline beats by 20k, prior revised down 70k. Net picture:",
            ["Stronger", "Weaker", "Neutral", "Unknown always"],
            1,
            "20 − 70 = −50k.",
        ),
    ],
}

COURSE = {
    "slug": "fundamental-analysis",
    "version": 1,
    "title": "Fundamental Analysis & Macroeconomics",
    "subtitle": "Understand what really moves currencies and gold",
    "summary": (
        "Learn how central banks and interest rates drive currencies, what "
        "inflation, jobs and growth data mean, how to use the economic calendar "
        "safely, how bond yields, risk sentiment and the dollar connect with "
        "gold, and how to turn all of it into a weekly bias you trade with "
        "technical timing."
    ),
    "level": "intermediate",
    "path": "intermediate",
    "position": 60,
    "hours": 2.5,
    "theme": "sky",
    "audience": "Traders who want to understand why markets move, not just where.",
    "prerequisites": ["Forex Fundamentals"],
    "outcomes": [
        "Explain how rates and expectations move currencies",
        "Read central bank tone: hawkish and dovish",
        "Interpret CPI, NFP, GDP and PMI releases",
        "Trade around the economic calendar safely",
        "Connect yields, risk sentiment, the dollar and gold",
        "Build a weekly fundamental bias",
    ],
    "modules": [M1, M2, M3, M4],
    "exam": EXAM,
}
