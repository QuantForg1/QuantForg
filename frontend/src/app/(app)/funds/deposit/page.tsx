import { Suspense } from "react";
import { DepositPage } from "@/components/wallet/deposit-page";

export default function Page() {
  return (
    <Suspense>
      <DepositPage />
    </Suspense>
  );
}
