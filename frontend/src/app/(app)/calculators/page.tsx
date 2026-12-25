"use client";

import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { ToolChromeProvider } from "@/components/tools/tool-chrome";
import { ToolsHubGrid } from "@/components/tools/tools-hub";

export default function TradingToolsPage() {
  return (
    <ToolChromeProvider value="app">
      <PageMotion>
        <PageHeader
          eyebrow="Tools"
          title="Trading tools"
          description="Size every trade, plan a prop challenge, check the news and the market hours before you trade."
        />
        <ToolsHubGrid />
      </PageMotion>
    </ToolChromeProvider>
  );
}
