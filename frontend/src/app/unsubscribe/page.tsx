import type { Metadata } from "next";
import { Suspense } from "react";
import { UnsubscribeCard } from "./unsubscribe-card";

export const metadata: Metadata = {
  title: "Email preferences",
  robots: { index: false, follow: false },
};

export default function UnsubscribePage() {
  return (
    <main className="flex min-h-[100dvh] items-center justify-center px-4 py-16">
      <Suspense fallback={null}>
        <UnsubscribeCard />
      </Suspense>
    </main>
  );
}
