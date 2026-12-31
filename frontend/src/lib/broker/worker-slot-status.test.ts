import assert from "node:assert/strict";
import { workerSlotStatus } from "./worker-slot-status.ts";

const now = Date.parse("2026-12-31T08:00:00Z");
const base = { last_heartbeat_at: "2026-12-31T07:59:30Z", lifecycle: "provisioning" };
const acct = { ...base, customer_server: "Exness-MT5Trial2" };

assert.equal(workerSlotStatus(base, now).label, "Free");
assert.equal(workerSlotStatus(acct, now).label, "Logging in");
assert.match(
  workerSlotStatus({ ...acct, last_error: "terminal_no_answer" }, now).detail,
  /tries again/,
);
assert.equal(
  workerSlotStatus({ ...acct, lifecycle: "ready", robot_state: "RUNNING" }, now).label,
  "Verified · robot on",
);
assert.equal(workerSlotStatus({ ...acct, lifecycle: "ready" }, now).label, "Verified");
assert.equal(
  workerSlotStatus({ ...acct, last_heartbeat_at: "2026-12-31T07:50:00Z" }, now).label,
  "Offline",
);
assert.equal(workerSlotStatus({}, now).label, "Offline");
console.log("worker-slot-status: ok");
