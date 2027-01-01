// Runs the API on a throwaway demo database.
import { spawn, spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const backend = resolve("backend");
const venv = process.platform === "win32" ? "Scripts/python.exe" : "bin/python";
const candidates = [process.env.E2E_PYTHON, join(backend, ".venv", venv)].filter(Boolean);
const python = candidates.find((path) => existsSync(path)) ?? "python";
const data = process.env.E2E_DATA_DIR ?? mkdtempSync(join(tmpdir(), "rdip-e2e-"));
mkdirSync(data, { recursive: true });
const seeded = existsSync(join(data, "rdip.db"));

const env = {
  ...process.env,
  APP_ENV: "development",
  DATABASE_URL: `sqlite:///${data.replaceAll("\\", "/")}/rdip.db`,
  STORAGE_BACKEND: "local",
  LOCAL_STORAGE_DIR: join(data, "storage"),
  JWT_SECRET: randomBytes(48).toString("base64url"),
  // Stored credentials must stay readable when the data is reused.
  ENCRYPTION_KEY: "e2e-only-encryption-key-0123456789-abcdef",
  RATE_LIMIT_ENABLED: "false",
  SMTP_HOST: "127.0.0.1",
  SMTP_PORT: "1125",
  SMTP_STARTTLS: "false",
  CORS_ORIGINS: "http://localhost:5193",
  APP_BASE_URL: "http://localhost:5193",
};

if (!seeded) {
  // Seeding must not send mail or start services.
  const seed = spawnSync(python, ["-m", "app.seed_demo"], {
    cwd: backend,
    env: { ...env, SMTP_HOST: "" },
    stdio: "inherit",
  });
  if (seed.status !== 0) process.exit(seed.status ?? 1);
}
const api = spawn(python, ["-m", "uvicorn", "app.main:app", "--port", "8010"], {
  cwd: backend,
  env,
  stdio: "inherit",
});
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => api.kill());
api.on("exit", (code) => process.exit(code ?? 0));
