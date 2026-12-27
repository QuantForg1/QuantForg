import type { Metadata } from "next";
import { PublicMarketProviders } from "@/providers/public-market-providers";

export const metadata: Metadata = {
  title: "QuantForg Forex Trading Academy: free courses from beginner to professional",
  description:
    "Free forex and gold trading courses: fundamentals, platforms, risk management, technical and fundamental analysis, strategies, psychology and algorithmic trading. Lessons with diagrams, practice, quizzes and certificates. Education only, not financial advice.",
  alternates: { canonical: "/courses" },
  robots: { index: true, follow: true },
};

export default function CoursesLayout({ children }: { children: React.ReactNode }) {
  return <PublicMarketProviders>{children}</PublicMarketProviders>;
}
