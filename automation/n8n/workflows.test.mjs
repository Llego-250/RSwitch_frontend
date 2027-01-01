import { createHmac } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { workflows } from "./build.mjs";

const folder = join(process.cwd(), "automation/n8n/workflows");
const read = (file) => JSON.parse(readFileSync(join(folder, file), "utf8"));
const files = readdirSync(folder).filter((f) => f.endsWith(".json"));
const AsyncFunction = (async () => undefined).constructor;

async function run(file, nodeName, { items = [{}], env = {}, nodes = {}, state = {}, raw } = {}) {
  const node = read(file).nodes.find((n) => n.name === nodeName);
  const input = items.map((json) => ({ json }));
  const code = new AsyncFunction(
    "$input",
    "$env",
    "$",
    "$getWorkflowStaticData",
    "require",
    "Buffer",
    node.parameters.jsCode,
  );
  return code.call(
    { helpers: { getBinaryDataBuffer: async () => raw } },
    { first: () => input[0], all: () => input },
    {
      APP_BASE_URL: "https://rdip.example.org",
      COMPLIANCE_TEAM_EMAIL: "team@example.org",
      COMPLIANCE_LEAD_EMAIL: "lead@example.org",
      TECHNICAL_TEAM_EMAIL: "it@example.org",
      ...env,
    },
    (name) => ({ first: () => ({ json: nodes[name] }) }),
    () => state,
    createRequire(import.meta.url),
    Buffer,
  );
}

it("keeps the exported files equal to their source", () => {
  expect(files.sort()).toEqual(Object.keys(workflows).sort());
  for (const file of files) expect(read(file)).toEqual(workflows[file]);
});

