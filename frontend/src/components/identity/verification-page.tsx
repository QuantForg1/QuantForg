"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  ArrowRight,
  Check,
  Clock3,
  IdCard,
  Loader2,
  ScanFace,
  ShieldCheck,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { useIdentity } from "@/components/identity/use-identity";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { problem } from "@/components/wallet/wallet-parts";
import { identityApi } from "@/lib/api/endpoints";
import { asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";

type Tone = "accent" | "success" | "warning" | "danger";

const TONE: Record<Tone, string> = {
  accent: "bg-[var(--accent-soft)] text-[var(--accent)]",
  success: "bg-[var(--success-soft)] text-[var(--success)]",
  warning: "bg-[var(--warning-soft)] text-[var(--warning)]",
  danger: "bg-[var(--danger-soft)] text-[var(--danger)]",
};

export function VerificationPage() {
  const router = useRouter();
  // Didit adds this when it sends the person back. It only makes us look sooner.
  const returned = useSearchParams().has("verificationSessionId");
  const [cameBack] = useState(returned);
  const [slow, setSlow] = useState(false);
  const q = useIdentity(cameBack && !slow);
  const now = q.data ? str(asRecord(q.data).state, "none") : "";
  // "You are verified" is shown once, to the person who just did it.
  const [celebrate, setCelebrate] = useState(returned);
  if (now && now !== "approved" && !celebrate) setCelebrate(true);
  const done = now === "approved";
  useEffect(() => {
    if (!done) return;
    if (celebrate) window.history.replaceState(null, "", "/verification");
    else router.replace("/funds");
  }, [done, celebrate, router]);
  useEffect(() => {
    if (!cameBack) return;
    const t = setTimeout(() => setSlow(true), 25_000);
    return () => clearTimeout(t);
  }, [cameBack]);
  const [agreed, setAgreed] = useState(false);
  const start = useMutation({
    mutationFn: identityApi.start,
    onSuccess: (raw) => {
      const url = str(asRecord(raw).url, "");
      if (url.startsWith("https://")) window.location.assign(url);
    },
    onError: (e) => {
      toast.error(problem(e));
      void q.refetch();
    },
  });

  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const state = str(data.state, "none");
  const tries = num(data.tries_left, 0);

  if (state === "approved" && !celebrate) return <DeskSkeleton rows={5} />;
  if (state === "approved")
    return (
      <Result
        tone="success"
        icon={Check}
        title="You are verified"
        action={
          <Button asChild className="mt-6 h-11 w-full rounded-xl text-sm font-semibold sm:h-11">
            <Link href="/funds">Go to my wallet</Link>
          </Button>
        }
      >
        Your identity is confirmed on QuantForg. You will not be asked again.
      </Result>
    );
  if (state === "in_review")
    return (
      <Result tone="warning" icon={Clock3} title="We are reviewing your documents">
        You do not need to do anything. This page updates by itself when the review is done.
      </Result>
    );
  if (state === "declined" && (data.under_age === true || tries <= 0))
    return (
      <Result
        tone="danger"
        icon={TriangleAlert}
        title="We could not verify you"
        action={
          <Button asChild className="mt-6 h-11 w-full rounded-xl text-sm font-semibold sm:h-11">
            <Link href="/support">Contact support</Link>
          </Button>
        }
      >
        {data.under_age === true
          ? "You must be 18 or older to use this service."
          : "You have used all your tries for now. Our support team can help you."}
      </Result>
    );
  if (data.ready !== true)
    return (
      <Result tone="warning" icon={Clock3} title="Verification opens soon">
        You will be able to confirm your identity here. You can keep using QuantForg meanwhile.
      </Result>
    );

  if (cameBack && !slow && (state === "in_progress" || state === "not_started"))
    return (
      <Result tone="accent" icon={Loader2} spin title="Checking your result">
        This takes a few seconds. Keep this page open.
      </Result>
    );

  const again = state === "declined" || state === "expired";
  const started = state === "in_progress" || state === "not_started";
  const busy = start.isPending || start.isSuccess;
  return (
    <form
      className="mx-auto w-full max-w-xl"
      onSubmit={(e) => {
        e.preventDefault();
        if (agreed && !busy) start.mutate();
      }}
    >
      <header className="mb-6 text-center sm:mb-8">
        <h1 className="text-balance text-2xl font-bold tracking-tight sm:text-4xl">Verify your identity</h1>
        <p className="mx-auto mt-2 max-w-md text-pretty text-sm text-[var(--fg)]/80 sm:text-base">
          Show your ID and your face. It usually takes a few minutes.
        </p>
      </header>

      {state === "test_passed" ? (
        <Note>This was a test check, so it does not count. Run it again when live checks are on.</Note>
      ) : again ? (
        <Note>
          {state === "declined"
            ? `The last check did not pass. Use a clear photo in good light, with no glare. You have ${tries} ${tries === 1 ? "try" : "tries"} left.`
            : "The last check was not finished. You can start again."}
        </Note>
      ) : started ? (
        <Note>You already started. Continue where you stopped.</Note>
      ) : null}

      <Card className="p-5 sm:p-8">
        <ol className="space-y-5">
          <Step icon={IdCard} title="Your document">
            National ID, passport or driving licence. It must be valid, and the original, not a copy.
          </Step>
          <Step icon={ScanFace} title="Your face">
            A short selfie, to confirm the document is yours.
          </Step>
          <Step icon={ShieldCheck} title="The result">
            You come back here, and the result appears on this page.
          </Step>
        </ol>
        <p className="mt-6 border-t border-[var(--border)] pt-5 text-xs leading-relaxed text-[var(--fg-muted)]">
          The check is done by Didit on its own secure page. Didit keeps your photos and document details. QuantForg
          keeps only the result, the document type and its country.
        </p>
        <label className="mt-4 flex cursor-pointer items-start gap-3 text-sm leading-relaxed">
          <input
            type="checkbox"
            className="mt-1 h-4 w-4 accent-[var(--accent)]"
            checked={agreed}
            onChange={(e) => setAgreed(e.target.checked)}
          />
          <span>
            I agree that Didit checks my document and my face to confirm who I am, as described in the{" "}
            <Link href="/privacy" className="text-[var(--accent)] underline underline-offset-2">
              Privacy Policy
            </Link>
            .
          </span>
        </label>
        <Button
          type="submit"
          className="mt-5 h-11 w-full rounded-xl text-sm font-semibold sm:h-11"
          disabled={!agreed || busy}
        >
          {busy ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
          {busy ? "Opening Didit" : started ? "Continue" : again ? "Try again" : "Start verification"}
          {busy ? null : <ArrowRight className="h-5 w-5" aria-hidden />}
        </Button>
      </Card>
    </form>
  );
}

function Step({ icon: Icon, title, children }: { icon: LucideIcon; title: string; children: ReactNode }) {
  return (
    <li className="flex gap-4">
      <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
        <Icon className="h-5 w-5" aria-hidden />
      </span>
      <div>
        <p className="font-semibold">{title}</p>
        <p className="mt-0.5 text-sm leading-relaxed text-[var(--fg-muted)]">{children}</p>
      </div>
    </li>
  );
}

function Note({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="mb-4 rounded-xl bg-[var(--warning-soft)] px-4 py-3 text-sm leading-relaxed">
      {children}
    </p>
  );
}

function Result({
  spin,
  tone,
  icon: Icon,
  title,
  action,
  children,
}: {
  spin?: boolean;
  tone: Tone;
  icon: LucideIcon;
  title: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Card className="mx-auto w-full max-w-xl p-6 text-center sm:p-10" role="status">
      <span className={cn("mx-auto grid h-16 w-16 place-items-center rounded-full", TONE[tone])}>
        <Icon className={cn("h-8 w-8", spin && "animate-spin motion-reduce:animate-none")} aria-hidden />
      </span>
      <h1 className="mt-4 text-balance text-2xl font-semibold">{title}</h1>
      <p className="mx-auto mt-2 max-w-sm text-pretty text-sm text-[var(--fg-muted)]">{children}</p>
      {action}
    </Card>
  );
}
