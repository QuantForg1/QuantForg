"use client";

import Link from "next/link";
import Script from "next/script";
import { useEffect, useState } from "react";

/** Public GA4 Measurement ID (not a secret). Override with NEXT_PUBLIC_GA_MEASUREMENT_ID. */
const GA_ID = process.env.NEXT_PUBLIC_GA_MEASUREMENT_ID || "G-E9K4GHM0VS";
const KEY = "qf_cookie_consent";
type Choice = "granted" | "denied" | null;

function read(): Choice {
  try {
    const v = window.localStorage.getItem(KEY);
    return v === "granted" || v === "denied" ? v : null;
  } catch {
    return null;
  }
}

/**
 * Analytics only loads after the visitor accepts. Declining (or ignoring the
 * banner) keeps Google Analytics off entirely.
 */
export function CookieConsent() {
  const [choice, setChoice] = useState<Choice>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setChoice(read());
    setReady(true);
  }, []);

  const bannerOpen = ready && choice === null;
  // The AI hint and orb sit in the same corner on phones; globals.css hides
  // them while the visitor has not answered yet.
  useEffect(() => {
    const root = document.documentElement;
    if (bannerOpen) root.setAttribute("data-cookie-banner", "open");
    else root.removeAttribute("data-cookie-banner");
    return () => root.removeAttribute("data-cookie-banner");
  }, [bannerOpen]);

  function save(next: "granted" | "denied") {
    try {
      window.localStorage.setItem(KEY, next);
    } catch {
      /* private mode: choice lasts for this page view */
    }
    setChoice(next);
  }

  const analyticsOn =
    choice === "granted" && process.env.NODE_ENV === "production" && Boolean(GA_ID);

  return (
    <>
      {analyticsOn ? (
        <>
          <Script
            src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`}
            strategy="afterInteractive"
          />
          <Script id="ga4-init" strategy="afterInteractive">
            {`window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','${GA_ID}',{anonymize_ip:true});`}
          </Script>
        </>
      ) : null}
      {bannerOpen ? (
        <div
          role="dialog"
          aria-label="Cookie preferences"
          className="qf-cookie-banner fixed inset-x-3 z-[60] mx-auto max-w-xl rounded-xl border border-[var(--border-strong)] p-4 shadow-lg"
        >
          <p className="text-sm text-[var(--fg)]">
            We use analytics cookies to understand which pages help visitors. They are off
            unless you accept.{" "}
            <Link href="/privacy" className="underline">
              Privacy policy
            </Link>
          </p>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              onClick={() => save("granted")}
              className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black"
            >
              Accept
            </button>
            <button
              type="button"
              onClick={() => save("denied")}
              className="rounded-lg border border-[var(--border)] px-4 py-2 text-sm"
            >
              Decline
            </button>
          </div>
        </div>
      ) : null}
    </>
  );
}
