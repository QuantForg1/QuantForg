"use client";

import { useEffect, useMemo, useState } from "react";
import { accountOptions, instrumentOptions, useRates } from "@/components/tools/lot-size-tool";
import { ToolShell } from "@/components/tools/tool-shell";
import { money, num, NumField, Panel, RatesNote, Segmented, SelectField, Stat, useGoldPrice } from "@/components/tools/tool-kit";
import { instrument, margin, pairPrice, pipValue, profitLoss, type Instrument, type Rates } from "@/lib/tools/calc";

/** Reference price for the chosen instrument: live gold when the feed has it, FX from reference rates. */
function useRefPrice(inst: Instrument, rates: Rates): number | null {
  const gold = useGoldPrice();
  if (inst.symbol === "XAUUSD") return gold.data ?? null;
  return pairPrice(inst, rates);
}

function digits(inst: Instrument): number {
  return inst.stopUnit === "price" ? 2 : inst.quote === "JPY" ? 3 : 5;
}

export function PipValueTool() {
  const { rates, fx } = useRates();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [account, setAccount] = useState("USD");
  const [lots, setLots] = useState("0.10");
  const inst = instrument(symbol);
  const v = useMemo(() => pipValue({ inst, account, lots: Number(lots), rates }), [inst, account, lots, rates]);
  const unit = inst.stopUnit === "pips" ? "1 pip" : `$1.00 move`;
  return (
    <ToolShell
      slug="pip-value"
      title="Pip value calculator"
      intro="See what each pip is worth for your lot size, in your account currency. For gold and silver it shows the value of a $1.00 price move, because brokers define a gold pip differently."
      faq={[
        { q: "What is one pip on EUR/USD worth?", a: "One standard lot (100,000 units) of EUR/USD is worth $10 per pip. A mini lot (0.10) is $1 and a micro lot (0.01) is $0.10." },
        { q: "What is a $1 move on gold worth?", a: "One lot of XAUUSD is 100 ounces, so each $1.00 move is $100 per lot, $10 for 0.10 lot and $1 for 0.01 lot." },
        { q: "Why does my account currency matter?", a: "Profit is paid in the pair's second currency and then converted. A JPY pair pays in yen, so a pip's value in dollars changes with the USD/JPY rate." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Position">
          <div className="grid grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-3 sm:grid-cols-2 sm:gap-4">
            <SelectField label="Instrument" value={symbol} onChange={setSymbol} options={instrumentOptions} />
            <SelectField label="Account currency" value={account} onChange={setAccount} options={accountOptions} />
            <div className="sm:col-span-2">
              <NumField label="Lot size" value={lots} onChange={setLots} suffix="lots" step="0.01" />
            </div>
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <Stat big label={`Value of ${unit}`} value={money(v, account)} />
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <Stat label={`${unit} on 1.00 lot`} value={money(pipValue({ inst, account, lots: 1, rates }), account)} />
            <Stat label={`${unit} on 0.01 lot`} value={money(pipValue({ inst, account, lots: 0.01, rates }), account, 3)} />
          </div>
          {account !== "USD" || inst.quote !== "USD" ? <RatesNote fx={fx} /> : null}
        </div>
      </div>
    </ToolShell>
  );
}

export function MarginTool() {
  const { rates, fx } = useRates();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [account, setAccount] = useState("USD");
  const [lots, setLots] = useState("0.10");
  const [leverage, setLeverage] = useState("100");
  const [price, setPrice] = useState("");
  const inst = instrument(symbol);
  const ref = useRefPrice(inst, rates);
  useEffect(() => {
    if (ref) setPrice(ref.toFixed(digits(inst)));
  }, [ref, inst]);
  const m = useMemo(
    () => margin({ inst, account, lots: Number(lots), leverage: Number(leverage), price: Number(price), rates }),
    [inst, account, lots, leverage, price, rates],
  );
  return (
    <ToolShell
      slug="margin"
      title="Margin calculator"
      intro="Margin is the part of your balance the broker holds while a trade is open. Enter the trade and your leverage to see how much is held and how much stays free."
      faq={[
        { q: "How is margin calculated?", a: "Margin = lots × contract size × price ÷ leverage, converted to your account currency. 0.10 lot of gold at 4,000 with 1:100 leverage holds $400." },
        { q: "Does higher leverage mean more risk?", a: "Leverage changes how much margin is held, not how much you lose per pip. The lot size decides the loss. High leverage only makes it easy to open trades that are too big." },
        { q: "What is a margin call?", a: "When losses shrink your free margin, the broker warns you (margin call) and then closes trades at its stop-out level, often 50% margin level or lower." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Trade">
          <div className="grid grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-3 sm:grid-cols-2 sm:gap-4">
            <SelectField label="Instrument" value={symbol} onChange={setSymbol} options={instrumentOptions} />
            <SelectField label="Account currency" value={account} onChange={setAccount} options={accountOptions} />
            <NumField label="Lot size" value={lots} onChange={setLots} suffix="lots" step="0.01" />
            <SelectField
              label="Leverage"
              value={leverage}
              onChange={setLeverage}
              options={["10", "20", "30", "50", "100", "200", "300", "400", "500", "1000"].map((x) => ({ value: x, label: `1:${x}` }))}
            />
            <div className="sm:col-span-2">
              <NumField
                label="Price"
                value={price}
                onChange={setPrice}
                suffix={inst.quote}
                hint={ref ? "Filled with the latest reference price; change it if you like." : "Type the current price."}
              />
            </div>
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <Stat big label="Margin required" value={money(m, account)} />
          <Stat
            label="Trade size"
            value={money(m != null ? m * Number(leverage) : null, account, 0)}
            note="The full value you control with this margin."
          />
          {account !== "USD" || inst.quote !== "USD" ? <RatesNote fx={fx} /> : null}
        </div>
      </div>
    </ToolShell>
  );
}

export function ProfitLossTool() {
  const { rates, fx } = useRates();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [account, setAccount] = useState("USD");
  const [side, setSide] = useState<"buy" | "sell">("buy");
  const [lots, setLots] = useState("0.10");
  const [entry, setEntry] = useState("");
  const [exit, setExit] = useState("");
  const inst = instrument(symbol);
  const ref = useRefPrice(inst, rates);
  useEffect(() => {
    if (!ref) return;
    const d = digits(inst);
    const step = inst.stopUnit === "price" ? 10 : inst.pip * 50;
    setEntry(ref.toFixed(d));
    setExit((ref + step).toFixed(d));
  }, [ref, inst]);
  const r = useMemo(
    () => profitLoss({ inst, account, side, lots: Number(lots), entry: Number(entry), exit: Number(exit), rates }),
    [inst, account, side, lots, entry, exit, rates],
  );
  return (
    <ToolShell
      slug="profit-loss"
      title="Profit and loss calculator"
      intro="Check what a trade makes or loses before you place it. Enter the direction, size, entry and exit."
      faq={[
        { q: "How is profit calculated?", a: "Profit = (exit − entry) × lots × contract size for a buy, and the opposite for a sell, converted to your account currency. Spread, commission and swap are not included." },
        { q: "Why is my real result a little different?", a: "Brokers charge a spread and sometimes a commission, and overnight trades pay or earn swap. Your fill price can also differ from the price you planned." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Trade">
          <div className="grid grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] gap-3 sm:grid-cols-2 sm:gap-4">
            <SelectField label="Instrument" value={symbol} onChange={setSymbol} options={instrumentOptions} />
            <SelectField label="Account currency" value={account} onChange={setAccount} options={accountOptions} />
            <Segmented label="Direction" value={side} onChange={setSide} options={[{ value: "buy", label: "Buy" }, { value: "sell", label: "Sell" }]} />
            <NumField label="Lot size" value={lots} onChange={setLots} suffix="lots" step="0.01" />
            <NumField label="Entry price" value={entry} onChange={setEntry} suffix={inst.quote} />
            <NumField label="Exit price" value={exit} onChange={setExit} suffix={inst.quote} />
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <Stat
            big
            label={r && r.money < 0 ? "Loss" : "Profit"}
            value={money(r?.money, account)}
            tone={r ? (r.money > 0 ? "good" : r.money < 0 ? "bad" : "default") : "default"}
          />
          <Stat
            label={inst.stopUnit === "pips" ? "Pips" : "Price move"}
            value={r ? (inst.stopUnit === "pips" ? `${num(r.pips, 1)} pips` : num(r.pips * inst.pip, 2)) : "—"}
          />
          {account !== "USD" || inst.quote !== "USD" ? <RatesNote fx={fx} /> : null}
        </div>
      </div>
    </ToolShell>
  );
}
