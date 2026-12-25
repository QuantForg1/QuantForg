import type { Metadata } from "next";
import { PipValueTool } from "@/components/tools/pip-margin-pnl-tools";
import { tool } from "@/lib/tools/catalog";

const t = tool("pip-value");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/pip-value" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/pip-value" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <PipValueTool />;
}
