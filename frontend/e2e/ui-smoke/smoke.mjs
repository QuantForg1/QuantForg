// UI smoke: every listed route on desktop and phone must render without a
// crash screen, an uncaught page error, horizontal overflow or content that is
// cut off with no way to scroll to it.
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const base = process.env.SMOKE_BASE_URL || "http://127.0.0.1:3000";
const routes = fs.readFileSync(path.join(here, "routes.txt"), "utf8").trim().split("\n").filter(Boolean);
const src = fs.readFileSync(path.join(here, "../../src/lib/auth/ite-ops-access.ts"), "utf8");
const email = (/DESIGNATED_OWNER_EMAIL\s*=\s*"([^"]+)"/.exec(src) || [])[1] || "owner@example.com";

const browser = await chromium.launch(
  process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH, args: ["--no-sandbox"] } : {},
);
const failures = [];
for (const vp of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  const ctx = await browser.newContext({ viewport: vp, isMobile: vp.width < 500 });
  await ctx.addInitScript((em) => {
    const u = { id: "00000000-0000-0000-0000-000000000001", email: em, display_name: "QA Owner", role: "owner", status: "active" };
    localStorage.setItem("qf_access_token", "qa.mock.token");
    localStorage.setItem("qf_refresh_token", "qa.mock.refresh");
    localStorage.setItem("qf_user", JSON.stringify(u));
    localStorage.setItem("qf_remember_me", "1");
    localStorage.setItem("qf.onboarding.tour.dismissed.v1", "1");
    localStorage.setItem("qf.onboarding.first_run.dismissed.v1", "1");
  }, email);
  for (const r of routes) {
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e).slice(0, 200)));
    try {
      await page.goto(base + r, { waitUntil: "load", timeout: 45000 });
    } catch (e) {
      errors.push("navigation: " + String(e).slice(0, 120));
    }
    await page.waitForTimeout(2000);
    const m = await page.evaluate(() => ({
      over: document.documentElement.scrollWidth - window.innerWidth,
      cut: [...document.querySelectorAll("main, main *")]
        .filter((e) => e.clientHeight > 500 && e.scrollHeight > e.clientHeight + 200 && getComputedStyle(e).overflowY === "hidden")
        .map((e) => `${e.tagName.toLowerCase()} ${e.clientHeight}/${e.scrollHeight}`)
        .slice(0, 3),
      crash: /something went wrong|application error|this page crashed/i.test(document.body.innerText),
    })).catch(() => ({ over: 0, cut: [], crash: true }));
    if (m.crash || m.over > 2 || m.cut.length || errors.length) {
      failures.push({ route: r, width: vp.width, overflowPx: m.over, cutOff: m.cut, crash: m.crash, errors });
    }
    await page.close();
  }
  await ctx.close();
}
await browser.close();
if (failures.length) {
  console.error(JSON.stringify(failures, null, 2));
  process.exit(1);
}
console.log(`UI smoke ok: ${routes.length} routes x 2 viewports`);
