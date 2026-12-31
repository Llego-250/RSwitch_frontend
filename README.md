# RSwitch Data Intelligence Platform (RDIP)

RDIP helps RSwitch's Compliance team collect, check, review and report on the documents and data returns of the institutions connected to Rwanda's national payment switch.

This release is **Option 1**: the compliance scope. RSwitch staff upload files on behalf of institutions, which never sign in. n8n handles scheduled digests and reminders outside the application.

## What it does

- Compliance register, deadlines, reviews and incidents
- Upload checks: file content, checksum, national ID and card numbers
- Maker-checker: a second person reviews every upload
- Audit log that reveals tampering
- PDF and Excel reports, including an audit pack per institution
- Signed webhooks and limited API keys for n8n

Governance, AI alerts, financial inclusion, mapping and the pipeline monitor are in the code but switched off.

## Structure

| Path          | Content                                                              |
| ------------- | -------------------------------------------------------------------- |
| `src/`        | Web application: React 19, TanStack Router, Vite                     |
| `backend/`    | API: FastAPI, SQLModel, Alembic. See `backend/README.md`             |
| `packages/`   | Design tokens and shared UI package                                  |
| `e2e/`        | Browser tests (Playwright)                                           |
| `benchmarks/` | Load test and evaluation report                                      |
| `Documents/`  | SRS v1.2, traceability matrix, handover guide, UAT checklist, slides |

Production uses PostgreSQL and MinIO on RSwitch's own servers.

## Run it locally

You need Node.js 22, Python 3.12 and, optionally, PostgreSQL.

**1. API**

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt    # Windows: .venv\Scripts\pip
cp .env.example .env
```

In `.env`, set `JWT_SECRET`. To run without PostgreSQL and MinIO, also set `DATABASE_URL=sqlite:///./rdip-dev.db` and `STORAGE_BACKEND=local`. Then:

```bash
.venv/bin/python -m app.seed_demo                # demo data, takes a few minutes
.venv/bin/uvicorn app.main:app --reload
```

**2. Web application**, from the repository root:

```bash
cp .env.example .env
npm ci
npm run dev
```

Open http://localhost:5173. The demo accounts are in `backend/README.md`. MFA is on, so the first sign-in asks you to add an authenticator app.

## Test it

| Command                                    | What it checks                                   |
| ------------------------------------------ | ------------------------------------------------ |
| `cd backend && python -m pytest --cov=app` | API and rules                                    |
| `npx tsc --noEmit && npm run lint`         | Types and style                                  |
| `npm run test:e2e`                         | The main workflow and accessibility in a browser |
| `k6 run benchmarks/load_test.js`           | 100 users at once                                |

The browser tests start their own API with a temporary database, and use `backend/.venv` or the Python in `E2E_PYTHON`. Run `npx playwright install chromium` once.

## Feature switches

| Setting                        | Where                 | Effect                                 |
| ------------------------------ | --------------------- | -------------------------------------- |
| `RDIP_ENABLE_EXTENDED_MODULES` | `backend/.env`        | Opens the APIs of the deferred modules |
| `VITE_FEATURE_EXTENDED`        | `.env`, at build time | Shows their screens. Keep both equal   |

## Documents

- [SRS v1.2](Documents/RSwitch_SRS_v1.2.md) and [traceability matrix](Documents/Traceability_Matrix.md)
- [Handover guide](Documents/Handover_Guide.md): installation, backup, go-live checklist
- [UAT checklist](Documents/UAT_Signoff_Checklist.md)
- [Evaluation report](benchmarks/evaluation_report.md)