it.each(files)("%s has valid connections, no secret and an error alert", (file) => {
  const workflow = read(file);
  const names = new Set(workflow.nodes.map((n) => n.name));
  for (const [from, { main }] of Object.entries(workflow.connections)) {
    expect(names).toContain(from);
    for (const target of main.flat()) expect(names).toContain(target.node);
  }
  expect(JSON.stringify(workflow)).not.toMatch(/rdip_[A-Za-z0-9]{12,}|password"\s*:/);
  if (!file.startsWith("99")) expect(workflow.settings.errorWorkflow).toBe("rdipErrorAlert00");
});

describe("event router", () => {
  const file = "00-event-router.json";
  const event = { id: "e1", event: "document.rejected", data: {} };
  const raw = Buffer.from(JSON.stringify(event));
  const signature = (secret) => `sha256=${createHmac("sha256", secret).update(raw).digest("hex")}`;
  const verify = (header, state = {}, env = { WEBHOOK_SECRET: "s3cret" }) =>
    run(file, "Verify signature", {
      items: [{ headers: { "x-rdip-signature": header } }],
      env,
      state,
      raw,
    });

  it("accepts an event signed with the shared secret", async () => {
    const [{ json }] = await verify(signature("s3cret"));
    expect(json).toEqual({ outcome: "accepted", ...event });
  });

  it.each([
    ["another key", signature("other")],
    ["no signature", undefined],
    ["junk", "sha256=é"],
  ])("rejects %s", async (_, header) => {
    expect((await verify(header))[0].json).toEqual({ outcome: "rejected" });
  });

  it("rejects everything while no secret is set", async () => {
    expect((await verify(signature(""), {}, { WEBHOOK_SECRET: "" }))[0].json.outcome).toBe(
      "rejected",
    );
  });

  it("handles a repeated delivery once", async () => {
    const state = {};
    await run(file, "Remember delivery", { state, nodes: { "Verify signature": event } });
    expect((await verify(signature("s3cret"), state))[0].json.outcome).toBe("repeated");
  });
});

describe("daily digest", () => {
  const summary = {
    as_of: "2026-03-02",
    expired: 1,
    expiring_soon: 1,
    missing: 0,
    critical_expired: 0,
    items: [
      {
        participant_name: "Bank <One>",
        document_type: "Licence",
        critical: false,
        status: "Expired",
        expiry_date: "2026-02-01",
        days_left: -29,
      },
      {
        participant_name: "Sacco Two",
        document_type: "Insurance",
        critical: false,
        status: "Expiring Soon",
        expiry_date: "2026-03-20",
        days_left: 18,
      },
    ],
  };
  const build = (over = {}, overdue = []) =>
    run("01-daily-digest.json", "Build digest", {
      nodes: { "Get document summary": { ...summary, ...over }, "Get calendar": { overdue } },
    });

  it("tells the team what is expired and expiring, with names escaped", async () => {
    const [{ json }] = await build();
    expect(json.to).toBe("team@example.org");
    expect(json.subject).toBe("RDIP daily digest: 1 expired, 1 expiring, 0 missing, 0 overdue");
    expect(json.html).toContain("Bank &lt;One&gt;");
    expect(json.html).toContain("https://rdip.example.org/compliance");
  });

  it("adds the lead when a critical document has expired or a return is overdue", async () => {
    expect((await build({ critical_expired: 1 }))[0].json.to).toBe(
      "team@example.org, lead@example.org",
    );
    const overdue = [
      {
        participant_name: "Bank One",
        requirement_name: "Return",
        due_date: "2026-02-20",
        days_until_due: -10,
      },
    ];
    const [{ json }] = await build({}, overdue);
    expect(json.to).toContain("lead@example.org");
    expect(json.html).toContain("10 days overdue");
  });

  it("sends nothing on a quiet day", async () => {
    expect(await build({ expired: 0, expiring_soon: 0, items: [] })).toEqual([]);
  });
});

describe("document events", () => {
  const data = (document) => ({
    data: {
      participant: { id: 7, name: "Bank One", code: "B1" },
      document: { ref: "DOC-4", type: "Licence", ...document },
    },
  });

  it("asks for a second reviewer only when a critical document arrives", async () => {
    const send = (critical) =>
      run("02-maker-checker-fast-track.json", "Build review request", {
        items: [data({ critical, status: "Pending Review", uploaded_by: "Aline" })],
      });
    expect(await send(false)).toEqual([]);
    const [{ json }] = await send(true);
    expect(json.to).toBe("team@example.org");
    expect(json.html).toContain("someone other than Aline");
  });

  it("sends the rejection follow-up to the team, never to the institution", async () => {
    const item = data({ rejection_reason: "The page is unreadable", reviewed_by: "Eric" });
    item.data.participant.contact_email = "contact@bank.example";
    const [{ json }] = await run("03-rejection-follow-up.json", "Build follow-up", {
      items: [item],
    });
    expect(json.to).toBe("team@example.org");
    expect(json.html).toContain("The page is unreadable");
  });

  it("lists the documents a new institution must provide", async () => {
    const [{ json }] = await run("05-onboarding-checklist.json", "Build checklist", {
      nodes: {
        "When called": data({}),
        "Get document summary": {
          items: [
            { participant_id: 7, document_type: "Licence", critical: true, status: "Missing" },
            { participant_id: 8, document_type: "Insurance", critical: false, status: "Missing" },
          ],
        },
      },
    });
    expect(json.html).toContain("Licence (critical)");
    expect(json.html).not.toContain("Insurance");
  });
});

describe("weekly report archive", () => {
  const check = (status, attempt) =>
    run("04-weekly-report-archive.json", "Check status", {
      items: [{ id: 5, status, error: "Boom" }],
      nodes: { "Generate report": { id: 5 } },
      state: { attempts: { 5: attempt } },
    });

  it("waits while the report is being made, then downloads it", async () => {
    expect((await check("Running", 0))[0].json.ready).toBe(false);
    expect((await check("Completed", 3))[0].json.ready).toBe(true);
  });

  it("fails when the report fails or takes too long", async () => {
    await expect(check("Failed", 0)).rejects.toThrow("Boom");
    await expect(check("Running", 30)).rejects.toThrow("took too long");
  });
});

describe("watchdog", () => {
  const health = (statusCode, state) =>
    run("06-health-audit-watchdog.json", "Compare health", {
      items: [
        {
          statusCode,
          body: { checks: { database: "ok", storage: statusCode === 200 ? "ok" : "failed" } },
        },
      ],
      state,
    });

  it("alerts once when RDIP goes down and once when it is back", async () => {
    const state = {};
    expect(await health(200, state)).toEqual([]);
    expect(await health(503, state)).toEqual([]);
    expect((await health(503, state))[0].json).toMatchObject({
      to: "it@example.org",
      subject: "RDIP is unavailable: storage",
    });
    expect(await health(503, state)).toEqual([]);
    expect((await health(200, state))[0].json.subject).toBe("RDIP is available again");
  });

  const audit = (result, state) =>
    run("06-health-audit-watchdog.json", "Check audit result", { items: [result], state });

  it("keeps the newest valid head as the next anchor", async () => {
    const state = {};
    const [{ json }] = await audit({ valid: true, head_hash: "abc", events_checked: 9 }, state);
    expect(state.anchor).toBe("abc");
    expect(json).toMatchObject({
      to: "it@example.org",
      subject: "RDIP audit log intact: 9 events",
    });
    expect(json.html).toContain("abc");
  });

  it("alerts the lead and keeps the old anchor when the log was changed", async () => {
    const state = { anchor: "abc" };
    const [{ json }] = await audit(
      { valid: false, reason: "altered_event", broken_event_id: 4, head_hash: "zzz" },
      state,
    );
    expect(json.to).toBe("it@example.org, lead@example.org");
    expect(json.subject).toBe("ALERT: the RDIP audit log was changed");
    expect(state.anchor).toBe("abc");
  });
});
