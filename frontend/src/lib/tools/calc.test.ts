import assert from "node:assert/strict";
import {
  currencyForTimeZone,
  forexOpen,
  instrument,
  localPrice,
  lotSize,
  margin,
  pairPrice,
  pipValue,
  profitLoss,
  propPlan,
  riskOfRuin,
  SESSIONS,
  sessionOpen,
} from "./calc.ts";

const rates = { USD: 1, EUR: 0.9, GBP: 0.8, JPY: 150, RWF: 1450 };
const close = (a: number | null | undefined, b: number, eps = 1e-6) =>
  assert.ok(a != null && Math.abs(a - b) < eps, `${a} != ${b}`);

// Gold: $1,000 balance, 1% risk, $5 stop -> $10 / (5 * 100) = 0.02 lot.
const gold = lotSize({ inst: instrument("XAUUSD"), account: "USD", balance: 1000, riskPct: 1, stop: 5, rates });
close(gold?.riskMoney, 10);
close(gold?.lots, 0.02);
assert.equal(gold?.lotsRounded, 0.02);
assert.equal(gold?.belowMinimum, false);

// Too small: $100, 1%, $5 stop -> 0.002 lot -> below the 0.01 minimum.
const tiny = lotSize({ inst: instrument("XAUUSD"), account: "USD", balance: 100, riskPct: 1, stop: 5, rates });
assert.equal(tiny?.belowMinimum, true);
assert.equal(tiny?.lotsRounded, 0);

// EURUSD: $10,000, 1%, 20 pips -> $100 / (20 * 0.0001 * 100000) = 0.5 lot.
close(lotSize({ inst: instrument("EURUSD"), account: "USD", balance: 10000, riskPct: 1, stop: 20, rates })?.lots, 0.5);

// Pip value: 1 lot EURUSD in USD = $10; USDJPY 1 lot = 1000 JPY = $6.6667.
close(pipValue({ inst: instrument("EURUSD"), account: "USD", lots: 1, rates }), 10);
close(pipValue({ inst: instrument("USDJPY"), account: "USD", lots: 1, rates }), 1000 / 150);
// In a EUR account: $10 -> 9 EUR.
close(pipValue({ inst: instrument("EURUSD"), account: "EUR", lots: 1, rates }), 9);

// Reference pair prices.
close(pairPrice(instrument("EURUSD"), rates), 1 / 0.9);
close(pairPrice(instrument("USDJPY"), rates), 150);
assert.equal(pairPrice(instrument("XAUUSD"), rates), null);

// Margin: 0.1 lot gold at 4000, 1:100 -> 0.1*100*4000/100 = $400.
close(margin({ inst: instrument("XAUUSD"), account: "USD", lots: 0.1, leverage: 100, price: 4000, rates }), 400);

// P/L: buy 0.1 gold 4000 -> 4010 = +$100; sell = -$100.
close(profitLoss({ inst: instrument("XAUUSD"), account: "USD", side: "buy", lots: 0.1, entry: 4000, exit: 4010, rates })?.money, 100);
close(profitLoss({ inst: instrument("XAUUSD"), account: "USD", side: "sell", lots: 0.1, entry: 4000, exit: 4010, rates })?.money, -100);

// Risk of ruin is deterministic and higher for higher risk.
const low = riskOfRuin({ winRatePct: 40, rewardRisk: 2, riskPct: 1, trades: 200, ruinDrawdownPct: 30 });
const high = riskOfRuin({ winRatePct: 40, rewardRisk: 2, riskPct: 5, trades: 200, ruinDrawdownPct: 30 });
assert.ok(low && high && high.ruinPct > low.ruinPct);
close(low?.expectancyR, 0.2);
assert.deepEqual(riskOfRuin({ winRatePct: 40, rewardRisk: 2, riskPct: 1, trades: 200, ruinDrawdownPct: 30 }), low);
assert.equal(riskOfRuin({ winRatePct: 0, rewardRisk: 2, riskPct: 1, trades: 10, ruinDrawdownPct: 30 }), null);

// Prop plan: 100k, 5% daily, 10% max, 1% risk -> 5 and 10 losses; suggested 1.66%.
const plan = propPlan({ size: 100000, dailyLossPct: 5, maxLossPct: 10, targetPct: 10, riskPct: 1, winRatePct: 45, rewardRisk: 2, tradesPerDay: 3, maxDays: 30 });
assert.equal(plan?.lossesToDaily, 5);
assert.equal(plan?.lossesToMax, 10);
assert.equal(plan?.suggestedMaxRiskPct, 1.66);
assert.ok(plan && plan.passPct + plan.failPct <= 100.0001);
assert.ok(plan && plan.tradesToTarget != null && plan.tradesToTarget > 0);

// Sessions: Wednesday 2026-12-02 09:00 UTC -> London open, Tokyo open (18:00 JST closes), NY closed.
const wed = new Date(Date.UTC(2026, 11, 2, 9, 0));
assert.equal(forexOpen(wed), true);
assert.equal(sessionOpen(SESSIONS.find((s) => s.id === "london")!, wed), true);
assert.equal(sessionOpen(SESSIONS.find((s) => s.id === "newyork")!, wed), false);
// Saturday: everything closed.
assert.equal(forexOpen(new Date(Date.UTC(2026, 11, 5, 12, 0))), false);

// Local currency.
assert.equal(currencyForTimeZone("Africa/Kigali"), "RWF");
assert.equal(currencyForTimeZone("Europe/Paris"), "EUR");
assert.equal(currencyForTimeZone("America/Chicago"), "USD");
assert.equal(localPrice(29, "RWF", rates), 42100);
assert.equal(localPrice(29, "XYZ", rates), null);

console.log("tools calc: ok");
