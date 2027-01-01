const result = $input.first().json;
const state = $getWorkflowStaticData("global");
if (result.valid) {
  state.anchor = result.head_hash;
  return email(
    $env.TECHNICAL_TEAM_EMAIL,
    `RDIP audit log intact: ${result.events_checked} events`,
    `<p>Keep this message. It proves the state of the log today.</p><p>Head hash: <code>${escapeHtml(result.head_hash)}</code></p>`,
  );
}
return email(
  [$env.TECHNICAL_TEAM_EMAIL, $env.COMPLIANCE_LEAD_EMAIL],
  "ALERT: the RDIP audit log was changed",
  `<p>Reason: ${escapeHtml(result.reason)}. First affected event: ${escapeHtml(result.broken_event_id ?? "unknown")}.</p>` +
    `<p>Last good head hash: <code>${escapeHtml(state.anchor ?? "none")}</code></p>` +
    "<p>Do not restart or repair anything before the log has been copied.</p>",
);
