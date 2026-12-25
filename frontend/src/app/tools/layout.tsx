import { PublicMarketProviders } from "@/providers/public-market-providers";

export default function ToolsLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
