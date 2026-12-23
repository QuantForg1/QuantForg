import assert from "node:assert/strict";
import { test } from "node:test";
import { friendlyHttpMessage, isBareHttpText } from "./friendly-error.ts";

test("bare HTTP phrases are detected", () => {
  assert.equal(isBareHttpText("Not Found"), true);
  assert.equal(isBareHttpText(" internal server error "), true);
  assert.equal(isBareHttpText("Broker login rejected"), false);
  assert.equal(isBareHttpText("MT5 gateway session not connected"), true);
});

test("friendly messages never show codes", () => {
  for (const s of [400, 401, 403, 404, 409, 429, 500, 502, 503, 504]) {
    const m = friendlyHttpMessage(s);
    assert.ok(m.length > 10);
    assert.ok(!/\d{3}/.test(m));
  }
});
