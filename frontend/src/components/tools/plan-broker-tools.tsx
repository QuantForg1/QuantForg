"use client";

import { useEffect, useMemo, useState } from "react";
import { ToolShell } from "@/components/tools/tool-shell";
import { NumField, Panel } from "@/components/tools/tool-kit";
import { cn } from "@/lib/utils";

/* ------------------------------------------------------------------ plan */

type Plan = {
  maxRiskPct: string;
  maxTradesPerDay: string;
  dailyStopPct: string;
  minRewardRisk: string;
  newsBufferMin: string;
  rules: string[];
};

const DEFAULT_PLAN: Plan = {
  maxRiskPct: "1",
  maxTradesPerDay: "3",
  dailyStopPct: "3",
  minRewardRisk: "1.5",
  newsBufferMin: "15",
  rules: ["The trade follows the trend on the higher timeframe", "I know exactly where my stop and target are"],
};

const KEY = "qf.tradingPlan.v1";

function loadPlan(): Plan {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (raw) return { ...DEFAULT_PLAN, ...(JSON.parse(raw) as Partial<Plan>) };
  } catch {
    /* storage unavailable */
  }
  return DEFAULT_PLAN;
}

function savePlan(p: Plan): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(p));
  } catch {
    /* storage unavailable: the plan still works for this visit */
  }
}

type Check = { id: string; label: string; ok: boolean | null; why: string };

