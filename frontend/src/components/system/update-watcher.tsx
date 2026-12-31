"use client";

import { useEffect } from "react";
import { shouldReload } from "@/lib/update-check";

const RUNNING = process.env.NEXT_PUBLIC_BUILD_SHA ?? "";
const KEY = "qf-reloaded-for";
const EVERY_MS = 5 * 60_000;

function isEditing(): boolean {
  return Array.from(
    document.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>("input, textarea"),
  ).some((el) => !["checkbox", "radio", "hidden", "range"].includes(el.type) && el.value !== el.defaultValue && el.value !== "");
}

/** Loads the newest version when the customer comes back to an old open page. */
export function UpdateWatcher() {
  useEffect(() => {
    if (!RUNNING) return;
    let last = 0;
    const check = async () => {
      if (document.visibilityState !== "visible" || Date.now() - last < 30_000) return;
      last = Date.now();
      try {
        const res = await fetch("/build-version", { cache: "no-store" });
        if (!res.ok) return;
        const live = String(((await res.json()) as { version?: unknown }).version ?? "");
        const seen = sessionStorage.getItem(KEY);
        if (shouldReload({ running: RUNNING, live, alreadyReloadedFor: seen, editing: isEditing() })) {
          sessionStorage.setItem(KEY, live);
          window.location.reload();
        }
      } catch {
        /* offline or storage blocked: try again later */
      }
    };
    const onVisible = () => void check();
    document.addEventListener("visibilitychange", onVisible);
    const timer = window.setInterval(onVisible, EVERY_MS);
    return () => {
      document.removeEventListener("visibilitychange", onVisible);
      window.clearInterval(timer);
    };
  }, []);
  return null;
}
