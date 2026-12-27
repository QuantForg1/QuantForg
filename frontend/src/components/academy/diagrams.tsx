/* Original teaching diagrams for the Academy. Pure SVG, theme-aware. */
import type { ReactNode } from "react";

const FG = "var(--fg)";
const MUTED = "var(--fg-muted)";
const SUB = "var(--fg-subtle)";
const ACC = "var(--accent)";
const UP = "var(--success)";
const DOWN = "var(--danger)";
const LINE = "var(--border)";
const CARD = "var(--surface-2)";

type P = Record<string, unknown>;

function Frame({ w = 640, h = 300, children, label }: { w?: number; h?: number; children: ReactNode; label: string }) {
  return (
    <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label} className="h-auto w-full" style={{ fontFamily: "inherit" }}>
      {children}
    </svg>
  );
}

function T({ x, y, children, size = 14, fill = FG, weight = 500, anchor = "middle" }: { x: number; y: number; children: ReactNode; size?: number; fill?: string; weight?: number; anchor?: "start" | "middle" | "end" }) {
  return (
    <text x={x} y={y} fontSize={size} fill={fill} fontWeight={weight} textAnchor={anchor} dominantBaseline="middle">
      {children}
    </text>
  );
}

function Box({ x, y, w, h, stroke = LINE, fill = CARD, r = 10 }: { x: number; y: number; w: number; h: number; stroke?: string; fill?: string; r?: number }) {
  return <rect x={x} y={y} width={w} height={h} rx={r} fill={fill} stroke={stroke} strokeWidth={1.5} />;
}

function Arrow({ x1, y1, x2, y2, color = MUTED }: { x1: number; y1: number; x2: number; y2: number; color?: string }) {
  const a = Math.atan2(y2 - y1, x2 - x1);
  const hx = x2 - 9 * Math.cos(a - 0.45);
  const hy = y2 - 9 * Math.sin(a - 0.45);
  const kx = x2 - 9 * Math.cos(a + 0.45);
  const ky = y2 - 9 * Math.sin(a + 0.45);
  return (
    <g stroke={color} strokeWidth={2} fill="none" strokeLinecap="round">
      <line x1={x1} y1={y1} x2={x2} y2={y2} />
      <polyline points={`${hx},${hy} ${x2},${y2} ${kx},${ky}`} />
    </g>
  );
}

function FxTurnover() {
  const data = [
    ["2016", 5.1],
    ["2019", 6.6],
    ["2022", 7.5],
    ["2025", 9.6],
  ] as const;
  const max = 10;
  return (
    <Frame label="FX turnover bar chart" h={280}>
      {[0, 2, 4, 6, 8, 10].map((v) => (
        <g key={v}>
          <line x1={70} x2={610} y1={240 - v * 20} y2={240 - v * 20} stroke={LINE} strokeDasharray={v ? "3 5" : undefined} />
          <T x={58} y={240 - v * 20} size={11} fill={SUB} anchor="end">${v}T</T>
        </g>
      ))}
      {data.map(([year, v], i) => {
        const x = 110 + i * 130;
        const hgt = (v / max) * 200;
        return (
          <g key={year}>
            <rect x={x} y={240 - hgt} width={70} height={hgt} rx={6} fill={i === 3 ? ACC : "var(--accent)"} opacity={i === 3 ? 1 : 0.45} />
            <T x={x + 35} y={240 - hgt - 14} weight={700}>${v}T</T>
            <T x={x + 35} y={258} size={12} fill={MUTED}>{year}</T>
          </g>
        );
      })}
      <T x={340} y={20} size={12} fill={SUB}>Average daily turnover, April of each survey year (BIS)</T>
    </Frame>
  );
}

function SupplyDemand() {
  return (
    <Frame label="Supply and demand moves price" h={260}>
      <Box x={30} y={60} w={170} h={140} stroke={UP} />
      <T x={115} y={90} weight={700} fill={UP}>Buyers</T>
      {[0, 1, 2, 3, 4].map((i) => <circle key={i} cx={70 + i * 22} cy={135} r={8} fill={UP} opacity={0.75} />)}
      {[0, 1, 2].map((i) => <circle key={i} cx={92 + i * 22} cy={165} r={8} fill={UP} opacity={0.75} />)}
      <T x={115} y={190} size={12} fill={MUTED}>more demand</T>
      <Box x={440} y={60} w={170} h={140} stroke={DOWN} />
      <T x={525} y={90} weight={700} fill={DOWN}>Sellers</T>
      {[0, 1, 2].map((i) => <circle key={i} cx={503 + i * 22} cy={140} r={8} fill={DOWN} opacity={0.75} />)}
      <T x={525} y={190} size={12} fill={MUTED}>less supply</T>
      <Box x={250} y={85} w={140} h={90} stroke={ACC} />
      <T x={320} y={112} size={12} fill={MUTED}>EUR/USD</T>
      <T x={320} y={142} size={22} weight={700}>1.0850 ↑</T>
      <Arrow x1={205} y1={130} x2={245} y2={130} color={UP} />
      <Arrow x1={435} y1={130} x2={395} y2={130} color={DOWN} />
      <T x={320} y={230} size={12} fill={SUB}>When buyers outnumber sellers, price rises until enough sellers appear.</T>
    </Frame>
  );
}

function MarketTiers() {
  const tiers = [
    ["Major dealing banks", "interbank market"],
    ["Institutions & electronic platforms", "funds, corporates, ECNs"],
    ["Brokers", "prices and access for clients"],
    ["Retail traders", "you trade here"],
  ];
  return (
    <Frame label="Layers of the FX market" h={300}>
      {tiers.map(([a, b], i) => {
        const w = 220 + i * 110;
        const x = 320 - w / 2;
        const y = 20 + i * 68;
        return (
          <g key={a}>
            <rect x={x} y={y} width={w} height={56} rx={10} fill={i === 3 ? "color-mix(in srgb, var(--accent) 22%, transparent)" : CARD} stroke={i === 3 ? ACC : LINE} strokeWidth={1.5} />
            <T x={320} y={y + 21} weight={700}>{a}</T>
            <T x={320} y={y + 40} size={11} fill={MUTED}>{b}</T>
          </g>
        );
      })}
    </Frame>
  );
}

function OrderFlow() {
  const nodes = [
    [20, "You", "MT5 platform"],
    [240, "Broker", "server & risk checks"],
    [460, "Liquidity", "banks & providers"],
  ] as const;
  return (
    <Frame label="Order flow" h={220}>
      {nodes.map(([x, a, b]) => (
        <g key={a}>
          <Box x={x} y={50} w={160} h={80} />
          <T x={x + 80} y={80} weight={700}>{a}</T>
          <T x={x + 80} y={104} size={11} fill={MUTED}>{b}</T>
        </g>
      ))}
      <Arrow x1={184} y1={78} x2={236} y2={78} color={ACC} />
      <Arrow x1={404} y1={78} x2={456} y2={78} color={ACC} />
      <Arrow x1={456} y1={104} x2={404} y2={104} color={UP} />
      <Arrow x1={236} y1={104} x2={184} y2={104} color={UP} />
      <T x={320} y={160} size={12} fill={ACC}>→ order</T>
      <T x={320} y={182} size={12} fill={UP}>← fill confirmation (price may differ: slippage)</T>
    </Frame>
  );
}

