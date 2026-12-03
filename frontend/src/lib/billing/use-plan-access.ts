"use client";

import { useQuery } from "@tanstack/react-query";
import { billingApi } from "@/lib/api/endpoints";
import { canAccessIteOps } from "@/lib/auth/ite-ops-access";
import { asRecord } from "@/lib/desk";
import { useAuth } from "@/providers/auth-provider";

/**
 * Whether the signed-in customer still needs a plan before the robot can trade.
 *
 * Customers without a plan see a "Subscription required" card instead of broker,
 * gateway or terminal status. Operators always see the real status.
 */
export function usePlanAccess(): { loading: boolean; planRequired: boolean } {
  const { user } = useAuth();
  const q = useQuery({
    queryKey: ["billing-me"],
    queryFn: () => billingApi.me(),
    retry: 1,
    staleTime: 15_000,
  });
  if (canAccessIteOps(user)) return { loading: false, planRequired: false };
  const allowed = asRecord(asRecord(q.data).robot_access).allowed === true;
  return { loading: q.isLoading, planRequired: !q.isLoading && !q.isError && !allowed };
}
