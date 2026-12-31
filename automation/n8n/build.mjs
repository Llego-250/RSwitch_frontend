// Builds workflows/*.json from code/*.js: node automation/n8n/build.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const root = join(process.cwd(), "automation/n8n");
const source = (file) => readFileSync(join(root, "code", file), "utf8").replaceAll("\r\n", "\n");
const API = "http://api:8000";
const ERROR_WORKFLOW = "rdipErrorAlert00";

const node = (name, type, typeVersion, parameters, extra = {}) => ({
  name,
  type: `n8n-nodes-base.${type}`,
  typeVersion,
  parameters,
  ...extra,
});
const code = (name, file) =>
  node(name, "code", 2, { jsCode: `${source("shared.js")}\n${source(file)}` });
const cron = (name, expression) =>
  node(name, "scheduleTrigger", 1.2, {
    rule: { interval: [{ field: "cronExpression", expression }] },
  });
const called = () =>
  node("When called", "executeWorkflowTrigger", 1.1, { inputSource: "passthrough" });
const call = (name, workflowId) =>
  node(
    name,
    "executeWorkflow",
    1.2,
    {
      workflowId: { __rl: true, mode: "id", value: workflowId },
      options: { waitForSubWorkflow: true },
    },
    { alwaysOutputData: true },
  );
const route = (name, outputs, output) =>
  node(name, "switch", 3.2, { mode: "expression", numberOutputs: outputs, output });
const respond = (name, responseCode) =>
  node(name, "respondToWebhook", 1.4, { respondWith: "noData", options: { responseCode } });
const send = (name) =>
  node(
    name,
    "emailSend",
    2.1,
    {
      fromEmail: "={{ $env.EMAIL_FROM }}",
      toEmail: "={{ $json.to }}",
      subject: "={{ $json.subject }}",
      emailFormat: "html",
      html: "={{ $json.html }}",
      options: { appendAttribution: false },
    },
    { credentials: { smtp: { id: "rdipSmtp00000000", name: "RDIP SMTP" } } },
  );
const request = (name, path, { key, response = {}, body, ...extra } = {}) =>
  node(
    name,
    "httpRequest",
    4.2,
    {
      method: body ? "POST" : "GET",
      url: `=${API}${path}`,
      ...(key && {
        sendHeaders: true,
        headerParameters: { parameters: [{ name: "X-API-Key", value: `={{ $env.${key} }}` }] },
      }),
      ...(body && { sendBody: true, specifyBody: "json", jsonBody: JSON.stringify(body) }),
      options: { timeout: 60000, response: { response } },
    },
    extra,
  );

function workflow(id, name, nodes, links) {
  const connections = {};
  for (const [from, to, output = 0] of links) {
    const main = (connections[from] ??= { main: [] }).main;
    while (main.length <= output) main.push([]);
    main[output].push({ node: to, type: "main", index: 0 });
  }
  return {
    id,
    name,
    active: false,
    nodes: nodes.map((n, i) => ({ id: `${id}-${i}`, position: [i * 220, 0], ...n })),
    connections,
    settings: {
      executionOrder: "v1",
      timezone: "Africa/Kigali",
      ...(id !== ERROR_WORKFLOW && { errorWorkflow: ERROR_WORKFLOW }),
    },
  };
}
const chain = (...names) => names.slice(1).map((name, i) => [names[i], name]);

const ROUTES = `={{ $json.outcome === "rejected" ? 4 : $json.outcome === "repeated" ? 3 : ({ "document.submitted": 0, "document.rejected": 1, "participant.created": 2 })[$json.event] ?? 3 }}`;

