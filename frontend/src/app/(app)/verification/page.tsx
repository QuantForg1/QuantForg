import { Suspense } from "react";
import { VerificationPage } from "@/components/identity/verification-page";

export default function Page() {
  return (
    <Suspense>
      <VerificationPage />
    </Suspense>
  );
}
