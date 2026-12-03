import type { Metadata } from "next";
import { IntelligenceHub } from "@/components/trading/intelligence-hub";

export const metadata: Metadata = {
  title: "AI Assistant",
  robots: { index: false, follow: false },
};

/** Full-screen QuantForg AI: chart screenshot analysis and gold Q&A. */
export default function AiAssistantPage() {
  return <IntelligenceHub assistantOnly />;
}
