"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { ArrowRight, Clock3, ShieldCheck } from "lucide-react";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { useIdentity } from "@/components/identity/use-identity";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { problem, type Row } from "@/components/wallet/wallet-parts";
import { asRecord, str } from "@/lib/desk";
import { cn } from "@/lib/utils";

/** The wallet opens only for a verified person. The server checks it again. */
export function WalletGate({ children }: { children: ReactNode }) {
  const q = useIdentity();
  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const identity = asRecord(q.data);
  return identity.verified === true ? children : <VerifyFirst identity={identity} />;
}

const TEXT: Record<string, { title: string; text: string; action?: string }> = {
  none: {
    title: "Verify your account",
    text: "Confirm who you are to use your wallet. It stops anyone else from using your name.",
    action: "Verify my account",
  },
  started: {
    title: "Finish your verification",
    text: "You already started. Complete it to use your wallet.",
    action: "Continue",
  },
  in_review: {
    title: "We are reviewing your documents",
    text: "You do not need to do anything. Your wallet opens here as soon as the review is done.",
  },
  declined: {
    title: "We could not verify you yet",
    text: "Your last check did not pass. Your wallet opens once your account is verified.",
    action: "See what to do",
  },
  soon: { title: "Verification opens soon", text: "You will need to verify your account before you use your wallet." },
};

export function verifyText(identity: Row) {
  const state = str(identity.state, "none");
  const key =
    state === "in_review" || state === "declined"
      ? state
      : identity.ready !== true
        ? "soon"
        : state === "in_progress" || state === "not_started"
          ? "started"
          : "none";
  return TEXT[key] ?? TEXT.none!;
}

function VerifyFirst({ identity }: { identity: Row }) {
  const { title, text, action } = verifyText(identity);
  const Icon = action ? ShieldCheck : Clock3;
  return (
    <Card className="mx-auto w-full max-w-xl p-6 text-center sm:p-10">
      <span
        className={cn(
          "mx-auto grid h-16 w-16 place-items-center rounded-full",
          action ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "bg-[var(--warning-soft)] text-[var(--warning)]",
        )}
      >
        <Icon className="h-8 w-8" aria-hidden />
      </span>
      <h1 className="mt-5 text-balance text-2xl font-bold tracking-tight sm:text-3xl">{title}</h1>
      <p className="mx-auto mt-2 max-w-sm text-pretty text-sm leading-relaxed text-[var(--fg)]/80 sm:text-base">
        {text}
      </p>
      {action ? (
        <>
          <Button asChild className="mt-6 h-11 w-full rounded-xl text-sm font-semibold sm:h-11">
            <Link href="/verification">
              {action}
              <ArrowRight className="h-5 w-5" aria-hidden />
            </Link>
          </Button>
          <p className="mt-4 text-xs leading-relaxed text-[var(--fg-muted)]">
            Have your ID card, passport or driving licence ready. It usually takes a few minutes.
          </p>
        </>
      ) : null}
    </Card>
  );
}
