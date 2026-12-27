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
};

export const DIAGRAM_NAMES = Object.keys(REGISTRY);

export function Diagram({ name, props = {} }: { name: string; props?: P }) {
  const D = REGISTRY[name];
  return D ? <D {...props} /> : null;
}
