import type { Metadata } from "next";
import { EconomicCalendarTool } from "@/components/tools/sessions-calendar";
import { tool } from "@/lib/tools/catalog";

const t = tool("economic-calendar");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/economic-calendar" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/economic-calendar" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <EconomicCalendarTool />;
}
