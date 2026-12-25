import type { Metadata } from "next";
import { PropFirmTool } from "@/components/tools/risk-prop-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("prop-firm");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/prop-firm" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/prop-firm" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <PropFirmTool />;
}
