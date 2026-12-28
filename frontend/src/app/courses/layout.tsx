import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: { absolute: "Free Forex Trading Courses with Certificates | QuantForg" },
  description:
    "13 free forex and gold trading courses from beginner to professional: risk, technical analysis, strategies, psychology and bots. Quizzes and certificates.",
  alternates: { canonical: "/courses" },
  robots: { index: true, follow: true },
};

export default function CoursesLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
