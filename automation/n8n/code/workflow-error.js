const { workflow, execution } = $input.first().json;
return email(
  $env.TECHNICAL_TEAM_EMAIL,
  `n8n workflow failed: ${workflow.name}`,
  `<p>${escapeHtml(execution?.error?.message ?? "See the execution in n8n.")}</p>`,
);
