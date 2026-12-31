import { expect, it } from "vitest";
import { demoAccountsEnabled } from "./demo";

it.each([
  [{ DEV: true }, true],
  [{ DEV: false }, false],
  [{ DEV: false, VITE_SHOW_DEMO_ACCOUNTS: "false" }, false],
  [{ DEV: false, VITE_SHOW_DEMO_ACCOUNTS: "true" }, true],
])("shows demo accounts for %o: %s", (env, expected) => {
  expect(demoAccountsEnabled(env)).toBe(expected);
});