export function TradingPlanTool() {
  const [plan, setPlan] = useState<Plan>(DEFAULT_PLAN);
  const [ready, setReady] = useState(false);
  const [newRule, setNewRule] = useState("");
  // Pre-trade inputs.
  const [risk, setRisk] = useState("1");
  const [rr, setRr] = useState("2");
  const [tradesToday, setTradesToday] = useState("0");
  const [lossToday, setLossToday] = useState("0");
  const [minsToNews, setMinsToNews] = useState("120");
  const [ticked, setTicked] = useState<Record<number, boolean>>({});

  useEffect(() => {
    setPlan(loadPlan());
    setReady(true);
  }, []);
  useEffect(() => {
    if (ready) savePlan(plan);
  }, [plan, ready]);

  const set = (k: keyof Omit<Plan, "rules">) => (v: string) => setPlan((p) => ({ ...p, [k]: v }));

  const checks: Check[] = useMemo(() => {
    const n = (s: string) => (s.trim() === "" ? NaN : Number(s));
    const c = (id: string, label: string, ok: boolean, why: string): Check => ({ id, label, ok, why });
    const list: Check[] = [
      c("risk", "Risk is within my limit", n(risk) <= n(plan.maxRiskPct), `This trade ${risk}% · my limit ${plan.maxRiskPct}%`),
      c("rr", "Reward is worth the risk", n(rr) >= n(plan.minRewardRisk), `This trade ${rr}R · my minimum ${plan.minRewardRisk}R`),
      c("count", "I have not hit my trade limit", n(tradesToday) < n(plan.maxTradesPerDay), `${tradesToday} of ${plan.maxTradesPerDay} trades today`),
      c(
        "stop",
        "I am not near my daily stop",
        n(lossToday) + n(risk) <= n(plan.dailyStopPct),
        `Down ${lossToday}% today; losing this trade would make it ${(n(lossToday) + n(risk)).toFixed(2)}% (stop ${plan.dailyStopPct}%)`,
      ),
      c("news", "No high-impact news too close", n(minsToNews) >= n(plan.newsBufferMin), `${minsToNews} min to the next news · I keep ${plan.newsBufferMin} min away`),
    ];
    plan.rules.forEach((r, i) => list.push({ id: `rule-${i}`, label: r, ok: ticked[i] ? true : null, why: "Tick it when it is true for this trade." }));
    return list;
  }, [plan, risk, rr, tradesToday, lossToday, minsToNews, ticked]);

  const failed = checks.filter((c) => c.ok === false).length;
  const open = checks.filter((c) => c.ok === null).length;
  const verdict = failed > 0 ? "no" : open > 0 ? "wait" : "go";

  return (
    <ToolShell
      slug="trading-plan"
      title="Trading plan and pre-trade checklist"
      intro="Write your rules once. Before each trade, the checklist tells you plainly whether the trade fits your plan. Your plan is saved in this browser only."
      faq={[
        { q: "Why use a checklist before every trade?", a: "Most rule breaks happen in the moment: after a loss, before news, or on a trade that is too big. A short checklist stops the trade before it starts." },
        { q: "Where is my plan saved?", a: "In this browser on this device. Nothing is sent to QuantForg. Clearing your browser data removes it." },
      ]}
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="My rules">
          <div className="grid grid-cols-2 gap-3 sm:gap-4">
            <NumField label="Max risk per trade" value={plan.maxRiskPct} onChange={set("maxRiskPct")} suffix="%" />
            <NumField label="Max trades a day" value={plan.maxTradesPerDay} onChange={set("maxTradesPerDay")} step="1" />
            <NumField label="Daily stop" value={plan.dailyStopPct} onChange={set("dailyStopPct")} suffix="%" />
            <NumField label="Minimum reward" value={plan.minRewardRisk} onChange={set("minRewardRisk")} suffix="R" />
            <div className="col-span-2">
              <NumField label="Stay away from high-impact news" value={plan.newsBufferMin} onChange={set("newsBufferMin")} suffix="min" step="1" />
            </div>
          </div>
          <p className="mb-2 mt-6 text-xs font-medium text-[var(--fg-muted)]">My own rules</p>
          <ul className="space-y-2">
            {plan.rules.map((r, i) => (
              <li key={`${r}-${i}`} className="flex items-start justify-between gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] px-3 py-2 text-sm text-[var(--fg)]">
                <span>{r}</span>
                <button
                  type="button"
                  aria-label={`Remove rule: ${r}`}
                  onClick={() => setPlan((p) => ({ ...p, rules: p.rules.filter((_, j) => j !== i) }))}
                  className="shrink-0 text-xs text-[var(--fg-subtle)] hover:text-[var(--danger)]"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <form
            className="mt-3 flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              const v = newRule.trim();
              if (v && plan.rules.length < 12) {
                setPlan((p) => ({ ...p, rules: [...p.rules, v.slice(0, 140)] }));
                setNewRule("");
              }
            }}
          >
            <input
              value={newRule}
              onChange={(e) => setNewRule(e.target.value)}
              placeholder="Add a rule, e.g. No trades on Friday after 18:00"
              aria-label="New rule"
              className="h-10 min-w-0 flex-1 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]"
            />
            <button type="submit" className="h-10 shrink-0 rounded-[var(--radius-sm)] border border-[var(--border)] px-3 text-sm font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]">
              Add
            </button>
          </form>
        </Panel>

        <div className="grid content-start gap-4">
          <Panel title="Before this trade">
            <div className="grid grid-cols-2 gap-3 sm:gap-4">
              <NumField label="Risk on this trade" value={risk} onChange={setRisk} suffix="%" />
              <NumField label="Reward-to-risk" value={rr} onChange={setRr} suffix="R" />
              <NumField label="Trades taken today" value={tradesToday} onChange={setTradesToday} step="1" />
              <NumField label="Loss so far today" value={lossToday} onChange={setLossToday} suffix="%" />
              <div className="col-span-2">
                <NumField label="Minutes to next high-impact news" value={minsToNews} onChange={setMinsToNews} suffix="min" step="1" hint="See the free economic calendar." />
              </div>
            </div>
          </Panel>
          <div
            role="status"
            className={cn(
              "rounded-[var(--radius-os)] border p-4",
              verdict === "go"
                ? "border-[var(--success)] bg-[color-mix(in_srgb,var(--success)_10%,transparent)]"
                : verdict === "no"
                  ? "border-[var(--danger)] bg-[color-mix(in_srgb,var(--danger)_10%,transparent)]"
                  : "border-[var(--warning)] bg-[color-mix(in_srgb,var(--warning)_10%,transparent)]",
            )}
          >
            <p className="text-lg font-semibold text-[var(--fg)]">
              {verdict === "go" ? "This trade fits your plan" : verdict === "no" ? `Don't take this trade (${failed} rule${failed > 1 ? "s" : ""} broken)` : "Tick your own rules first"}
            </p>
            <ul className="mt-3 space-y-2">
              {checks.map((c, i) => {
                const own = c.id.startsWith("rule-");
                const idx = i - (checks.length - plan.rules.length);
                return (
                  <li key={c.id} className="flex items-start gap-3 text-sm">
                    {own ? (
                      <input
                        type="checkbox"
                        checked={Boolean(ticked[idx])}
                        onChange={(e) => setTicked((t) => ({ ...t, [idx]: e.target.checked }))}
                        aria-label={c.label}
                        className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--accent)]"
                      />
                    ) : (
                      <span aria-hidden className={cn("mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] font-bold", c.ok ? "bg-[var(--success)] text-black" : "bg-[var(--danger)] text-white")}>
                        {c.ok ? "✓" : "✕"}
                      </span>
                    )}
                    <span>
                      <span className="text-[var(--fg)]">{c.label}</span>
                      {!own ? <span className="block text-xs text-[var(--fg-muted)]">{c.why}</span> : null}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </div>
    </ToolShell>
  );
}

/* ---------------------------------------------------------------- broker */

const REGISTERS = [
  { country: "Rwanda", regulator: "Capital Market Authority (CMA Rwanda)", url: "https://www.cma.rw/index.php?id=25", note: "CMA has said it has not yet licensed any online forex broker in Rwanda." },
  { country: "Kenya", regulator: "Capital Markets Authority (CMA Kenya)", url: "https://licensees.cma.or.ke/licenses/5", note: "Publishes its list of licensed online forex brokers." },
  { country: "South Africa", regulator: "FSCA (via the JSE broker and FSP checker)", url: "https://www.jse.co.za/verify-a-broker-or-fsp", note: "Search by name or FSP number." },
  { country: "United Kingdom", regulator: "Financial Conduct Authority (FCA)", url: "https://www.fca.org.uk/consumers/how-check-firm-individual-authorised", note: "Also lists clone firms and warnings." },
  { country: "Cyprus / EU", regulator: "CySEC", url: "https://www.cysec.gov.cy/en-GB/entities/investment-firms/cypriot/", note: "Check the licence is active and the website domain matches." },
  { country: "Australia", regulator: "ASIC", url: "https://asic.gov.au/online-services/search-asic-registers/professional-registers-search/", note: "Search by company name or licence number." },
] as const;

const RED_FLAGS = [
  { id: "guarantee", q: "They promise fixed or guaranteed profits (for example \"10% a week\")." },
  { id: "manage", q: "Someone offers to trade your money for you, or asks for your trading password." },
  { id: "dm", q: "You were contacted first on WhatsApp, Telegram, Facebook or Instagram." },
  { id: "pressure", q: "They push you to deposit quickly, or to deposit more before you can withdraw." },
  { id: "pay", q: "They ask you to pay to a personal mobile money number, a personal bank account or a private crypto wallet." },
  { id: "fee", q: "You must pay a \"tax\", \"fee\" or \"unlock\" charge before a withdrawal." },
  { id: "licence", q: "You cannot find the company on a regulator's register, or the website on the register is different." },
  { id: "testimonials", q: "The proof is screenshots of profits and messages from happy clients, not an independently verified record." },
] as const;

export function BrokerCheckTool() {
  const [flags, setFlags] = useState<Record<string, boolean>>({});
  const count = Object.values(flags).filter(Boolean).length;
  return (
    <ToolShell
      slug="broker-check"
      title="Check a broker or signal seller"
      intro="Before you send money, check two things: is the company on an official regulator's register, and does the offer show the signs of a scam? It takes five minutes."
      faq={[
        { q: "What is a clone firm?", a: "A scam that copies the name, logo and licence number of a real regulated company. Always open the regulator's register yourself and check that the website and phone number listed there match the ones you were given." },
        { q: "Can a real broker manage my money for me?", a: "A broker gives you a trading account; it does not ask for your password or promise returns. Managing other people's money needs a separate licence in most countries." },
        { q: "Is QuantForg a broker?", a: "No. QuantForg is software. Your money stays with your own broker, in your own account. QuantForg never asks you to deposit trading money with it." },
      ]}
    >
      <Panel title="1. Find the company on an official register">
        <ul className="divide-y divide-[var(--border)]">
          {REGISTERS.map((r) => (
            <li key={r.country} className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[var(--fg)]">
                  {r.country} <span className="font-normal text-[var(--fg-muted)]">· {r.regulator}</span>
                </p>
                <p className="text-xs text-[var(--fg-subtle)]">{r.note}</p>
              </div>
              <a
                href={r.url}
                target="_blank"
                rel="noopener noreferrer"
                className="shrink-0 text-sm font-medium text-[var(--accent)] hover:underline"
              >
                Open the register ↗
              </a>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-[var(--fg-subtle)]">
          Open the register yourself; never use a link the seller sent you. Check that the company name, website and phone on the register match.
        </p>
      </Panel>

      <Panel title="2. Count the red flags">
        <ul className="space-y-2">
          {RED_FLAGS.map((f) => (
            <li key={f.id}>
              <label className="flex cursor-pointer items-start gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] px-3 py-2.5 text-sm text-[var(--fg)] hover:bg-[var(--surface-2)]">
                <input
                  type="checkbox"
                  checked={Boolean(flags[f.id])}
                  onChange={(e) => setFlags((s) => ({ ...s, [f.id]: e.target.checked }))}
                  className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--danger)]"
                />
                {f.q}
              </label>
            </li>
          ))}
        </ul>
        <div
          role="status"
          className={cn(
            "mt-4 rounded-[var(--radius-os)] border p-4",
            count === 0
              ? "border-[var(--border)]"
              : count === 1
                ? "border-[var(--warning)] bg-[color-mix(in_srgb,var(--warning)_10%,transparent)]"
                : "border-[var(--danger)] bg-[color-mix(in_srgb,var(--danger)_10%,transparent)]",
          )}
        >
          <p className="text-base font-semibold text-[var(--fg)]">
            {count === 0
              ? "No red flags ticked"
              : count === 1
                ? "1 red flag: be very careful"
                : `${count} red flags: this looks like a scam. Do not send money.`}
          </p>
          <p className="mt-1 text-sm text-[var(--fg-muted)]">
            {count === 0
              ? "Still check the register. A clean checklist is not proof that a company is safe."
              : "If you already paid, stop sending money, keep every message and receipt, and report it to your regulator and the police."}
          </p>
        </div>
      </Panel>
    </ToolShell>
  );
}
