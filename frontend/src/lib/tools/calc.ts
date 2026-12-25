/**
 * Pure maths for the free trader tools (no React, no network).
 *
 * Rates are "units of currency per 1 USD" (USD base), as /public/market/fx-rates
 * returns them. Every function returns null when an input it needs is missing.
 */

export type Rates = Record<string, number>;

export type Instrument = {
  symbol: string;
  label: string;
  base: string;
  quote: string;
  /** Units per 1.00 lot. */
  contract: number;
  /** Size of one pip in price terms (FX). Metals use a price distance instead. */
  pip: number;
  /** "pips" for FX pairs, "price" for metals (stop entered as a $ distance). */
  stopUnit: "pips" | "price";
};

const fx = (base: string, quote: string): Instrument => ({
  symbol: `${base}${quote}`,
  label: `${base}/${quote}`,
  base,
  quote,
  contract: 100_000,
  pip: quote === "JPY" ? 0.01 : 0.0001,
  stopUnit: "pips",
});

export const INSTRUMENTS: Instrument[] = [
  { symbol: "XAUUSD", label: "Gold (XAU/USD)", base: "XAU", quote: "USD", contract: 100, pip: 0.1, stopUnit: "price" },
  { symbol: "XAGUSD", label: "Silver (XAG/USD)", base: "XAG", quote: "USD", contract: 5000, pip: 0.01, stopUnit: "price" },
  fx("EUR", "USD"),
  fx("GBP", "USD"),
  fx("USD", "JPY"),
  fx("USD", "CHF"),
  fx("AUD", "USD"),
  fx("NZD", "USD"),
  fx("USD", "CAD"),
  fx("EUR", "GBP"),
  fx("EUR", "JPY"),
  fx("GBP", "JPY"),
];

export const ACCOUNT_CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "ZAR"] as const;

export function instrument(symbol: string): Instrument {
  return INSTRUMENTS.find((i) => i.symbol === symbol) ?? INSTRUMENTS[0];
}

const ok = (n: unknown): n is number => typeof n === "number" && Number.isFinite(n);

/** Value of 1 unit of `ccy` in the account currency. */
export function toAccount(ccy: string, account: string, rates: Rates): number | null {
  if (ccy === account) return 1;
  const perUsdCcy = ccy === "USD" ? 1 : rates[ccy];
  const perUsdAcc = account === "USD" ? 1 : rates[account];
  if (!ok(perUsdCcy) || !ok(perUsdAcc) || perUsdCcy <= 0) return null;
  return perUsdAcc / perUsdCcy;
}

/** Reference price of an FX pair from USD-base rates (metals need a live price). */
export function pairPrice(inst: Instrument, rates: Rates): number | null {
  if (inst.stopUnit === "price") return null;
  const b = inst.base === "USD" ? 1 : rates[inst.base];
  const q = inst.quote === "USD" ? 1 : rates[inst.quote];
  if (!ok(b) || !ok(q) || b <= 0) return null;
  return q / b;
}

/** Stop distance in price terms. */
export function stopDistance(inst: Instrument, stop: number): number {
  return inst.stopUnit === "pips" ? stop * inst.pip : stop;
}

/** Money gained or lost per 1.00 lot for a 1-pip move (FX) or a 1.00 move (metals). */
export function valuePerLot(inst: Instrument, account: string, rates: Rates): number | null {
  const conv = toAccount(inst.quote, account, rates);
  if (conv == null) return null;
  const step = inst.stopUnit === "pips" ? inst.pip : 1;
  return step * inst.contract * conv;
}

export type LotSizeResult = {
  riskMoney: number;
  lots: number;
  /** Rounded down to the broker step (0.01). */
  lotsRounded: number;
  /** Actual risk with the rounded lot size. */
  riskAtRounded: number;
  /** True when even 0.01 lot risks more than allowed. */
  belowMinimum: boolean;
};

