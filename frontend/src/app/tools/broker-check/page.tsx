import type { Metadata } from "next";
import { BrokerCheckTool } from "@/components/tools/plan-broker-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("broker-check");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/broker-check" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/broker-check" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <BrokerCheckTool />;
}
