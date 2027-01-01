"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { ArrowDownLeft, ArrowLeft, ArrowUpRight, Check, Clock3, Loader2, TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CoinMark, CopyButton, problem, RequestRow, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { amountProblem, depositStep, money, type WalletKind } from "@/lib/wallet/wallet-form";

const KEY = ["broker-wallet"];
const QUICK = ["50", "100", "250", "1000"];

export function ClientWallet() {
  const qc = useQueryClient();
  const [kind, setKind] = useState<WalletKind>("deposit");
  const [paying, setPaying] = useState<Row | null>(null);
  const panel = useRef<HTMLDivElement>(null);
  const q = useQuery({ queryKey: KEY, queryFn: brokerWalletApi.get, retry: 1, refetchInterval: 30_000 });
  const refresh = () => void qc.invalidateQueries({ queryKey: KEY });
  const cancel = useMutation({
    mutationFn: (id: string) => brokerWalletApi.cancel(id),
    onSuccess: () => toast.success("Withdrawal cancelled. The money is available again."),
    onError: (e) => toast.error(problem(e)),
    onSettled: refresh,
  });
  const show = (next: WalletKind, deposit: Row | null = null) => {
    setKind(next);
    setPaying(deposit);
    panel.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const rows = asList(data.requests).map(asRecord);
  const held = num(data.held, 0);

  return (
    <div className="mx-auto grid w-full max-w-6xl items-start gap-5 lg:grid-cols-[minmax(0,1fr)_26rem] lg:grid-rows-[auto_1fr]">
      <section aria-labelledby="wallet-title" className="lg:col-start-1">
        <h1 id="wallet-title" className="!text-sm !font-medium text-[var(--fg-muted)]">
          Wallet balance
        </h1>
        <p className="mt-1 text-[clamp(2.5rem,11vw,4rem)] font-semibold leading-none tracking-tight tabular-nums">
          {money(data.balance)}
        </p>
        <p className="mt-3 text-sm tabular-nums text-[var(--fg-muted)]">
          {money(data.available)} available
          {held > 0 ? ` · ${money(held)} in withdrawals` : ""}
        </p>
        <div role="group" aria-label="Deposit or withdraw" className="mt-5 grid max-w-md grid-cols-2 gap-3">
          {(
            [
              ["deposit", "Deposit", ArrowDownLeft],
              ["withdrawal", "Withdraw", ArrowUpRight],
            ] as const
          ).map(([id, label, Icon]) => (
            <Button
              key={id}
              type="button"
              variant={kind === id ? "default" : "secondary"}
              aria-pressed={kind === id}
              className="h-12 text-base sm:h-12"
              onClick={() => show(id)}
            >
              <Icon className="h-5 w-5" aria-hidden />
              {label}
            </Button>
          ))}
        </div>
      </section>

      <div ref={panel} className="scroll-mt-20 lg:col-start-2 lg:row-span-2 lg:row-start-1">
        <Card className="overflow-hidden">
          {kind === "withdrawal" ? (
            <Withdraw data={data} onDone={refresh} onDeposit={() => show("deposit")} />
          ) : paying ? (
            <PayDeposit key={str(paying.id)} first={paying} onBack={() => setPaying(null)} onChange={refresh} />
          ) : data.can_deposit === true ? (
            <Deposit
              data={data}
              onOpened={(row) => {
                show("deposit", row);
                refresh();
              }}
            />
          ) : (
            <Empty title="Deposits open soon">You will be able to add funds with crypto here.</Empty>
          )}
        </Card>
      </div>

      <Card className="min-w-0 overflow-hidden lg:col-start-1">
        <h2 className="border-b border-[var(--border)] px-4 py-4 text-base font-semibold sm:px-6">Activity</h2>
        {rows.length === 0 ? (
          <Empty title="Nothing here yet">Your deposits and withdrawals will be listed here.</Empty>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {rows.map((r) => {
              const id = str(r.id);
              const state = str(r.status);
              return (
                <RequestRow key={id} row={r}>
                  {state === "waiting" && str(r.address, "") ? (
                    <Button size="sm" variant="secondary" onClick={() => show("deposit", r)}>
                      View payment
                    </Button>
                  ) : state === "pending" ? (
                    <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(id)}>
                      Cancel
                    </Button>
                  ) : null}
                </RequestRow>
              );
            })}
          </ul>
        )}
      </Card>
      <Licence row={data.licence} />
    </div>
  );
}

