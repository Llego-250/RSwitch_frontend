/** Set these variables to test a running stack. */
export const stack = {
  external: !!process.env.E2E_BASE_URL,
  webUrl: process.env.E2E_BASE_URL ?? "http://localhost:5193",
  apiUrl: process.env.E2E_API_URL ?? "http://localhost:8010",
  mailUrl: process.env.MAILPIT_URL ?? "http://localhost:8125",
};

/** Seeded demo accounts; override them for another environment. */
export const accounts = {
  password: process.env.E2E_PASSWORD ?? "Rdip-Demo-2026!",
  admin: "admin@rswitch.rw",
  maker: "compliance@rswitch.rw",
  checker: "compliance.lead@rswitch.rw",
};
