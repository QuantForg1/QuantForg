/**
 * Signal board helpers.
 * Run: node --experimental-strip-types src/lib/trading/signal-board.test.ts
 */
import assert from "node:assert/strict";
import {
  asBoard,
  progressPosition,
  signedPips,
  signedR,
  timeAgo,
  goldLots,
  type BoardSignal,
} from "./signal-board.ts";

assert.equal(signedPips(12.34), "+12.3");
assert.equal(signedPips(-5), "-5.0");
assert.equal(signedPips(null), "—");
assert.equal(signedR(2), "+2.00R");
assert.equal(signedR(-1), "-1.00R");

const buy = { entry: 100, stop_loss: 98, take_profit: 104, current_price: 101 } as BoardSignal;
assert.ok(Math.abs(progressPosition(buy) - 0.5) < 1e-9);
const sell = { entry: 100, stop_loss: 102, take_profit: 96, current_price: 99 } as BoardSignal;
assert.ok(Math.abs(progressPosition(sell) - 0.5) < 1e-9);

const now = Date.parse("2026-12-30T12:00:00Z");
assert.equal(timeAgo("2026-12-30T11:30:00Z", now), "30 min ago");
assert.equal(asBoard({}), null);
assert.notEqual(asBoard({ history: [], stats: {} }), null);

// $1,000 at 1% = $10; stop $10 away -> 0.01 lot risks $10 -> 0.01 lots.
assert.equal(goldLots(1000, 1, 3500, 3490).lots, 0.01);
assert.equal(goldLots(5000, 2, 3500, 3490).lots, 0.1);
assert.equal(goldLots(100, 1, 3500, 3480).lots, null);
assert.equal(goldLots(100, 1, 3500, 3480).minLotRiskUsd, 20);

console.log("signal-board tests passed");
