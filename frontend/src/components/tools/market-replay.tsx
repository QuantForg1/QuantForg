"use client";

import { useQuery } from "@tanstack/react-query";
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  createChart,
  type IChartApi,
  type IPriceLine,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { Pause, Play, RotateCcw, SkipForward } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ToolShell } from "@/components/tools/tool-shell";
import { NumField, Panel, Segmented, Stat } from "@/components/tools/tool-kit";
import { apiFetch } from "@/lib/api/client";

type Bar = { time: UTCTimestamp; open: number; high: number; low: number; close: number };
type Side = "buy" | "sell";
type Position = { side: Side; entry: number; sl: number; tp: number; openedAt: number; lots: number };
type Closed = Position & { exit: number; closedAt: number; r: number; pnl: number; reason: "tp" | "sl" | "manual" };

const TF = [
  { value: "H1", label: "1 hour" },
  { value: "H4", label: "4 hours" },
] as const;
const START_AT = 120; // bars visible before the replay starts

function useHistory(tf: string) {
  return useQuery({
    queryKey: ["replay", tf],
    staleTime: 30 * 60_000,
    queryFn: async () => {
      const r = await apiFetch<{ candles: { open_time: string; open: string; high: string; low: string; close: string }[] }>(
        `/public/market/candles/XAUUSD?timeframe=${tf}&count=1500`,
        { auth: false, silent: true },
      );
      return (r.candles ?? [])
        .map((c): Bar => ({
          time: Math.floor(new Date(c.open_time).getTime() / 1000) as UTCTimestamp,
          open: Number(c.open),
          high: Number(c.high),
          low: Number(c.low),
          close: Number(c.close),
        }))
        .filter((b) => Number.isFinite(b.close))
        .sort((a, b) => a.time - b.time);
    },
  });
}