function LongShort() {
  const panel = (x: number, long: boolean) => {
    const pts = long ? "20,150 70,120 110,135 160,90 210,60" : "20,60 70,95 110,80 160,125 210,150";
    return (
      <g transform={`translate(${x},20)`}>
        <Box x={0} y={0} w={280} h={220} />
        <T x={140} y={22} weight={700} fill={long ? UP : DOWN}>{long ? "Long (buy)" : "Short (sell)"}</T>
        <g transform="translate(30,25)">
          <polyline points={pts} fill="none" stroke={long ? UP : DOWN} strokeWidth={3} strokeLinejoin="round" />
          <circle cx={20} cy={long ? 150 : 60} r={6} fill={FG} />
          <circle cx={210} cy={long ? 60 : 150} r={6} fill={long ? UP : DOWN} />
          <T x={30} y={long ? 172 : 40} size={11} fill={MUTED} anchor="start">entry</T>
          <T x={210} y={long ? 40 : 172} size={11} fill={MUTED}>exit</T>
        </g>
        <T x={140} y={205} size={12} fill={MUTED}>{long ? "profit = exit − entry" : "profit = entry − exit"}</T>
      </g>
    );
  };
  return (
    <Frame label="Long and short positions" h={260}>
      {panel(20, true)}
      {panel(340, false)}
    </Frame>
  );
}

function CurrencyPair({ base = "EUR", quote = "USD", price = "1.0850" }: P) {
  return (
    <Frame label="Currency pair structure" h={260}>
      <Box x={70} y={70} w={150} h={90} stroke={ACC} />
      <T x={145} y={115} size={34} weight={800}>{String(base)}</T>
      <T x={250} y={115} size={34} fill={MUTED}>/</T>
      <Box x={280} y={70} w={150} h={90} />
      <T x={355} y={115} size={34} weight={800}>{String(quote)}</T>
      <T x={460} y={115} size={34} fill={MUTED}>=</T>
      <T x={545} y={115} size={30} weight={800} fill={ACC}>{String(price)}</T>
      <T x={145} y={185} size={12} fill={ACC} weight={700}>BASE currency</T>
      <T x={145} y={204} size={11} fill={MUTED}>the one you buy or sell</T>
      <T x={355} y={185} size={12} weight={700}>QUOTE currency</T>
      <T x={355} y={204} size={11} fill={MUTED}>the price is in this</T>
      <T x={545} y={185} size={12} weight={700}>PRICE</T>
      <T x={545} y={204} size={11} fill={MUTED}>{`${String(quote)} per 1 ${String(base)}`}</T>
      <T x={320} y={36} size={13} fill={SUB}>{`“One ${String(base)} costs ${String(price)} ${String(quote)}”`}</T>
    </Frame>
  );
}

function PairGroups() {
  const cols = [
    ["Majors", "with USD, most liquid", ["EUR/USD", "USD/JPY", "GBP/USD", "USD/CHF", "AUD/USD", "USD/CAD"], ACC],
    ["Minors (crosses)", "two majors, no USD", ["EUR/GBP", "EUR/JPY", "GBP/JPY", "AUD/NZD", "EUR/CHF", "CAD/JPY"], "var(--fg)"],
    ["Exotics", "with an emerging-market currency", ["USD/ZAR", "USD/TRY", "USD/MXN", "USD/KES", "EUR/PLN", "USD/SGD"], "var(--warning)"],
  ] as const;
  return (
    <Frame label="Currency pair groups" h={300}>
      {cols.map(([t, s, items, c], i) => (
        <g key={t} transform={`translate(${15 + i * 210},10)`}>
          <Box x={0} y={0} w={190} h={280} />
          <T x={95} y={26} weight={700} fill={c}>{t}</T>
          <T x={95} y={46} size={10.5} fill={MUTED}>{s}</T>
          {items.map((it, j) => (
            <g key={it}>
              <rect x={30} y={64 + j * 34} width={130} height={26} rx={13} fill="transparent" stroke={c} strokeOpacity={0.5} />
              <T x={95} y={77 + j * 34} size={13} weight={600}>{it}</T>
            </g>
          ))}
        </g>
      ))}
    </Frame>
  );
}

function BidAsk({ bid = "1.08500", ask = "1.08512" }: P) {
  return (
    <Frame label="Bid and ask" h={240}>
      <T x={320} y={26} size={13} fill={SUB}>EUR/USD</T>
      <Box x={60} y={50} w={220} h={110} stroke={DOWN} />
      <T x={170} y={74} size={12} fill={DOWN} weight={700}>BID · you SELL here</T>
      <T x={170} y={115} size={30} weight={800}>{String(bid)}</T>
      <Box x={360} y={50} w={220} h={110} stroke={UP} />
      <T x={470} y={74} size={12} fill={UP} weight={700}>ASK · you BUY here</T>
      <T x={470} y={115} size={30} weight={800}>{String(ask)}</T>
      <line x1={285} x2={355} y1={105} y2={105} stroke={ACC} strokeWidth={2} strokeDasharray="4 4" />
      <T x={320} y={190} weight={700} fill={ACC}>Spread = ask − bid</T>
      <T x={320} y={214} size={12} fill={MUTED}>{`${String(ask)} − ${String(bid)} = 1.2 pips, a cost on every trade`}</T>
    </Frame>
  );
}

function PipDigits() {
  const digits = (s: string, pipIdx: number, x0: number, y: number) =>
    s.split("").map((ch, i) => {
      const x = x0 + i * 34;
      const pip = i === pipIdx;
      const pipette = i === pipIdx + 1;
      return (
        <g key={i}>
          {pip || pipette ? <rect x={x - 15} y={y - 24} width={30} height={46} rx={6} fill={pip ? "color-mix(in srgb, var(--accent) 30%, transparent)" : "color-mix(in srgb, var(--warning) 22%, transparent)"} /> : null}
          <T x={x} y={y} size={34} weight={800} fill={pip ? ACC : pipette ? "var(--warning)" : FG}>{ch}</T>
        </g>
      );
    });
  return (
    <Frame label="Pip and pipette digits" h={280}>
      <T x={120} y={60} size={13} fill={MUTED} anchor="start">EUR/USD</T>
      {digits("1.08503", 5, 250, 60)}
      <T x={120} y={150} size={13} fill={MUTED} anchor="start">USD/JPY</T>
      {digits("150.123", 5, 250, 150)}
      <rect x={160} y={215} width={14} height={14} rx={3} fill="color-mix(in srgb, var(--accent) 30%, transparent)" />
      <T x={182} y={222} size={12} anchor="start">pip (0.0001, or 0.01 for JPY pairs)</T>
      <rect x={160} y={243} width={14} height={14} rx={3} fill="color-mix(in srgb, var(--warning) 22%, transparent)" />
      <T x={182} y={250} size={12} anchor="start">pipette (1/10 of a pip)</T>
    </Frame>
  );
}

function PipValueTable() {
  const rows = [
    ["Standard (1.00)", "$10", "$100"],
    ["Mini (0.10)", "$1", "$10"],
    ["Micro (0.01)", "$0.10", "$1"],
  ];
  return (
    <Frame label="Pip value table" h={240}>
      <Box x={40} y={20} w={560} h={200} />
      <T x={150} y={50} weight={700} fill={MUTED}>Position size</T>
      <T x={350} y={50} weight={700} fill={MUTED}>EUR/USD: 1 pip</T>
      <T x={510} y={50} weight={700} fill={MUTED}>Gold: $1 move</T>
      <line x1={60} x2={580} y1={70} y2={70} stroke={LINE} />
      {rows.map(([a, b, c], i) => (
        <g key={a}>
          <T x={150} y={100 + i * 42}>{a}</T>
          <T x={350} y={100 + i * 42} size={18} weight={800} fill={ACC}>{b}</T>
          <T x={510} y={100 + i * 42} size={18} weight={800} fill="var(--warning)">{c}</T>
        </g>
      ))}
    </Frame>
  );
}

