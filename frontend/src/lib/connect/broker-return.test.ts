import assert from "node:assert/strict";
import { brokerReturn, connectHref } from "./broker-return.ts";

assert.equal(connectHref("journal"), "/broker?from=journal");
assert.equal(brokerReturn("journal")?.href, "/my-journal");
for (const bad of [null, "", "https://evil.example", "toString", "__proto__", "/admin"]) {
  assert.equal(brokerReturn(bad), null, String(bad));
}
console.log("broker return ok");
