# RDIP Technical Handover Guide

For the RSwitch Technical team. It covers installing, running, backing up and securing RDIP (Option 1) on RSwitch's own servers.

> The production `docker-compose` file, the n8n workflows and the scheduled backup scripts are a separate work item (S1 to S4). Until they are merged, sections 3 and 6 describe the manual steps.

## 1. Components

| Component | Role | Reachable from |
|---|---|---|
| Reverse proxy (nginx) | TLS, security headers, serves the web files, forwards the API | Staff network |
| Web application | Static files built from the repository | Through the proxy |
| API (FastAPI, port 8000) | Rules, permissions, reports, scheduled jobs | Proxy and n8n only |
| PostgreSQL 16 or later | All data except files | API only |
| MinIO | Uploaded files and generated reports | API only |
| n8n | Digests and reminders | Technical team only |

The API also runs the scheduled jobs. **Run exactly one API process**: a second one repeats some of them.

## 2. Settings

Copy `backend/.env.example` to `backend/.env`. Only the service account should be able to read it.

| Setting | Production value |
|---|---|
| `DATABASE_URL` | PostgreSQL address, with a dedicated user |
| `JWT_SECRET`, `ENCRYPTION_KEY` | Two different random values. The API refuses weak ones |
| `STORAGE_BACKEND` and `MINIO_*` | `minio`, with new keys and not the sample values |
| `CORS_ORIGINS`, `APP_BASE_URL` | The HTTPS address of the web application |
| `SMTP_*`, `EMAIL_FROM` | RSwitch's mail server. While empty, email is recorded but not sent |
| `WEBHOOK_URL`, `WEBHOOK_SECRET` | The n8n address and a third random value |
| `RDIP_ENABLE_EXTENDED_MODULES` | `false` |
| `MAX_ACTIVE_REQUESTS` | `20`. PostgreSQL must allow 2.5 times this many connections (50) |

Generate a secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Keep `ENCRYPTION_KEY` in RSwitch's password vault, apart from the backups.** If it is lost, stored integration credentials cannot be read.

## 3. Installing

1. Create the PostgreSQL database and user, and the MinIO keys.
2. Install the API with `pip install -r requirements.txt` in a virtual environment.
3. Start it with one process:

   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

   The supplied `backend/Dockerfile` starts with `--reload`, which is for development. Override the command in production.
4. The first start creates the tables and one administrator, `admin@rswitch.rw`, with the demo password from `backend/README.md`. **Sign in at once, change the password and set up MFA**, before opening access to anyone else.
5. Build the web application. `VITE_API_URL` is fixed at build time.

   ```bash
   VITE_API_URL=https://<rdip-host>/api VITE_FEATURE_EXTENDED=false npm run build
   ```
6. Serve `dist/` from the proxy.

Do **not** run `app.seed_demo` on the production database.

### Proxy requirements

- Return `index.html` for unknown paths, so that page addresses work after a refresh.
- Forward `/api/` to the API and remove the `/api` prefix.
- Allow request bodies of at least 55 MB, because uploads go up to 50 MB.
- Send these headers. They were previously set by the cloud host's configuration, which has been removed:

```
Strict-Transport-Security: max-age=31536000
Content-Security-Policy: frame-ancestors 'none'
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), geolocation=(), microphone=()
```

## 4. First configuration

1. Invite the users. Create **at least two Compliance users**: with maker-checker on, nobody can review a file they uploaded.
2. In Settings, check the expiry period (60 days), reminder days (14, 7, 1), maker-checker (on), internal-only email (off) and MFA (on).
3. Enter the institutions with their type, then the document types: which institution types need each one, and which are critical.
4. Create the n8n API keys with only the scopes each workflow needs (`backend/README.md`).

## 5. Daily operation

| Check | How |
|---|---|
| API is up | `GET /health` returns `{"status": "ok"}`. It does not test the database |
| Audit log is intact | `GET /audit-log/verify`. Save `head_hash` outside the server and send it back as `anchor` the next day |
| Webhooks arrive | Table `webhookdelivery`, rows with status `Failed` |
| Email is sent | Settings, email log |

## 6. Backup and restore

SRS targets: lose at most 1 hour of data, and be back within 4 hours.

**Back up every hour:** the database and the MinIO bucket. The database only holds the names of files, so one without the other is not enough.

```bash
pg_dump --format=custom --file=rdip-$(date +%F-%H%M).dump "$DATABASE_URL"
```

Encrypt the backups and keep a copy on another machine in Rwanda.

**Restore:**

1. Stop the API.
2. Create an empty database, then run:

   ```bash
   pg_restore --exit-on-error --no-owner --dbname="$DATABASE_URL" rdip-<date>.dump
   ```
3. Restore the MinIO bucket from the same hour.
4. Start the API with the **same** `ENCRYPTION_KEY`. It applies any missing migration.
5. Check `GET /audit-log/verify`, then open one document and one report.

Rehearse this every quarter and write down the time. The first drill is in `benchmarks/evaluation_report.md`.

## 7. Updating

1. Back up.
2. Install the new code and requirements, then start the API. Migrations run by themselves.
3. If the API reports that the schema is behind the models, do not edit tables by hand. Contact the developers.
4. To go back: stop the API, run `alembic downgrade <previous revision>` with the **new** code, then start the old code. Restore the backup if the downgrade would drop data you need.

## 8. Common problems

| Sign | Cause and action |
|---|---|
| API stops at start with a message about `JWT_SECRET` | The secret is short or a sample value. Generate one |
| "Database schema is behind the models" | A migration is missing from the release |
| Browser says the API cannot be reached | `VITE_API_URL` was wrong at build time, or `CORS_ORIGINS` lacks the site |
| Pages answer 404 after a refresh | The proxy does not return `index.html` |
| "Another Compliance user must review it" | Maker-checker works as intended. Use a second account |
| Upload refused for personal data | The file holds an ID or card number. Ask for a version without it |
| 429 answers | More than 100 requests a minute from one user or 1,000 from one address. Behind a proxy, check that real client addresses are forwarded |

## 9. Go-live checklist

- [ ] The demo credentials panel is removed from the login page (`src/routes/login.tsx`)
- [ ] The first administrator's password is changed and MFA is set up
- [ ] New secrets are generated; no sample value remains
- [ ] The database password that was once committed to Git has been replaced at the provider
- [ ] Development `--reload` is off
- [ ] TLS and the headers of section 3 are checked with a browser
- [ ] Only the proxy is reachable from the staff network
- [ ] Hourly backup works, and a restore on RSwitch's server took less than 4 hours
- [ ] The load test passes on RSwitch's server
- [ ] No Critical or High finding is open in the dependency and security scans
- [ ] The legal references in SRS section 3 are confirmed
- [ ] The UAT checklist is signed

## 10. Handover record

| Item | Received by | Date | Signature |
|---|---|---|---|
| Source code and documents | | | |
| Secrets, through the password vault | | | |
| Restore drill done with the Technical team | | | |
| Administrator training | | | |
