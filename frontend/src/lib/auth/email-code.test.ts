import assert from "node:assert/strict";
import { codeFrom } from "./email-code.ts";

assert.equal(codeFrom("123456"), "123456");
assert.equal(codeFrom(" 123 456\n"), "123456");
assert.equal(codeFrom("123-456"), "123456");
assert.equal(codeFrom("12"), "12");
assert.equal(codeFrom("QuantForg 2027: your code is 048213. It works for 60 minutes."), "048213");
assert.equal(codeFrom("Your code: 048 213"), "048213");
assert.equal(codeFrom("no code here 2027"), "");
console.log("email code ok");
