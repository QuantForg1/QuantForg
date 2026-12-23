// Offline mock of the QuantForg API for the UI smoke test (CI only).
// /auth/me returns the owner so every route renders; a few account fixtures;
// everything else 404 so error states are exercised too.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const fixtures = JSON.parse(fs.readFileSync(path.join(here, "fixtures.json"), "utf8"));
const src = fs.readFileSync(path.join(here, "../../src/lib/auth/ite-ops-access.ts"), "utf8");
const email = (/DESIGNATED_OWNER_EMAIL\s*=\s*"([^"]+)"/.exec(src) || [])[1] || "owner@example.com";
const user = { id: "00000000-0000-0000-0000-000000000001", email, display_name: "QA Owner", role: "owner", status: "active" };

http
  .createServer((req, res) => {
    const p = new URL(req.url, "http://x").pathname.replace(/^\/api\/v1/, "");
    const cors = {
      "Access-Control-Allow-Origin": req.headers.origin || "*",
      "Access-Control-Allow-Credentials": "true",
      "Access-Control-Allow-Headers": "*",
      "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
      "Content-Type": "application/json",
    };
    if (req.method === "OPTIONS") { res.writeHead(204, cors); return res.end(); }
    if (p === "/auth/me") { res.writeHead(200, cors); return res.end(JSON.stringify(user)); }
    const hit = fixtures[`${req.method} ${p}`];
    if (hit !== undefined) { res.writeHead(200, cors); return res.end(JSON.stringify(hit)); }
    res.writeHead(404, cors);
    res.end(JSON.stringify({ detail: "Not Found" }));
  })
  .listen(4010, "127.0.0.1", () => console.log("mock api on 4010"));
