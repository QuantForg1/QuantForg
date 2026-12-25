"use client";

import { useMemo, useState } from "react";
import { ToolShell } from "@/components/tools/tool-shell";
import { money, num, NumField, Panel, RatesNote, SelectField, Stat, useFxRates } from "@/components/tools/tool-kit";
import { ACCOUNT_CURRENCIES, INSTRUMENTS, instrument, lotSize, type Rates } from "@/lib/tools/calc";

export const instrumentOptions = INSTRUMENTS.map((i) => ({ value: i.symbol, label: i.label }));
export const accountOptions = ACCOUNT_CURRENCIES.map((c) => ({ value: c, label: c }));

export function useRates(): { rates: Rates; fx: ReturnType<typeof useFxRates>["data"] } {
  const q = useFxRates();
  return { rates: q.data?.rates ?? { USD: 1 }, fx: q.data };
}

export function LotSizeTool() {
  const { rates, fx } = useRates();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [account, setAccount] = useState("USD");
  const [balance, setBalance] = useState("1000");
  const [risk, setRisk] = useState("1");
  const [stop, setStop] = useState("5");
  const inst = instrument(symbol);
  const res = useMemo(
    () =>
      lotSize({ inst, account, balance: Number(balance), riskPct: Number(risk), stop: Number(stop), rates }),
    [inst, account, balance, risk, stop, rates],
  );
  const needsRate = account !== "USD" || inst.quote !== "USD";
  const missing = needsRate && !res;
  const minBalance =
    res && res.lots > 0 ? (0.01 / res.lots) * Number(balance) : null;

  return (
    <ToolShell
      slug="lot-size"
      title="Lot size calculator"
      intro="Enter your balance, how much you are willing to lose on this trade, and your stop loss. You get the lot size that keeps the loss at that amount if the stop is hit."
      faq={[
        {
          q: "How is the lot size calculated?",
          a: "Lot size = money at risk ÷ (stop distance × contract size × currency conversion). For gold, one lot is 100 ounces, so a $5 stop costs $500 per lot. Risking $10 means 0.02 lot.",
        },
        {
          q: "Why does it say the trade is below the minimum lot?",
          a: "Most brokers' smallest gold trade is 0.01 lot. If your balance and stop make the right size smaller than that, even 0.01 lot would risk more than you chose. The options are a tighter stop, a larger balance, or skipping the trade.",
        },
        {
          q: "What risk per trade is sensible?",
          a: "Many professional traders risk 0.5% to 1% per trade. At 1%, ten losses in a row cost about 10% of the account; at 5%, the same streak costs about 40%.",
        },
        {
          q: "Is a gold pip $0.10 or $1?",
          a: "Brokers differ, so this calculator asks for the stop as a price distance in dollars for gold and silver. A stop from 4,000.00 to 3,995.00 is a $5 stop.",
        },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <Panel title="Your trade">
          <div className="grid grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-3 sm:grid-cols-2 sm:gap-4">
            <SelectField label="Instrument" value={symbol} onChange={setSymbol} options={instrumentOptions} />
            <SelectField label="Account currency" value={account} onChange={setAccount} options={accountOptions} />
            <NumField label="Account balance" value={balance} onChange={setBalance} suffix={account} />
            <NumField label="Risk per trade" value={risk} onChange={setRisk} suffix="%" hint="Most professionals use 0.5–1%." />
            <div className="sm:col-span-2">
              <NumField
                label={inst.stopUnit === "pips" ? "Stop loss" : "Stop loss distance"}
                value={stop}
                onChange={setStop}
                suffix={inst.stopUnit === "pips" ? "pips" : inst.quote}
                hint={
                  inst.stopUnit === "pips"
                    ? "Distance from entry to stop, in pips."
                    : "Distance from entry to stop in price: 4,000.00 → 3,995.00 is 5."
                }
              />
            </div>
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <Stat
            big
            label="Lot size"
            value={missing ? "—" : res ? (res.belowMinimum ? "Below 0.01" : `${res.lotsRounded.toFixed(2)} lots`) : "—"}
            tone={res?.belowMinimum ? "warn" : "default"}
            note={
              res?.belowMinimum
                ? `The exact size is ${num(res.lots, 4)} lots. Even 0.01 lot would risk more than ${risk}%.${minBalance ? ` You need about ${money(minBalance, account, 0)} for 0.01 lot with this stop.` : ""}`
                : res
                  ? `Exact size ${num(res.lots, 4)} lots, rounded down to the 0.01 step.`
                  : missing
                    ? "Waiting for exchange rates for this currency."
                    : "Fill in every field."
            }
          />
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <Stat label="Money at risk" value={money(res?.riskMoney, account)} />
            <Stat
              label="Loss if stop is hit"
              value={res && !res.belowMinimum ? money(res.riskAtRounded, account) : "—"}
              note="With the rounded lot size."
            />
          </div>
          {needsRate ? <RatesNote fx={fx} /> : null}
        </div>
      </div>
    </ToolShell>
  );
}