function LotSizes() {
  const lots = [
    ["Standard", "100,000", 1, "1.00"],
    ["Mini", "10,000", 0.1, "0.10"],
    ["Micro", "1,000", 0.01, "0.01"],
    ["Nano", "100", 0.001, "0.001"],
  ] as const;
  return (
    <Frame label="Lot sizes" h={260}>
      {lots.map(([name, units, f, vol], i) => {
        const y = 30 + i * 56;
        const w = Math.max(6, 330 * f);
        return (
          <g key={name}>
            <T x={20} y={y + 14} anchor="start" weight={700}>{name}</T>
            <T x={20} y={y + 34} anchor="start" size={11} fill={MUTED}>{`MT5 volume ${vol}`}</T>
            <rect x={160} y={y + 6} width={w} height={30} rx={6} fill={ACC} opacity={1 - i * 0.18} />
            <T x={170 + w} y={y + 21} anchor="start" weight={700}>{`${units} units`}</T>
          </g>
        );
      })}
    </Frame>
  );
}

function LeverageMargin() {
  return (
    <Frame label="Leverage and margin" h={240}>
      <T x={320} y={26} size={13} fill={SUB}>1 lot EUR/USD at 1.0850 with 1:30 leverage</T>
      <rect x={40} y={60} width={560} height={56} rx={10} fill={CARD} stroke={LINE} />
      <rect x={40} y={60} width={560 / 30} height={56} rx={6} fill={ACC} />
      <T x={330} y={88} weight={700}>Position value $108,500</T>
      <line x1={49} x2={49} y1={120} y2={150} stroke={ACC} strokeWidth={2} />
      <T x={60} y={160} anchor="start" weight={700} fill={ACC}>Margin from your account: $3,617 (1/30)</T>
      <T x={60} y={190} anchor="start" size={12} fill={MUTED}>A 1% move in EUR/USD = $1,085 ≈ 30% of that margin.</T>
      <T x={60} y={212} anchor="start" size={12} fill={MUTED}>Leverage magnifies gains and losses; size from your stop, not your margin.</T>
    </Frame>
  );
}

function Sessions() {
  const x = (h: number) => 70 + h * 22;
  const rows = [
    ["Sydney", 21, 30, "#a78bfa"],
    ["Tokyo", 0, 9, "#38bdf8"],
    ["London", 8, 17, "#22d3ee"],
    ["New York", 13, 22, "#34d399"],
  ] as const;
  return (
    <Frame label="Trading sessions timeline" w={640} h={290}>
      {[0, 3, 6, 9, 12, 15, 18, 21, 24].map((h) => (
        <g key={h}>
          <line x1={x(h)} x2={x(h)} y1={30} y2={232} stroke={LINE} strokeDasharray="2 5" />
          <T x={x(h)} y={248} size={11} fill={SUB}>{`${String(h % 24).padStart(2, "0")}:00`}</T>
        </g>
      ))}
      <rect x={x(13)} y={30} width={x(17) - x(13)} height={202} fill="color-mix(in srgb, var(--accent) 14%, transparent)" />
      <T x={(x(13) + x(17)) / 2} y={20} size={11} fill={ACC} weight={700}>London–NY overlap</T>
      {rows.map(([name, a, b, c], i) => {
        const y = 50 + i * 46;
        const seg = (s: number, e: number, k: string) => (
          <rect key={k} x={x(s)} y={y} width={x(e) - x(s)} height={28} rx={7} fill={c} opacity={0.85} />
        );
        return (
          <g key={name}>
            <T x={62} y={y + 14} anchor="end" size={12} weight={700}>{name}</T>
            {b > 24 ? [seg(a, 24, "a"), seg(0, b - 24, "b")] : seg(a, b, "a")}
          </g>
        );
      })}
      <T x={320} y={274} size={11} fill={SUB}>UTC, northern winter. Subtract one hour for London and New York in summer.</T>
    </Frame>
  );
}

function Participants() {
  const items = [
    ["Central banks", "policy & reserves"],
    ["Dealing banks", "make markets"],
    ["Asset managers", "invest abroad"],
    ["Hedge funds", "speculate"],
    ["Corporations", "trade & hedge"],
    ["Retail traders", "speculate via brokers"],
  ];
  return (
    <Frame label="Market participants" h={320}>
      <circle cx={320} cy={160} r={58} fill="color-mix(in srgb, var(--accent) 18%, transparent)" stroke={ACC} strokeWidth={2} />
      <T x={320} y={152} weight={800}>FX market</T>
      <T x={320} y={172} size={11} fill={MUTED}>$9.6T / day</T>
      {items.map(([a, b], i) => {
        const ang = (i / items.length) * Math.PI * 2 - Math.PI / 2;
        const cx = 320 + Math.cos(ang) * 210;
        const cy = 160 + Math.sin(ang) * 118;
        return (
          <g key={a}>
            <line x1={320 + Math.cos(ang) * 60} y1={160 + Math.sin(ang) * 60} x2={cx - Math.cos(ang) * 20} y2={cy - Math.sin(ang) * 20} stroke={LINE} strokeWidth={1.5} />
            <rect x={cx - 72} y={cy - 22} width={144} height={44} rx={10} fill={CARD} stroke={i === 5 ? ACC : LINE} strokeWidth={1.5} />
            <T x={cx} y={cy - 6} size={12} weight={700}>{a}</T>
            <T x={cx} y={cy + 11} size={10.5} fill={MUTED}>{b}</T>
          </g>
        );
      })}
    </Frame>
  );
}

function TrendTypes() {
  const panel = (x: number, title: string, pts: string, color: string, labels: [number, number, string][]) => (
    <g transform={`translate(${x},10)`}>
      <Box x={0} y={0} w={196} h={250} />
      <T x={98} y={22} weight={700} fill={color}>{title}</T>
      <polyline points={pts} fill="none" stroke={color} strokeWidth={2.5} strokeLinejoin="round" />
      {labels.map(([lx, ly, t]) => (
        <T key={`${lx}${ly}`} x={lx} y={ly} size={10.5} weight={700} fill={MUTED}>{t}</T>
      ))}
    </g>
  );
  return (
    <Frame label="Uptrend, downtrend and range" h={270}>
      {panel(12, "Uptrend", "16,215 50,170 75,190 110,130 135,152 170,90 185,100", UP, [[110, 118, "HH"], [75, 204, "HL"], [135, 166, "HL"], [170, 78, "HH"]])}
      {panel(222, "Downtrend", "16,60 50,110 75,90 110,150 135,128 170,190 185,180", DOWN, [[75, 76, "LH"], [110, 164, "LL"], [135, 114, "LH"], [170, 204, "LL"]])}
      {panel(432, "Range", "16,160 45,80 75,160 105,82 135,158 165,80 185,120", "var(--warning)", [[98, 66, "resistance"], [98, 176, "support"]])}
      <line x1={448} x2={612} y1={78} y2={78} stroke="var(--warning)" strokeDasharray="5 4" />
      <line x1={448} x2={612} y1={170} y2={170} stroke="var(--warning)" strokeDasharray="5 4" />
    </Frame>
  );
}

