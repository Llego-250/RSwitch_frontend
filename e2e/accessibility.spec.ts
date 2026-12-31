import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { account, signIn } from "./support/api";
import { accounts } from "./support/stack";

const PAGES = [
  "/",
  "/participants",
  "/participant-360?id=1",
  "/compliance",
  "/compliance?tab=calendar",
  "/compliance?tab=documents",
  "/compliance?tab=review",
  "/compliance?tab=incidents",
  "/reports",
  "/audit",
  "/settings",
];
const BLOCKING = ["critical", "serious"];
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];

for (const theme of ["light", "dark"])
  test(`main pages have no serious WCAG 2.1 AA violation in ${theme} mode`, async ({
    page,
    request,
  }, info) => {
    await page.addInitScript((value) => localStorage.setItem("theme", value), theme);
    const found: {
      page: string;
      rule: string;
      impact: string;
      elements: number;
      examples: string[];
    }[] = [];
    const scan = async (name: string) => {
      const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze();
      for (const v of violations)
        found.push({
          page: name,
          rule: v.id,
          impact: v.impact ?? "",
          elements: v.nodes.length,
          examples: v.nodes.map((n) => `${n.html.slice(0, 160)} ${n.any[0]?.message ?? ""}`),
        });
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
    const blocking = found.filter((v) => BLOCKING.includes(v.impact));
    expect(blocking.map((v) => `${v.page}: ${v.rule} (${v.elements})`)).toEqual([]);
  });
