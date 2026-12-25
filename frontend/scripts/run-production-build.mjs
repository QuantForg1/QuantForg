#!/usr/bin/env node
/**
 * Production build wrapper — ensures NEXT_PUBLIC_API_BASE_URL is set.
 * Prefer process env / CI; otherwise load the public URL from .env.example.
 */
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, "..");

function loadExampleApiBase() {
  const examplePath = path.join(frontendRoot, ".env.example");
  if (!fs.existsSync(examplePath)) return null;
  const text = fs.readFileSync(examplePath, "utf8");
  for (const line of text.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const m = trimmed.match(/^NEXT_PUBLIC_API_BASE_URL\s*=\s*(.+)$/);
    if (m) return m[1].trim().replace(/^["']|["']$/g, "");
  }
  return null;
}

const env = { ...process.env };
// Cap the V8 heap so garbage collection runs before the build container
// (8 GB on Vercel, shared by the build worker and static page workers) is
// exhausted. Keep any value set in the project environment.
if (!/max-old-space-size/.test(env.NODE_OPTIONS ?? "")) {
  env.NODE_OPTIONS = `${env.NODE_OPTIONS ?? ""} --max-old-space-size=3072`.trim();
}
if (!env.NEXT_PUBLIC_API_BASE_URL?.trim()) {
  const fromExample = loadExampleApiBase();
  if (!fromExample) {
    console.error(
      "NEXT_PUBLIC_API_BASE_URL is required. Set it in the environment or frontend/.env.example.",
    );
    process.exit(1);
  }
  env.NEXT_PUBLIC_API_BASE_URL = fromExample;
  console.log(
    `NEXT_PUBLIC_API_BASE_URL unset — using value from .env.example for build: ${fromExample}`,
  );
}

// Force webpack for production builds. Vercel Turbopack currently fails on
// next/font/google ("queries have exactly one entry") for IBM Plex Sans.
const result = spawnSync("npx", ["next", "build", "--webpack"], {
  cwd: frontendRoot,
  env,
  stdio: "inherit",
  shell: true,
});

process.exit(result.status ?? 1);
