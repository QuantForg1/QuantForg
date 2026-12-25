"use client";

import { useMemo, useState } from "react";
import { ToolShell } from "@/components/tools/tool-shell";
import { money, num, NumField, Panel, Stat } from "@/components/tools/tool-kit";
import { propPlan, riskOfRuin } from "@/lib/tools/calc";

function pct(v: number | null | undefined, d = 1): string {
  return v == null || !Number.isFinite(v) ? "—" : `${v.toFixed(d)}%`;
}

export function RiskOfRuinTool() {
  const [win, setWin] = useState("45");
  const [rr, setRr] = useState("2");
  const [risk, setRisk] = useState("1");
  const [trades, setTrades] = useState("200");
  const [ruin, setRuin] = useState("30");
  const res = useMemo(
    () =>
      riskOfRuin({
        winRatePct: Number(win),
        rewardRisk: Number(rr),
        riskPct: Number(risk),
        trades: Math.min(2000, Math.round(Number(trades))),
        ruinDrawdownPct: Number(ruin),
      }),
    [win, rr, risk, trades, ruin],
  );
  const tone = !res ? "default" : res.ruinPct >= 20 ? "bad" : res.ruinPct >= 5 ? "warn" : "good";
  return (
    <ToolShell
      slug="risk-of-ruin"
      title="Risk of ruin calculator"
      intro="Even a winning strategy has losing streaks. This tool plays your numbers 2,000 times and shows how often a drawdown as deep as you choose happens, and the losing streak you should be ready for."
      faq={[
        { q: "What does risk of ruin mean here?", a: "The share of simulated trade sequences in which the account falls from its highest point by at least the drawdown you choose, for example 30%." },
        { q: "Why does a small change in risk % matter so much?", a: "Losses compound. At 1% risk, ten losses in a row cost about 9.6%; at 3% they cost about 26%; at 5% about 40%. Deep drawdowns are also much harder to recover from." },
        { q: "What is expectancy?", a: "The average result per trade in units of risk (R). With a 45% win rate and 2:1 reward-to-risk it is 0.45 × 2 − 0.55 = +0.35R. Below zero, no risk % makes the strategy profitable over time." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Your strategy">
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <NumField label="Win rate" value={win} onChange={setWin} suffix="%" />
            <NumField label="Reward-to-risk" value={rr} onChange={setRr} suffix="R" hint="2 = you aim to win twice what you risk." />
            <NumField label="Risk per trade" value={risk} onChange={setRisk} suffix="%" />
            <NumField label="Number of trades" value={trades} onChange={setTrades} step="1" />
            <div className="sm:col-span-2">
              <NumField label="Drawdown you call ruin" value={ruin} onChange={setRuin} suffix="%" hint="From the account's highest point." />
            </div>
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <Stat
            big
            label={`Chance of a ${ruin}% drawdown`}
            value={pct(res?.ruinPct)}
            tone={tone}
            note={res ? `In ${trades} trades, across 2,000 simulated sequences.` : "Fill in every field."}
          />
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <Stat
              label="Expectancy"
              value={res ? `${res.expectancyR >= 0 ? "+" : ""}${num(res.expectancyR, 2)}R` : "—"}
              tone={res ? (res.expectancyR > 0 ? "good" : "bad") : "default"}
              note="Average result per trade."
            />
            <Stat label="Losing streak to expect" value={res ? `${res.typicalWorstStreak} in a row` : "—"} note="Seen in half of the runs or more." />
          </div>
          <Stat label="Typical result" value={res ? `${res.medianEndPct >= 0 ? "+" : ""}${num(res.medianEndPct, 1)}%` : "—"} note="Median account change at the end (runs stopped at ruin count as they stood)." />
        </div>
      </div>
    </ToolShell>
  );
}

export function PropFirmTool() {
  const [size, setSize] = useState("100000");
  const [daily, setDaily] = useState("5");
  const [maxL, setMaxL] = useState("10");
  const [target, setTarget] = useState("10");
  const [risk, setRisk] = useState("1");
  const [win, setWin] = useState("45");
  const [rr, setRr] = useState("2");
  const [perDay, setPerDay] = useState("2");
  const [days, setDays] = useState("30");
  const res = useMemo(
    () =>
      propPlan({
        size: Number(size),
        dailyLossPct: Number(daily),
        maxLossPct: Number(maxL),
        targetPct: Number(target),
        riskPct: Number(risk),
        winRatePct: Number(win),
        rewardRisk: Number(rr),
        tradesPerDay: Math.min(20, Math.round(Number(perDay))),
        maxDays: Math.min(120, Math.round(Number(days))),
      }),
    [size, daily, maxL, target, risk, win, rr, perDay, days],
  );
  const tooHot = res ? Number(risk) > res.suggestedMaxRiskPct : false;
  return (
    <ToolShell
      slug="prop-firm"
      title="Prop firm challenge planner"
      intro="Most challenges are lost by breaking a rule, not by a bad strategy. Enter the firm's rules and your numbers to see how much room each loss uses and your simulated chance of passing."
      faq={[
        { q: "What risk per trade is safe for a prop challenge?", a: "Keep at least three full losses between you and the daily loss limit. With a 5% daily limit that means no more than about 1.66% per trade; many funded traders use 0.5% to 1%." },
        { q: "How many traders pass?", a: "Industry figures put challenge pass rates at roughly 5% to 14%, and fewer still reach a payout. Rule breaks on daily loss are a common cause." },
        { q: "Does this follow every firm's exact rules?", a: "It models a static daily and maximum loss in money terms. Some firms use trailing or end-of-day drawdowns and other rules; check your firm's terms." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Challenge rules">
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <NumField label="Account size" value={size} onChange={setSize} suffix="USD" step="1000" />
            <NumField label="Profit target" value={target} onChange={setTarget} suffix="%" />
            <NumField label="Daily loss limit" value={daily} onChange={setDaily} suffix="%" />
            <NumField label="Maximum loss" value={maxL} onChange={setMaxL} suffix="%" />
            <NumField label="Days you have" value={days} onChange={setDays} step="1" />
          </div>
          <h3 className="mb-3 mt-6 text-sm font-semibold text-[var(--fg)]">Your trading</h3>
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <NumField label="Risk per trade" value={risk} onChange={setRisk} suffix="%" />
            <NumField label="Trades per day" value={perDay} onChange={setPerDay} step="1" />
            <NumField label="Win rate" value={win} onChange={setWin} suffix="%" />
            <NumField label="Reward-to-risk" value={rr} onChange={setRr} suffix="R" />
          </div>
        </Panel>
        <div className="grid content-start gap-4">
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <Stat big label="Pass" value={pct(res?.passPct, 0)} tone={res ? (res.passPct >= 50 ? "good" : res.passPct >= 25 ? "warn" : "bad") : "default"} />
            <Stat big label="Break a rule" value={pct(res?.failPct, 0)} tone={res ? (res.failPct >= 40 ? "bad" : res.failPct >= 20 ? "warn" : "good") : "default"} />
          </div>
          <p className="text-xs text-[var(--fg-subtle)]">
            2,000 simulated challenges, assuming your win rate and reward-to-risk hold. The rest ran out of days without passing or failing. Trading stops for the day one loss before the daily limit.
          </p>
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <Stat label="Losses to daily limit" value={res ? `${res.lossesToDaily} in a row` : "—"} note={money(res?.dailyLossMoney, "USD", 0)} />
            <Stat label="Losses to maximum loss" value={res ? `${res.lossesToMax} in a row` : "—"} note={money(res?.maxLossMoney, "USD", 0)} />
            <Stat
              label="Safe risk per trade"
              value={res ? `≤ ${res.suggestedMaxRiskPct}%` : "—"}
              tone={tooHot ? "warn" : "default"}
              note={tooHot ? "Your risk is above this: one bad day can end the challenge." : "Keeps three losses before the daily limit."}
            />
            <Stat
              label="Trades to target"
              value={res ? (res.tradesToTarget != null ? `about ${res.tradesToTarget}` : "Not reachable") : "—"}
              note={res && res.tradesToTarget == null ? "Your expectancy is zero or negative." : `Target ${money(res?.targetMoney, "USD", 0)}, risk ${money(res?.riskMoney, "USD", 0)} a trade.`}
            />
          </div>
        </div>
      </div>
    </ToolShell>
  );
}
