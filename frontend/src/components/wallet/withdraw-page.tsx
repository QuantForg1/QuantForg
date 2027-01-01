"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  AmountField,
  Empty,
  PayLine,
  StepHeader,
  useRequestKey,
  useWallet,
  WALLET_KEY,
} from "@/components/wallet/wallet-flow";
import { CoinMark, problem, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { amountProblem, money } from "@/lib/wallet/wallet-form";

const PHONE_HINT: Record<string, string> = {
  momo_rw: "+250 7XX XXX XXX",
  momo_ke: "+254 7XX XXX XXX",
  momo_tz: "+255 7XX XXX XXX",
};

export function WithdrawPage() {
  const q = useWallet();
  return (
    <div className="mx-auto w-full max-w-xl">
      {q.isLoading ? (
        <DeskSkeleton rows={4} />
      ) : q.isError ? (
        <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />
      ) : (
        <Withdraw data={asRecord(q.data)} />
      )}
    </div>
  );
}

function Withdraw({ data }: { data: Row }) {
  const qc = useQueryClient();
  const router = useRouter();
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
  const phone = str(coin?.group) === "mobile_money";
  const card = str(coin?.group) === "card";
  const addressIssue =
    card || address.trim().length >= 10
      ? ""
      : phone
        ? "Enter your number with the country code."
        : "Paste the address you want the money sent to.";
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
      router.push("/funds");
    },
    onError: (e) => {
      setConfirming(false);
      toast.error(problem(e));
    },
    onSettled: () => void qc.invalidateQueries({ queryKey: WALLET_KEY }),
  });
  const edit = (fn: () => void) => {
    key.reset();
    fn();
  };

  if (!coin)
    return (
      <>
        <StepHeader title="Withdraw" back="/funds" />
        <Card>
          <Empty title="Deposit first">Withdrawals go out in a coin you have deposited with.</Empty>
          <div className="px-6 pb-6">
            <Button asChild className="h-12 w-full sm:h-12">
              <Link href="/funds/deposit">Make a deposit</Link>
            </Button>
          </div>
        </Card>
      </>
    );

  if (confirming)
    return (
      <>
        <StepHeader title="Check before you send" back={() => setConfirming(false)} />
        <Card className="p-5 sm:p-6">
          <p className="text-4xl font-semibold tabular-nums">{money(amount)}</p>
          <dl className="mt-5 divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)]">
            <PayLine label="Paid in">
              {str(coin.symbol)}, {str(coin.network)}
            </PayLine>
            <PayLine label={phone ? "To this number" : card ? "To" : "To this address"}>
              <span className="break-all font-mono text-[13px]">
                {card ? "The card you paid with" : address.trim()}
              </span>
            </PayLine>
          </dl>
          <p className="mt-4 text-xs leading-relaxed text-[var(--fg-muted)]">
            {card
              ? "We refund the card you deposited with. Your bank decides how long it takes to show."
              : phone
                ? "Check the number. The money is sent in your local currency at the rate of the day it is paid."
                : "A crypto payment cannot be taken back. Compare the address with the one in your own wallet. The network fee may reduce what arrives."}
          </p>
          <div className="mt-5 grid grid-cols-2 gap-3">
            <Button
              variant="secondary"
              className="h-12 sm:h-12"
              disabled={send.isPending}
              onClick={() => setConfirming(false)}
            >
              Edit
            </Button>
            <Button className="h-12 sm:h-12" disabled={send.isPending} onClick={() => send.mutate()}>
              {send.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
              Withdraw
            </Button>
          </div>
        </Card>
      </>
    );

  return (
    <>
      <StepHeader title="Withdraw" back="/funds" />
      <Card>
        <form
          className="space-y-6 p-5 sm:p-6"
          onSubmit={(e) => {
            e.preventDefault();
            setTouched(true);
            if (!issue && !addressIssue) setConfirming(true);
          }}
        >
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
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Receive in</legend>
            <div className="grid gap-2">
              {coins.map((c) => {
                const id = str(c.id);
                const on = id === str(coin.id);
                return (
                  <label
                    key={id}
                    className={cn(
                      "flex min-h-14 cursor-pointer items-center gap-3 rounded-xl border px-3 py-2 transition-colors focus-within:ring-2 focus-within:ring-[var(--ring)]",
                      on
                        ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                        : "border-[var(--border)] hover:border-[var(--border-strong)]",
                    )}
                  >
                    <input
                      type="radio"
                      name="withdraw-coin"
                      className="sr-only"
                      checked={on}
                      onChange={() => edit(() => setPicked(id))}
                    />
                    {str(c.group) === "crypto" ? <CoinMark symbol={str(c.symbol)} /> : null}
                    <span>
                      <span className="block text-sm font-medium">{str(c.symbol)}</span>
                      <span className="block text-xs text-[var(--fg-muted)]">
                        {str(c.group) === "mobile_money" ? `${str(c.label)}, ${str(c.network)}` : str(c.network)}
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>
          </fieldset>
          {card ? null : (
            <div>
              <Label htmlFor="withdraw-address">
                {phone
                  ? `Your mobile money number in ${str(coin.network)}`
                  : `Your ${str(coin.symbol)} address on ${str(coin.network)}`}
              </Label>
              <Input
                id="withdraw-address"
                autoComplete="off"
                inputMode={phone ? "tel" : undefined}
                placeholder={phone ? PHONE_HINT[str(coin.id)] : undefined}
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
          )}
          <Button type="submit" className="h-12 w-full text-base sm:h-12">
            Continue
          </Button>
        </form>
      </Card>
    </>
  );
}
