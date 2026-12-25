import type { Metadata } from "next";
import { TradingPlanTool } from "@/components/tools/plan-broker-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("trading-plan");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/trading-plan" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/trading-plan" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <TradingPlanTool />;
}
