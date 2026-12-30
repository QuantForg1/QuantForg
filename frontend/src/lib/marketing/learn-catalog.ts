/**
 * Public education pages. Copy is limited to behavior already implemented:
 * the marketing site, the billing catalog, and the decision-evidence report.
 * No sample performance, no trial, no invented confidence.
 */

export type LearnFaq = { question: string; answer: string };

export type LearnSection = { heading: string; paragraphs: string[] };

export type LearnPage = {
  slug: string;
  title: string;
  description: string;
  sections: LearnSection[];
  faqs: LearnFaq[];
};

export const LEARN_UPDATED = "28 December 2026";

export const LEARN_PAGES: readonly LearnPage[] = [
  {
    slug: "analysis-versus-order",
    title: "Analysis is not an order",
    description:
      "How QuantForg separates a market reading, a strategy intention, a risk check, and an order sent to your MT5 broker.",
    sections: [
      {
        heading: "Four different events",
        paragraphs: [
          "QuantForg can analyze XAUUSD, record a strategy intention, check risk, and send an order to the MetaTrader 5 account you connected. Those are separate events. A chart reading, an assistant answer, or a BUY or SELL intention is not an executed trade.",
          "Execution still depends on the engine, your risk settings, the platform ceilings, a working broker connection, and you having started the robot. If a risk check fails, the order is not submitted.",
        ],
      },
      {
        heading: "What the desk does, in order",
        paragraphs: [
          "The public product describes eight stages: market scanning, analysis, strategy evaluation, risk validation, order execution, trade management, closure, and a performance review taken from your broker’s history.",
          "Scanning and analysis happen before any order. Risk validation sits in front of execution. A quiet market is allowed to produce no trade.",
        ],
      },
      {
        heading: "What this page does not claim",
        paragraphs: [
          "An analysis is not a prediction of profit. A connected account is not a promise that an order will be accepted by the broker. QuantForg does not hold your funds. Your broker holds the account.",
        ],
      },
    ],
    faqs: [
      {
        question: "If the assistant describes a bullish scenario, is that a buy order?",
        answer:
          "No. The assistant explains and analyzes. Only the robot can trade, and only after you start it, the broker connection is usable, and the risk checks pass.",
      },
      {
        question: "What happens when a risk check fails?",
        answer:
          "A failed check means no order is submitted for that decision. It does not close positions that are already open at your broker.",
      },
    ],
  },
  {
    slug: "stops-and-daily-loss",
    title: "Stops and the daily-loss halt",
    description:
      "Why QuantForg requires a protective stop and a daily-loss halt, and what those checks do not guarantee.",
    sections: [
      {
        heading: "What the checks are for",
        paragraphs: [
          "A new QuantForg order needs a protective stop. The platform also halts new entries when the effective daily-loss threshold is reached. Your own limits can be stricter than the platform ceilings. They cannot loosen those ceilings, and a subscription does not bypass the check.",
          "Spread is checked before an order is submitted. A wide spread blocks the send. Volume is capped by the platform maximum. The autonomous desk’s public trading universe is XAUUSD.",
        ],
      },
      {
        heading: "What a stop does not promise",
        paragraphs: [
          "A stop is an instruction to exit. It is not a guarantee of the price you will be filled at. If the market gaps, a realized loss can exceed the planned amount. Grid, martingale, and averaging-down stay disabled. Those absences are limits, not a claim that losses cannot occur.",
          "This page does not publish private multipliers, lot ceilings, or account settings.",
        ],
      },
    ],
    faqs: [
      {
        question: "Can a plan raise my risk ceiling?",
        answer:
          "No. Starter, Professional, and Premium are software access. A plan cannot make a failed risk check pass.",
      },
      {
        question: "If the daily-loss halt triggers, are open positions closed?",
        answer:
          "The halt stops new entries. Positions already open remain at your broker with the stop and take-profit that were placed. QuantForg does not describe the halt as a guarantee against further loss on those positions.",
      },
    ],
  },
  {
    slug: "decision-record",
    title: "The decision record",
    description:
      "What a QuantForg decision report can show when the engine stored it, and how missing fields stay missing.",
    sections: [
      {
        heading: "A report copies stored evidence",
        paragraphs: [
          "The decision report reads an existing signal record. It does not invent a reason, a confidence score, or a price. If the engine did not store a field, the report says that the field is not available.",
          "When the record has them, the report can include the decision (BUY, SELL, WAIT, HOLD, REJECT, or a recorded block), the instrument, the timestamp, the strategy, a recorded reason, session, price, trend, structure, ATR, spread, market regime, timeframe, and the market-data state.",
        ],
      },
      {
        heading: "Risk and execution stay separate lines",
        paragraphs: [
          "Risk results on the report are copied from the signal record. The report does not recalculate risk and does not replace the risk check that runs before an order.",
          "A BUY or SELL value is a research or strategy decision. It is not proof that an order was sent or filled. An execution outcome appears only when the record contains one, such as an order lifecycle or a ticket.",
        ],
      },
    ],
    faqs: [
      {
        question: "Why is a field blank or marked not available?",
        answer:
          "Because the source record did not contain it. The report is not allowed to fill the gap with an estimate.",
      },
      {
        question: "Is the decision record my broker statement?",
        answer:
          "No. It explains a decision the software recorded. Fills, commission, swap, and net profit come from your broker’s trade history.",
      },
    ],
  },
  {
    slug: "simulation",
    title: "Simulation and broker results",
    description:
      "Why a simulated QuantForg outcome is not your live account profit and loss.",
    sections: [
      {
        heading: "Two records that must not be added together",
        paragraphs: [
          "A simulation asks what a decision would have implied under stated assumptions. Your live result is the history on the MT5 account you connected: entry, exit, commission, swap, and net profit as the broker recorded them.",
          "QuantForg does not publish sample or simulated statistics as customer performance. A simulated row, when the product shows one, has to stay labeled as simulated. It is not added to broker profit and loss.",
        ],
      },
      {
        heading: "Assumptions are part of the result",
        paragraphs: [
          "A simulation depends on the prices, spread, and fill assumptions it was given. Those assumptions can differ from the spread, slippage, and rejects on a live account. The difference is the point of the comparison. It is not a forecast.",
          "Nothing on this page is a track record. QuantForg does not promise that a simulated path will repeat.",
        ],
      },
    ],
    faqs: [
      {
        question: "Where do live results come from?",
        answer:
          "From your broker’s own trade history after a real order. QuantForg does not custody the account and does not replace the broker statement.",
      },
      {
        question: "Can I treat a simulation as proof the robot is profitable?",
        answer:
          "No. A simulation is a hypothetical record. It is not live account performance, and this site does not publish example profits.",
      },
    ],
  },
  {
    slug: "decision-lifecycle",
    title: "What a decision word means",
    description:
      "How QuantForg uses BUY, SELL, WAIT, ORDER_SENT, FILLED, and NOT_REACHED, and why a missing history field stays missing.",
    sections: [
      {
        heading: "A decision word is not a fill",
        paragraphs: [
          "BUY and SELL on a decision report are recorded research or strategy intentions. WAIT, HOLD, and NO_TRADE are recorded decisions to stand aside. EXECUTION_BLOCKED is a recorded block. None of those words means the broker filled an order.",
          "ORDER_SENT means the record says an order was sent. It is not a fill. FILLED is the only lifecycle word this report treats as an executed order, and only when the stored lifecycle says so. A ticket number is shown only when the record contains one.",
        ],
      },
      {
        heading: "NOT_REACHED is not a pass",
        paragraphs: [
          "If the risk or safety gate on the record is NOT_REACHED, the check was not performed for that decision. The report does not rewrite that into a pass, and it does not calculate a replacement risk value.",
          "When the record has no risk limit attached, the report says the limit is not available. A limit from today’s settings is not shown as the limit that applied to an older decision.",
        ],
      },
      {
        heading: "Older rows are thinner on purpose",
        paragraphs: [
          "Signal history stores fewer fields than the current live signal. If an older row has no ATR, spread, risk gate, or ticket, those lines stay unavailable. QuantForg does not fill them from the current gold price or from a later cycle.",
        ],
      },
    ],
    faqs: [
      {
        question: "Does ORDER_SENT mean the trade made money?",
        answer:
          "No. ORDER_SENT is not FILLED, and neither word is a profit figure. Broker profit and loss come from the broker’s own history.",
      },
      {
        question: "Why can today’s signal show a spread when yesterday’s row does not?",
        answer:
          "Because the historical record did not keep that field. The report does not copy the current quote backward.",
      },
    ],
  },
  {
    slug: "mt5-and-broker-history",
    title: "MT5 connection and broker history",
    description:
      "How a QuantForg account relates to the MT5 broker account you choose to connect, and where live results come from.",
    sections: [
      {
        heading: "The broker still holds the account",
        paragraphs: [
          "QuantForg is software for XAUUSD on MetaTrader 5. Customer funds stay at the broker. This guide does not collect a broker password, and connecting a broker is a separate action you take in the broker screen.",
          "Closing this website does not close a position at the broker. An open position remains on the MT5 account, with whatever stop or take-profit was already placed there.",
        ],
      },
      {
        heading: "Live results are the broker’s history",
        paragraphs: [
          "A number that counts as account profit or loss comes from the broker’s own trade history: entry, exit, commission, swap, and net result as that account recorded them.",
          "A decision report, a chart, and a simulation are not that history. They are not added to it.",
        ],
      },
    ],
    faqs: [
      {
        question: "Does reading this page connect my broker?",
        answer:
          "No. Nothing on this page starts a connection or sends an order. Broker connection stays on the broker screen, and only when you choose it.",
      },
      {
        question: "If QuantForg is closed, what happens to an open trade?",
        answer:
          "The trade remains at the broker. This page does not claim that a stop will fill at a particular price.",
      },
    ],
  },
  {
    slug: "spread-slippage-and-rejects",
    title: "Spread, slippage, and rejects",
    description:
      "What those words mean on QuantForg, and why this page does not rank a broker.",
    sections: [
      {
        heading: "A wide spread can block a new order",
        paragraphs: [
          "Before a new order is sent, QuantForg checks the spread. If the spread is too wide for the existing rule, the order is not submitted. That check is a gate. It is not a measurement of a broker’s average spread, and this page does not publish one.",
        ],
      },
      {
        heading: "Slippage and a reject are broker outcomes",
        paragraphs: [
          "Slippage means the filled price can differ from the price you saw when the order was sent. A gap can make a loss larger than the planned stop. A reject means the broker did not accept the order. Neither word is a profit figure.",
          "QuantForg does not rank brokers here, and it does not show a sample slippage statistic. If a live measurement is not stored, the product should say it is unavailable rather than substitute zero.",
        ],
      },
    ],
    faqs: [
      {
        question: "Does a passed spread check guarantee the fill price?",
        answer:
          "No. The spread check decides whether an order may be sent. The broker’s fill can still differ from the requested price.",
      },
      {
        question: "Where would a real reject count come from?",
        answer:
          "From the broker or gateway record of that order. This page does not invent a reject rate.",
      },
    ],
  },
  {
    slug: "what-is-xauusd",
    title: "What is XAUUSD? Gold trading explained",
    description:
      "XAUUSD is the price of one troy ounce of gold in US dollars. What moves it, how big one lot is, when it is most active, and how to start on a demo account.",
    sections: [
      {
        heading: "The symbol",
        paragraphs: [
          "XAU is the ISO code for gold and USD is the US dollar, so XAUUSD is the price of one troy ounce of gold quoted in dollars. When XAUUSD rises, gold is getting more expensive against the dollar; when it falls, gold is getting cheaper.",
          "On MetaTrader 5 most brokers list it as XAUUSD, sometimes with a suffix such as XAUUSDm or GOLD. It trades almost 24 hours a day from Monday to Friday, with a short daily break that depends on your broker.",
        ],
      },
      {
        heading: "How big is one lot?",
        paragraphs: [
          "At most brokers one standard lot of XAUUSD is 100 troy ounces. A one-dollar move in the gold price is then worth about 100 dollars per lot, 10 dollars per 0.10 lot and 1 dollar per 0.01 lot. Check the contract size in your broker’s symbol specification, because some brokers use a different size.",
          "Because a normal day can move gold by tens of dollars, position size matters more on gold than on most currency pairs. The free lot size calculator works this out from your account size, your risk and your stop.",
        ],
      },
      {
        heading: "What moves the gold price",
        paragraphs: [
          "Gold usually reacts to the US dollar, to US interest rates and inflation expectations, to Federal Reserve decisions, and to fear in the wider market. Big US data releases such as jobs and inflation reports can move it sharply within minutes.",
          "The most active hours are usually the London session and the overlap with New York. The quietest hours are late in the US afternoon and early in the Asian morning, when spreads can widen.",
        ],
      },
      {
        heading: "How to start safely",
        paragraphs: [
          "Open a demo account with your broker first and trade the smallest size. Learn how a stop loss and a daily loss limit protect the account before you use real money. The QuantForg Academy has free gold courses with certificates, and the robot can be watched on a demo account for 3 days at no cost.",
        ],
      },
    ],
    faqs: [
      {
        question: "Is XAUUSD the same as gold?",
        answer:
          "It is the gold price quoted in US dollars per troy ounce. Trading XAUUSD with a broker is usually a contract on that price, not ownership of physical gold.",
      },
      {
        question: "How much is 0.01 lot of gold worth per dollar move?",
        answer:
          "With the common contract size of 100 ounces per lot, 0.01 lot is 1 ounce, so each one-dollar move in price is about one dollar of profit or loss.",
      },
      {
        question: "Can I see the XAUUSD chart for free?",
        answer:
          "Yes. QuantForg has a free live XAUUSD chart on the Live page; no account is needed to view it.",
      },
    ],
  },
  {
    slug: "how-to-trade-gold",
    title: "How to trade gold: a beginner’s plan",
    description:
      "A step-by-step plan for trading gold (XAUUSD) on MT5: demo first, small size, fixed risk per trade, a daily loss limit and a journal.",
    sections: [
      {
        heading: "1. Start on a demo account",
        paragraphs: [
          "A demo account uses the same prices and platform as a real one, without real money. Use it until you can follow your own rules for several weeks in a row.",
        ],
      },
      {
        heading: "2. Fix your risk before you look for trades",
        paragraphs: [
          "Decide how much of the account you are willing to lose on one trade, for example one percent, and the most you will lose in a day. Set the stop loss first and size the trade from it, never the other way round.",
        ],
      },
      {
        heading: "3. Trade the active hours and avoid surprises",
        paragraphs: [
          "Gold moves most in the London and New York sessions. Check the economic calendar for US data such as jobs and inflation releases; spreads and price can jump around them.",
        ],
      },
      {
        heading: "4. Keep a journal",
        paragraphs: [
          "Write down why you entered, where your stop was and what happened. A journal shows whether you follow your plan, and which mistakes repeat. QuantForg has a free journal that can import your MT5 trades.",
        ],
      },
      {
        heading: "5. Automate only what you understand",
        paragraphs: [
          "A robot follows rules without emotion, but it can still lose money. Watch any robot on a demo account first, read its risk settings, and never use money you cannot afford to lose.",
        ],
      },
    ],
    faqs: [
      {
        question: "How much money do I need to trade gold?",
        answer:
          "Less than many people think if you use 0.01 lot, but a small account leaves little room for losses. Start on demo and use real money only once your rules are working.",
      },
      {
        question: "Is gold good for beginners?",
        answer:
          "Gold is liquid and well covered by news, but it moves fast. Beginners should use small size, a stop loss on every trade and a daily loss limit.",
      },
    ],
  },
  {
    slug: "gold-position-size",
    title: "Gold position size: how many lots to trade",
    description:
      "The formula for XAUUSD lot size from your account balance, risk per trade and stop distance, with a worked example.",
    sections: [
      {
        heading: "The formula",
        paragraphs: [
          "Lots = money at risk ÷ (stop distance in dollars × contract size). With the common contract size of 100 ounces per lot, a stop that is 5 dollars away costs 500 dollars per full lot if it is hit.",
        ],
      },
      {
        heading: "A worked example",
        paragraphs: [
          "Account: 1,000 dollars. Risk: one percent, so 10 dollars. Stop: 5 dollars below entry. Lots = 10 ÷ (5 × 100) = 0.02 lots. If the stop is hit you lose about 10 dollars plus spread and commission.",
          "If the calculation gives less than your broker’s minimum size, the trade is too large for that stop and that account. Use a closer stop only if the setup really allows it; otherwise skip the trade.",
        ],
      },
      {
        heading: "Do it in one click",
        paragraphs: [
          "The free QuantForg lot size calculator does this for XAUUSD and other symbols, and the risk of ruin tool shows how quickly a losing streak can shrink an account at different risk levels.",
        ],
      },
    ],
    faqs: [
      {
        question: "Why is my lot size so small on gold?",
        answer:
          "Gold moves many dollars a day, so a normal stop is wide. A wide stop with a fixed money risk gives a small lot size. That is the calculation protecting the account.",
      },
      {
        question: "Do spread and commission change the size?",
        answer:
          "They add to the loss if the stop is hit. On a small account, leave room for them by risking slightly less than your limit.",
      },
    ],
  },
  {
    slug: "prop-firm-challenge-rules",
    title: "Prop firm challenge rules for gold traders",
    description:
      "Daily loss limits, maximum drawdown, profit targets and news rules explained, and how to size gold trades so one bad day does not end a challenge.",
    sections: [
      {
        heading: "The rules that end most challenges",
        paragraphs: [
          "Most prop firm challenges have a daily loss limit and a maximum overall drawdown, both set as a percentage of the starting balance, plus a profit target. Breaking a loss limit once usually ends the challenge, even if the account is still in profit overall.",
          "Some firms measure drawdown from the starting balance, others trail it from the highest balance or equity. Read your firm’s exact wording; the difference decides how much room you really have.",
        ],
      },
      {
        heading: "Why gold is risky in a challenge",
        paragraphs: [
          "Gold can move tens of dollars in minutes around US data. Many firms also limit trading around high-impact news. Two or three full-size losses on gold can be enough to hit a daily limit.",
        ],
      },
      {
        heading: "A simple way to stay inside the limits",
        paragraphs: [
          "Work out your daily loss limit in money, then risk only a small fraction of it per trade so that several losses in a row still leave room. Stop for the day well before the limit. The free QuantForg prop firm checker turns your firm’s rules into money amounts for your account size.",
        ],
      },
    ],
    faqs: [
      {
        question: "What is a daily loss limit?",
        answer:
          "The most the account may lose in one trading day, usually measured from the balance or equity at the start of the day. Breaking it normally fails the challenge.",
      },
      {
        question: "Can I use a robot in a prop challenge?",
        answer:
          "It depends on the firm. Many allow expert advisors with conditions; some ban copy trading or certain strategies. Check the firm’s rules before you start.",
      },
    ],
  },
  {
    slug: "gold-small-account-cent-account",
    title: "Trading gold with a small account: cent accounts explained",
    description:
      "Why a $50 account cannot trade even 0.01 lot of gold at sensible risk, how a cent account fixes that, and what to check before you open one.",
    sections: [
      {
        heading: "The minimum-lot problem",
        paragraphs: [
          "On a standard account the smallest gold trade is usually 0.01 lot, which is 1 ounce. A normal stop on gold is several dollars away, so one minimum trade can lose 5 to 20 dollars. On a 50-dollar account that is 10 to 40 percent of the money on one trade.",
          "Risking one percent per trade on a standard account needs roughly 500 to 2,000 dollars for gold, depending on how far the stop is. Below that, a careful robot skips trades instead of forcing a size that is too big.",
        ],
      },
      {
        heading: "How a cent account fixes it",
        paragraphs: [
          "A cent account shows the balance in US cents: 50 dollars appears as 5,000 cents, and the smallest trade is a hundred times smaller in money. The same one percent risk rule then works on a small balance.",
          "Prices, charts and the strategy are the same. Only the size of each trade in money changes. Profit and loss are a hundred times smaller in dollars, so growth is just as gradual as on a large account.",
        ],
      },
      {
        heading: "Before you open one",
        paragraphs: [
          "Check that your broker offers a cent account on MetaTrader 5 with gold (often listed as XAUUSDc or similar), what the spread is, and whether there is a commission. Start on a demo account first.",
          "QuantForg sizes each trade from your equity, your risk setting and the stop, in your account's own currency, so cent accounts are measured correctly. If even the smallest trade would risk more than your limit, the trade is skipped.",
        ],
      },
      {
        heading: "What to expect",
        paragraphs: [
          "No strategy turns a small account into a large one in a few weeks without taking risks that usually wipe the account out. Steady growth at one percent risk per trade is slow, and losing months happen. Never trade money you cannot afford to lose.",
        ],
      },
    ],
    faqs: [
      {
        question: "Can I trade gold with 50 dollars?",
        answer:
          "Not safely on a standard account, because the smallest trade risks too much. A cent account lets the same risk rules work on a small balance.",
      },
      {
        question: "Is a cent account a demo?",
        answer:
          "No. It is a real account with real money; only the units are smaller. Try the strategy on a demo account first.",
      },
    ],
  },
] as const;

export function learnPath(slug: string): string {
  return `/learn/${slug}`;
}

export function getLearnPage(slug: string): LearnPage | undefined {
  return LEARN_PAGES.find((page) => page.slug === slug);
}
