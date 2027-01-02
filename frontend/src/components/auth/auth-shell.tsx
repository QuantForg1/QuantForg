import Link from "next/link";
import { BarChart3, Brain, Shield, Zap } from "lucide-react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MountainBackdrop } from "@/components/brand/mountain-backdrop";

const POINTS = [
  {
    title: "Real Market Analysis",
    body: "Research on the connected gold feed. A chart is not a filled order.",
    icon: BarChart3,
    tone: "bg-[var(--accent)]",
  },
  {
    title: "Automated Execution",
    body: "From signal to broker only after the existing risk gates pass.",
    icon: Brain,
    tone: "bg-[var(--accent-hover)]",
  },
  {
    title: "Advanced Risk Management",
    body: "Saved limits can block an order before it is sent.",
    icon: Shield,
    tone: "bg-[var(--accent-active)]",
  },
  {
    title: "24/5 Trading",
    body: "Active Monday to Friday. The weekend is not marked as a live session.",
    icon: Zap,
    tone: "bg-[var(--success)]",
  },
] as const;

export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden">
      <MountainBackdrop intensity="vivid" />
      <header className="relative z-10 flex items-center justify-center px-4 py-5 sm:px-8 lg:justify-start">
        <Link href="/">
          <BrandLogo size={36} priority caption={false} />
        </Link>
      </header>
      <main
        id="main-content"
        className="relative z-10 mx-auto grid w-full max-w-6xl flex-1 items-center gap-8 px-4 pb-[max(1.5rem,env(safe-area-inset-bottom))] sm:px-8 lg:grid-cols-[1fr_minmax(0,440px)] lg:gap-10"
        tabIndex={-1}
      >
        <section className="hidden max-w-xl lg:block">
          <h2 className="font-[family-name:var(--font-display)] text-[1.7rem] leading-[1.12] tracking-tight sm:text-4xl lg:text-5xl">
            Trade Smarter with <span className="text-[var(--accent-hover)]">Institutional Intelligence.</span>
          </h2>
          <p className="mt-4 text-base leading-relaxed text-[var(--fg-muted)]">
            Connect your broker, let QuantForg analyze markets, manage risk, and execute trades under your approved
            settings.
          </p>
          <ul className="mt-8 space-y-4">
            {POINTS.map((point) => {
              const Icon = point.icon;
              return (
                <li key={point.title} className="flex gap-3">
                  <span
                    className={`mt-0.5 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white shadow-[0_8px_20px_rgba(2,8,24,0.35)] ${point.tone}`}
                  >
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <span>
                    <span className="block font-semibold">{point.title}</span>
                    <span className="mt-0.5 block text-sm text-[var(--fg-muted)]">{point.body}</span>
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
        <section className="qf-auth-card qf-glass-card mx-auto w-full max-w-[440px] rounded-[1.25rem] border border-white/15 p-5 shadow-[var(--shadow-elevated)] sm:p-8">
          <div className="mb-6 flex flex-col items-center text-center">
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1>
            <p className="mt-2 text-sm leading-relaxed text-[var(--fg-muted)]">{subtitle}</p>
          </div>
          {children}
        </section>
      </main>
      <footer className="relative z-10 px-4 pb-6 pt-2">
        <nav aria-label="Legal" className="flex items-center justify-center gap-6 text-xs text-[var(--fg-muted)]">
          {[
            ["/terms", "Terms"],
            ["/privacy", "Privacy"],
          ].map(([href, label]) => (
            <Link key={href} href={href!} className="inline-flex min-h-9 items-center hover:text-[var(--fg)]">
              {label}
            </Link>
          ))}
        </nav>
      </footer>
    </div>
  );
}