function Licence({ row }: { row: unknown }) {
  const l = asRecord(row);
  if (!str(l.licence_number, "")) return null;
  return (
    <p className="text-xs leading-relaxed text-[var(--fg-muted)] lg:col-span-2">
      {str(l.licensed_entity)} is licensed by {str(l.regulator)}, licence {str(l.licence_number)}.{" "}
      <a className="underline underline-offset-2" href={str(l.register_url)} target="_blank" rel="noreferrer">
        Check the register
      </a>
    </p>
  );
}

function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="px-6 py-12 text-center">
      <p className="font-medium">{title}</p>
      <p className="mx-auto mt-1 max-w-xs text-sm text-[var(--fg-muted)]">{children}</p>
    </div>
  );
}

function CoinPicker({ coins, value, legend, onPick }: { coins: Row[]; value: string; legend: string; onPick: (id: string) => void }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">{legend}</legend>
      <div className="overflow-hidden rounded-[var(--radius-sm)] border border-[var(--border)]">
        {coins.map((c) => {
          const id = str(c.id);
          const on = id === value;
          return (
            <label
              key={id}
              className={cn(
                "flex min-h-14 cursor-pointer items-center gap-3 border-b border-[var(--border)] px-3 py-2 transition-colors last:border-b-0 focus-within:ring-2 focus-within:ring-inset focus-within:ring-[var(--ring)]",
                on ? "bg-[var(--accent-soft)]" : "hover:bg-[var(--surface-2)]",
              )}
            >
              <input type="radio" name={legend} className="sr-only" checked={on} onChange={() => onPick(id)} />
              <CoinMark symbol={str(c.symbol)} />
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-medium">{str(c.symbol)}</span>
                <span className="block text-xs text-[var(--fg-muted)]">{str(c.network)}</span>
              </span>
              <span
                aria-hidden
                className={cn(
                  "grid h-5 w-5 place-items-center rounded-full border",
                  on ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]" : "border-[var(--border-strong)]",
                )}
              >
                {on ? <Check className="h-3 w-3" strokeWidth={3} /> : null}
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

function AmountField({ id, value, help, issue, onChange, children }: { id: string; value: string; help: string; issue: string; onChange: (v: string) => void; children?: ReactNode }) {
  return (
    <div>
      <Label htmlFor={id}>Amount in US dollars</Label>
      <div className="relative mt-2">
        <span aria-hidden className="absolute left-4 top-1/2 -translate-y-1/2 text-xl text-[var(--fg-muted)]">
          $
        </span>
        <Input
          id={id}
          inputMode="decimal"
          autoComplete="off"
          placeholder="0.00"
          className="h-14 pl-9 text-2xl font-semibold tabular-nums sm:h-14"
          value={value}
          aria-invalid={Boolean(issue)}
          aria-describedby={`${id}-help`}
          onChange={(e) => onChange(e.target.value)}
        />
      </div>
      <p id={`${id}-help`} role={issue ? "alert" : undefined} className={cn("mt-2 text-xs", issue ? "text-[var(--danger)]" : "text-[var(--fg-muted)]")}>
        {issue || help}
      </p>
      {children}
    </div>
  );
}

/** Same key while the same request is retried, so it can never count twice. */
function useRequestKey() {
  const key = useRef("");
  return {
    get: () => (key.current ||= crypto.randomUUID()),
    reset: () => {
      key.current = "";
    },
  };
}

function Deposit({ data, onOpened }: { data: Row; onOpened: (row: Row) => void }) {
  const coins = asList(data.coins).map(asRecord);
  const limits = asRecord(data.limits);
  const [coin, setCoin] = useState(str(coins[0]?.id, ""));
  const [amount, setAmount] = useState("");
  const [touched, setTouched] = useState(false);
  const key = useRequestKey();
  const issue = amountProblem({ kind: "deposit", amount, min: num(limits.min, 20), max: num(limits.max, 10_000), available: 0 });
  const open = useMutation({
    mutationFn: () => brokerWalletApi.deposit({ coin, amount: amount.trim(), idempotency_key: key.get() }),
    onSuccess: (row) => onOpened(asRecord(row)),
    onError: (e) => {
      key.reset();
      toast.error(problem(e));
    },
  });
  const edit = (fn: () => void) => {
    key.reset();
    fn();
  };
  return (
    <form
      className="space-y-6 p-5 sm:p-6"
      onSubmit={(e) => {
        e.preventDefault();
        setTouched(true);
        if (!issue && !open.isPending) open.mutate();
      }}
    >
      <h2 className="text-lg font-semibold">Deposit</h2>
      <AmountField
        id="deposit-amount"
        value={amount}
        issue={touched ? issue : ""}
        help={`From ${money(limits.min)} to ${money(limits.max)}. QuantForg adds no fee.`}
        onChange={(v) => edit(() => setAmount(v))}
      >
        <div className="mt-3 grid grid-cols-4 gap-2">
          {QUICK.map((v) => (
            <Button key={v} type="button" size="sm" variant="secondary" aria-pressed={amount === v} onClick={() => edit(() => setAmount(v))}>
              ${Number(v).toLocaleString("en-US")}
            </Button>
          ))}
        </div>
      </AmountField>
      <CoinPicker legend="Pay with" coins={coins} value={coin} onPick={(id) => edit(() => setCoin(id))} />
      <Button type="submit" className="h-12 w-full text-base sm:h-12" disabled={open.isPending}>
        {open.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
        {open.isPending ? "Opening payment" : "Continue"}
      </Button>
    </form>
  );
}

function useTimeLeft(until: string): string {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const left = Math.floor((new Date(until).getTime() - now) / 1000);
  if (!Number.isFinite(left) || left <= 0) return "";
  return `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
}

function PayDeposit({ first, onBack, onChange }: { first: Row; onBack: () => void; onChange: () => void }) {
  const id = str(first.id);
  const q = useQuery({
    queryKey: [...KEY, "request", id],
    queryFn: () => brokerWalletApi.one(id),
    initialData: first,
    refetchInterval: (query) => (str(asRecord(query.state.data).status) === "waiting" ? 10_000 : false),
  });
  const row = asRecord(q.data);
  const state = str(row.status);
  const seen = useRef(state);
  useEffect(() => {
    if (seen.current === state) return;
    seen.current = state;
    onChange();
  }, [state, onChange]);
  const left = useTimeLeft(str(row.expires_at, ""));
  const step = depositStep(state, str(row.provider_status, ""));
  const symbol = str(row.symbol);
  const address = str(row.address, "");
  const extra = str(row.extra_id, "");

  if (state !== "waiting") {
    const done = state === "completed";
    const review = state === "review";
    return (
      <div className="p-6 text-center sm:p-8" role="status">
        <span
          className={cn(
            "mx-auto grid h-16 w-16 place-items-center rounded-full",
            done ? "bg-[var(--success-soft)] text-[var(--success)]" : "bg-[var(--warning-soft)] text-[var(--warning)]",
          )}
        >
          {done ? <Check className="h-8 w-8" aria-hidden /> : review ? <Clock3 className="h-8 w-8" aria-hidden /> : <TriangleAlert className="h-8 w-8" aria-hidden />}
        </span>
        <h2 className="mt-4 text-xl font-semibold">
          {done ? `${money(row.credited)} added` : review ? "Payment in review" : "Payment not completed"}
        </h2>
        <p className="mx-auto mt-2 max-w-xs text-sm text-[var(--fg-muted)]">
          {done
            ? "It is in your wallet balance now."
            : review
              ? "The amount we received is different from the amount requested. Our team will check it and credit what arrived."
              : str(row.note, "") || `This payment was closed. If you already sent the money, contact support with reference ${str(row.reference)}.`}
        </p>
        <Button className="mt-6 h-12 w-full sm:h-12" variant={done ? "default" : "secondary"} onClick={onBack}>
          {done ? "Done" : "New deposit"}
        </Button>
      </div>
    );
  }

  return (
    <div className="p-5 sm:p-6">
      <div className="flex items-center gap-2">
        <Button type="button" variant="ghost" size="icon" className="-ml-2" aria-label="Back to deposit" onClick={onBack}>
          <ArrowLeft className="h-5 w-5" aria-hidden />
        </Button>
        <h2 className="flex-1 text-lg font-semibold">Send {symbol}</h2>
        {left && step === 0 ? (
          <span className="inline-flex items-center gap-1.5 text-sm tabular-nums text-[var(--fg-muted)]">
            <Clock3 className="h-4 w-4" aria-hidden />
            <span className="sr-only">Price held for</span>
            {left}
          </span>
        ) : null}
      </div>

      <div className="mx-auto mt-4 w-fit rounded-2xl bg-white p-4">
        <QRCodeSVG value={address} size={184} level="M" title={`${symbol} address`} />
      </div>

      <dl className="mt-5 divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)]">
        <PayLine label="Exact amount" copy={str(row.pay_amount)}>
          <span className="text-lg font-semibold tabular-nums">
            {str(row.pay_amount)} {symbol}
          </span>
        </PayLine>
        <PayLine label="Address" copy={address}>
          <span className="break-all font-mono text-[13px] leading-snug">{address}</span>
        </PayLine>
        {extra ? (
          <PayLine label="Memo (required)" copy={extra}>
            <span className="break-all font-mono text-[13px]">{extra}</span>
          </PayLine>
        ) : null}
        <PayLine label="Network">{str(row.network)}</PayLine>
      </dl>

      <p className="mt-4 flex gap-2 rounded-[var(--radius-sm)] bg-[var(--warning-soft)] px-3 py-2.5 text-xs leading-relaxed">
        <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warning)]" aria-hidden />
        <span>
          Send only {symbol} on {str(row.network)}. Another coin or network can be lost. Make sure the full amount
          arrives after your wallet&apos;s fee.
        </span>
      </p>

      <ol className="mt-5 grid grid-cols-3 gap-2 text-center text-xs" aria-label="Payment progress">
        {["Waiting for transfer", "Confirming", "Added to wallet"].map((label, i) => (
          <li key={label} aria-current={i === step ? "step" : undefined} className={i <= step ? "text-[var(--fg)]" : "text-[var(--fg-muted)]"}>
            <span className={cn("mb-2 block h-1 rounded-full", i < step ? "bg-[var(--success)]" : i === step ? "animate-pulse bg-[var(--accent)] motion-reduce:animate-none" : "bg-[var(--surface-3)]")} />
            {label}
          </li>
        ))}
      </ol>
      <p className="mt-4 text-center text-xs text-[var(--fg-muted)]">
        You can close this page. The deposit is added by itself.{" "}
        <span className="whitespace-nowrap">Reference {str(row.reference)}</span>
      </p>
    </div>
  );
}

function PayLine({ label, copy, children }: { label: string; copy?: string; children: ReactNode }) {
  return (
    <div className="flex items-center gap-3 px-3 py-3">
      <div className="min-w-0 flex-1">
        <dt className="text-xs text-[var(--fg-muted)]">{label}</dt>
        <dd className="mt-0.5 text-sm">{children}</dd>
      </div>
      {copy ? <CopyButton value={copy} label={label.toLowerCase()} /> : null}
    </div>
  );
}

function Withdraw({ data, onDone, onDeposit }: { data: Row; onDone: () => void; onDeposit: () => void }) {
  const coins = asList(data.coins)
    .map(asRecord)
    .filter((c) => c.can_withdraw === true);
  const limits = asRecord(data.limits);
  const [picked, setPicked] = useState("");
  const [amount, setAmount] = useState("");
  const [address, setAddress] = useState("");
  const [touched, setTouched] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const key = useRequestKey();
  const coin = coins.find((c) => str(c.id) === picked) ?? coins[0];
  const issue = amountProblem({
    kind: "withdrawal",
    amount,
    min: num(limits.min, 20),
    max: num(limits.max, 10_000),
    available: num(data.available, 0),
  });
  const addressIssue = address.trim().length < 10 ? "Paste the address you want the money sent to." : "";
  const send = useMutation({
    mutationFn: () =>
      brokerWalletApi.withdraw({
        coin: str(coin?.id),
        amount: amount.trim(),
        address: address.trim(),
        idempotency_key: key.get(),
      }),
    onSuccess: () => {
      toast.success("Withdrawal requested. We will review it and send it.");
      key.reset();
      setAmount("");
      setAddress("");
      setTouched(false);
      setConfirming(false);
    },
    onError: (e) => {
      setConfirming(false);
      toast.error(problem(e));
    },
    onSettled: onDone,
  });
  const edit = (fn: () => void) => {
    key.reset();
    fn();
  };

  if (!coin)
    return (
      <Empty title="Deposit first">
        Withdrawals go out in a coin you have deposited with.
        <Button className="mt-5 h-11 w-full" variant="secondary" onClick={onDeposit}>
          Make a deposit
        </Button>
      </Empty>
    );

  if (confirming)
    return (
      <div className="p-5 sm:p-6">
        <h2 className="text-lg font-semibold">Check before you send</h2>
        <p className="mt-5 text-4xl font-semibold tabular-nums">{money(amount)}</p>
        <dl className="mt-5 divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)]">
          <PayLine label="Paid in">
            {str(coin.symbol)} on {str(coin.network)}
          </PayLine>
          <PayLine label="To this address">
            <span className="break-all font-mono text-[13px]">{address.trim()}</span>
          </PayLine>
        </dl>
        <p className="mt-4 text-xs leading-relaxed text-[var(--fg-muted)]">
          A crypto payment cannot be taken back. Compare the address with the one in your own wallet. The network fee may
          reduce what arrives.
        </p>
        <div className="mt-5 grid grid-cols-2 gap-3">
          <Button variant="secondary" className="h-12 sm:h-12" disabled={send.isPending} onClick={() => setConfirming(false)}>
            Edit
          </Button>
          <Button className="h-12 sm:h-12" disabled={send.isPending} onClick={() => send.mutate()}>
            {send.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
            Withdraw
          </Button>
        </div>
      </div>
    );

  return (
    <form
      className="space-y-6 p-5 sm:p-6"
      onSubmit={(e) => {
        e.preventDefault();
        setTouched(true);
        if (!issue && !addressIssue) setConfirming(true);
      }}
    >
      <h2 className="text-lg font-semibold">Withdraw</h2>
      <AmountField
        id="withdraw-amount"
        value={amount}
        issue={touched ? issue : ""}
        help={`${money(data.available)} available. The minimum is ${money(limits.min)}.`}
        onChange={(v) => edit(() => setAmount(v))}
      >
        <Button
          type="button"
          size="sm"
          variant="secondary"
          className="mt-3"
          disabled={num(data.available, 0) <= 0}
          onClick={() => edit(() => setAmount(str(data.available, "")))}
        >
          Withdraw all
        </Button>
      </AmountField>
      <CoinPicker legend="Receive in" coins={coins} value={str(coin.id)} onPick={(id) => edit(() => setPicked(id))} />
      <div>
        <Label htmlFor="withdraw-address">
          Your {str(coin.symbol)} address on {str(coin.network)}
        </Label>
        <Input
          id="withdraw-address"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          className="mt-2 h-12 font-mono text-sm sm:h-12"
          value={address}
          aria-invalid={touched && Boolean(addressIssue)}
          aria-describedby="withdraw-address-help"
          onChange={(e) => edit(() => setAddress(e.target.value))}
        />
        {touched && addressIssue ? (
          <p id="withdraw-address-help" role="alert" className="mt-2 text-xs text-[var(--danger)]">
            {addressIssue}
          </p>
        ) : null}
      </div>
      <Button type="submit" className="h-12 w-full text-base sm:h-12">
        Continue
      </Button>
    </form>
  );
}
