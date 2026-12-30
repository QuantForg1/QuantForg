/**
 * A CSS variable that nobody defines makes the browser drop the whole style:
 * see-through cards, lost borders, wrong text colours. Every var(--name) used
 * without a fallback must be defined somewhere in src.
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const root = path.join(process.cwd(), "src");
const files: string[] = [];
(function walk(dir: string) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else if (/\.(tsx?|css)$/.test(entry.name) && !/\.test\.ts$/.test(entry.name)) files.push(full);
  }
})(root);

const defined = new Set<string>();
const used = new Map<string, string>();
for (const file of files) {
  const text = fs.readFileSync(file, "utf8");
  for (const m of text.matchAll(/(--[\w-]+)["'`]?\s*\]?\s*:/g)) defined.add(m[1]);
  for (const m of text.matchAll(/variable:\s*["'](--[\w-]+)/g)) defined.add(m[1]);
  for (const m of text.matchAll(/var\((--[\w-]+)\s*\)/g)) {
    if (!used.has(m[1])) used.set(m[1], path.relative(root, file));
  }
}

const missing = [...used].filter(([name]) => !defined.has(name));
assert.deepEqual(missing, [], "CSS variables used but never defined");
console.log(`css tokens ok (${used.size} used)`);
