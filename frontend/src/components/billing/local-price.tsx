"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { apiFetch } from "@/lib/api/client";
import { currencyForTimeZone, localPrice, type Rates } from "@/lib/tools/calc";

/**
 * "≈ 42,100 RWF / month" under a USD price. Display only: checkout stays in USD.
 * Rates come from /public/market/fx-rates (daily reference rates, cached).
 */

const KEY = "qf.localCurrency.v1";
const EVENT = "qf-local-currency";
export const LOCAL_CURRENCIES = [
  "RWF", "KES", "UGX", "TZS", "BIF", "CDF", "ETB", "NGN", "GHS", "ZAR", "XOF", "XAF", "MAD", "EGP",
  "ZMW", "MWK", "MZN", "BWP", "EUR", "GBP", "AED", "SAR", "INR", "PKR", "BRL", "MXN", "TRY", "USD",
] as const;

let ratesPromise: Promise<Rates | null> | null = null;
function loadRates(): Promise<Rates | null> {
  ratesPromise ??= apiFetch<{ available: boolean; rates: Rates }>("/public/market/fx-rates", {
    auth: false,
    silent: true,
  })
    .then((r) => (r?.available ? r.rates : null))
    .catch(() => null);
  return ratesPromise;
}

function detected(): string {
  try {
    return currencyForTimeZone(Intl.DateTimeFormat().resolvedOptions().timeZone || "");
  } catch {
    return "USD";
  }
}

function read(): string {
  try {
    const v = window.localStorage.getItem(KEY);
    if (v && (LOCAL_CURRENCIES as readonly string[]).includes(v)) return v;
  } catch {
    /* storage unavailable */
  }
  return detected();
}

function subscribe(cb: () => void): () => void {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function useLocalCurrency(): [string | null, (c: string) => void] {
  const ccy = useSyncExternalStore(subscribe, read, () => null);
  const set = (c: string) => {
    try {
      window.localStorage.setItem(KEY, c);
    } catch {
      /* storage unavailable */
    }
    window.dispatchEvent(new Event(EVENT));
  };
  return [ccy, set];
}

function useRates(): Rates | null {
  const [rates, setRates] = useState<Rates | null>(null);
  useEffect(() => {
    let alive = true;
    void loadRates().then((r) => {
      if (alive) setRates(r);
    });
    return () => {
      alive = false;
    };
  }, []);
  return rates;
}

export function LocalPrice({ usd, suffix = "/ month" }: { usd: number; suffix?: string }) {
  const [ccy] = useLocalCurrency();
  const rates = useRates();
  if (!ccy || ccy === "USD" || !rates) return null;
  const v = localPrice(usd, ccy, rates);
  if (v == null) return null;
  return (
    <span className="block text-sm text-[var(--fg-muted)]">
      ≈ {new Intl.NumberFormat("en-US").format(v)} {ccy} {suffix}
    </span>
  );
}

export function LocalCurrencyPicker() {
  const [ccy, setCcy] = useLocalCurrency();
  if (!ccy) return null;
  return (
    <label className="inline-flex items-center gap-2 text-sm text-[var(--fg-muted)]">
      Show prices in
      <select
        value={ccy}
        onChange={(e) => setCcy(e.target.value)}
        className="h-9 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-2 text-sm text-[var(--fg)]"
      >
        {LOCAL_CURRENCIES.map((c) => (
          <option key={c} value={c}>
            {c === "USD" ? "USD only" : c}
          </option>
        ))}
      </select>
    </label>
  );
}
