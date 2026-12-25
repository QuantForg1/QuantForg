import type { Metadata } from "next";
import { InstallPrompt } from "@/components/pwa/install-prompt";
import { AppProviders } from "@/providers/app-providers";

export const metadata: Metadata = {
  robots: {
    index: false,
    follow: false,
  },
};

export default function ProtectedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AppProviders>
      {children}
      <InstallPrompt />
    </AppProviders>
  );
}
