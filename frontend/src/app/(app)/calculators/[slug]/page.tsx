"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { PageMotion } from "@/components/desk/motion";
import { ToolChromeProvider } from "@/components/tools/tool-chrome";
import { TOOL_COMPONENTS } from "@/components/tools/registry";

export default function TradingToolPage() {
  const { slug } = useParams<{ slug: string }>();
  const Tool = TOOL_COMPONENTS[slug];
  return (
    <ToolChromeProvider value="app">
      <PageMotion>
        {Tool ? (
          <Tool />
        ) : (
          <div className="py-16 text-center">
            <p className="text-lg font-semibold text-[var(--fg)]">This tool does not exist</p>
            <Link href="/calculators" className="mt-3 inline-block text-sm text-[var(--accent)] underline">
              See all trading tools
            </Link>
          </div>
        )}
      </PageMotion>
    </ToolChromeProvider>
  );
}
