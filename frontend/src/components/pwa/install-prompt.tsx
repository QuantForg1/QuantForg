"use client";

import { Download, Share, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { BrandMark } from "@/components/brand/brand-logo";
import { useEffect, useState } from "react";

type BIPEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

const KEY = "qf-install-dismissed-at";
const QUIET_DAYS = 14;

function dismissedRecently(): boolean {
  try {
    const at = Number(window.localStorage.getItem(KEY) || 0);
    return Date.now() - at < QUIET_DAYS * 86_400_000;
  } catch {
    return false;
  }
}

function standalone(): boolean {
  return (
    window.matchMedia?.("(display-mode: standalone)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

/**
 * Offers "Install QuantForg" on phones: the browser's own install sheet on
 * Android/Chrome, and Share → Add to Home Screen steps on iPhone Safari.
 * Hidden once installed, and for two weeks after "Not now".
 */
export function InstallPrompt() {
  const pathname = usePathname();
  const [evt, setEvt] = useState<BIPEvent | null>(null);
  const [ios, setIos] = useState(false);
  const [show, setShow] = useState(false);

  useEffect(() => {
    if (standalone() || dismissedRecently()) return;
    const onPrompt = (e: Event) => {
      e.preventDefault();
      setEvt(e as BIPEvent);
      setShow(true);
    };
    window.addEventListener("beforeinstallprompt", onPrompt);
    const ua = navigator.userAgent;
    const isIos = /iPhone|iPad|iPod/.test(ua) && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua);
    let timer: ReturnType<typeof setTimeout> | undefined;
    if (isIos) {
      setIos(true);
      timer = setTimeout(() => setShow(true), 20_000);
    }
    const onInstalled = () => setShow(false);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      window.removeEventListener("appinstalled", onInstalled);
      if (timer) clearTimeout(timer);
    };
  }, []);

  if (!show || pathname?.startsWith("/tg")) return null;

  const close = () => {
    try {
      window.localStorage.setItem(KEY, String(Date.now()));
    } catch {
      /* ignore */
    }
    setShow(false);
  };

  return (
    <div
      role="dialog"
      aria-label="Install QuantForg"
      className="fixed inset-x-3 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-[60] mx-auto max-w-md rounded-2xl border border-[var(--border)] bg-[var(--bg-solid)] p-4 shadow-2xl backdrop-blur-xl md:bottom-6"
    >
      <div className="flex items-start gap-3">
        <BrandMark size={44} className="shrink-0" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-[var(--fg)]">Install QuantForg</p>
          {ios && !evt ? (
            <p className="mt-0.5 text-xs leading-relaxed text-[var(--fg-muted)]">
              Tap <Share className="inline size-3.5 align-[-2px]" aria-label="Share" /> then <b>Add to Home Screen</b> for one-tap access and alerts.
            </p>
          ) : (
            <p className="mt-0.5 text-xs leading-relaxed text-[var(--fg-muted)]">Open it like an app from your home screen, with price, news and trade alerts.</p>
          )}
        </div>
        <button type="button" aria-label="Close" onClick={close} className="grid size-8 shrink-0 place-items-center rounded-md text-[var(--fg-muted)] hover:bg-[var(--surface-2)]">
          <X className="size-4" />
        </button>
      </div>
      <div className="mt-3 flex justify-end gap-2">
        <button type="button" onClick={close} className="h-9 rounded-md px-3 text-sm text-[var(--fg-muted)] hover:text-[var(--fg)]">
          Not now
        </button>
        {evt ? (
          <button
            type="button"
            onClick={async () => {
              await evt.prompt();
              const choice = await evt.userChoice.catch(() => ({ outcome: "dismissed" }));
              if (choice.outcome !== "accepted") close();
              setEvt(null);
              setShow(false);
            }}
            className="inline-flex h-9 items-center gap-1.5 rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)]"
          >
            <Download className="size-4" aria-hidden /> Install
          </button>
        ) : null}
      </div>
    </div>
  );
}
