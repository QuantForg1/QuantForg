import { type BillingPlan, discountPercent, formatUsd } from "@/lib/billing/plans";
import { cn } from "@/lib/utils";

/** Discounted monthly price with the previous price struck through. */
export function PlanPrice({
  plan,
  size = "lg",
  className,
  suffix = "/ month",
}: {
  plan: Pick<BillingPlan, "monthlyPriceUsd" | "listPriceUsd">;
  size?: "sm" | "lg";
  className?: string;
  suffix?: string | null;
}) {
  const off = discountPercent(plan);
  return (
    <span className={cn("inline-flex flex-wrap items-baseline gap-x-2 gap-y-1", className)}>
      {off > 0 && plan.listPriceUsd ? (
        <s
          className={cn(
            "font-medium text-[var(--fg-subtle)] decoration-[#f25c05] decoration-2",
            size === "lg" ? "text-lg" : "text-sm",
          )}
          aria-label={`Was ${formatUsd(plan.listPriceUsd)}`}
        >
          {formatUsd(plan.listPriceUsd)}
        </s>
      ) : null}
      <span
        className={cn(
          "font-semibold tabular-nums text-[var(--fg)]",
          size === "lg" ? "text-3xl tracking-tight" : "text-base",
        )}
      >
        {formatUsd(plan.monthlyPriceUsd)}
      </span>
      {suffix ? <span className="text-sm font-normal text-[var(--fg-muted)]">{suffix}</span> : null}
      {off > 0 ? (
        <span className="rounded-full bg-[color-mix(in_srgb,#f25c05_14%,transparent)] px-2 py-0.5 text-[11px] font-semibold text-[#ff8a1f]">
          Save {formatUsd((plan.listPriceUsd ?? 0) - plan.monthlyPriceUsd)} ({off}% off)
        </span>
      ) : null}
    </span>
  );
}
