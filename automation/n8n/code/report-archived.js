const { id, filename } = $("Check status").first().json;
return email(
  $env.COMPLIANCE_TEAM_EMAIL,
  "RDIP weekly compliance report",
  `<p>The network compliance report was saved to the report archive as ${escapeHtml(filename)}.</p>` +
    link("/reports", `Open RPT-${String(id).padStart(4, "0")} in RDIP`),
);
