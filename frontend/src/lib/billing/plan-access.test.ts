import assert from "node:assert/strict";
import { resolvePlanAccess } from "./plan-access.ts";

// No answer, or the server could not check the plan: unknown, never "subscribe".
for (const answer of [undefined, null, {}, { allowed: false, reason: "SUBSCRIPTION_UNVERIFIED" }]) {
  assert.deepEqual(resolvePlanAccess(answer, "ended"), {
    loading: true,
    planRequired: false,
    showSubscribe: false,
  });
}
assert.deepEqual(resolvePlanAccess({ allowed: true }, "ended"), {
  loading: false,
  planRequired: false,
  showSubscribe: false,
});
const none = { allowed: false, reason: "SUBSCRIPTION_INACTIVE" };
assert.equal(resolvePlanAccess(none, "ended").showSubscribe, true);
assert.equal(resolvePlanAccess(none, "off").showSubscribe, true);
// The free trial is still open, or its state is unknown: do not ask for money.
assert.equal(resolvePlanAccess(none, "available").showSubscribe, false);
assert.equal(resolvePlanAccess(none, undefined).showSubscribe, false);
assert.equal(resolvePlanAccess(none, undefined).planRequired, true);
console.log("plan-access: ok");
