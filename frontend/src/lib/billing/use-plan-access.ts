"use client";

import { useQuery } from "@tanstack/react-query";
import { billingApi } from "@/lib/api/endpoints";
import { growthApi } from "@/lib/growth/api";
import { asRecord } from "@/lib/desk";
import { resolvePlanAccess, type PlanAccess } from "@/lib/billing/plan-access";

/**
 * Whether the signed-in customer still needs a plan before the robot can trade.
 * Asks again every few seconds until the server really answered.
 */
export function usePlanAccess(): PlanAccess {
  const q = useQuery({
    queryKey: ["billing-me"],
    queryFn: () => billingApi.me(),
    retry: 2,
    staleTime: 15_000,
    refetchInterval: (query) => (query.state.data === undefined ? 5_000 : false),
  });
  const access = asRecord(asRecord(q.data).robot_access);
  const noPlan = access.allowed === false;
  const trialQ = useQuery({
    queryKey: ["growth", "demo-trial"],
    queryFn: growthApi.trial,
    retry: 2,
    staleTime: 30_000,
    enabled: noPlan,
  });
  return resolvePlanAccess(access, trialQ.data?.state);
}
