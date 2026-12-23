"use client";

import { useEffect, useState } from "react";
import { billingApi } from "@/lib/api/endpoints";

const NEUTRAL =
  "Pay monthly with crypto. Paid access activates only after a verified completed payment; a browser redirect never grants access.";

/**
 * Live payment status for marketing pages. Server-rendered pages cannot know
 * whether checkout is open, so this reads /billing/provider in the browser and
 * shows the backend's own customer-safe note.
 */
export function CheckoutStatusNote({ className }: { className?: string }) {
  const [note, setNote] = useState(NEUTRAL);
  useEffect(() => {
    let alive = true;
    billingApi
      .provider()
      .then((p) => {
        const text = typeof p.note === "string" && p.note.trim() ? p.note.trim() : NEUTRAL;
        if (alive) setNote(text);
      })
      .catch(() => {
        /* keep the neutral note */
      });
    return () => {
      alive = false;
    };
  }, []);
  return <p className={className}>{note}</p>;
}
