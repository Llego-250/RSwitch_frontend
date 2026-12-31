# RDIP Backend

The API of the RSwitch Data Intelligence Platform, Option 1: compliance documents, data returns, reviews, incidents, audit log and reports. The project overview is in the root `README.md`; installing on a server is in `Documents/Handover_Guide.md`.

## Stack

FastAPI, SQLModel and Alembic on PostgreSQL. Files go to a local folder (a Docker volume in production) or to MinIO. APScheduler runs the background jobs inside the API process, so **run one API process only**. SQLite works for development and tests.

| Path | Content |
|---|---|
| `app/routers/` | HTTP endpoints, grouped by area |
| `app/services/` | Rules, reports, scheduled jobs |
| `app/core/` | Sign-in, permissions, encryption, audit chain |
| `app/models/` | Database tables |
| `app/seeds/`, `app/seed_demo.py` | Demo data |
| `alembic/` | Database migrations |
| `tests/` | Test suite |

## Quickstart

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt    # Windows: .venv\Scripts\pip
cp .env.example .env                             # then set JWT_SECRET
.venv/bin/python -m app.seed_demo                # optional demo data
.venv/bin/uvicorn app.main:app --reload
```

Without PostgreSQL and MinIO, set `DATABASE_URL=sqlite:///./rdip-dev.db` and `STORAGE_BACKEND=local` in `.env`.

- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

The web application calls this API at `VITE_API_URL`. Keep its address in `CORS_ORIGINS`.

**Demo accounts**, all with the password `Rdip-Demo-2026!`:

| Account | Role |
|---|---|
| `admin@rswitch.rw` | Technical / Admin |
| `compliance@rswitch.rw` | Compliance |
| `compliance.lead@rswitch.rw` | Senior Compliance |
| `management@rswitch.rw`, `management.lead@rswitch.rw` | Management, read-only |

In development, an empty database gets only `admin@rswitch.rw` with that password. In production, `BOOTSTRAP_ADMIN_EMAIL` and
`BOOTSTRAP_ADMIN_PASSWORD` are required instead.

## Tests

```bash
python -m pytest                    # seeds a temporary database first
python -m pytest --cov=app          # with coverage
```

Set `DATABASE_URL` to run them on PostgreSQL, as CI does.

## File formats

The expected columns of each data return are rows in `IngestionTemplate` and `TemplateColumn`, edited through `/templates`. A new format is a data change, not a release.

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
(for example from `/docs`). On a server,
`python -m app.automation_keys <email>` creates the three n8n keys. Send the key in the `X-API-Key` header.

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
| `compliance.escalate_after_days` | 1 | Days overdue before senior Compliance users are told |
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

## Data model notes

- `Participant.is_active` is the institution's own status. Failed integrations and expired documents never change it.
- A document's status (On File, Expiring Soon, Expired) is calculated from its expiry date when read. Missing means no file exists for a required type.
