import { defineConfig, devices } from "@playwright/test";
import { stack } from "./e2e/support/stack";

const servers = [
  {
    command: "node e2e/support/mail-catcher.mjs",
    url: `${stack.mailUrl}/api/v1/messages`,
    timeout: 20_000,
  },
  {
    command: "node e2e/support/start-api.mjs",
    url: `${stack.apiUrl}/health`,
    timeout: 600_000, // seeds a new database
  },
  {
    command: `npm run build && npm run preview -- --port ${new URL(stack.webUrl).port} --strictPort`,
    url: stack.webUrl,
    env: { VITE_API_URL: stack.apiUrl },
    timeout: 300_000,
  },
];

export default defineConfig({
  testDir: "./e2e",
  timeout: 180_000,
  expect: { timeout: 20_000 },
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    actionTimeout: 20_000,
    baseURL: stack.webUrl,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: stack.external
    ? undefined
    : servers.map((server) => ({ ...server, reuseExistingServer: !process.env.CI })),
});
