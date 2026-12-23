import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: "System status · QuantForg",
  description: "Live status of the QuantForg website, API, market data, AI assistant and automated trading.",
  alternates: { canonical: "/status" },
  robots: { index: true, follow: true },
};

export default function StatusLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
