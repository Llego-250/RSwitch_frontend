const { participant, document } = $input.first().json.data;
if (!document.critical) return [];
return email(
  $env.COMPLIANCE_TEAM_EMAIL,
  `Review needed: ${document.type} for ${participant.name}`,
  `<p>${escapeHtml(document.ref)} is a critical document and is waiting for a decision.</p>` +
    `<p>It must be reviewed by someone other than ${escapeHtml(document.uploaded_by)}, who uploaded it.</p>` +
    link("/compliance?tab=review", "Open the review queue"),
);
