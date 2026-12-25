import type { Metadata } from "next";
import { SessionsTool } from "@/components/tools/sessions-calendar";
import { tool } from "@/lib/tools/catalog";

const t = tool("sessions");

export const metadata: Metadata = {
  title: `${t.title} (free) · QuantForg`,
  description: t.description,
  keywords: t.keywords,
  alternates: { canonical: "/tools/sessions" },
  openGraph: { title: `${t.title} · QuantForg`, description: t.description, url: "/tools/sessions" },
  robots: { index: true, follow: true },
};

export default function Page() {
  return <SessionsTool />;
}
