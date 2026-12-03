"use client";

import Link from "next/link";
import { forwardRef } from "react";
import { Crown } from "lucide-react";
import { cn } from "@/lib/utils";

/** The single message customers without a plan see where broker status used to be. */
export const SubscribeRequiredCard = forwardRef<
  HTMLDivElement,
  { title?: string; className?: string }
>(function SubscribeRequiredCard({ title = "Subscription required", className }, ref) {
  return (
    <div
      ref={ref}
      role="status"
      data-testid="subscribe-required-card"
      tabIndex={-1}
      className={cn(
        "overflow-hidden rounded-2xl border border-[color-mix(in_srgb,#f25c05_40%,var(--border))] bg-[color-mix(in_srgb,#f25c05_8%,transparent)] px-4 py-5 text-center outline-none sm:px-6",
        className,
      )}
    >
      <p className="text-base font-semibold text-[var(--fg)]">{title}</p>
      <p className="mx-auto mt-1.5 max-w-md text-sm leading-relaxed text-[var(--fg-muted)]">
        A QuantForg subscription is required to continue. Subscribe to activate the robot on
        this account.
      </p>
      <Link
        href="/pricing"
        className="mt-4 inline-flex items-center gap-2.5 rounded-full bg-[linear-gradient(180deg,#ff8a1f,#f25c05)] px-8 py-3 text-base font-semibold text-white shadow-[0_12px_30px_-8px_rgba(242,92,5,0.75)] transition hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange-300"
      >
        <Crown className="h-4 w-4" fill="currentColor" aria-hidden />
        Subscribe Now
      </Link>
    </div>
  );
});