export const workflows = {
  "00-event-router.json": workflow(
    "rdipEventRouter0",
    "RDIP 00 Event router",
    [
      node(
        "RDIP event",
        "webhook",
        2.1,
        {
          httpMethod: "POST",
          path: "rdip-events",
          responseMode: "responseNode",
          options: { rawBody: true },
        },
        { webhookId: "rdip-events" },
      ),
      code("Verify signature", "verify-signature.js"),
      route("Route event", 5, ROUTES),
      call("Request review", "rdipFastTrack000"),
      call("Follow up rejection", "rdipRejection000"),
      call("Start onboarding", "rdipOnboarding00"),
      code("Remember delivery", "remember-delivery.js"),
      respond("Accept", 204),
      respond("Refuse", 401),
    ],
    [
      ...chain("RDIP event", "Verify signature", "Route event"),
      ["Route event", "Request review", 0],
      ["Route event", "Follow up rejection", 1],
      ["Route event", "Start onboarding", 2],
      ["Route event", "Accept", 3],
      ["Route event", "Refuse", 4],
      ["Request review", "Remember delivery"],
      ["Follow up rejection", "Remember delivery"],
      ["Start onboarding", "Remember delivery"],
      ["Remember delivery", "Accept"],
    ],
  ),
  "01-daily-digest.json": workflow(
    "rdipDailyDigest0",
    "RDIP 01 Daily digest and escalation",
    [
      cron("Weekdays at 08:00", "0 8 * * 1-5"),
      request("Get document summary", "/compliance/expiring-summary", {
        key: "RDIP_COMPLIANCE_KEY",
      }),
      request("Get calendar", "/compliance/calendar?days=7", { key: "RDIP_COMPLIANCE_KEY" }),
      code("Build digest", "daily-digest.js"),
      send("Send digest"),
    ],
    chain(
      "Weekdays at 08:00",
      "Get document summary",
      "Get calendar",
      "Build digest",
      "Send digest",
    ),
  ),
  "02-maker-checker-fast-track.json": workflow(
    "rdipFastTrack000",
    "RDIP 02 Maker-checker fast track",
    [called(), code("Build review request", "review-request.js"), send("Send review request")],
    chain("When called", "Build review request", "Send review request"),
  ),
  "03-rejection-follow-up.json": workflow(
    "rdipRejection000",
    "RDIP 03 Rejection follow-up",
    [called(), code("Build follow-up", "rejection-follow-up.js"), send("Send follow-up")],
    chain("When called", "Build follow-up", "Send follow-up"),
  ),
  "04-weekly-report-archive.json": workflow(
    "rdipWeeklyReport",
    "RDIP 04 Weekly report archive",
    [
      cron("Mondays at 07:00", "0 7 * * 1"),
      request("Generate report", "/reports/generate", {
        key: "RDIP_REPORTS_KEY",
        body: { report: "network_compliance", format: "pdf", name: "Weekly network compliance" },
      }),
      node("Wait", "wait", 1.1, { amount: 10, unit: "seconds" }),
      request("Get report", "/reports/{{ $('Generate report').first().json.id }}", {
        key: "RDIP_REPORTS_KEY",
      }),
      code("Check status", "report-status.js"),
      route("Is it ready", 2, "={{ $json.ready ? 0 : 1 }}"),
      request("Download report", "/reports/{{ $json.id }}/download", {
        key: "RDIP_REPORTS_KEY",
        response: { responseFormat: "file" },
      }),
      node("Save to archive", "readWriteFile", 1, {
        operation: "write",
        dataPropertyName: "data",
        fileName:
          "=/archive/{{ $now.toFormat('yyyy-MM-dd') }}-{{ $('Check status').first().json.filename }}",
      }),
      code("Build message", "report-archived.js"),
      send("Send message"),
    ],
    [
      ...chain(
        "Mondays at 07:00",
        "Generate report",
        "Wait",
        "Get report",
        "Check status",
        "Is it ready",
      ),
      ...chain(
        "Is it ready",
        "Download report",
        "Save to archive",
        "Build message",
        "Send message",
      ),
      ["Is it ready", "Wait", 1],
    ],
  ),
  "05-onboarding-checklist.json": workflow(
    "rdipOnboarding00",
    "RDIP 05 Onboarding checklist",
    [
      called(),
      request("Get document summary", "/compliance/expiring-summary", {
        key: "RDIP_COMPLIANCE_KEY",
      }),
      code("Build checklist", "onboarding-checklist.js"),
      send("Send checklist"),
    ],
    chain("When called", "Get document summary", "Build checklist", "Send checklist"),
  ),
  "06-health-audit-watchdog.json": workflow(
    "rdipWatchdog0000",
    "RDIP 06 Health and audit watchdog",
    [
      cron("Every 5 minutes", "*/5 * * * *"),
      request("Check readiness", "/health/ready", {
        response: { fullResponse: true, neverError: true },
        onError: "continueRegularOutput",
      }),
      code("Compare health", "compare-health.js"),
      cron("Daily at 06:00", "0 6 * * *"),
      code("Read anchor", "audit-anchor.js"),
      request("Verify audit log", "/audit-log/verify?anchor={{ $json.anchor }}", {
        key: "RDIP_AUDIT_KEY",
      }),
      code("Check audit result", "audit-result.js"),
      send("Send alert"),
    ],
    [
      ...chain("Every 5 minutes", "Check readiness", "Compare health", "Send alert"),
      ...chain(
        "Daily at 06:00",
        "Read anchor",
        "Verify audit log",
        "Check audit result",
        "Send alert",
      ),
    ],
  ),
  "99-error-alert.json": workflow(
    ERROR_WORKFLOW,
    "RDIP 99 Error alert",
    [
      node("On error", "errorTrigger", 1, {}),
      code("Build alert", "workflow-error.js"),
      send("Send alert"),
    ],
    chain("On error", "Build alert", "Send alert"),
  ),
};

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href)
  for (const [file, content] of Object.entries(workflows))
    writeFileSync(join(root, "workflows", file), `${JSON.stringify(content, null, 2)}\n`);