export function MarketReplayTool() {
  const [tf, setTf] = useState<"H1" | "H4">("H1");
  const history = useHistory(tf);
  const bars = useMemo(() => history.data ?? [], [history.data]);
  const [start, setStart] = useState(0);
  const [cursor, setCursor] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<"1" | "2" | "4">("2");
  const [slDist, setSlDist] = useState("8");
  const [rr, setRr] = useState("2");
  const [lots, setLots] = useState("0.1");
  const [pos, setPos] = useState<Position | null>(null);
  const [trades, setTrades] = useState<Closed[]>([]);
  const host = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const linesRef = useRef<IPriceLine[]>([]);

  const newSession = useCallback(() => {
    if (bars.length < START_AT + 50) return;
    // A random point in the past, leaving at least 200 bars to play.
    const maxStart = bars.length - 200;
    const s = START_AT + Math.floor(Math.random() * Math.max(1, maxStart - START_AT));
    setStart(s);
    setCursor(s);
    setPos(null);
    setTrades([]);
    setPlaying(false);
  }, [bars.length]);

  useEffect(() => newSession(), [newSession]);

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    const chart = createChart(el, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: "rgba(226,232,240,0.72)", fontSize: 11 },
      grid: { vertLines: { color: "rgba(148,163,184,0.06)" }, horzLines: { color: "rgba(148,163,184,0.06)" } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderVisible: false },
      timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false, rightOffset: 6 },
    });
    seriesRef.current = chart.addSeries(CandlestickSeries, {
      upColor: "#14b8a6",
      downColor: "#f43f5e",
      borderUpColor: "#14b8a6",
      borderDownColor: "#f43f5e",
      wickUpColor: "#14b8a6",
      wickDownColor: "#f43f5e",
    });
    chartRef.current = chart;
    return () => {
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  const visible = useMemo(() => bars.slice(Math.max(0, start - START_AT), cursor + 1), [bars, start, cursor]);
  useEffect(() => {
    seriesRef.current?.setData(visible);
  }, [visible]);
  useEffect(() => {
    if (start) chartRef.current?.timeScale().fitContent();
  }, [start]);

  // Price lines for the open position.
  useEffect(() => {
    const s = seriesRef.current;
    if (!s) return;
    for (const l of linesRef.current) s.removePriceLine(l);
    linesRef.current = [];
    if (pos) {
      linesRef.current = [
        s.createPriceLine({ price: pos.entry, color: "#94a3b8", lineWidth: 1, title: pos.side === "buy" ? "Buy" : "Sell" }),
        s.createPriceLine({ price: pos.sl, color: "#f43f5e", lineWidth: 1, lineStyle: 2, title: "SL" }),
        s.createPriceLine({ price: pos.tp, color: "#14b8a6", lineWidth: 1, lineStyle: 2, title: "TP" }),
      ];
    }
  }, [pos]);

  const close = useCallback(
    (p: Position, exit: number, at: number, reason: Closed["reason"]) => {
      const dist = Math.abs(p.entry - p.sl);
      const move = p.side === "buy" ? exit - p.entry : p.entry - exit;
      // XAUUSD: $1 move on 1 lot = $100.
      setTrades((t) => [...t, { ...p, exit, closedAt: at, r: dist ? move / dist : 0, pnl: move * 100 * p.lots, reason }]);
      setPos(null);
    },
    [],
  );

  const step = useCallback(() => {
    const next = Math.min(cursor + 1, bars.length - 1);
    const b = bars[next];
    if (b && pos) {
      const hitSl = pos.side === "buy" ? b.low <= pos.sl : b.high >= pos.sl;
      const hitTp = pos.side === "buy" ? b.high >= pos.tp : b.low <= pos.tp;
      // When both are touched in one bar, count the stop first (conservative).
      if (hitSl) close(pos, pos.sl, next, "sl");
      else if (hitTp) close(pos, pos.tp, next, "tp");
    }
    if (next >= bars.length - 1) setPlaying(false);
    setCursor(next);
  }, [bars, cursor, pos, close]);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(step, 900 / Number(speed));
    return () => clearInterval(id);
  }, [playing, speed, step]);

  const open = (side: Side) => {
    const price = bars[cursor]?.close;
    const d = Number(slDist);
    const ratio = Number(rr);
    if (!price || !(d > 0) || !(ratio > 0) || pos) return;
    setPos({
      side,
      entry: price,
      sl: side === "buy" ? price - d : price + d,
      tp: side === "buy" ? price + d * ratio : price - d * ratio,
      openedAt: cursor,
      lots: Math.max(0.01, Number(lots) || 0.01),
    });
  };

  const totalR = trades.reduce((a, t) => a + t.r, 0);
  const totalPnl = trades.reduce((a, t) => a + t.pnl, 0);
  const wins = trades.filter((t) => t.r > 0).length;
  const current = bars[cursor];
  const enough = bars.length >= START_AT + 50;

  return (
    <ToolShell
      slug="market-replay"
      title="Market replay"
      intro="Practise on real gold history without risking money. The chart starts at a random day in the past and moves one candle at a time. Place trades with a stop and a target, and see how you would have done."
      faq={[
        { q: "Is this real price data?", a: "Yes. The candles are real XAUUSD history. Only the starting day is random, so you cannot see what comes next." },
        { q: "How is the result calculated?", a: "On gold, a $1 move on 1 lot is $100. Results are also shown in R: 1R is the amount you risked between entry and stop." },
        { q: "What if the stop and the target are touched in the same candle?", a: "The replay counts the stop first. Real markets can be worse, so treat these results as a best case." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <Panel>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-[12rem]">
              <Segmented label="Candles" value={tf} onChange={(v) => setTf(v as "H1" | "H4")} options={TF.map((t) => ({ ...t }))} />
            </div>
            <p className="text-sm tabular-nums text-[var(--fg-muted)]">
              {current ? new Date(current.time * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : ""}
              {current ? ` · ${current.close.toFixed(2)}` : ""}
            </p>
          </div>
          <div className="relative mt-3 h-[340px] w-full sm:h-[420px]">
            <div ref={host} className="absolute inset-0" />
            {!enough ? (
              <div className="absolute inset-0 flex items-center justify-center rounded-[var(--radius-sm)] bg-[var(--surface-2)] p-6 text-center text-sm text-[var(--fg-muted)]">
                {history.isLoading ? "Loading gold history…" : "Gold history is not available right now (the market may be closed). Try again later."}
              </div>
            ) : null}
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Button onClick={() => setPlaying((p) => !p)} disabled={!enough} className="h-11">
              {playing ? <Pause className="size-4" aria-hidden /> : <Play className="size-4" aria-hidden />}
              {playing ? "Pause" : "Play"}
            </Button>
            <Button variant="secondary" onClick={step} disabled={!enough || playing} className="h-11">
              <SkipForward className="size-4" aria-hidden /> Next candle
            </Button>
            <div className="w-40">
              <Segmented label="Speed" value={speed} onChange={(v) => setSpeed(v as "1" | "2" | "4")} options={[{ value: "1", label: "1×" }, { value: "2", label: "2×" }, { value: "4", label: "4×" }]} />
            </div>
            <Button variant="ghost" onClick={newSession} disabled={!enough} className="ml-auto h-11">
              <RotateCcw className="size-4" aria-hidden /> New random day
            </Button>
          </div>
        </Panel>

        <div className="space-y-4">
          <Panel title="Your trade">
            <div className="grid grid-cols-3 gap-3">
              <NumField label="Stop" value={slDist} onChange={setSlDist} suffix="$" />
              <NumField label="Target" value={rr} onChange={setRr} suffix="R" />
              <NumField label="Lots" value={lots} onChange={setLots} step="0.01" />
            </div>
            {pos ? (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-[var(--fg-muted)]">
                  {pos.side === "buy" ? "Buy" : "Sell"} at {pos.entry.toFixed(2)} · SL {pos.sl.toFixed(2)} · TP {pos.tp.toFixed(2)}
                </p>
                <Button variant="secondary" className="h-11 w-full" onClick={() => current && close(pos, current.close, cursor, "manual")}>
                  Close now
                </Button>
              </div>
            ) : (
              <div className="mt-4 grid grid-cols-2 gap-2">
                <Button className="h-11 bg-[#14b8a6] text-white hover:bg-[#0f9e90]" onClick={() => open("buy")} disabled={!enough}>
                  Buy
                </Button>
                <Button className="h-11 bg-[#f43f5e] text-white hover:bg-[#e11d48]" onClick={() => open("sell")} disabled={!enough}>
                  Sell
                </Button>
              </div>
            )}
          </Panel>
          <div className="grid grid-cols-2 gap-3">
            <Stat label="Trades" value={String(trades.length)} />
            <Stat label="Won" value={trades.length ? `${Math.round((100 * wins) / trades.length)}%` : "–"} />
            <Stat label="Result" value={`${totalR >= 0 ? "+" : ""}${totalR.toFixed(1)}R`} tone={totalR > 0 ? "good" : totalR < 0 ? "bad" : "default"} />
            <Stat label="In dollars" value={`${totalPnl >= 0 ? "+" : ""}$${Math.abs(totalPnl).toFixed(0)}`} tone={totalPnl > 0 ? "good" : totalPnl < 0 ? "bad" : "default"} />
          </div>
          {trades.length ? (
            <Panel title="Trades this session">
              <ul className="divide-y divide-[var(--border)] text-sm">
                {trades
                  .slice()
                  .reverse()
                  .map((t, i) => (
                    <li key={i} className="flex items-center justify-between py-2">
                      <span className="text-[var(--fg-muted)]">
                        {t.side === "buy" ? "Buy" : "Sell"} · {t.reason === "tp" ? "target" : t.reason === "sl" ? "stop" : "closed"}
                      </span>
                      <span className="font-semibold tabular-nums" style={{ color: t.r >= 0 ? "var(--success)" : "var(--danger)" }}>
                        {t.r >= 0 ? "+" : ""}
                        {t.r.toFixed(2)}R
                      </span>
                    </li>
                  ))}
              </ul>
            </Panel>
          ) : null}
        </div>
      </div>
    </ToolShell>
  );
}
