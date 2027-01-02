"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, ExternalLink, GraduationCap, Landmark, Loader2, type LucideIcon } from "lucide-react";
import { toast } from "sonner";
import { ACCOUNTS_KEY, useTradingAccounts } from "@/components/accounts/accounts-home";
import { GetMt5 } from "@/components/accounts/get-mt5";
import { BrokerLogo } from "@/components/broker/broker-logo";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StepHeader } from "@/components/wallet/wallet-flow";
import { problem, type Row } from "@/components/wallet/wallet-parts";
import { tradingAccountsApi } from "@/lib/api/endpoints";
import { MT5_BROKER_OPTIONS } from "@/lib/broker/mt5-broker-catalog";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";

type Kind = "" | "demo" | "real";

export function OpenAccount() {
  const [kind, setKind] = useState<Kind>("");
  const q = useTradingAccounts();
  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const demo = asRecord(asRecord(q.data).demo);
  const back = () => setKind("");
  return (
    <div className="mx-auto w-full max-w-xl">
      {kind === "demo" ? (
        demo.ready === true ? (
          <DemoForm demo={demo} onBack={back} />
        ) : (
          <DemoGuide onBack={back} />
        )
      ) : kind === "real" ? (
        <RealGuide onBack={back} />
      ) : (
        <>
          <StepHeader title="Open an account" back="/funds">
            Choose how you want to trade on MetaTrader 5.
          </StepHeader>
          <div className="space-y-4">
            <Choice icon={GraduationCap} title="Demo account" onClick={() => setKind("demo")}>
              Practise with virtual money. Free, and no identity check.
            </Choice>
            <Choice icon={Landmark} title="Real account" onClick={() => setKind("real")}>
              Trade your own money, held by the broker you choose. You can lose it.
            </Choice>
          </div>
        </>
      )}
    </div>
  );
}

function Choice({
  icon: Icon,
  title,
  onClick,
  children,
}: {
  icon: LucideIcon;
  title: string;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex w-full items-center gap-4 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 text-left transition-colors hover:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:p-6"
    >
      <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
        <Icon className="h-6 w-6" aria-hidden />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-lg font-semibold">{title}</span>
        <span className="mt-0.5 block text-sm leading-relaxed text-[var(--fg-muted)]">{children}</span>
      </span>
      <ArrowRight className="h-5 w-5 shrink-0 text-[var(--fg-muted)]" aria-hidden />
    </button>
  );
}

function DemoForm({ demo, onBack }: { demo: Row; onBack: () => void }) {
  const router = useRouter();
  const qc = useQueryClient();
  const { user } = useAuth();
  const [name, setName] = useState(user?.display_name ?? "");
  const [phone, setPhone] = useState("");
  const [balance, setBalance] = useState(1000);
  const [leverage, setLeverage] = useState(100);
  const open = useMutation({
    mutationFn: () => tradingAccountsApi.openDemo({ name, phone, balance, leverage }),
    onSuccess: (raw) => {
      void qc.invalidateQueries({ queryKey: ACCOUNTS_KEY, exact: true });
      router.replace(`/funds/accounts/${str(asRecord(raw).id)}`);
    },
    onError: (e) => toast.error(problem(e)),
  });
  const busy = open.isPending || open.isSuccess;
  const company = str(demo.company);
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!busy) open.mutate();
      }}
    >
      <StepHeader title="Open a demo account" back={onBack}>
        Your MT5 login is ready in about a minute.
      </StepHeader>
      <Card className="space-y-6 p-5 sm:p-8">
        <Options
          legend="Virtual balance"
          values={asList(demo.balances).map((v) => num(v, 0))}
          value={balance}
          label={(v) => `$${v.toLocaleString("en-US")}`}
          onPick={setBalance}
        />
        <Options
          legend="Leverage"
          values={asList(demo.leverages).map((v) => num(v, 0))}
          value={leverage}
          label={(v) => `1:${v}`}
          onPick={setLeverage}
        />
        <div>
          <Label htmlFor="demo-name">Full name</Label>
          <Input
            id="demo-name"
            className="mt-2 h-12 text-base sm:h-12"
            autoComplete="name"
            required
            minLength={3}
            maxLength={80}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor="demo-phone">Phone number</Label>
          <Input
            id="demo-phone"
            type="tel"
            className="mt-2 h-12 text-base sm:h-12"
            autoComplete="tel"
            placeholder="+250 7XX XXX XXX"
            required
            maxLength={30}
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
          <p className="mt-2 text-xs leading-relaxed text-[var(--fg-muted)]">
            {company} runs the demo server. It receives your name, email and phone number. QuantForg does not keep your
            phone number.
          </p>
        </div>
        <Button type="submit" className="h-14 w-full rounded-xl text-base font-semibold sm:h-14" disabled={busy}>
          {busy ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
          {busy ? "Opening your account" : "Open demo account"}
        </Button>
      </Card>
    </form>
  );
}

