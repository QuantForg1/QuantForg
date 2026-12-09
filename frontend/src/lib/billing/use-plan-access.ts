"use client";

import { useQuery } from "@tanstack/react-query";
import { billingApi } from "@/lib/api/endpoints";
import { asRecord } from "@/lib/desk";

/**
 * Whether the signed-in customer still needs a plan before the robot can trade.
 *
 * Anyone without an active plan (robot access) sees a "Subscription required"
 * card instead of broker, gateway or terminal status.
 */
export function usePlanAccess(): { loading: boolean; planRequired: boolean } {
  const q = useQuery({
    queryKey: ["billing-me"],
    queryFn: () => billingApi.me(),
    retry: 1,
    staleTime: 15_000,
  });
  const allowed = asRecord(asRecord(q.data).robot_access).allowed === true;
  return { loading: q.isLoading, planRequired: !q.isLoading && !q.isError && !allowed };
}
