const ENTITIES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ENTITIES[c]);
const list = (rows) => `<ul>${rows.map((row) => `<li>${row}</li>`).join("")}</ul>`;
const link = (path, text) => `<p><a href="${$env.APP_BASE_URL}${path}">${text}</a></p>`;
const email = (to, subject, html) => [{ json: { to: [].concat(to).join(", "), subject, html } }];