function CandleAnatomy() {
  const candle = (x: number, bull: boolean) => {
    const c = bull ? UP : DOWN;
    return (
      <g transform={`translate(${x},0)`}>
        <line x1={60} x2={60} y1={30} y2={250} stroke={c} strokeWidth={3} />
        <rect x={30} y={80} width={60} height={120} rx={4} fill={c} />
        <T x={60} y={18} size={12} weight={700} fill={c}>{bull ? "Bullish" : "Bearish"}</T>
        <line x1={95} x2={140} y1={30} y2={30} stroke={LINE} />
        <T x={145} y={30} size={12} anchor="start">High</T>
        <line x1={95} x2={140} y1={80} y2={80} stroke={LINE} />
        <T x={145} y={80} size={12} anchor="start" weight={700}>{bull ? "Close" : "Open"}</T>
        <line x1={95} x2={140} y1={200} y2={200} stroke={LINE} />
        <T x={145} y={200} size={12} anchor="start" weight={700}>{bull ? "Open" : "Close"}</T>
        <line x1={95} x2={140} y1={250} y2={250} stroke={LINE} />
        <T x={145} y={250} size={12} anchor="start">Low</T>
        <T x={22} y={140} size={11} fill={MUTED} anchor="end">body</T>
        <T x={52} y={55} size={11} fill={MUTED} anchor="end">wick</T>
      </g>
    );
  };
  return (
    <Frame label="Candle anatomy" h={270}>
      {candle(80, true)}
      {candle(360, false)}
    </Frame>
  );
}

function OrderTypes() {
  const y = (v: number) => 150 - v;
  return (
    <Frame label="Pending order types" h={300}>
      <line x1={120} x2={520} y1={150} y2={150} stroke={ACC} strokeWidth={2.5} />
      <T x={110} y={150} anchor="end" weight={700} fill={ACC}>Current price</T>
      <line x1={120} x2={520} y1={y(80)} y2={y(80)} stroke={LINE} strokeDasharray="5 4" />
      <line x1={120} x2={520} y1={y(-80)} y2={y(-80)} stroke={LINE} strokeDasharray="5 4" />
      <rect x={160} y={y(80) - 22} width={150} height={44} rx={10} fill={CARD} stroke={UP} />
      <T x={235} y={y(80) - 6} weight={700} fill={UP}>Buy stop</T>
      <T x={235} y={y(80) + 11} size={10.5} fill={MUTED}>buy on a breakout up</T>
      <rect x={340} y={y(80) - 22} width={150} height={44} rx={10} fill={CARD} stroke={DOWN} />
      <T x={415} y={y(80) - 6} weight={700} fill={DOWN}>Sell limit</T>
      <T x={415} y={y(80) + 11} size={10.5} fill={MUTED}>sell higher than now</T>
      <rect x={160} y={y(-80) - 22} width={150} height={44} rx={10} fill={CARD} stroke={UP} />
      <T x={235} y={y(-80) - 6} weight={700} fill={UP}>Buy limit</T>
      <T x={235} y={y(-80) + 11} size={10.5} fill={MUTED}>buy cheaper than now</T>
      <rect x={340} y={y(-80) - 22} width={150} height={44} rx={10} fill={CARD} stroke={DOWN} />
      <T x={415} y={y(-80) - 6} weight={700} fill={DOWN}>Sell stop</T>
      <T x={415} y={y(-80) + 11} size={10.5} fill={MUTED}>sell on a breakdown</T>
      <T x={560} y={y(80)} anchor="start" size={11} fill={SUB}>above</T>
      <T x={560} y={y(-80)} anchor="start" size={11} fill={SUB}>below</T>
    </Frame>
  );
}

function BrokerModels() {
  const col = (x: number, title: string, note: string, kids: ReactNode) => (
    <g>
      <Box x={x} y={20} w={190} h={230} />
      <T x={x + 95} y={44} weight={700}>{title}</T>
      {kids}
      <T x={x + 95} y={232} size={10.5} fill={MUTED}>{note}</T>
    </g>
  );
  const node = (x: number, y: number, label: string, stroke = LINE) => (
    <g>
      <rect x={x - 55} y={y - 16} width={110} height={32} rx={8} fill={CARD} stroke={stroke} strokeWidth={1.5} />
      <T x={x} y={y} size={12} weight={600}>{label}</T>
    </g>
  );
  return (
    <Frame label="Broker execution models" h={270}>
      {col(10, "Market maker", "broker takes the other side",
        <g>
          {node(105, 90, "You", ACC)}
          <Arrow x1={105} y1={108} x2={105} y2={150} color={ACC} />
          {node(105, 170, "Broker (dealer)")}
        </g>)}
      {col(225, "STP / agency", "orders passed to providers",
        <g>
          {node(320, 76, "You", ACC)}
          <Arrow x1={320} y1={93} x2={320} y2={114} color={ACC} />
          {node(320, 132, "Broker")}
          <Arrow x1={320} y1={149} x2={320} y2={170} color={ACC} />
          {node(320, 188, "Liquidity providers")}
        </g>)}
      {col(440, "ECN", "many participants’ prices meet",
        <g>
          {node(535, 80, "You", ACC)}
          <Arrow x1={535} y1={97} x2={535} y2={122} color={ACC} />
          <circle cx={535} cy={165} r={38} fill={CARD} stroke={ACC} strokeWidth={1.5} />
          <T x={535} y={160} size={12} weight={700}>Network</T>
          <T x={535} y={177} size={10} fill={MUTED}>banks, funds, traders</T>
        </g>)}
    </Frame>
  );
}

function CostStack() {
  const rows = [
    ["Standard account", [["Spread 1.2 pips", 12, ACC]], "$12"],
    ["Raw / ECN account", [["0.2", 2, ACC], ["Commission", 7, "var(--warning, #f59e0b)"]], "$9"],
  ] as const;
  const scale = 26;
  return (
    <Frame label="Cost of one round-trip standard lot" h={210}>
      <T x={320} y={20} size={12} fill={SUB}>Example: 1.00 lot EUR/USD, opened and closed (round trip)</T>
      {rows.map(([name, parts, total], i) => {
        const y = 50 + i * 70;
        let x = 190;
        return (
          <g key={name}>
            <T x={20} y={y + 18} anchor="start" weight={700}>{name}</T>
            {parts.map(([label, v, color]) => {
              const w = v * scale;
              const el = (
                <g key={label}>
                  <rect x={x} y={y} width={w} height={36} rx={6} fill={color} opacity={0.85} />
                  <T x={x + w / 2} y={y + 18} size={11} weight={700} fill="#04121c">{label}</T>
                </g>
              );
              x += w + 4;
              return el;
            })}
            <T x={x + 10} y={y + 18} anchor="start" weight={700}>{total}</T>
          </g>
        );
      })}
      <T x={320} y={196} size={11} fill={MUTED}>Illustrative numbers. Check your broker’s live spreads and commission.</T>
    </Frame>
  );
}

