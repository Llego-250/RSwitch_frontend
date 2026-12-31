import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { account, signIn } from "./support/api";
import { accounts } from "./support/stack";

const PAGES = ["/", "/compliance", "/compliance?tab=documents", "/reports", "/audit", "/settings"];
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];

test("main pages have no critical WCAG 2.1 AA violation", async ({ page, request }, info) => {
  const found: { page: string; rule: string; impact: string; elements: number }[] = [];
  const scan = async (name: string) => {
    const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze();
    for (const v of violations)
      found.push({ page: name, rule: v.id, impact: v.impact ?? "", elements: v.nodes.length });
  };
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Sign In" })).toBeVisible();
  await scan("/login");
  await signIn(page, await account(request, accounts.admin));
  for (const path of PAGES) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await scan(path);
  }
  await info.attach("violations.json", {
    body: JSON.stringify(found, null, 2),
    contentType: "application/json",
  });
  console.table(found);
  expect(found.filter((v) => v.impact === "critical")).toEqual([]);
});
