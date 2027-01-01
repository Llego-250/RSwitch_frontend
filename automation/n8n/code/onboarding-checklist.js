const { participant } = $("When called").first().json.data;
const missing = $("Get document summary")
  .first()
  .json.items.filter((item) => item.participant_id === participant.id && item.status === "Missing");
const rows = missing.map((item) =>
  escapeHtml(item.document_type + (item.critical ? " (critical)" : "")),
);
return email(
  $env.COMPLIANCE_TEAM_EMAIL,
  `New institution: ${participant.name}`,
  `<p>${escapeHtml(participant.name)} (${escapeHtml(participant.code)}) was added to RDIP.</p>` +
    (rows.length
      ? `<h3>Documents to collect</h3>${list(rows)}`
      : "<p>No required document is missing.</p>") +
    link(`/participant?id=${participant.id}`, "Open the institution"),
);
