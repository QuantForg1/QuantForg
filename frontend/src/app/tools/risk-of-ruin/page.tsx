import type { Metadata } from "next";
import { RiskOfRuinTool } from "@/components/tools/risk-prop-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("risk-of-ruin");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/risk-of-ruin" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/risk-of-ruin" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <RiskOfRuinTool />;
}
