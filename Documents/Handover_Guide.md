# RDIP Technical Handover Guide

For the RSwitch Technical team. It covers installing, running, backing up and securing RDIP (Option 1) on RSwitch's own servers.

> Sections 2 to 7 use the Docker stack in `docker-compose.yml`.

## 1. Components

| Component | Role | Reachable from |
|---|---|---|
| Reverse proxy (nginx) | TLS, security headers, serves the web files, forwards the API | Staff network |
| Web application | Static files built from the repository | Through the proxy |
| API (FastAPI, port 8000) | Rules, permissions, reports, scheduled jobs | Proxy and n8n only |
| PostgreSQL 16 or later | All data except files | API only |
| `files` volume (or MinIO) | Uploaded files and generated reports | API only |
| n8n | Digests and reminders | Technical team only |

The API also runs the scheduled jobs. **Run exactly one API process**: a second one repeats some of them.

## 2. Settings

Create `.env` beside `docker-compose.yml`. The script writes new secrets and never replaces an existing file:

```bash
python deploy/create_env.py <rdip-host>
```

| Setting | Value |
|---|---|
| `RDIP_HOST`, `APP_BASE_URL` | The name staff use, and its HTTPS address |
| `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` | The first administrator. Used only while the database has no user |
| `SMTP_*`, `EMAIL_FROM` | RSwitch's mail server. While `SMTP_HOST` is unset, Mailpit catches every message and nothing leaves the server |
| `COMPLIANCE_TEAM_EMAIL`, `COMPLIANCE_LEAD_EMAIL`, `TECHNICAL_TEAM_EMAIL` | Who receives the n8n messages |
| `BACKUP_DIR` | Best on another disk |

The API refuses to start in production with weak, shared or sample secrets.

**Keep `ENCRYPTION_KEY`, `N8N_ENCRYPTION_KEY` and `BACKUP_PASSPHRASE` in RSwitch's password vault, apart from the backups.** Without them, stored credentials and backups cannot be read.

## 3. Installing

1. Put RSwitch's certificate in `deploy/certs` as `tls.crt` and `tls.key`. Without one, a self-signed certificate is created and browsers show a warning.
2. Start everything. The first start takes several minutes, because n8n prepares its database.

   ```bash
   docker compose up --build --detach --wait
   sh deploy/smoke_test.sh
   ```
3. Sign in with the first administrator's account, change the password and set up MFA.

Run **one** API container only: scheduled jobs run inside it. Never run `app.seed_demo` here; it refuses in production.

nginx redirects HTTP to HTTPS, sends the security headers, forwards `/api/` and allows 55 MB bodies (`deploy/nginx.conf`). PostgreSQL has no public port. n8n, Mailpit and Uptime Kuma listen on `127.0.0.1` only; use an SSH tunnel.

**File storage.** Files are kept in the `files` volume. MinIO is optional: its official images are no longer published, so `docker-compose.minio.yml` needs an image chosen by RSwitch in `MINIO_IMAGE`. That variant has not been tested. Choose before the first upload.

## 4. First configuration

1. Invite the users. Create **at least two Compliance users**: with maker-checker on, nobody can review a file they uploaded.
2. In Settings, check *Compliance controls* (expiry period 60 days, escalation after 1 day, maker-checker on, internal-only email off, personal data checks), the reminder days (14, 7, 1) and MFA (on).
3. Enter the institutions with their type, then the document types: which institution types need each one, and which are critical.
4. Create the n8n keys (`automation/n8n/README.md`). Until then, the digest, report and audit workflows fail and email the technical team.
5. In Uptime Kuma, create the account, then add an HTTP monitor for `http://api:8000/health/ready` every 60 seconds.

## 5. Daily operation

| Check | How |
|---|---|
| API, database and storage are up | `GET /health/ready` returns 200, or 503 with the failed part |
| Audit log is intact | `GET /audit-log/verify`. n8n does this daily at 06:00 and emails the `head_hash`. Keep those messages |
| Webhooks arrive | Table `webhookdelivery`, rows with status `Failed` |
| Email is sent | Settings, email log |

## 6. Backup and restore

SRS targets: lose at most 1 hour of data, and be back within 4 hours.

The `backup` container saves the RDIP database, the n8n database and the stored files **every hour** and keeps them 14 days. They are encrypted with `BACKUP_PASSPHRASE` and carry checksums. **Copy `BACKUP_DIR` to another machine in Rwanda every hour**; the stack does not do this.

| Task | Command |
|---|---|
| Back up now | `docker compose exec backup backup.sh once` |
| Age of the newest backup | `docker compose exec backup backup.sh check` |
| Rehearse a restore | `docker compose exec backup restore_test.sh` |

The rehearsal restores into a temporary database, then checks the users, the audit chain and that every stored file exists. It prints the time taken and touches no live data. Run it every quarter and write down the result.

**Real restore on a new server**, with the same `.env`:

1. `docker compose up --detach postgres`, then create an empty database and restore into it:

   ```bash
   docker compose run --rm --no-deps --volume rdip_files:/restored backup sh -c \
     'createdb rswitch_restored && restore.sh rswitch_restored /backups/<folder> /restored'
   ```
2. With the API stopped, swap the names in `psql`: rename `rswitch` to `rswitch_old`, then `rswitch_restored` to `rswitch`.
3. Files must belong to the API's user: `docker compose run --rm --no-deps --user root api chown -R rdip /files`.
4. `docker compose up --detach --wait`, then check `/audit-log/verify`, one document and one report.

## 7. Updating

1. Back up now.
2. Get the new code, then `docker compose up --build --detach --wait`. Migrations run by themselves.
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

- [ ] The login page shows no demo accounts (`VITE_SHOW_DEMO_ACCOUNTS` is unset)
- [ ] The first administrator's password is changed and MFA is set up
- [ ] New secrets are generated; no sample value remains
- [ ] The database password that was once committed to Git has been replaced at the provider
- [ ] `APP_ENV` is unset or `production`
- [ ] The three n8n keys exist, and a test digest arrived
- [ ] TLS and the headers of section 3 are checked with a browser
- [ ] Only the proxy is reachable from the staff network
- [ ] Hourly backup works, copies reach a second machine, and a restore on RSwitch's server took less than 4 hours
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
