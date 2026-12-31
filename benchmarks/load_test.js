// k6 run -e API_URL=http://localhost:8000 -e TOKENS=token1,token2 benchmarks/load_test.js
import http from "k6/http";
import { check, sleep } from "k6";
import { LIMIT_MS, PAGES, USERS, thinkTime } from "./scenario.js";

const api = __ENV.API_URL || "http://localhost:8000";
const tokens = (__ENV.TOKENS || "").split(",").filter(Boolean);

export const options = {
  stages: [
    { duration: "30s", target: USERS },
    { duration: "2m", target: USERS },
    { duration: "10s", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: [`p(95)<${LIMIT_MS}`],
    ...Object.fromEntries(
      PAGES.map(({ name }) => [`http_req_duration{page:${name}}`, [`p(95)<${LIMIT_MS}`]]),
    ),
  },
};

export function setup() {
  if (!tokens.length) throw new Error("Set TOKENS to one or more session tokens");
}

export default function () {
  const page = PAGES[Math.floor(Math.random() * PAGES.length)];
  const params = {
    headers: { Authorization: `Bearer ${tokens[__VU % tokens.length]}` },
    tags: { page: page.name },
  };
  const responses = http.batch(page.paths.map((path) => ["GET", api + path, null, params]));
  check(responses, { "every request succeeded": (all) => all.every((r) => r.status === 200) });
  sleep(thinkTime());
}
