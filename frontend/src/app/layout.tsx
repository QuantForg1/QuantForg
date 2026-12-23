import type { Metadata, Viewport } from "next";
import { RegisterServiceWorker } from "@/components/pwa/register-sw";
import type { ReactNode } from "react";
import localFont from "next/font/local";
import "./globals.css";
import { CookieConsent } from "@/components/marketing/cookie-consent";
import { ReferralCapture } from "@/components/referrals/referral-tracking";

/**
 * Self-hosted IBM Plex (latin) — avoids next/font/google fetch failures on Vercel
 * and keeps CSP font-src on 'self'. Display headings reuse --font-sans via
 * --font-display alias in globals.css.
 */
const sans = localFont({
  src: [
    { path: "../fonts/IBMPlexSans-Regular.woff2", weight: "400", style: "normal" },
    { path: "../fonts/IBMPlexSans-Medium.woff2", weight: "500", style: "normal" },
    { path: "../fonts/IBMPlexSans-SemiBold.woff2", weight: "600", style: "normal" },
  ],
  variable: "--font-sans",
  display: "swap",
  preload: true,
});

const mono = localFont({
  src: [
    { path: "../fonts/IBMPlexMono-Regular.woff2", weight: "400", style: "normal" },
    { path: "../fonts/IBMPlexMono-Medium.woff2", weight: "500", style: "normal" },
  ],
  variable: "--font-mono",
  display: "swap",
  preload: true,
});

const SITE_URL =
  process.env.NEXT_PUBLIC_APP_URL ||
  (process.env.VERCEL_URL
    ? `https://${process.env.VERCEL_URL.replace(/^https?:\/\//, "")}`
    : process.env.NODE_ENV === "production"
      ? "https://www.quantforg.com"
      : "http://localhost:3000");

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#061B35" },
    { media: "(prefers-color-scheme: light)", color: "#061B35" },
  ],
  colorScheme: "dark",
};

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "QuantForg — AI Gold Trading Robot for MT5 & AI Trading Assistant",
    template: "%s · QuantForg",
  },
  description:
    "QuantForg is an AI gold trading robot for MetaTrader 5, with QuantForg AI: an assistant that explains the live gold market, key levels and news, and analyzes your chart screenshots. Risk limits on every trade; your capital stays at your broker. Trading outcomes are not guaranteed.",
  applicationName: "QuantForg",
  authors: [{ name: "QuantForg" }],
  creator: "QuantForg",
  publisher: "QuantForg",
  keywords: [
    "QuantForg",
    "gold trading robot",
    "XAUUSD robot",
    "gold EA MT5",
    "AI trading assistant",
    "chart screenshot analysis",
    "automated gold trading",
    "MT5 trading bot",
    "XAUUSD trading strategies",
  ],
  manifest: "/manifest.webmanifest",
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
      { url: "/favicon-32x32.png", type: "image/png", sizes: "32x32" },
      { url: "/favicon-16x16.png", type: "image/png", sizes: "16x16" },
      { url: "/favicon-48x48.png", type: "image/png", sizes: "48x48" },
      { url: "/icon-192.png", type: "image/png", sizes: "192x192" },
      { url: "/icon-512.png", type: "image/png", sizes: "512x512" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    shortcut: ["/favicon.ico"],
    apple: [{ url: "/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: SITE_URL,
    siteName: "QuantForg",
    title: "QuantForg — AI Gold Trading Robot for MT5",
    description:
      "AI gold trading robot for MT5 plus QuantForg AI, an assistant that analyzes the live market and your chart screenshots. Risk limits on every trade. No profit guarantees.",
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "QuantForg — AI Gold Trading Robot for MT5",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "QuantForg — AI Gold Trading Robot for MT5",
    description:
      "AI gold trading robot for MT5 and QuantForg AI market assistant with chart screenshot analysis. Software access only.",
    images: ["/og-image.png"],
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body
        className={`${sans.variable} ${mono.variable} antialiased`}
      >
        <a href="#main-content" className="qf-skip-link">
          Skip to content
        </a>
        <CookieConsent />
        <ReferralCapture />
        <RegisterServiceWorker />
        {children}
      </body>
    </html>
  );
}