function MarginLadder() {
  const levels = [
    [40, "300%+", "Comfortable: plenty of free margin", UP],
    [110, "100%", "Margin call (common level): no new trades", "var(--warning, #f59e0b)"],
    [180, "50%", "Stop out: broker starts closing positions", DOWN],
    [240, "0%", "Equity gone", SUB],
  ] as const;
  return (
    <Frame label="Margin level ladder" h={270}>
      <defs>
        <linearGradient id="ml" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="var(--success)" />
          <stop offset="0.5" stopColor="var(--warning, #f59e0b)" />
          <stop offset="1" stopColor="var(--danger)" />
        </linearGradient>
      </defs>
      <rect x={120} y={30} width={26} height={220} rx={8} fill="url(#ml)" opacity={0.85} />
      <T x={133} y={16} size={11} fill={SUB}>Margin level</T>
      {levels.map(([y, lv, text, color]) => (
        <g key={lv}>
          <line x1={150} x2={200} y1={y} y2={y} stroke={color} strokeWidth={2} />
          <T x={110} y={y} anchor="end" weight={700} fill={color}>{lv}</T>
          <T x={210} y={y} anchor="start" size={13}>{text}</T>
        </g>
      ))}
      <T x={210} y={262} anchor="start" size={11} fill={MUTED}>Margin level = equity ÷ used margin × 100. Exact levels vary by broker.</T>
    </Frame>
  );
}

function Mt5Layout() {
  const pane = (x: number, y: number, w: number, h: number, title: string, sub: string, hl = false) => (
    <g>
      <rect x={x} y={y} width={w} height={h} rx={6} fill={hl ? "color-mix(in srgb, var(--accent) 16%, transparent)" : CARD} stroke={hl ? ACC : LINE} strokeWidth={1.5} />
      <T x={x + w / 2} y={sub ? y + h / 2 - 8 : y + h / 2} weight={700} size={13}>{title}</T>
      {sub ? <T x={x + w / 2} y={y + h / 2 + 11} size={10.5} fill={MUTED}>{sub}</T> : null}
    </g>
  );
  return (
    <Frame label="MetaTrader 5 window layout" h={300}>
      <rect x={10} y={10} width={620} height={280} rx={10} fill="none" stroke={LINE} strokeWidth={1.5} />
      {pane(20, 20, 600, 30, "Toolbar", "")}
      {pane(20, 58, 170, 110, "Market Watch", "symbols, bid & ask")}
      {pane(20, 176, 170, 66, "Navigator", "accounts, indicators, EAs")}
      {pane(198, 58, 422, 184, "Chart", "price, indicators, trade levels", true)}
      {pane(20, 250, 600, 32, "Toolbox: Trade · History · Journal", "")}
    </Frame>
  );
}

function RecoveryGain() {
  const data = [
    [10, 11.1],
    [20, 25],
    [30, 42.9],
    [50, 100],
    [75, 300],
    [90, 900],
  ] as const;
  const h = (v: number) => (Math.log10(1 + v) / Math.log10(1001)) * 190;
  return (
    <Frame label="Gain needed to recover a loss" h={290}>
      <T x={320} y={18} size={12} fill={SUB}>Loss (red) and the gain needed to get back to the start (green)</T>
      {data.map(([loss, gain], i) => {
        const x = 50 + i * 95;
        return (
          <g key={loss}>
            <rect x={x} y={240 - h(loss)} width={30} height={h(loss)} rx={4} fill={DOWN} opacity={0.85} />
            <rect x={x + 34} y={240 - h(gain)} width={30} height={h(gain)} rx={4} fill={UP} opacity={0.85} />
            <T x={x + 15} y={(loss >= 50 ? 232 : 220) - h(loss)} size={10} weight={700} fill={DOWN}>−{loss}%</T>
            <T x={x + 49} y={232 - h(gain)} size={10} weight={700} fill={UP}>+{gain}%</T>
            <T x={x + 32} y={258} size={11} fill={MUTED}>lose {loss}%</T>
          </g>
        );
      })}
      <line x1={40} x2={610} y1={240} y2={240} stroke={LINE} />
      <T x={320} y={280} size={11} fill={MUTED}>Needed gain = loss ÷ what is left. Bar heights use a log scale.</T>
    </Frame>
  );
}

function SrFlip() {
  const pts = "30,220 90,170 130,190 190,120 230,140 280,80 330,115 380,118 430,90 480,120 520,118 570,70 610,60";
  return (
    <Frame label="Resistance becomes support" h={260}>
      <line x1={20} x2={620} y1={118} y2={118} stroke={ACC} strokeWidth={2} strokeDasharray="7 5" />
      <polyline points={pts} fill="none" stroke={FG} strokeWidth={2.5} strokeLinejoin="round" />
      <circle cx={190} cy={120} r={7} fill="none" stroke={DOWN} strokeWidth={2} />
      <circle cx={380} cy={118} r={7} fill="none" stroke={UP} strokeWidth={2} />
      <circle cx={520} cy={118} r={7} fill="none" stroke={UP} strokeWidth={2} />
      <T x={150} y={100} size={12} fill={DOWN}>acts as resistance</T>
      <T x={300} y={60} size={12} fill={FG}>breaks above</T>
      <T x={450} y={150} size={12} fill={UP}>retest holds as support</T>
      <T x={600} y={132} size={11} fill={ACC} anchor="end">key level</T>
      <T x={320} y={248} size={11} fill={MUTED}>Illustration. A broken level often changes role on the retest; it can also fail.</T>
    </Frame>
  );
}

function FibLevels() {
  const top = 40, bottom = 220;
  const lv = [[0, "0% (high 1.1000)"], [0.382, "38.2% (1.09236)"], [0.5, "50% (1.0900)"], [0.618, "61.8% (1.08764)"], [1, "100% (low 1.0800)"]] as const;
  return (
    <Frame label="Fibonacci retracement levels" h={260}>
      <polyline points={`60,${bottom} 240,${top} 330,${top + (bottom - top) * 0.6} 420,${top + 20}`} fill="none" stroke={FG} strokeWidth={2.5} />
      {lv.map(([f, label]) => {
        const y = top + (bottom - top) * f;
        const key = f === 0.5 || f === 0.618;
        return (
          <g key={label}>
            <line x1={240} x2={470} y1={y} y2={y} stroke={key ? ACC : LINE} strokeWidth={key ? 2 : 1.5} strokeDasharray={f === 0 || f === 1 ? undefined : "6 4"} />
            <T x={478} y={y} size={11} anchor="start" fill={key ? ACC : MUTED}>{label}</T>
          </g>
        );
      })}
      <T x={340} y={250} size={11} fill={MUTED}>Pullback often pauses near 38.2–61.8% (no guarantee)</T>
    </Frame>
  );
}

function MaCross() {
  const price = "20,200 70,190 120,205 170,180 220,160 270,150 320,120 370,125 420,95 470,100 520,75 570,80 620,60";
  const fast = "20,205 70,198 120,197 170,190 220,175 270,160 320,140 370,130 420,112 470,104 520,90 570,84 620,72";
  const slow = "20,190 70,191 120,193 170,192 220,188 270,180 320,170 370,158 420,146 470,134 520,122 570,110 620,98";
  return (
    <Frame label="Moving averages" h={250}>
      <polyline points={price} fill="none" stroke={MUTED} strokeWidth={1.5} />
      <polyline points={fast} fill="none" stroke={ACC} strokeWidth={2.5} />
      <polyline points={slow} fill="none" stroke="var(--warning, #f59e0b)" strokeWidth={2.5} />
      <circle cx={215} cy={178} r={8} fill="none" stroke={UP} strokeWidth={2} />
      <T x={215} y={225} size={12} fill={UP}>fast crosses above slow</T>
      <T x={30} y={30} anchor="start" size={12} fill={ACC} weight={700}>Fast MA (e.g. 20)</T>
      <T x={30} y={50} anchor="start" size={12} fill="var(--warning, #f59e0b)" weight={700}>Slow MA (e.g. 50)</T>
      <T x={30} y={70} anchor="start" size={12} fill={MUTED}>Price</T>
      <T x={330} y={244} size={11} fill={MUTED}>Illustration. Crosses lag price and give false signals in ranges.</T>
    </Frame>
  );
}

