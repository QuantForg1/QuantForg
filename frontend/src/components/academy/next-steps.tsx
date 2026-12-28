import { ArrowUpRight, Sparkles, Wrench } from "lucide-react";
import Link from "next/link";
import { nextSteps } from "@/lib/academy/next-steps";

/** Practise with free tools, then see the QuantForg product that applies the course. */
export function NextSteps({ slug, compact = false }: { slug: string; compact?: boolean }) {
  const { tools, product } = nextSteps(slug);
  const shown = compact ? tools.slice(0, 2) : tools;
  return (
    <section aria-labelledby={`next-${slug}`} className={compact ? "mt-10" : "mt-12"}>
      <h2 id={`next-${slug}`} className="flex items-center gap-2 text-base font-semibold text-[var(--fg)]">
        <Wrench className="size-4 text-[var(--accent)]" aria-hidden /> Put it into practice
      </h2>
      <div className={`mt-3 grid gap-3 ${compact ? "sm:grid-cols-3" : "sm:grid-cols-2 lg:grid-cols-4"}`}>
        {shown.map((t) => (
          <Link key={t.href} href={t.href} className="group rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface-2)] p-4 transition hover:border-[var(--accent)]">
            <span className="flex items-center justify-between text-sm font-semibold text-[var(--fg)]">
              {t.title}
              <ArrowUpRight className="size-4 text-[var(--fg-subtle)] group-hover:text-[var(--accent)]" aria-hidden />
            </span>
            <span className="mt-1 block text-xs leading-relaxed text-[var(--fg-muted)]">{t.text}</span>
            <span className="mt-2 inline-block text-[10px] font-semibold uppercase tracking-wider text-[var(--success)]">Free tool</span>
          </Link>
        ))}
        <Link
          href={product.href}
          className="group rounded-[var(--radius-os)] border border-[color-mix(in_srgb,var(--accent)_50%,transparent)] bg-[color-mix(in_srgb,var(--accent)_10%,transparent)] p-4 transition hover:border-[var(--accent)]"
        >
          <span className="flex items-center justify-between text-sm font-semibold text-[var(--fg)]">
            <span className="flex items-center gap-1.5">
              <Sparkles className="size-4 text-[var(--accent)]" aria-hidden />
              {product.title}
            </span>
            <ArrowUpRight className="size-4 text-[var(--accent)]" aria-hidden />
          </span>
          <span className="mt-1 block text-xs leading-relaxed text-[var(--fg-muted)]">{product.text}</span>
          <span className="mt-2 inline-block text-[10px] font-semibold uppercase tracking-wider text-[var(--accent)]">QuantForg</span>
        </Link>
      </div>
    </section>
  );
}
