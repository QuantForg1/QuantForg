import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: "Robot Track Record · QuantForg Gold Robot",
  description:
    "Every closed XAUUSD trade from the QuantForg robot, wins and losses, with no filtering. Demo and real results are labelled.",
  alternates: { canonical: "/track-record" },
  robots: { index: true, follow: true },
};

export default function PerformanceLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