export function lotSize(input: {
  inst: Instrument;
  account: string;
  balance: number;
  riskPct: number;
  stop: number;
  rates: Rates;
  minLot?: number;
  lotStep?: number;
}): LotSizeResult | null {
  const { inst, account, balance, riskPct, stop, rates } = input;
  const minLot = input.minLot ?? 0.01;
  const step = input.lotStep ?? 0.01;
  if (!ok(balance) || !ok(riskPct) || !ok(stop) || balance <= 0 || riskPct <= 0 || stop <= 0) return null;
  const conv = toAccount(inst.quote, account, rates);
  if (conv == null) return null;
  const riskMoney = (balance * riskPct) / 100;
  const lossPerLot = stopDistance(inst, stop) * inst.contract * conv;
  if (lossPerLot <= 0) return null;
  const lots = riskMoney / lossPerLot;
  const lotsRounded = Math.floor(lots / step + 1e-9) * step;
  const belowMinimum = lotsRounded < minLot;
  const used = belowMinimum ? 0 : Number(lotsRounded.toFixed(2));
  return {
    riskMoney,
    lots,
    lotsRounded: used,
    riskAtRounded: used * lossPerLot,
    belowMinimum,
  };
}

export function pipValue(input: {
  inst: Instrument;
  account: string;
  lots: number;
  rates: Rates;
}): number | null {
  const per = valuePerLot(input.inst, input.account, input.rates);
  if (per == null || !ok(input.lots) || input.lots <= 0) return null;
  return per * input.lots;
}

export function margin(input: {
  inst: Instrument;
  account: string;
  lots: number;
  leverage: number;
  price: number;
  rates: Rates;
}): number | null {
  const { inst, account, lots, leverage, price, rates } = input;
  if (!ok(lots) || !ok(leverage) || !ok(price) || lots <= 0 || leverage <= 0 || price <= 0) return null;
  // Notional in the quote currency, converted to the account currency.
  const conv = toAccount(inst.quote, account, rates);
  if (conv == null) return null;
  return (lots * inst.contract * price * conv) / leverage;
}

export function profitLoss(input: {
  inst: Instrument;
  account: string;
  side: "buy" | "sell";
  lots: number;
  entry: number;
  exit: number;
  rates: Rates;
}): { money: number; pips: number } | null {
  const { inst, account, side, lots, entry, exit, rates } = input;
  if (!ok(lots) || !ok(entry) || !ok(exit) || lots <= 0 || entry <= 0 || exit <= 0) return null;
  const conv = toAccount(inst.quote, account, rates);
  if (conv == null) return null;
  const move = (exit - entry) * (side === "buy" ? 1 : -1);
  return { money: move * lots * inst.contract * conv, pips: move / inst.pip };
}

/** Small deterministic PRNG so simulations give the same answer every time. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export type RiskOfRuin = {
  ruinPct: number;
  medianEndPct: number;
  /** Expected profit per trade, in R. */
  expectancyR: number;
  /** Longest losing streak seen in half of the simulated runs or more. */
  typicalWorstStreak: number;
};

export function riskOfRuin(input: {
  winRatePct: number;
  rewardRisk: number;
  riskPct: number;
  trades: number;
  ruinDrawdownPct: number;
  runs?: number;
  seed?: number;
}): RiskOfRuin | null {
  const { winRatePct, rewardRisk, riskPct, trades, ruinDrawdownPct } = input;
  if (
    !ok(winRatePct) || !ok(rewardRisk) || !ok(riskPct) || !ok(trades) || !ok(ruinDrawdownPct) ||
    winRatePct <= 0 || winRatePct >= 100 || rewardRisk <= 0 || riskPct <= 0 || trades < 1 ||
    ruinDrawdownPct <= 0 || ruinDrawdownPct >= 100
  )
    return null;
  const runs = input.runs ?? 2000;
  const rnd = mulberry32(input.seed ?? 7);
  const p = winRatePct / 100;
  const r = riskPct / 100;
  const floor = 1 - ruinDrawdownPct / 100;
  let ruined = 0;
  const ends: number[] = [];
  const streaks: number[] = [];
  for (let k = 0; k < runs; k += 1) {
    let eq = 1;
    let peak = 1;
    let streak = 0;
    let worst = 0;
    let dead = false;
    for (let t = 0; t < trades; t += 1) {
      if (rnd() < p) {
        eq *= 1 + r * rewardRisk;
        streak = 0;
      } else {
        eq *= 1 - r;
        streak += 1;
        if (streak > worst) worst = streak;
      }
      if (eq > peak) peak = eq;
      if (eq <= peak * floor) {
        dead = true;
        break;
      }
    }
    if (dead) ruined += 1;
    ends.push(eq);
    streaks.push(worst);
  }
  ends.sort((a, b) => a - b);
  streaks.sort((a, b) => a - b);
  return {
    ruinPct: (ruined / runs) * 100,
    medianEndPct: (ends[Math.floor(runs / 2)] - 1) * 100,
    expectancyR: p * rewardRisk - (1 - p),
    typicalWorstStreak: streaks[Math.floor(runs / 2)],
  };
}

