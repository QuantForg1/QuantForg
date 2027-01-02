"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Sparkles, X } from "lucide-react";
import { cn } from "@/lib/utils";

const PHRASES = [
  "Send me a chart screenshot",
  "Where is gold heading today?",
  "Key support and resistance now",
  "Ask me in any language",
];

const HIDDEN_PREFIXES = ["/funds", "/verification", "/ai-assistant", "/intelligence", "/admin", "/login", "/register", "/mfa", "/support"];
const DISMISS_KEY = "qf_ai_fab_bubble_hidden";

function useTypedPhrase(active: boolean): string {
  const [text, setText] = useState(PHRASES[0]);
  useEffect(() => {
    if (!active) return;
    const reduce =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      setText(PHRASES[0]);
      return;
    }
    let phrase = 0;
    let chars = 0;
    let deleting = false;
    let timer = 0;
    const tick = () => {
      const full = PHRASES[phrase];
      if (!deleting) {
        chars += 1;
        setText(full.slice(0, chars));
        if (chars >= full.length) {
          deleting = true;
          timer = window.setTimeout(tick, 1800);
          return;
        }
        timer = window.setTimeout(tick, 55);
        return;
      }
      chars -= 2;
      if (chars <= 0) {
        chars = 0;
        deleting = false;
        phrase = (phrase + 1) % PHRASES.length;
        setText("");
        timer = window.setTimeout(tick, 350);
        return;
      }
      setText(full.slice(0, chars));
      timer = window.setTimeout(tick, 28);
    };
    setText("");
    timer = window.setTimeout(tick, 600);
    return () => window.clearTimeout(timer);
  }, [active]);
  return text;
}

/**
 * Floating entry point to QuantForg AI. Opens the full-screen assistant page,
 * where chart screenshots and images are analysed. Purely a link: it never
 * reads account data or affects trading.
 */
export function AiAssistantFab({ placement = "app" }: { placement?: "app" | "public" }) {
  const pathname = usePathname() || "";
  const [bubble, setBubble] = useState(true);
  useEffect(() => {
    try {
      if (window.sessionStorage.getItem(DISMISS_KEY) === "1") setBubble(false);
    } catch {
      /* storage unavailable: keep the bubble */
    }
    // Phones: the hint covers content, so it folds into the orb after a while.
    if (!window.matchMedia("(max-width: 639px)").matches) return;
    const t = window.setTimeout(() => setBubble(false), 12_000);
    return () => window.clearTimeout(t);
  }, []);
  const hidden = HIDDEN_PREFIXES.some((p) => pathname === p || pathname.startsWith(`${p}/`));
  const typed = useTypedPhrase(bubble && !hidden);
  if (hidden) return null;

  return (
    <div
      className={cn(
        "qf-ai-fab-dock pointer-events-none fixed right-3 z-40 flex items-end gap-2 sm:right-5",
        placement === "app"
          ? "bottom-[calc(5.75rem+env(safe-area-inset-bottom))] lg:bottom-6"
          : "bottom-[calc(1.25rem+env(safe-area-inset-bottom))]",
      )}
    >
      {bubble ? (
        <div className="qf-ai-bubble pointer-events-auto relative mb-2 flex max-w-[min(15rem,calc(100vw-6.5rem))] items-center gap-1.5 rounded-2xl rounded-br-md border border-[color-mix(in_srgb,var(--accent)_35%,var(--border))] bg-[color-mix(in_srgb,var(--surface)_92%,transparent)] py-2 pl-3 pr-1.5 text-[13px] font-medium text-[var(--fg)] shadow-[var(--shadow-card)] backdrop-blur-md">
          <Link href="/ai-assistant" className="min-w-0 flex-1" aria-label="Open QuantForg AI Assistant">
            <span className="block text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">
              QuantForg AI
            </span>
            <span className="block min-h-[1.25rem] truncate">
              {typed}
              <span className="qf-ai-caret" aria-hidden />
            </span>
          </Link>
          <button
            type="button"
            aria-label="Hide hint"
            className="shrink-0 rounded-full p-1 text-[var(--fg-subtle)] hover:text-[var(--fg)]"
            onClick={() => {
              setBubble(false);
              try {
                window.sessionStorage.setItem(DISMISS_KEY, "1");
              } catch {
                /* ignore */
              }
            }}
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      ) : null}
      <Link
        href="/ai-assistant"
        aria-label="Open QuantForg AI Assistant"
        className="qf-ai-orb qf-ai-fab pointer-events-auto relative inline-flex h-14 w-14 shrink-0 items-center justify-center rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--bg)]"
      >
        <Sparkles className="qf-ai-spark h-6 w-6" aria-hidden />
      </Link>
    </div>
  );
}
