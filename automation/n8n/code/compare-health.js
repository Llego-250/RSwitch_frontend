const { statusCode, body } = $input.first().json;
const state = $getWorkflowStaticData("global");
if (statusCode === 200) {
  const wasDown = state.down;
  state.failures = 0;
  state.down = false;
  return wasDown
    ? email(
        $env.TECHNICAL_TEAM_EMAIL,
        "RDIP is available again",
        "<p>The database and file storage answer.</p>",
      )
    : [];
}

state.failures = (state.failures ?? 0) + 1;
if (state.failures < 2 || state.down) return [];
state.down = true;
const failed = Object.entries(body?.checks ?? { API: "failed" })
  .filter(([, result]) => result !== "ok")
  .map(([name]) => name);
return email(
  $env.TECHNICAL_TEAM_EMAIL,
  `RDIP is unavailable: ${failed.join(", ") || "API"}`,
  "<p>Two checks in a row failed. See the API log on the server.</p>",
);
