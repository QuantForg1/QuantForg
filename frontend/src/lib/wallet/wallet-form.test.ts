import assert from "node:assert/strict";
import { amountProblem, money } from "./wallet-form.ts";

const base = { kind: "deposit" as const, amount: "50", min: 10, max: 10000, available: 20 };
assert.equal(amountProblem(base), "");
assert.match(amountProblem({ ...base, amount: "" }), /Enter/);
assert.match(amountProblem({ ...base, amount: "1e3" }), /numbers/);
assert.match(amountProblem({ ...base, amount: "10.555" }), /decimals/);
assert.match(amountProblem({ ...base, amount: "5" }), /minimum is \$10\.00/);
assert.match(amountProblem({ ...base, amount: "10001" }), /maximum/);
assert.match(amountProblem({ ...base, kind: "withdrawal" }), /up to \$20\.00/);
assert.equal(money("1234.5"), "$1,234.50");
assert.equal(money(undefined), "—");
console.log("wallet-form: ok");