export type PropPlan = {
  dailyLossMoney: number;
  maxLossMoney: number;
  targetMoney: number;
  riskMoney: number;
  /** Losses in a row that hit the daily limit. */
  lossesToDaily: number;
  /** Losses in a row that hit the overall limit. */
  lossesToMax: number;
  /** Largest risk % that still leaves 3 losses before the daily limit. */
  suggestedMaxRiskPct: number;
  /** Average trades to reach the target (null when expectancy <= 0). */
  tradesToTarget: number | null;
  passPct: number;
  failPct: number;
};

export function propPlan(input: {
  size: number;
  dailyLossPct: number;
  maxLossPct: number;
  targetPct: number;
  riskPct: number;
  winRatePct: number;
  rewardRisk: number;
  tradesPerDay: number;
  maxDays: number;
  runs?: number;
  seed?: number;
}): PropPlan | null {
  const i = input;
  const nums = [i.size, i.dailyLossPct, i.maxLossPct, i.targetPct, i.riskPct, i.winRatePct, i.rewardRisk, i.tradesPerDay, i.maxDays];
  if (!nums.every(ok) || nums.some((n) => n <= 0) || i.winRatePct >= 100) return null;
  const runs = i.runs ?? 2000;
  const rnd = mulberry32(i.seed ?? 11);
  const p = i.winRatePct / 100;
  const risk = (i.size * i.riskPct) / 100;
  const daily = (i.size * i.dailyLossPct) / 100;
  const maxL = (i.size * i.maxLossPct) / 100;
  const target = (i.size * i.targetPct) / 100;
  let pass = 0;
  let fail = 0;
  for (let k = 0; k < runs; k += 1) {
    let pnl = 0;
    let done = false;
    for (let d = 0; d < i.maxDays && !done; d += 1) {
      let day = 0;
      for (let t = 0; t < i.tradesPerDay; t += 1) {
        const x = rnd() < p ? risk * i.rewardRisk : -risk;
        day += x;
        pnl += x;
        if (pnl >= target) {
          pass += 1;
          done = true;
          break;
        }
        if (-day >= daily - 1e-9 || -pnl >= maxL - 1e-9) {
          fail += 1;
          done = true;
          break;
        }
        // Stop for the day one loss before the daily limit.
        if (-day + risk > daily + 1e-9) break;
      }
    }
  }
  const expectancy = p * i.rewardRisk - (1 - p);
  return {
    dailyLossMoney: daily,
    maxLossMoney: maxL,
    targetMoney: target,
    riskMoney: risk,
    lossesToDaily: Math.max(0, Math.ceil(daily / risk - 1e-9)),
    lossesToMax: Math.max(0, Math.ceil(maxL / risk - 1e-9)),
    suggestedMaxRiskPct: Math.floor((i.dailyLossPct / 3) * 100) / 100,
    tradesToTarget: expectancy > 0 ? Math.ceil(target / (expectancy * risk)) : null,
    passPct: (pass / runs) * 100,
    failPct: (fail / runs) * 100,
  };
}

export type Session = { id: string; name: string; tz: string; open: number; close: number };

/** Main sessions in their own local time (hours), so daylight saving is handled by the zone. */
export const SESSIONS: Session[] = [
  { id: "sydney", name: "Sydney", tz: "Australia/Sydney", open: 7, close: 16 },
  { id: "tokyo", name: "Tokyo", tz: "Asia/Tokyo", open: 9, close: 18 },
  { id: "london", name: "London", tz: "Europe/London", open: 8, close: 17 },
  { id: "newyork", name: "New York", tz: "America/New_York", open: 8, close: 17 },
];

function localParts(at: Date, tz: string): { hour: number; minute: number; weekday: number } {
  const f = new Intl.DateTimeFormat("en-US", { timeZone: tz, hour: "numeric", minute: "numeric", weekday: "short", hourCycle: "h23" });
  const parts = f.formatToParts(at);
  const get = (t: string) => parts.find((p) => p.type === t)?.value ?? "";
  const wd = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(get("weekday"));
  return { hour: Number(get("hour")), minute: Number(get("minute")), weekday: wd };
}

