import type { Metadata } from "next";
import { ProfitLossTool } from "@/components/tools/pip-margin-pnl-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("profit-loss");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/profit-loss" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/profit-loss" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <ProfitLossTool />;
}
