import { createHmac } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, type APIRequestContext, type Page } from "@playwright/test";
import { accounts, stack } from "./stack";

export interface Account {
  email: string;
  secret: string;
  token: string;
}

/** RFC 6238 code for a base32 secret. */
export function totp(secret: string, now = Date.now()): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  const bits = [...secret].map((c) => alphabet.indexOf(c).toString(2).padStart(5, "0")).join("");
  const key = Buffer.from((bits.match(/.{8}/g) ?? []).map((byte) => parseInt(byte, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 30_000)));
  const digest = createHmac("sha1", key).update(counter).digest();
  const value = digest.readUInt32BE(digest[19] & 15) & 0x7fffffff;
  return String(value % 1_000_000).padStart(6, "0");
}

export async function call<T>(
  request: APIRequestContext,
  method: "get" | "post" | "put",
  path: string,
  token = "",
  data?: unknown,
): Promise<T> {
  const response = await request[method](`${stack.apiUrl}${path}`, {
    data,
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  expect(response.ok(), `${method} ${path}: ${await response.text()}`).toBeTruthy();
  return response.json();
}

// Kept between workers and runs, because enrolment happens only once.
const secretsFile = join(tmpdir(), "rdip-e2e-mfa.json");
const readSecrets = (): Record<string, string> =>
  existsSync(secretsFile) ? JSON.parse(readFileSync(secretsFile, "utf8")) : {};

/** Signs in by API; enrols in MFA the first time. */
export async function account(request: APIRequestContext, email: string): Promise<Account> {
  const login = await call<{ access_token?: string; mfa_required?: boolean; mfa_token?: string }>(
    request,
    "post",
    "/auth/login",
    "",
    { email, password: accounts.password },
  );
  let secret = readSecrets()[email];
  if (login.mfa_required) {
    if (!secret) throw new Error(`${email} already has MFA; use a fresh database`);
    const done = await call<{ access_token: string }>(request, "post", "/auth/mfa/verify", "", {
      mfa_token: login.mfa_token,
      code: totp(secret),
    });
    return { email, secret, token: done.access_token };
  }
  const setup = await call<{ secret: string }>(
    request,
    "post",
    "/auth/mfa/setup",
    login.access_token,
  );
  secret = setup.secret;
  const done = await call<{ access_token: string }>(
    request,
    "post",
    "/auth/mfa/enable",
    login.access_token,
    { code: totp(secret) },
  );
  writeFileSync(secretsFile, JSON.stringify({ ...readSecrets(), [email]: secret }));
  return { email, secret, token: done.access_token };
}

export async function signIn(page: Page, user: Account): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill(user.email);
  await page.getByLabel("Password", { exact: true }).fill(accounts.password);
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page.getByRole("group", { name: "Authentication code" })).toBeVisible();
  for (const [index, digit] of [...totp(user.secret)].entries())
    await page.getByLabel(`Digit ${index + 1}`).fill(digit);
  const verify = page.getByRole("button", { name: /verify/i });
  if (await verify.isEnabled().catch(() => false)) await verify.click().catch(() => undefined);
  await expect(page).not.toHaveURL(/login/);
}

/** Mailpit search, newest first. */
export async function mailTo(request: APIRequestContext, address: string): Promise<string[]> {
  const query = encodeURIComponent(`to:"${address}"`);
  const response = await request.get(`${stack.mailUrl}/api/v1/search?query=${query}`);
  expect(response.ok()).toBeTruthy();
  const body: { messages: { Subject: string }[] } = await response.json();
  return body.messages.map((message) => message.Subject);
}
