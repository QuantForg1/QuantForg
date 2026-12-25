import type { Metadata } from "next";
import { MarketReplayTool } from "@/components/tools/market-replay";
import { tool } from "@/lib/tools/catalog";

const t = tool("market-replay");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/market-replay" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/market-replay" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <MarketReplayTool />;
}
