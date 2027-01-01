# Evaluation Report: Option 1

**Date:** 27 December 2026. Every number here was measured on that day. What could not be measured is listed in section 7.

**Test computer:** a laptop (Intel i5-10310U, 8 GB of memory, slowed by other programs), with the API, PostgreSQL 18 and the load generator on the same machine. RSwitch's server will give different times, so **repeat sections 2 and 5 there**.

## 1. Results

| Target (SRS section 8) | Result | Met? |
|---|---|---|
| 95% of requests under 2 s with 100 users | 22.4 s. Met with up to 20 users (0.97 s) | **No, on this laptop** |
| No failed requests under load | 0 of 419 with 100 users | Yes, after a fix |
| No open Critical or High security finding | None in RDIP's code. One High npm advisory and three Python advisories remain, see section 4 | To be accepted or fixed |
| WCAG 2.1 level AA | No critical violation. Two serious kinds remain | **No** |
| Backend coverage of 85% | 91% on the previous branch | Yes |
| Restore within 4 hours | 21 seconds with demo data | Yes, for small data |

## 2. Load test

100 users open random pages (dashboard, register, documents, review queue, reports) and read each for 3 to 7 seconds. The database held 60 institutions, 102 submissions and 163 documents. One API process, rate limiting off.

k6 was not installed, so the same scenario ran with `load_test_node.mjs`. `load_test.js` is the k6 version and **has not been run**.

| Users | Requests | Failed | p50 | p95 |
|---|---|---|---|---|
| 10 | 147 | 0 | 0.21 s | 0.83 s |
| 20 | 287 | 0 | 0.21 s | 0.97 s |
| 30 | 383 | 0 | 0.59 s | 2.42 s |
| 100 | 419 | 0 | 15.6 s | 22.4 s |

**The problem found and fixed.** In the first run with 100 users, 71 of 90 requests failed. Requests held all 15 database connections while waiting for a free thread, and the threads were waiting for a connection. Now the pool is larger, and extra requests wait their turn. The register, calendar and documents pages also no longer query the database once per row, and return exactly the same data as before.

| 100 users | Before the fix | After |
|---|---|---|
| Requests answered correctly | 19 | 419 |
| Failed | 71 | 0 |
| p95 | 115 s | 22.4 s |

The first run lasted 90 seconds and the second 75.

**What limits it now.** One API process uses one processor core, and each request costs 40 to 280 ms of processor time on this laptop. To reach 100 users:

1. Run the test on RSwitch's server first. RSwitch's own staff may be far fewer than 100.
2. If it still fails, reduce the cost of the review queue and dashboard (about 100 database queries each).
3. Then allow several API processes. The scheduled jobs and the import worker must first move to their own process.

## 3. Accessibility

axe-core 4.14 checked seven pages in Chromium for WCAG 2.0 and 2.1, levels A and AA. No critical violation was found. Lighthouse was not run.

| Rule | Impact | Pages | Elements |
|---|---|---|---|
| Colour contrast too low | Serious | 6 of 7 | 140 |
| Visible label differs from the name read aloud | Serious | 6 of 7 | 6, probably one shared control |

Automated checks find only part of the problems. A keyboard and screen reader check is still needed. These fixes belong to task A6.

## 4. Security

| Check | Before | After |
|---|---|---|
| npm packages installed (lock file) | 1,595 | 599 |
| npm advisories, production packages | 57 (4 critical, 27 high) | 1 (high) |
| Python packages with advisories | 5 | 3 |
| bandit High / Medium / Low | 1 / 10 / 18 | 0 / 10 / 18 |

Most npm advisories came from the unused mobile application.

| Still open | Why it is low risk |
|---|---|
| `zod` 3, high | Memory use when checking very large lists. It runs in the user's own browser. The fix needs a new major version |
| `python-jose` and `ecdsa`, no fix available | Concern public-key signatures. RDIP uses a shared secret and accepts one algorithm only. **Since removed: RDIP now uses PyJWT** |
| `pillow`, no fix listed | Comes with the PDF and QR code packages. RDIP does not open uploaded images. The details of the advisory were not public |
| bandit, 9 Medium (SQL text) | The statements are built from constants in `app/db.py`, never from user input |
| bandit, 1 Medium (URL) | The address is checked to be http or https when it is saved |

## 5. Backup and restore drill

| Step | Time |
|---|---|
| Back up the database and files | 3.0 s |
| Restore both into an empty system | 5.5 s |
| API ready on the restored copy | 15.1 s |

- All 43 tables had the same number of rows, and all files were identical.
- The audit chain of the restored copy was valid (26 events).
- The database dump was only 0.2 MB, on the same computer. The time to copy backups from another machine, and to notice the failure, is not included. The hourly backup itself is not set up yet.

## 6. Before and after

"Before" is the `main` branch; "after" is `iris_workspace`, which includes the work of Fiacre and Elyse.

| Measure | Before | After |
|---|---|---|
| Backend test functions | 169 | 234 |
| Browser tests of the main workflow | 0 | 2 |
| Same person can upload and approve | Yes | No, unless switched off |
| Files with ID or card numbers | Accepted | Refused |
| File type check | By name | By content |
| Change to a past audit event | Not detected | Detected |
| API operations open by default | All 204 | 161; the rest are switched off |
| Contradictions in the SRS | 12 | Settled, to be confirmed |
| Invented BNR references in the demo data | 3 | 0 |

"All 204" counts today's operations with the deferred modules on, because `main` had no switch.

## 7. Not measured

- **Time saved by the Compliance team.** This needs RSwitch's real times for the manual process. Without them, any percentage would be invented. During UAT, record for ten files each:

| Task | By email and spreadsheet | With RDIP |
|---|---|---|
| Record and check a received document | | |
| Find every document that expires in 60 days | | |
| Prepare the audit pack of one institution | | |

- k6 and Lighthouse, which were not installed.
- Real Mailpit and n8n servers. The browser test read emails from a small stand-in.
- Speed and restore on RSwitch's server, with real volumes of data.

## 8. How to repeat

```bash
k6 run -e API_URL=<address> -e TOKENS=<token1,token2> benchmarks/load_test.js
API_URL=<address> TOKENS=<token1,token2> node benchmarks/load_test_node.mjs 120 100
npm run test:e2e
npm audit --omit=dev
bandit -r backend/app        # pip install bandit pip-audit
pip-audit -r backend/requirements.txt
```

For the load test, sign in and copy the `token` from the browser's session storage. Set `RATE_LIMIT_ENABLED=false` on the **test** server, because a few accounts stand for 100 users.
