import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: "Gold Signals (XAUUSD) · QuantForg",
  description:
    "Automated XAUUSD signals from the QuantForg robot, posted to Telegram as trades open, move and close. Wins and losses shown. Not financial advice.",
  alternates: { canonical: "/gold-signals" },
  robots: { index: true, follow: true },
};

export default function SignalsLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
