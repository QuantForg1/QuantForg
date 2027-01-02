"use client";

import { Suspense } from "react";
import { BrokerConfigWorkspace } from "@/components/broker/broker-config-workspace";
import { BrokerReturnBar } from "@/components/connect/connect-account";

export default function BrokerWorkspacePage() {
  return (
    <>
      <Suspense>
        <BrokerReturnBar />
      </Suspense>
      <BrokerConfigWorkspace />
    </>
  );
}