function RsiZones() {
  const y = (v: number) => 220 - v * 1.8;
  const rsi = [45, 52, 60, 68, 74, 72, 63, 55, 48, 40, 32, 27, 31, 42, 50];
  const pts = rsi.map((v, i) => `${40 + i * 40},${y(v)}`).join(" ");
  return (
    <Frame label="RSI zones" h={250}>
      <rect x={40} y={y(100)} width={560} height={y(70) - y(100)} fill={DOWN} opacity={0.1} />
      <rect x={40} y={y(30)} width={560} height={y(0) - y(30)} fill={UP} opacity={0.1} />
      {[70, 50, 30].map((v) => (
        <g key={v}>
          <line x1={40} x2={600} y1={y(v)} y2={y(v)} stroke={v === 50 ? LINE : v === 70 ? DOWN : UP} strokeDasharray="6 4" />
          <T x={32} y={y(v)} size={11} anchor="end" fill={MUTED}>{v}</T>
        </g>
      ))}
      <polyline points={pts} fill="none" stroke={ACC} strokeWidth={2.5} />
      <T x={600} y={y(85)} size={12} anchor="end" fill={DOWN}>overbought zone (above 70)</T>
      <T x={600} y={y(15)} size={12} anchor="end" fill={UP}>oversold zone (below 30)</T>
      <T x={320} y={242} size={11} fill={MUTED}>Illustration. In strong trends RSI can stay overbought or oversold for a long time.</T>
    </Frame>
  );
}

function MtfStack() {
  const rows = [
    ["Daily", "Direction", "Uptrend: higher highs and higher lows"],
    ["4-hour", "Zone", "Price pulls back to support / 50% retracement"],
    ["1-hour", "Trigger", "Bullish engulfing or break of minor high"],
  ] as const;
  return (
    <Frame label="Top-down multi-timeframe analysis" h={250}>
      {rows.map(([tf, role, text], i) => {
        const y = 20 + i * 76;
        return (
          <g key={tf}>
            <Box x={20 + i * 30} y={y} w={600 - i * 60} h={60} stroke={i === 2 ? ACC : LINE} />
            <T x={40 + i * 30} y={y + 22} anchor="start" weight={700}>{tf}</T>
            <T x={40 + i * 30} y={y + 42} anchor="start" size={11} fill={ACC}>{role}</T>
            <T x={160 + i * 30} y={y + 31} anchor="start" size={13}>{text}</T>
            {i < 2 ? <Arrow x1={320} y1={y + 61} x2={320} y2={y + 75} color={ACC} /> : null}
          </g>
        );
      })}
    </Frame>
  );
}

function CandlePatterns() {
  const c = (x: number, o: number, cl: number, hi: number, lo: number) => {
    const up = cl < o;
    return (
      <g>
        <line x1={x} x2={x} y1={hi} y2={lo} stroke={up ? UP : DOWN} strokeWidth={2} />
        <rect x={x - 11} y={Math.min(o, cl)} width={22} height={Math.max(3, Math.abs(cl - o))} rx={2} fill={up ? UP : DOWN} />
      </g>
    );
  };
  return (
    <Frame label="Common candlestick patterns" h={250}>
      {c(70, 150, 135, 130, 210)}
      <T x={70} y={232} size={12} weight={700}>Hammer</T>
      {c(185, 135, 150, 70, 155)}
      <T x={185} y={232} size={12} weight={700}>Shooting star</T>
      {c(300, 140, 141, 100, 185)}
      <T x={300} y={232} size={12} weight={700}>Doji</T>
      {c(400, 120, 150, 112, 158)}
      {c(435, 160, 100, 92, 166)}
      <T x={418} y={232} size={12} weight={700}>Bullish engulfing</T>
      {c(540, 165, 110, 100, 172)}
      {c(575, 125, 145, 118, 150)}
      <T x={558} y={232} size={12} weight={700}>Inside bar</T>
    </Frame>
  );
}

function ChartPatterns() {
  const panel = (x: number, title: string, pts: string, extra: ReactNode) => (
    <g>
      <Box x={x} y={20} w={190} h={200} />
      <T x={x + 95} y={42} weight={700} size={13}>{title}</T>
      <polyline points={pts} fill="none" stroke={FG} strokeWidth={2} strokeLinejoin="round" />
      {extra}
    </g>
  );
  return (
    <Frame label="Classic chart patterns" h={240}>
      {panel(10, "Double top", "25,190 60,90 90,140 125,92 160,150 190,200",
        <line x1={20} x2={195} y1={140} y2={140} stroke={DOWN} strokeDasharray="5 4" />)}
      {panel(225, "Head & shoulders", "240,190 265,120 285,150 320,75 350,150 375,122 400,200",
        <line x1={235} x2={410} y1={150} y2={150} stroke={DOWN} strokeDasharray="5 4" />)}
      {panel(440, "Bull flag", "455,200 480,90 500,105 515,95 535,112 550,102 570,120 600,60",
        <g><line x1={478} x2={572} y1={88} y2={110} stroke={ACC} strokeDasharray="4 4" /><line x1={498} x2={572} y1={107} y2={124} stroke={ACC} strokeDasharray="4 4" /></g>)}
      <T x={320} y={234} size={11} fill={MUTED}>Dashed line = neckline or channel. Patterns are confirmed only when price breaks it.</T>
    </Frame>
  );
}

function RateFlow() {
  const items = [
    ["Central bank raises rates", "or signals hikes"],
    ["Higher yields on that currency", "bonds and deposits pay more"],
    ["Capital flows in", "investors buy the currency"],
    ["Currency tends to strengthen", "if the move was not already expected"],
  ];
  return (
    <Frame label="How interest rates move currencies" h={300}>
      {items.map(([a, b], i) => {
        const y = 14 + i * 72;
        return (
          <g key={a}>
            <Box x={150} y={y} w={340} h={54} stroke={i === 3 ? ACC : LINE} />
            <T x={320} y={y + 21} weight={700}>{a}</T>
            <T x={320} y={y + 39} size={11} fill={MUTED}>{b}</T>
            {i < 3 ? <Arrow x1={320} y1={y + 55} x2={320} y2={y + 70} color={ACC} /> : null}
          </g>
        );
      })}
    </Frame>
  );
}

function NewsSurprise() {
  const bars = [
    ["Forecast", 180, MUTED],
    ["Actual (beat)", 250, UP],
    ["Actual (miss)", 110, DOWN],
  ] as const;
  return (
    <Frame label="Actual versus forecast" h={240}>
      <T x={320} y={20} size={12} fill={SUB}>Example: US jobs added (thousands)</T>
      {bars.map(([label, v, color], i) => {
        const x = 90 + i * 170;
        return (
          <g key={label}>
            <rect x={x} y={200 - v * 0.6} width={90} height={v * 0.6} rx={6} fill={color} opacity={0.85} />
            <T x={x + 45} y={190 - v * 0.6} weight={700}>{v}k</T>
            <T x={x + 45} y={218} size={12} fill={MUTED}>{label}</T>
          </g>
        );
      })}
      <T x={320} y={236} size={11} fill={MUTED}>Markets react to the surprise (actual minus forecast), not to the number alone.</T>
    </Frame>
  );
}

