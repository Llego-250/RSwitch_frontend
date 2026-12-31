const summary = $("Get document summary").first().json;
const { overdue } = $("Get calendar").first().json;
if (!summary.items.length && !overdue.length) return [];

const section = (title, rows) =>
  rows.length ? `<h3>${title} (${rows.length})</h3>${list(rows)}` : "";
const documents = (status, detail) =>
  summary.items
    .filter((item) => item.status === status)
    .map((item) => {
      const critical = item.critical ? " (critical)" : "";
      return escapeHtml(
        `${item.participant_name}: ${item.document_type}${critical}${detail(item)}`,
      );
    });
const urgent = summary.critical_expired > 0 || overdue.length > 0;

return email(
  urgent ? [$env.COMPLIANCE_TEAM_EMAIL, $env.COMPLIANCE_LEAD_EMAIL] : $env.COMPLIANCE_TEAM_EMAIL,
  `RDIP daily digest: ${summary.expired} expired, ${summary.expiring_soon} expiring, ${summary.missing} missing, ${overdue.length} overdue`,
  section(
    "Overdue",
    overdue.map((d) =>
      escapeHtml(
        `${d.participant_name}: ${d.requirement_name}, ${Math.abs(d.days_until_due)} days overdue`,
      ),
    ),
  ) +
    section(
      "Expired documents",
      documents("Expired", (d) => `, since ${d.expiry_date}`),
    ) +
    section(
      "Expiring soon",
      documents("Expiring Soon", (d) => `, ${d.days_left} days left`),
    ) +
    section(
      "Missing documents",
      documents("Missing", () => ""),
    ) +
    link("/compliance", "Open Compliance in RDIP"),
);
