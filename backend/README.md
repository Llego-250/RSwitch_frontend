# RDIP Backend

FastAPI backend for the RSwitch Data Intelligence Platform (RDIP) v1 — scoped
to four modules: Data Ingestion, Integrations Monitor, Compliance Document
Repository, and Reporting & Issue Tracking. AI/ML detection, automated API
pulls, financial inclusion analytics, and governance are explicitly out of
scope for this service.

## Stack

FastAPI + SQLModel (SQLAlchemy + Pydantic) + PostgreSQL + MinIO (file
storage) + APScheduler (the one automated job: flagging overdue
integrations). No message broker — batch file upload doesn't need one.

## Structure-agnostic ingestion

Per-FSP file schemas live in the `IngestionTemplate` / `TemplateColumn`
tables, edited via the `/templates` API — adding a new participant's format
is a data change, not a deploy. `app/services/ingestion.py` reads `.csv` and
`.xlsx` today; adding a new file format means adding a reader function there,
without touching the validation logic that runs against the template.

## Quickstart

From the repo root: `docker compose up` (see the root `docker-compose.yml`)
brings up this service alongside the frontend, Postgres, and MinIO.

Standalone:

```bash
cp .env.example .env   # then set JWT_SECRET (32+ random characters)
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Without Docker/MinIO, set `STORAGE_BACKEND=local` in `.env` and uploaded
files are stored on disk under `LOCAL_STORAGE_DIR`. Seed demo data with
`python -m app.seed_demo` (staff logins: `admin@`, `compliance@`,
`compliance.lead@`, `management@`, `management.lead@rswitch.rw` — all
`Rdip-Demo-2026!`). Participant institutions never log in.

The web app (repo root, `npm run dev` on :5173) talks to this API at
`VITE_API_URL` (default `http://localhost:8000`); keep its origin in
`CORS_ORIGINS`.

- API docs (Swagger UI): http://localhost:8000/docs
- Health check: http://localhost:8000/health

A default admin user (`admin@rswitch.rw` / `Rdip-Demo-2026!`) is seeded on first
startup — change the password immediately in anything beyond local dev.

## Migrations

The schema is managed by Alembic and upgraded automatically at startup. A
database created before Alembic is adopted at the baseline revision.

```bash
alembic upgrade head                                # apply
alembic downgrade -1                                # undo the last one
alembic revision --autogenerate -m "describe it"    # after changing a model
```

A model change without its migration stops the API at startup.

## Automation API keys (n8n)

A key never exceeds its creator's role. Technical/Admin creates keys under
*Settings → API keys*. `reports:generate` needs a Compliance creator, who calls
`POST /settings/api-keys` with `{"name": "n8n", "scopes": ["reports:generate"]}`
(for example from `/docs`). Send the key in the `X-API-Key` header.

| Scope | Opens |
|---|---|
| `audit:verify` | `GET /audit-log/verify?anchor=<head hash saved earlier>` |
| `reports:generate` | `POST /reports/generate`, `GET /reports/{id}`, `GET /reports/{id}/download` for the three audit reports |
| `compliance:read` | `GET /compliance/calendar`, `GET /compliance/documents`, `GET /compliance/expiring-summary` |

A new endpoint opts in with `require_cap("<capability>", scope="<scope>")`;
scoped keys are refused everywhere else.

## Compliance controls

*Settings* keys, changed by Technical/Admin with `PUT /settings/{key}`:

| Key | Default | Effect |
|---|---|---|
| `compliance.expiring_soon_days` | 60 | When a document counts as Expiring Soon |
| `compliance.maker_checker` | on | The uploader can't review their own file (`403`, code `maker_checker`), and every document needs a review |
| `email_policy.internal_only` | off | Email goes to RDIP users only, never to institutions |
| `upload_guard.national_id`, `.payment_card` | `block` | The upload is refused |
| `upload_guard.phone` | `flag` | The file is stored and the finding shown to the reviewer |

Uploads are checked by content, not name: PDF, DOCX, XLSX or CSV for documents;
CSV, XLSX or XML for returns. A SHA-256 checksum is kept. Scanned images have
no text to search, so they are marked `Not readable` for the reviewer.

A document type can apply to chosen institution types only. When a *critical*
document expires, an incident is opened; the participant's status never changes.

## Webhooks (n8n)

Set `WEBHOOK_URL` and `WEBHOOK_SECRET`. Events: `document.submitted`,
`document.approved`, `document.rejected`, `participant.created`. They are stored
with the change itself and delivered within about 15 seconds, then retried after
1, 5, 30 and 120 minutes. Redirects are not followed.

`X-RDIP-Signature` is `sha256=` plus the HMAC-SHA256 of the raw body. Compare it
in constant time before trusting the body, and use `X-RDIP-Delivery` to ignore
repeats. `contact_email` is empty while `email_policy.internal_only` is on.

`GET /compliance/expiring-summary` (scope `compliance:read`) lists expired,
expiring and missing documents for a digest.

## Extended modules

Governance, AI alerts, financial inclusion and the pipeline monitor answer 404
until `RDIP_ENABLE_EXTENDED_MODULES=true`. Keep it equal to
`VITE_FEATURE_EXTENDED` in the frontend.

## Demo data

`python -m app.seed_demo` also adds the 22 connected institutions and 30
simulated district SACCOs. With `DEMO_ANONYMIZE=true` (default) the 22 get
numbered, fictional names and simulated documents. With `false` they get their
real names and **no** compliance data, so nothing invented is attached to a
real institution.

## Data model

`Participant` carries `is_active` (trading eligibility) — this is never read
by or confused with `Integration.status` (Connected/Degraded/Disconnected/
Maintenance), which lives in its own table. `ComplianceDocument.status` is
never stored: `app/services/compliance.py` derives it from `expiry_date` at
read time, and "Missing" is the absence of a row for a required
`RequiredDocumentType`, not a stored value either.
