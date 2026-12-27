/* Illustrative candlestick charts for lessons. Generated from fixed paths and
   always labelled "Illustration": they teach a shape, they are not market data. */

type Candle = { o: number; h: number; l: number; c: number };

const PATHS: Record<string, number[]> = {
  uptrend: [20, 26, 23, 31, 36, 31, 28, 35, 42, 48, 43, 39, 45, 53, 58, 52, 49, 56, 63, 68, 64, 61, 67, 74],
  downtrend: [78, 72, 75, 67, 62, 67, 70, 63, 56, 50, 55, 59, 53, 45, 40, 46, 49, 42, 35, 30, 34, 37, 31, 24],
  range: [40, 52, 63, 68, 60, 48, 36, 32, 41, 55, 66, 69, 58, 45, 34, 31, 43, 56, 67, 68, 57, 44, 35, 38],
  "candles-basic": [40, 44, 42, 47, 51, 49, 55, 53, 50, 46, 48, 52],
};

function rand(i: number) {
  const x = Math.sin(i * 12.9898) * 43758.5453;
  return x - Math.floor(x);
}

function build(path: number[]): Candle[] {
  return path.slice(1).map((c, i) => {
    const o = path[i];
    const body = Math.abs(c - o);
    const h = Math.max(o, c) + 1 + rand(i) * (2 + body * 0.3);
    const l = Math.min(o, c) - 1 - rand(i + 50) * (2 + body * 0.3);
    return { o, h, l, c };
  });
}

export function IllustrativeChart({ preset }: { preset: string }) {
  const path = PATHS[preset];
  if (!path) return null;
  const candles = build(path);
  if (preset === "candles-basic") candles[6] = { ...candles[6], h: candles[6].h + 14 };
  const W = 640;
  const H = 300;
  const padX = 30;
  const top = 20;
  const bottom = 260;
  const vals = candles.flatMap((k) => [k.h, k.l]);
  const min = Math.min(...vals) - 3;
  const max = Math.max(...vals) + 3;
  const y = (v: number) => bottom - ((v - min) / (max - min)) * (bottom - top);
  const step = (W - padX * 2) / candles.length;
  const cx = (i: number) => padX + step * i + step / 2;
  const bw = Math.max(6, step * 0.55);

  const lows = (idx: number[]) => idx.map((i) => [cx(i), y(candles[i].l)] as const);
  const highs = (idx: number[]) => idx.map((i) => [cx(i), y(candles[i].h)] as const);

  let overlay: React.ReactNode = null;
  if (preset === "uptrend") {
    const pts = lows([5, 10, 15, 20]);
    const [a, , , d] = pts;
    overlay = (
      <g>
        <line x1={a[0]} y1={a[1] + 4} x2={d[0] + 30} y2={d[1] + 4 - ((d[1] - a[1]) / (d[0] - a[0])) * -30} stroke="var(--success)" strokeWidth={2} strokeDasharray="6 5" />
        {pts.map(([px, py], i) => (
          <g key={i}>
            <circle cx={px} cy={py + 4} r={5} fill="var(--success)" />
            <text x={px} y={py + 22} fontSize={11} fontWeight={700} textAnchor="middle" fill="var(--success)">HL</text>
          </g>
        ))}
      </g>
    );
  } else if (preset === "downtrend") {
    const pts = highs([4, 10, 15, 20]);
    overlay = (
      <g>
        {pts.map(([px, py], i) => (
          <g key={i}>
            <circle cx={px} cy={py - 4} r={5} fill="var(--danger)" />
            <text x={px} y={py - 16} fontSize={11} fontWeight={700} textAnchor="middle" fill="var(--danger)">LH</text>
          </g>
        ))}
      </g>
    );
  } else if (preset === "range") {
    const res = Math.max(...candles.map((k) => k.h)) - 1.5;
    const sup = Math.min(...candles.map((k) => k.l)) + 1.5;
    overlay = (
      <g>
        <rect x={padX} y={y(res) - 6} width={W - padX * 2} height={12} fill="var(--danger)" opacity={0.12} />
        <line x1={padX} x2={W - padX} y1={y(res)} y2={y(res)} stroke="var(--danger)" strokeWidth={2} strokeDasharray="6 5" />
        <text x={W - padX} y={y(res) - 12} fontSize={11} fontWeight={700} textAnchor="end" fill="var(--danger)">Resistance (ceiling)</text>
        <rect x={padX} y={y(sup) - 6} width={W - padX * 2} height={12} fill="var(--success)" opacity={0.12} />
        <line x1={padX} x2={W - padX} y1={y(sup)} y2={y(sup)} stroke="var(--success)" strokeWidth={2} strokeDasharray="6 5" />
        <text x={W - padX} y={y(sup) + 20} fontSize={11} fontWeight={700} textAnchor="end" fill="var(--success)">Support (floor)</text>
      </g>
    );
  } else if (preset === "candles-basic") {
    const k = candles[6];
    overlay = (
      <g>
        <line x1={cx(6) + 8} y1={y(k.h) + 4} x2={cx(6) + 60} y2={y(k.h) - 6} stroke="var(--fg-muted)" />
        <text x={cx(6) + 64} y={y(k.h) - 6} fontSize={12} fontWeight={700} fill="var(--fg)">Long upper wick: higher prices rejected</text>
      </g>
    );
  }

  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Illustrative ${preset} candlestick chart`} className="h-auto w-full">
      {[0.25, 0.5, 0.75].map((f) => (
        <line key={f} x1={padX} x2={W - padX} y1={top + (bottom - top) * f} y2={top + (bottom - top) * f} stroke="var(--border)" strokeDasharray="2 6" />
      ))}
      {candles.map((k, i) => {
        const up = k.c >= k.o;
        const color = up ? "var(--success)" : "var(--danger)";
        const yt = y(Math.max(k.o, k.c));
        const yb = y(Math.min(k.o, k.c));
        return (
          <g key={i}>
            <line x1={cx(i)} x2={cx(i)} y1={y(k.h)} y2={y(k.l)} stroke={color} strokeWidth={1.6} />
            <rect x={cx(i) - bw / 2} y={yt} width={bw} height={Math.max(2, yb - yt)} rx={1.5} fill={color} />
          </g>
        );
      })}
      {overlay}
      <text x={padX} y={H - 12} fontSize={11} fill="var(--fg-subtle)">Illustration · not real market data</text>
    </svg>
  );
}
