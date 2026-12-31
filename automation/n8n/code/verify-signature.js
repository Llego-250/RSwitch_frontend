const { createHmac, timingSafeEqual } = require("crypto");

const raw = await this.helpers.getBinaryDataBuffer(0, "data");
const received = Buffer.from(String($input.first().json.headers["x-rdip-signature"] ?? ""));
const secret = $env.WEBHOOK_SECRET;
const expected = Buffer.from(
  `sha256=${createHmac("sha256", secret || "unset")
    .update(raw)
    .digest("hex")}`,
);
if (!secret || received.length !== expected.length || !timingSafeEqual(received, expected))
  return [{ json: { outcome: "rejected" } }];

const event = JSON.parse(raw.toString("utf8"));
const seen = $getWorkflowStaticData("global").seen ?? [];
return [{ json: { outcome: seen.includes(event.id) ? "repeated" : "accepted", ...event } }];
