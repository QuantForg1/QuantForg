import assert from "node:assert/strict";
import { shouldReload } from "./update-check.ts";

const base = { running: "a", live: "b", alreadyReloadedFor: null, editing: false };
assert.equal(shouldReload(base), true);
assert.equal(shouldReload({ ...base, live: "a" }), false);
assert.equal(shouldReload({ ...base, live: "" }), false);
assert.equal(shouldReload({ ...base, running: "" }), false);
assert.equal(shouldReload({ ...base, editing: true }), false);
assert.equal(shouldReload({ ...base, alreadyReloadedFor: "b" }), false);
console.log("update-check: ok");
