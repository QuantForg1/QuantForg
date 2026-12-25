import type { Metadata } from "next";
import { LotSizeTool } from "@/components/tools/lot-size-tool";
import { tool } from "@/lib/tools/catalog";

const t = tool("lot-size");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/lot-size" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/lot-size" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <LotSizeTool />;
}