/** Forex trades from Sunday ~22:00 UTC to Friday ~22:00 UTC (New York 17:00). */
export function forexOpen(at: Date): boolean {
  const ny = localParts(at, "America/New_York");
  const mins = ny.hour * 60 + ny.minute;
  if (ny.weekday === 6) return false;
  if (ny.weekday === 0) return mins >= 17 * 60;
  if (ny.weekday === 5) return mins < 17 * 60;
  return true;
}

export function sessionOpen(s: Session, at: Date): boolean {
  if (!forexOpen(at)) return false;
  const l = localParts(at, s.tz);
  if (l.weekday === 0 || l.weekday === 6) return false;
  const h = l.hour + l.minute / 60;
  return h >= s.open && h < s.close;
}

/** "HH:MM" of a session boundary shown in another time zone, for today. */
export function sessionTimeIn(s: Session, which: "open" | "close", viewerTz: string, at: Date): string {
  // Find the UTC instant when the session's local clock shows the boundary hour today.
  const hour = which === "open" ? s.open : s.close;
  const base = new Date(at);
  for (let offset = -36; offset <= 36; offset += 1) {
    const probe = new Date(Date.UTC(base.getUTCFullYear(), base.getUTCMonth(), base.getUTCDate(), 0, 0) + offset * 3600_000);
    const l = localParts(probe, s.tz);
    if (l.hour === hour && l.minute === 0) {
      const v = localParts(probe, viewerTz);
      return `${String(v.hour).padStart(2, "0")}:${String(v.minute).padStart(2, "0")}`;
    }
  }
  return "";
}

/** Rough local currency for a browser time zone (display only). */
export function currencyForTimeZone(tz: string): string {
  const map: Record<string, string> = {
    "Africa/Kigali": "RWF", "Africa/Nairobi": "KES", "Africa/Kampala": "UGX", "Africa/Dar_es_Salaam": "TZS",
    "Africa/Bujumbura": "BIF", "Africa/Kinshasa": "CDF", "Africa/Lubumbashi": "CDF", "Africa/Addis_Ababa": "ETB",
    "Africa/Lagos": "NGN", "Africa/Accra": "GHS", "Africa/Johannesburg": "ZAR", "Africa/Abidjan": "XOF",
    "Africa/Dakar": "XOF", "Africa/Bamako": "XOF", "Africa/Ouagadougou": "XOF", "Africa/Lome": "XOF",
    "Africa/Porto-Novo": "XOF", "Africa/Niamey": "XOF", "Africa/Douala": "XAF", "Africa/Libreville": "XAF",
    "Africa/Brazzaville": "XAF", "Africa/Casablanca": "MAD", "Africa/Cairo": "EGP", "Africa/Lusaka": "ZMW",
    "Africa/Blantyre": "MWK", "Africa/Maputo": "MZN", "Africa/Gaborone": "BWP", "Africa/Windhoek": "NAD",
    "Asia/Dubai": "AED", "Asia/Riyadh": "SAR", "Asia/Kolkata": "INR", "Asia/Calcutta": "INR", "Asia/Karachi": "PKR",
    "Asia/Tokyo": "JPY", "Asia/Shanghai": "CNY", "Asia/Singapore": "SGD", "Asia/Hong_Kong": "HKD",
    "Europe/London": "GBP", "Europe/Zurich": "CHF", "Europe/Istanbul": "TRY", "America/Sao_Paulo": "BRL",
    "America/Mexico_City": "MXN", "America/Toronto": "CAD", "Australia/Sydney": "AUD", "Pacific/Auckland": "NZD",
  };
  if (map[tz]) return map[tz];
  if (tz.startsWith("Europe/")) return "EUR";
  return "USD";
}

/** Approximate local price, rounded to a friendly step. */
export function localPrice(usd: number, ccy: string, rates: Rates): number | null {
  if (ccy === "USD") return usd;
  const r = rates[ccy];
  if (!ok(r) || r <= 0 || !ok(usd)) return null;
  const v = usd * r;
  const step = v >= 100_000 ? 1000 : v >= 10_000 ? 100 : v >= 1000 ? 10 : 1;
  return Math.round(v / step) * step;
}
