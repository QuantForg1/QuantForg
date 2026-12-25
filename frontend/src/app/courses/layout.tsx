import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: "QuantForg Academy: free trading courses",
  description:
    "Free QuantForg courses on gold (XAUUSD) trading, risk and using the robot. Written by the QuantForg team. Education only, not financial advice.",
  alternates: { canonical: "/courses" },
  robots: { index: true, follow: true },
};

export default function CoursesLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
