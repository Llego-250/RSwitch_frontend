const { participant, document } = $input.first().json.data;
return email(
  $env.COMPLIANCE_TEAM_EMAIL,
  `Follow up with ${participant.name}: ${document.type} was rejected`,
  `<p>${escapeHtml(document.reviewed_by)} rejected ${escapeHtml(document.ref)}.</p>` +
    `<p><strong>Reason:</strong> ${escapeHtml(document.rejection_reason)}</p>` +
    `<p>RDIP does not write to the institution. Contact ${escapeHtml(participant.name)} for a corrected file.</p>` +
    link(`/participant?id=${participant.id}`, "Open the institution"),
);
