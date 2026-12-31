import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { account, call, mailTo, signIn, type Account } from "./support/api";
import { accounts } from "./support/stack";

const run = Date.now().toString(36).toUpperCase();
const institution = { name: `E2E Bank ${run}`, code: `E${run}`.slice(0, 12) };
const contact = `contact.${run.toLowerCase()}@example.org`;
const reason = "The licence number is missing on the first page.";

let maker: Account;
let checker: Account;
let participantId: number;

/** A small valid PDF with one line of text. */
function pdf(text: string): Buffer {
  const stream = `BT /F1 12 Tf 40 700 Td (${text}) Tj ET`;
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let file = "%PDF-1.4\n";
  const offsets = objects.map((body, index) => {
    const offset = file.length;
    file += `${index + 1} 0 obj\n${body}\nendobj\n`;
    return offset;
  });
  const start = file.length;
  file += `xref\n0 6\n0000000000 65535 f \n${offsets.map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}`;
  return Buffer.from(`${file}trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);
}

async function openLicenceUpload(page: Page) {
  await page.goto("/compliance?tab=documents");
  await page.getByLabel("Participant", { exact: true }).selectOption({ label: institution.name });
  await page
    .getByRole("row", { name: /Operating licence/ })
    .getByRole("button", { name: "Upload" })
    .click();
}

async function chooseFile(page: Page, text: string) {
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel(/^Expiry date/).fill(`${new Date().getFullYear() + 2}-06-30`);
  await dialog
    .locator('input[type="file"]')
    .setInputFiles({ name: "licence.pdf", mimeType: "application/pdf", buffer: pdf(text) });
  await dialog.getByRole("button", { name: "Upload", exact: true }).click();
}

async function queueEntry(page: Page) {
  await page.goto("/compliance?tab=review");
  return page.getByRole("listitem").filter({ hasText: institution.name });
}

test.beforeAll(async ({ request }) => {
  const admin = await account(request, accounts.admin);
  maker = await account(request, accounts.maker);
  checker = await account(request, accounts.checker);
  await call(request, "put", "/settings/email_policy", admin.token, { internal_only: true });
  const created = await call<{ id: number }>(request, "post", "/participants", admin.token, {
    ...institution,
    type: "Commercial Bank",
    region: "Kigali City",
    primary_contact_name: "Test Contact",
    primary_contact_email: contact,
  });
  participantId = created.id;
});

test("a licence goes from upload to audited approval", async ({ browser, request }) => {
  const makerPage = await (await browser.newContext()).newPage();
  const checkerPage = await (await browser.newContext()).newPage();

  await test.step("both users sign in with MFA", async () => {
    await signIn(makerPage, maker);
    await signIn(checkerPage, checker);
  });

  await test.step("a file with a national ID is blocked", async () => {
    await openLicenceUpload(makerPage);
    await chooseFile(makerPage, "Holder 1 1990 8 0012345 0 12");
    await expect(makerPage.getByText(/Upload blocked.*national ID/)).toBeVisible();
  });

  await test.step("a clean file is accepted for review", async () => {
    await chooseFile(makerPage, "Operating licence");
    await expect(makerPage.getByText(/DOC-\d+ uploaded/)).toBeVisible();
  });

  await test.step("the uploader cannot review it", async () => {
    await (await queueEntry(makerPage)).getByRole("button", { name: "Start review" }).click();
    await expect(makerPage.getByText(/another Compliance user must review it/)).toBeVisible();
  });

  await test.step("a second user rejects it with a reason", async () => {
    const entry = await queueEntry(checkerPage);
    await entry.getByRole("button", { name: "Start review" }).click();
    await entry.getByRole("button", { name: "Reject" }).click();
    const dialog = checkerPage.getByRole("dialog");
    await dialog.getByLabel("Rejection reason (required)").fill(reason);
    await dialog.getByRole("button", { name: "Reject" }).click();
    await expect(dialog).toBeHidden();
  });

  await test.step("the corrected file is uploaded", async () => {
    await openLicenceUpload(makerPage);
    await expect(makerPage.getByText("Upload corrected document")).toBeVisible();
    await chooseFile(makerPage, "Operating licence 2026-114");
    await expect(makerPage.getByText(/DOC-\d+ uploaded/)).toBeVisible();
  });

  await test.step("the second user approves it", async () => {
    const entry = await queueEntry(checkerPage);
    await entry.getByRole("button", { name: "Start review" }).click();
    await entry.getByRole("button", { name: "Approve" }).click();
    const dialog = checkerPage.getByRole("dialog");
    await dialog.getByRole("button", { name: "Approve" }).click();
    await expect(dialog).toBeHidden();
    await checkerPage.goto("/compliance?tab=documents");
    await checkerPage
      .getByLabel("Participant", { exact: true })
      .selectOption({ label: institution.name });
    await expect(
      checkerPage.getByRole("row", { name: /Operating licence.*On File/ }),
    ).toBeVisible();
  });

  await test.step("the audit chain is intact and holds the blocked upload", async () => {
    await checkerPage.goto("/audit");
    await expect(checkerPage.getByText("Chain Verified")).toBeVisible();
    await expect(checkerPage.getByRole("cell", { name: "UPLOAD_BLOCKED" }).first()).toBeVisible();
  });

  await test.step("the audit pack downloads as PDF", async () => {
    await checkerPage.goto("/reports");
    await checkerPage.getByRole("button", { name: "Generate report" }).first().click();
    const dialog = checkerPage.getByRole("dialog");
    await dialog.getByLabel(/^Report/).selectOption("participant_audit_pack");
    await dialog.getByLabel(/^Institution/).selectOption(String(participantId));
    const download = checkerPage.waitForEvent("download");
    await dialog.getByRole("button", { name: /^Generate/ }).click();
    const file = await readFile(await (await download).path());
    expect(file.subarray(0, 5).toString()).toBe("%PDF-");
  });

  await test.step("the incident owner gets an email, the institution does not", async () => {
    const incident = await call<{ ref: string }>(
      request,
      "post",
      "/compliance/incidents",
      checker.token,
      {
        participant_id: participantId,
        description: "Licence was first sent without its number.",
        severity: "Low",
        incident_date: new Date().toISOString().slice(0, 10),
        owner_id: (await call<{ id: number }>(request, "get", "/auth/me", maker.token)).id,
      },
    );
    await expect
      .poll(async () => (await mailTo(request, maker.email)).join("\n"))
      .toContain(incident.ref);
    expect(await mailTo(request, contact)).toEqual([]);
  });
});