function Options({
  legend,
  values,
  value,
  label,
  onPick,
}: {
  legend: string;
  values: number[];
  value: number;
  label: (v: number) => string;
  onPick: (v: number) => void;
}) {
  return (
    <fieldset>
      <legend className="text-sm font-medium">{legend}</legend>
      <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-5">
        {values.map((v) => (
          <label
            key={v}
            className={cn(
              "grid h-11 cursor-pointer place-items-center rounded-xl border text-sm font-semibold tabular-nums transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-[var(--ring)]",
              v === value
                ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                : "border-[var(--border)] hover:border-[var(--accent)]",
            )}
          >
            <input type="radio" name={legend} className="sr-only" checked={v === value} onChange={() => onPick(v)} />
            {label(v)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Steps({ items }: { items: { title: string; text: ReactNode }[] }) {
  return (
    <ol className="space-y-5">
      {items.map((s, i) => (
        <li key={s.title} className="flex gap-4">
          <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-[var(--accent-soft)] text-sm font-semibold text-[var(--accent)]">
            {i + 1}
          </span>
          <div className="min-w-0 flex-1">
            <p className="font-semibold">{s.title}</p>
            <div className="mt-0.5 text-sm leading-relaxed text-[var(--fg-muted)]">{s.text}</div>
          </div>
        </li>
      ))}
    </ol>
  );
}

function ConnectButton() {
  return (
    <Button asChild className="mt-6 h-14 w-full rounded-xl text-base font-semibold sm:h-14">
      <Link href="/broker">
        Connect my account
        <ArrowRight className="h-5 w-5" aria-hidden />
      </Link>
    </Button>
  );
}

function DemoGuide({ onBack }: { onBack: () => void }) {
  return (
    <>
      <StepHeader title="Open a demo account" back={onBack}>
        You open it in the MT5 app in about two minutes, then connect it here.
      </StepHeader>
      <Card className="p-5 sm:p-8">
        <Steps
          items={[
            { title: "Get MetaTrader 5", text: <GetMt5 /> },
            {
              title: "Find a broker",
              text: "In the app, open the accounts page and add an account. Search for a broker, for example Exness or XM, and choose its server.",
            },
            {
              title: "Choose Open a demo account",
              text: "Fill in your name, email, phone, leverage and the virtual balance, then register.",
            },
            {
              title: "Save what MT5 shows you",
              text: "The login, the password and the server. MT5 shows the password once.",
            },
            { title: "Connect it to QuantForg", text: "Enter the same login, password and server here." },
          ]}
        />
        <ConnectButton />
      </Card>
    </>
  );
}

function RealGuide({ onBack }: { onBack: () => void }) {
  return (
    <>
      <StepHeader title="Open a real account" back={onBack}>
        The broker holds your money and gives you your MT5 login. Then you connect it here.
      </StepHeader>
      <Card className="p-5 sm:p-8">
        <Steps
          items={[
            {
              title: "Choose a broker",
              text: (
                <>
                  <p>
                    QuantForg can connect to these. Before you register, check that the broker accepts your country and
                    is licensed.
                  </p>
                  <ul className="mt-3 grid grid-cols-1 gap-2 min-[420px]:grid-cols-2">
                    {MT5_BROKER_OPTIONS.filter((b) => b.customerSelectable).map((b) => (
                      <li key={b.slug}>
                        <a
                          href={b.website}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex h-12 items-center gap-3 rounded-xl border border-[var(--border)] px-3 font-medium text-[var(--fg)] transition-colors hover:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
                        >
                          <BrokerLogo src={b.logoSrc} name={b.name} size={28} />
                          <span className="min-w-0 flex-1 truncate">{b.name}</span>
                          <ExternalLink className="h-4 w-4 shrink-0 text-[var(--fg-muted)]" aria-hidden />
                        </a>
                      </li>
                    ))}
                  </ul>
                </>
              ),
            },
            {
              title: "Register and verify with the broker",
              text: "Choose MetaTrader 5 as the platform and Real as the account type.",
            },
            {
              title: "Get your MT5 login",
              text: "The broker gives you the login number and the server. You set the password yourself, or the broker sends it.",
            },
            { title: "Add money at the broker", text: "Use only money you can afford to lose." },
            { title: "Connect it to QuantForg", text: "Enter the login, password and server here." },
          ]}
        />
        <ConnectButton />
      </Card>
    </>
  );
}
