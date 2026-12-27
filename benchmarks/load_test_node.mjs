// The k6 scenario for machines without k6:
// API_URL=... TOKENS=... node benchmarks/load_test_node.mjs [seconds] [users]
import { setTimeout as wait } from "node:timers/promises";
import { LIMIT_MS, PAGES, USERS, thinkTime } from "./scenario.js";

const api = process.env.API_URL ?? "http://localhost:8000";
const tokens = (process.env.TOKENS ?? "").split(",").filter(Boolean);
if (!tokens.length) throw new Error("Set TOKENS to one or more session tokens");
const seconds = Number(process.argv[2] ?? 120);
const users = Number(process.argv[3] ?? USERS);
const RAMP_UP = 0.2;

const start = performance.now();
const end = start + seconds * 1000;
const samples = [];

async function request(page, path, token) {
  const sent = performance.now();
  let status = 0;
  try {
    const response = await fetch(api + path, { headers: { Authorization: `Bearer ${token}` } });
    await response.arrayBuffer();
    status = response.status;
  } catch {
    status = 0;
  }
  samples.push({ page, at: sent, ms: performance.now() - sent, ok: status === 200 });
}

async function user(index) {
  await wait((index / users) * seconds * 1000 * RAMP_UP);
  while (performance.now() < end) {
    const page = PAGES[Math.floor(Math.random() * PAGES.length)];
    const token = tokens[index % tokens.length];
    await Promise.all(page.paths.map((path) => request(page.name, path, token)));
    await wait(thinkTime() * 1000);
  }
}

await Promise.all(Array.from({ length: users }, (_, index) => user(index)));

// Only count the time when every user was active.
const steady = samples.filter((s) => s.at >= start + seconds * 1000 * RAMP_UP);
const summarise = (rows) => {
  const times = rows.map((r) => r.ms).sort((a, b) => a - b);
  const percentile = (p) => Math.round(times[Math.ceil(times.length * p) - 1] ?? 0);
  return {
    requests: rows.length,
    failed: rows.filter((r) => !r.ok).length,
    p50: percentile(0.5),
    p95: percentile(0.95),
    p99: percentile(0.99),
  };
};
const table = Object.fromEntries(
  PAGES.map(({ name }) => [name, summarise(steady.filter((s) => s.page === name))]),
);
table.all = summarise(steady);
console.log(`${users} users, ${seconds} s, times in ms`);
console.table(table);
const passed = table.all.p95 < LIMIT_MS && table.all.failed <= table.all.requests * 0.01;
console.log(passed ? "PASS" : "FAIL", `p95 ${table.all.p95} ms, limit ${LIMIT_MS} ms`);
process.exitCode = passed ? 0 : 1;
