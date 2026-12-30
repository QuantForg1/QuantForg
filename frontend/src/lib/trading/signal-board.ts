/** Types and helpers for the Signal board (/api/v1/signal/board). */

export type SignalStatus = "RUNNING" | "WIN" | "LOSS";

export type BoardSignal = {
  id: string;
  timeframe: string;
  side: "BUY" | "SELL";
  published_at: string;
  entry: number;
  stop_loss: number;
  take_profit: number;
  risk_pips: number;
  target_pips: number;
  status: SignalStatus;
  exit_price: number | null;
  closed_at: string | null;
  result_pips: number | null;
  result_r: number | null;
  max_favourable_pips: number;
  current_price?: number;
  floating_pips?: number;
  floating_r?: number;
  progress_to_target?: number;
};

export type BoardStats = {
  signals: number;
  closed: number;
  running: number;
  wins: number;
  losses: number;
  win_rate: number | null;
  net_pips: number;
  net_r: number;
  profit_factor: number | null;
};

export type SignalBoard = {
  symbol: string;
  as_of: string;
  price: number | null;
  h1_trend: string;
  current: BoardSignal | null;
  running: BoardSignal[];
  history: BoardSignal[];
  stats: BoardStats;
  pip_size: number;
  target_r: number;
  method: string;
  disclaimer: string;
  data_ok?: boolean;
};

export function asBoard(raw: unknown): SignalBoard | null {
  if (!raw || typeof raw !== "object") return null;
  const b = raw as Partial<SignalBoard>;
  if (!Array.isArray(b.history) || !b.stats) return null;
  return b as SignalBoard;
}

export function signedPips(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "—";
  const r = Math.round(v * 10) / 10;
  return `${r > 0 ? "+" : ""}${r.toFixed(1)}`;
}

export function signedR(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return `${v > 0 ? "+" : ""}${v.toFixed(2)}R`;
}

export function price(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function timeAgo(iso: string | null | undefined, now = Date.now()): string {
  if (!iso) return "—";
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return "—";
  const s = Math.max(0, Math.round((now - ms) / 1000));
  if (s < 60) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 48) return `${h} h ago`;
  return `${Math.round(h / 24)} d ago`;
}

/** 0..1 position of the current price between stop (0) and target (1). */
export function progressPosition(sig: BoardSignal): number {
  const cur = sig.current_price;
  if (cur == null) return 1 / 3;
  const span = sig.take_profit - sig.stop_loss;
  if (span === 0) return 0.5;
  return Math.min(1, Math.max(0, (cur - sig.stop_loss) / span));
}
