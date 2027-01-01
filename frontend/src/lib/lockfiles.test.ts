// The site host installs with pnpm and CI with npm. A package missing from
// either lock file builds in one place and fails in the other.
import assert from "node:assert/strict";
import fs from "node:fs";

const read = (name: string) => fs.readFileSync(new URL(`../../${name}`, import.meta.url), "utf8");
const pkg = JSON.parse(read("package.json"));
const npm = JSON.parse(read("package-lock.json")).packages[""];
const pnpm = read("pnpm-lock.yaml");
for (const group of ["dependencies", "devDependencies"] as const) {
  for (const [name, range] of Object.entries<string>(pkg[group] ?? {})) {
    assert.equal(npm[group]?.[name], range, `${name} differs in package-lock.json`);
    const quoted = name.startsWith("@") ? `'${name}'` : name;
    assert.ok(
      pnpm.includes(`\n      ${quoted}:\n        specifier: ${range}\n`) ||
        pnpm.includes(`\n      ${quoted}:\n        specifier: '${range}'\n`),
      `${name} differs in pnpm-lock.yaml: run pnpm install --lockfile-only`,
    );
  }
}
console.log("lockfiles: ok");
