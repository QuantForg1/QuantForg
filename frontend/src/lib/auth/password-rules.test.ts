import assert from "node:assert/strict";
import { PASSWORD_RULES, passwordOk } from "./password-rules.ts";

assert.equal(passwordOk("Gold2027!"), true);
for (const bad of ["Gold27!", "gold2027!", "GOLD2027!", "Goldgold!", "Gold20277", "Gold 2027"]) {
  assert.equal(passwordOk(bad), false, bad);
}
// Every symbol the account service accepts must count here too.
for (const ch of "!@#$%^&*()_+-=[]{};'\\:\"|<>?,./`~") {
  assert.equal(passwordOk(`Gold2027${ch}`), true, ch);
}
assert.equal(PASSWORD_RULES.length, 5);
console.log("password rules ok");
