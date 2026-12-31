import assert from "node:assert/strict";
import { describeReason, describeState } from "./no-trade-reasons.ts";

assert.equal(describeReason("MAX_POSITIONS_2"), "Maximum open positions reached");
assert.match(describeReason("GUARD_MAX_RISK: planned loss 29.49"), /gateway/);
assert.equal(describeReason("SOMETHING_NEW"), "SOMETHING_NEW");
assert.equal(describeReason(null), "—");
assert.equal(describeState("BREAK_EVEN_ACTIVE"), "Break-even active");
console.log("no-trade-reasons: ok");
