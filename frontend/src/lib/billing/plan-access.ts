export type PlanAccess = {
  /** The plan is not known yet (loading, or the server did not answer). */
  loading: boolean;
  /** The server said that this customer has no plan. Never a guess. */
  planRequired: boolean;
  /** Ask for a subscription now: no plan, and no free demo trial to use first. */
  showSubscribe: boolean;
};

/**
 * A failed request must never look like "Subscription required": paying
 * customers saw that card while the server restarted (31 Dec 2026).
 */
export function resolvePlanAccess(
  robotAccess: { allowed?: unknown; reason?: unknown } | null | undefined,
  trialState?: string | null,
): PlanAccess {
  const known =
    typeof robotAccess?.allowed === "boolean" &&
    !(robotAccess.allowed === false && robotAccess.reason === "SUBSCRIPTION_UNVERIFIED");
  if (!known) return { loading: true, planRequired: false, showSubscribe: false };
  const planRequired = robotAccess?.allowed === false;
  return {
    loading: false,
    planRequired,
    showSubscribe: planRequired && (trialState === "ended" || trialState === "off"),
  };
}