type Cd = [number, number, number, number];
function Candles({ data, x0 = 40, step = 34, w = 18 }: { data: Cd[]; x0?: number; step?: number; w?: number }) {
  return (
    <g>
      {data.map(([o, c, hi, lo], i) => {
        const up = c < o;
        const x = x0 + i * step;
        return (
          <g key={i}>
            <line x1={x} x2={x} y1={hi} y2={lo} stroke={up ? UP : DOWN} strokeWidth={1.8} />
            <rect x={x - w / 2} y={Math.min(o, c)} width={w} height={Math.max(2, Math.abs(c - o))} rx={2} fill={up ? UP : DOWN} />
          </g>
        );
      })}
    </g>
  );
}

function AsianRange() {
  return (
    <Frame label="Asian range and London breakout" h={260}>
      <rect x={40} y={100} width={250} height={60} fill="color-mix(in srgb, var(--accent) 14%, transparent)" stroke={ACC} strokeDasharray="5 4" />
      <T x={165} y={88} size={12} fill={ACC} weight={700}>Asian session range</T>
      <polyline points="40,130 70,115 100,145 130,108 160,150 190,120 220,140 250,112 290,135 320,95 350,70 380,82 420,55 470,62 520,40 600,30" fill="none" stroke={FG} strokeWidth={2.2} />
      <line x1={290} x2={290} y1={30} y2={220} stroke={LINE} strokeDasharray="4 4" />
      <T x={292} y={232} size={11} fill={MUTED}>London open</T>
      <T x={470} y={95} size={12} fill={UP}>breakout above the range high</T>
      <T x={320} y={252} size={11} fill={MUTED}>Illustration. Many breakouts fail; a stop inside the range limits the damage.</T>
    </Frame>
  );
}

function RegimeMap() {
  const cells = [
    [20, 20, "Trending + calm", "Pullback entries, trend following", UP],
    [330, 20, "Trending + volatile", "Smaller size, wider stops, breakouts", "var(--warning, #f59e0b)"],
    [20, 140, "Ranging + calm", "Buy support, sell resistance", ACC],
    [330, 140, "Ranging + volatile", "Often best to stand aside", DOWN],
  ] as const;
  return (
    <Frame label="Market regimes and suitable strategies" h={260}>
      {cells.map(([x, y, t, d, c]) => (
        <g key={t}>
          <rect x={x} y={y} width={290} height={105} rx={10} fill={CARD} stroke={c} strokeWidth={1.5} />
          <T x={x + 145} y={y + 38} weight={700} fill={c}>{t}</T>
          <T x={x + 145} y={y + 66} size={12} fill={MUTED}>{d}</T>
        </g>
      ))}
    </Frame>
  );
}

function LiquiditySweep() {
  return (
    <Frame label="Liquidity sweep above equal highs" h={260}>
      <line x1={40} x2={560} y1={80} y2={80} stroke={DOWN} strokeDasharray="6 4" />
      <T x={565} y={80} anchor="start" size={11} fill={DOWN}>equal highs</T>
      <T x={40} y={34} anchor="start" size={11} fill={MUTED}>buy stops of sellers and breakout orders rest above</T>
      <Candles data={[[200, 160, 150, 205], [160, 120, 80, 170], [125, 170, 115, 180], [170, 130, 125, 175], [130, 95, 82, 140], [100, 140, 92, 150], [140, 110, 105, 150], [110, 105, 55, 125], [105, 160, 98, 168], [160, 200, 150, 210], [198, 225, 190, 235]]} x0={60} step={46} />
      <circle cx={382} cy={58} r={12} fill="none" stroke={ACC} strokeWidth={2} />
      <T x={402} y={56} anchor="start" size={12} fill={ACC} weight={700}>sweep, then reversal</T>
      <T x={320} y={252} size={11} fill={MUTED}>Illustration. Not every sweep reverses; treat it as one clue, not a rule.</T>
    </Frame>
  );
}

function FairValueGap() {
  return (
    <Frame label="Fair value gap" h={250}>
      <rect x={110} y={95} width={420} height={45} fill="color-mix(in srgb, var(--accent) 18%, transparent)" stroke={ACC} strokeDasharray="5 4" />
      <T x={530} y={170} anchor="end" size={12} fill={ACC} weight={700}>gap: candle 1 high to candle 3 low</T>
      <Candles data={[[200, 160, 140, 210], [160, 60, 52, 170], [70, 40, 30, 95], [45, 60, 38, 70], [60, 85, 55, 92], [85, 110, 80, 118], [108, 80, 72, 114]]} x0={100} step={60} w={24} />
      <T x={100} y={226} size={11} fill={MUTED}>1</T>
      <T x={160} y={226} size={11} fill={MUTED}>2</T>
      <T x={220} y={226} size={11} fill={MUTED}>3</T>
      <T x={320} y={244} size={11} fill={MUTED}>Illustration. Price often revisits part of a gap; whether it reacts there must be tested.</T>
    </Frame>
  );
}

function OrderBlock() {
  return (
    <Frame label="Order block" h={250}>
      <rect x={80} y={150} width={480} height={36} fill="color-mix(in srgb, var(--success) 16%, transparent)" stroke={UP} strokeDasharray="5 4" />
      <T x={555} y={204} anchor="end" size={12} fill={UP} weight={700}>order block: last down candle before the impulse</T>
      <Candles data={[[120, 150, 112, 158], [150, 182, 145, 190], [182, 150, 146, 186], [150, 90, 84, 156], [92, 55, 48, 98], [56, 70, 50, 78], [70, 110, 64, 118], [110, 150, 104, 160], [150, 128, 120, 154]]} x0={100} step={50} w={22} />
      <T x={320} y={240} size={11} fill={MUTED}>Illustration. A zone where a strong move began; a reaction on return is possible, not certain.</T>
    </Frame>
  );
}

function BosChoch() {
  return (
    <Frame label="Break of structure and change of character" h={260}>
      <polyline points="30,210 90,150 120,175 180,110 210,140 270,80 300,115 340,160 380,130 430,190 470,165 540,225" fill="none" stroke={FG} strokeWidth={2.4} />
      <line x1={180} x2={290} y1={110} y2={110} stroke={UP} strokeDasharray="5 4" />
      <T x={292} y={74} anchor="start" size={11} fill={UP} weight={700}>BOS (new high)</T>
      <line x1={210} x2={360} y1={140} y2={140} stroke={DOWN} strokeDasharray="5 4" />
      <T x={330} y={180} size={11} fill={DOWN} weight={700}>CHoCH: breaks last higher low</T>
      <line x1={340} x2={480} y1={160} y2={160} stroke={DOWN} strokeDasharray="5 4" />
      <T x={430} y={228} anchor="end" size={11} fill={DOWN} weight={700}>BOS down confirms</T>
      <T x={320} y={250} size={11} fill={MUTED}>Same idea as classic market structure, with different labels.</T>
    </Frame>
  );
}

