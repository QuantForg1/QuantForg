import { PublicMarketProviders } from "@/providers/public-market-providers";

export default function CertificatesLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
