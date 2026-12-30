"use client";

import { SignalBoardView } from "@/components/trading/signal-board";
import { PriceAlertsCard } from "@/components/ai/price-alerts-card";

/** Signal is free for every signed-in user (owner decision, 30 Dec 2026). */
export default function SignalPage() {
  return (
    <div className="space-y-5">
      <SignalBoardView />
      <div className="mx-auto w-full max-w-3xl">
        <PriceAlertsCard />
      </div>
    </div>
  );
}