function EmotionCycle() {
  const items = ["Hope", "Excitement", "Greed / overconfidence", "Anxiety", "Fear", "Revenge / desperation", "Giving up", "Hope"];
  const cx = 320, cy = 140, r = 105;
  return (
    <Frame label="The emotional cycle of undisciplined trading" h={290}>
      <circle cx={cx} cy={cy} r={r} fill="none" stroke={LINE} strokeWidth={1.5} strokeDasharray="4 6" />
      {items.slice(0, 7).map((t, i) => {
        const a = -Math.PI / 2 + (i * 2 * Math.PI) / 7;
        const x = cx + r * Math.cos(a), y = cy + r * Math.sin(a);
        const danger = i >= 2 && i <= 5;
        return (
          <g key={t}>
            <circle cx={x} cy={y} r={6} fill={danger ? DOWN : ACC} />
            <T x={x + (Math.cos(a) >= 0 ? 12 : -12)} y={y} anchor={Math.cos(a) >= 0 ? "start" : "end"} size={12} weight={600}>{t}</T>
          </g>
        );
      })}
      <T x={cx} y={cy - 8} size={13} weight={700}>Without rules,</T>
      <T x={cx} y={cy + 12} size={13} weight={700}>emotions decide</T>
      <T x={cx} y={280} size={11} fill={MUTED}>A written plan and fixed risk break the cycle.</T>
    </Frame>
  );
}

function WalkForward() {
  const rows = [0, 1, 2];
  return (
    <Frame label="In-sample and out-of-sample testing" h={240}>
      <T x={320} y={18} size={12} fill={SUB}>Walk-forward: optimise on one block, test on the next unseen block</T>
      {rows.map((i) => {
        const y = 40 + i * 58;
        const x = 30 + i * 100;
        return (
          <g key={i}>
            <rect x={x} y={y} width={220} height={40} rx={6} fill="color-mix(in srgb, var(--accent) 22%, transparent)" stroke={ACC} />
            <T x={x + 110} y={y + 20} size={12} weight={700}>In-sample (build)</T>
            <rect x={x + 226} y={y} width={110} height={40} rx={6} fill="color-mix(in srgb, var(--success) 22%, transparent)" stroke={UP} />
            <T x={x + 281} y={y + 20} size={12} weight={700}>Out-of-sample</T>
          </g>
        );
      })}
      <Arrow x1={40} y1={222} x2={600} y2={222} color={MUTED} />
      <T x={600} y={210} size={11} anchor="end" fill={MUTED}>time</T>
    </Frame>
  );
}

function GoldDrivers() {
  const items = [
    [110, 60, "US dollar", "weaker USD → gold often up"],
    [530, 60, "Real yields", "higher real yields → often down"],
    [110, 220, "Fear & geopolitics", "safe-haven demand"],
    [530, 220, "Central banks", "reserve buying"],
  ] as const;
  return (
    <Frame label="Main drivers of gold" h={280}>
      <circle cx={320} cy={140} r={52} fill="color-mix(in srgb, #d4a017 25%, transparent)" stroke="#d4a017" strokeWidth={2} />
      <T x={320} y={134} weight={700}>XAU/USD</T>
      <T x={320} y={154} size={11} fill={MUTED}>price per oz</T>
      {items.map(([x, y, t, d]) => (
        <g key={t}>
          <Box x={x - 95} y={y - 30} w={190} h={60} />
          <T x={x} y={y - 8} weight={700} size={13}>{t}</T>
          <T x={x} y={y + 13} size={10.5} fill={MUTED}>{d}</T>
          <line x1={x < 320 ? x + 95 : x - 95} y1={y} x2={x < 320 ? 272 : 368} y2={y < 140 ? 118 : 162} stroke={LINE} strokeWidth={1.5} />
        </g>
      ))}
      <T x={320} y={272} size={11} fill={MUTED}>Tendencies, not fixed rules. Their strength changes over time.</T>
    </Frame>
  );
}

function BotPipeline() {
  const steps = ["Market data", "Signal logic", "Risk checks", "Order execution", "Monitoring & logs"];
  return (
    <Frame label="How a trading robot works" h={200}>
      {steps.map((t, i) => {
        const x = 14 + i * 126;
        return (
          <g key={t}>
            <Box x={x} y={60} w={108} h={64} stroke={i === 2 ? ACC : LINE} />
            <T x={x + 54} y={92} size={12} weight={700}>{t}</T>
            {i < 4 ? <Arrow x1={x + 110} y1={92} x2={x + 124} y2={92} color={ACC} /> : null}
          </g>
        );
      })}
      <T x={320} y={160} size={11} fill={MUTED}>Risk checks sit between the idea and the order. A kill switch can stop everything.</T>
    </Frame>
  );
}

function PropDrawdown() {
  return (
    <Frame label="Prop firm loss limits" h={260}>
      <line x1={60} x2={600} y1={60} y2={60} stroke={UP} strokeDasharray="6 4" />
      <T x={600} y={48} size={11} anchor="end" fill={UP}>profit target +10% ($110,000)</T>
      <line x1={60} x2={600} y1={110} y2={110} stroke={LINE} />
      <T x={600} y={98} size={11} anchor="end" fill={MUTED}>start $100,000</T>
      <line x1={60} x2={600} y1={160} y2={160} stroke="var(--warning, #f59e0b)" strokeDasharray="6 4" />
      <T x={600} y={148} size={11} anchor="end" fill="var(--warning, #f59e0b)">daily limit: −5% of the day’s start</T>
      <line x1={60} x2={600} y1={210} y2={210} stroke={DOWN} strokeDasharray="6 4" />
      <T x={600} y={198} size={11} anchor="end" fill={DOWN}>max loss −10% ($90,000)</T>
      <polyline points="60,110 120,100 170,125 220,95 270,120 320,140 370,115 420,90 470,80 520,72 580,62" fill="none" stroke={ACC} strokeWidth={2.4} />
      <T x={320} y={248} size={11} fill={MUTED}>Example rules. Each firm sets its own; read them before you pay.</T>
    </Frame>
  );
}

const REGISTRY: Record<string, (props: P) => ReactNode> = {
  "fx-turnover": FxTurnover,
  "supply-demand": SupplyDemand,
  "market-tiers": MarketTiers,
  "order-flow": OrderFlow,
  "long-short": LongShort,
  "currency-pair": CurrencyPair,
  "pair-groups": PairGroups,
  "bid-ask": BidAsk,
  "pip-digits": PipDigits,
  "pip-value-table": PipValueTable,
  "lot-sizes": LotSizes,
  "leverage-margin": LeverageMargin,
  sessions: Sessions,
  participants: Participants,
  "trend-types": TrendTypes,
  "candle-anatomy": CandleAnatomy,
  "order-types": OrderTypes,
  "broker-models": BrokerModels,
  "cost-stack": CostStack,
  "margin-ladder": MarginLadder,
  "mt5-layout": Mt5Layout,
  "recovery-gain": RecoveryGain,
  "sr-flip": SrFlip,
  "fib-levels": FibLevels,
  "ma-cross": MaCross,
  "rsi-zones": RsiZones,
  "mtf-stack": MtfStack,
  "candle-patterns": CandlePatterns,
  "chart-patterns": ChartPatterns,
  "rate-flow": RateFlow,
  "news-surprise": NewsSurprise,
  "asian-range": AsianRange,
  "regime-map": RegimeMap,
  "liquidity-sweep": LiquiditySweep,
  "fair-value-gap": FairValueGap,
  "order-block": OrderBlock,
  "bos-choch": BosChoch,
  "emotion-cycle": EmotionCycle,
  "walk-forward": WalkForward,
  "gold-drivers": GoldDrivers,
  "bot-pipeline": BotPipeline,
  "prop-drawdown": PropDrawdown,
};

export const DIAGRAM_NAMES = Object.keys(REGISTRY);

export function Diagram({ name, props = {} }: { name: string; props?: P }) {
  const D = REGISTRY[name];
  return D ? <D {...props} /> : null;
}
