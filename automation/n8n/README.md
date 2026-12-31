# n8n workflows

n8n starts with the stack, loads these workflows and publishes them. Times are Kigali time.

| Workflow | Starts | Does |
|---|---|---|
| 00 Event router | Signed RDIP event | Checks the signature on the raw body, ignores repeats, calls 02, 03 or 05 |
| 01 Daily digest and escalation | Weekdays 08:00 | Emails expired, expiring, missing and overdue items. Adds the Compliance lead when a critical document has expired or something is overdue |
| 02 Maker-checker fast track | Critical document submitted | Asks for a reviewer other than the uploader |
| 03 Rejection follow-up | Document rejected | Sends the Compliance team the reason. RDIP never writes to the institution about it |
| 04 Weekly report archive | Mondays 07:00 | Saves the network compliance PDF in the `report-archive` volume |
| 05 Onboarding checklist | Institution created | Lists the documents to collect |
| 06 Health and audit watchdog | Every 5 minutes; daily 06:00 | Alerts after two failed health checks, and when the audit log was changed. Emails the head hash every day, as proof kept outside the server |
| 99 Error alert | Any workflow fails | Emails the technical team |

## API keys

The keys need a person, so create them after the first start. Sign in as a **Compliance** user, open
`https://<host>/api/docs`, and call `POST /settings/api-keys` three times:

| Setting in `.env` | Scope |
|---|---|
| `RDIP_COMPLIANCE_KEY` | `compliance:read` |
| `RDIP_REPORTS_KEY` | `reports:generate` |
| `RDIP_AUDIT_KEY` | `audit:verify` |

Then run `docker compose up -d n8n`. A key stops working when its creator is deactivated.

## Changing a workflow

Edit `code/*.js` or `build.mjs`, then:

```bash
node automation/n8n/build.mjs
npx vitest run automation
docker compose restart n8n
```

Changes made in the n8n editor are replaced the next time these files change.

## Access

The editor listens on the server only (`127.0.0.1:5678`); reach it through an SSH tunnel. Workflows can read
the container's settings, including the keys, so give accounts to the technical team only.
