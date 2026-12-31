# Software Requirements Specification v1.2

**RSwitch Data Intelligence Platform (RDIP), Option 1: compliance focus**

| | |
|---|---|
| Version | 1.2 (draft for RSwitch approval) |
| Date | 27 December 2026 |
| Replaces | v1.1, 24 July 2026 |
| Audience | RSwitch Compliance, Technical and Management teams; AUCA supervisors; developers and testers |
| Classification | Confidential, internal use |

## 1. What changed from v1.1

1. The scope is reduced to **Option 1**: compliance documents, returns, reviews, incidents, audit and reports.
2. Twelve contradictions in v1.1 are settled (section 9).
3. The invented reference "BNR Directive 07/2024" is removed and replaced by real laws and regulations (section 3).
4. New requirements describe controls that v1.1 lacked: maker-checker, upload checks, tamper-evident audit, scoped API keys and signed events.

Requirement numbers from v1.1 are kept. New requirements use the prefix `REQ-CTL`. The tests that prove each one are in `Traceability_Matrix.md`.

## 2. Purpose and scope

RSwitch operates Rwanda's national payment switch. Its Compliance team collects licences, certificates and returns from the connected institutions, mostly by email and spreadsheet. RDIP gives the team one place to receive, check, review and report on them.

### 2.1 In scope

Sign-in and roles; participant register and profile; required documents and data returns; review workflow; deadlines, reminders and incidents; upload checks; audit log; reports; API keys and webhooks for n8n; settings.

### 2.2 Deferred

Governance, AI alerts, financial inclusion, the pipeline monitor and the mapping screens. The code exists but is switched off by `RDIP_ENABLE_EXTENDED_MODULES` and `VITE_FEATURE_EXTENDED`. Their v1.1 requirements (REQ-GOV, REQ-AI, REQ-FIN, REQ-PIPE, REQ-MAP) remain valid for a later release but are not part of Option 1 acceptance.

### 2.3 Out of scope

Processing payments, a portal or login for institutions, mobile applications, credit decisions about customers, and cloud hosting.

### 2.4 Constraints

- RDIP runs on RSwitch's own servers.
- RDIP does not hold customer-level records unless RSwitch approves it in writing. Uploaded files that contain identity or card numbers are refused.
- Institutions do not log in. RSwitch staff upload on their behalf.

## 3. Legal and regulatory basis

| Reference | Subject | Why it matters to RDIP |
|---|---|---|
| Law Nº 061/2021 of 14/10/2021 governing the payment system (Official Gazette nº 41 bis of 01/11/2021) | Payment systems, licensing and oversight by the National Bank of Rwanda (BNR) | Basis for tracking licences and oversight evidence |
| BNR Regulation Nº 74/2023 governing payment services providers (2023) | Licensing and duties of payment service providers | Basis for provider licence documents |
| BNR Regulation Nº 50/2022 on cyber security in regulated institutions (in force June 2022) | Cyber security governance, risk assessment and controls | Basis for security certificates, access control and audit |
| Law Nº 058/2021 of 13/10/2021 relating to the protection of personal data and privacy | Processing, security and storage of personal data | Basis for the upload checks, internal-only email and hosting in Rwanda |

**Verification status.** Titles, numbers and publication details were checked against public sources on 27 December 2026. The article-by-article obligations were not. RSwitch's legal or compliance officer must confirm which articles apply before this list is used in a regulatory report. Returns that RSwitch asks for under its own rules must cite that internal rule, not a BNR text.

Sources: [Law 061/2021, BNR](https://www.bnr.rw/documents/Law_governing_the_Payment_system_2021.pdf), [Regulation 74/2023, BNR](https://www.bnr.rw/documents/Regulation_governing_payment_services_providers_2023_1.pdf), [Regulation 50/2022, summary](https://digitalpolicyalert.org/change/12084-national-bank-of-rwanda-regulation-on-cyber-security-in-regulated-institutions-no-502022), [Law 058/2021, summary](https://www.dlapiperdataprotection.com/index.html?c=RW&t=law).

## 4. Users and permissions

| Role | Purpose |
|---|---|
| Compliance | Manages requirements, reviews, incidents, reports and schedules |
| Technical / Admin | Manages institutions, integrations, users, settings and API keys |
| Management | Reads dashboards, compliance status and reports; changes nothing |

| Area | Compliance | Technical | Management |
|---|---|---|---|
| Dashboard, participant profile | View | View | View |
| Compliance register, reviews, incidents | Manage | View | View |
| Upload on an institution's behalf | Yes | Yes | No |
| Integrations and institutions | View | Manage | View |
| Reports | Generate, schedule | Generate Integration Health; view some | View some |
| Audit log | View | View | No |
| Users, API keys | No | Manage | No |
| Settings | No | Manage | View |

Every rule is enforced by the API. The interface only hides what a user cannot use.

## 5. Functional requirements

"SHALL" marks a mandatory requirement.

### 5.1 Sign-in and access

| ID | Requirement |
|---|---|
| REQ-AUTH-001 | Users SHALL sign in with an email address and password. |
| REQ-AUTH-002 | A 6-digit authenticator code SHALL be required while MFA is enforced in Settings (the default). |
| REQ-AUTH-003 | An account SHALL lock for 30 minutes after 5 failed sign-ins. |
| REQ-AUTH-004 | Password reset links SHALL expire after 60 minutes and work once. |
| REQ-AUTH-005 | A session SHALL end after 30 minutes without activity. |
| REQ-AUTH-006 | A device MAY be trusted for 30 days after MFA. |
| REQ-AUTH-007 | Every sign-in attempt SHALL be recorded with time, address and browser. |
| REQ-AUTH-008 | Access SHALL follow the table in section 4. |

### 5.2 Participants and uploads

| ID | Requirement |
|---|---|
| REQ-INTG-001 | RDIP SHALL keep a register of connected institutions and their data sources. |
| REQ-INTG-007 | Compliance and Technical users SHALL upload files on an institution's behalf. |
| REQ-INTG-008 | A return SHALL be checked against its expected columns. An invalid file SHALL be refused whole, with an error list by row and column. |
| REQ-INTG-011 | Every attempt, including failed ones, SHALL stay in the history. |
| REQ-P360-001 | Each institution SHALL have a profile with its documents, returns, incidents and risk score. |
| REQ-P360-011 | Risk weights and limits SHALL be adjustable in Settings. |
| REQ-P360-012 | No risk score SHALL be shown with less than 3 months of history. |

### 5.3 Compliance

| ID | Requirement |
|---|---|
| REQ-COMP-001 | A register SHALL list the documents and returns each institution must provide. |
| REQ-COMP-002 | Each entry SHALL have a name, regulatory reference, frequency (Monthly, Quarterly, Annual, Ad hoc), institution, due date and status. |
| REQ-COMP-003 | The statuses SHALL be the eight in section 6.1. |
| REQ-COMP-004 | A calendar SHALL show the deadlines of the next 90 days. |
| REQ-COMP-005 | Overdue items SHALL be shown in red. Reminders SHALL go to Compliance, and to the institution's contact only when internal-only email is off. |
| REQ-COMP-006 | Compliance SHALL record incidents with date, description, severity and owner. |
| REQ-COMP-007 | The incident statuses SHALL be the five in section 6.2. |
| REQ-COMP-008 | The rate of rejected or failed submissions SHALL be calculated over 12 months. |
| REQ-COMP-009 | The full history of each institution SHALL be kept. |
| REQ-COMP-010 | Incidents SHALL have remediation actions with owner and due date. |
| REQ-COMP-011 | An overdue remediation action SHALL be escalated to senior Compliance users. |

### 5.4 Controls added in v1.2

| ID | Requirement |
|---|---|
| REQ-CTL-001 | A document type SHALL be able to apply to chosen institution types only. |
| REQ-CTL-002 | The "Expiring Soon" period SHALL be adjustable (default 60 days). |
| REQ-CTL-003 | While maker-checker is on (the default), a user SHALL NOT review a file they uploaded. |
| REQ-CTL-004 | While internal-only email is on, RDIP SHALL email only people with an RDIP account. |
| REQ-CTL-005 | A file SHALL be refused when its content does not match its type. |
| REQ-CTL-006 | A SHA-256 checksum SHALL be stored for each uploaded file. |
| REQ-CTL-007 | Files with national ID or payment card numbers SHALL be refused; phone numbers SHALL be flagged. The numbers themselves SHALL NOT be stored or shown in results. |
| REQ-CTL-008 | An expired critical document SHALL open one incident and SHALL NOT change the institution's status. |
| REQ-CTL-009 | Document and institution events SHALL be sent to n8n signed with HMAC-SHA256, and retried on failure. |
| REQ-CTL-010 | Audit events SHALL be linked by hash so that changes to earlier events are detectable. |
| REQ-CTL-011 | API keys SHALL be limited to named scopes and SHALL never exceed their creator's rights. |
| REQ-CTL-012 | Modules outside Option 1 SHALL be unavailable unless switched on. |
| REQ-CTL-013 | The number of days before an overdue item is escalated SHALL be adjustable (default 1 day). |
| REQ-CTL-014 | The dashboard SHALL show expired, missing and expiring documents, and files waiting for review. |
| REQ-CTL-015 | In production, RDIP SHALL refuse sample or shared secrets and demo data. |
| REQ-CTL-016 | RDIP SHALL report whether its database and file storage can be reached. |
| REQ-CTL-017 | MFA secrets SHALL be stored encrypted. |

### 5.5 Reports, notifications and administration

| ID | Requirement |
|---|---|
| REQ-RPT-001 | Users SHALL generate the reports their role allows, including the audit pack for one institution and the network compliance report. |
| REQ-RPT-003 | Reports SHALL be available in PDF and Excel. |
| REQ-RPT-004 | Generated reports SHALL be listed with type, date, author and download link. |
| REQ-RPT-005 | Compliance SHALL schedule recurring reports. |
| REQ-NOTIF-001 | Users SHALL receive notifications inside RDIP. |
| REQ-NOTIF-003 | Technical users SHALL switch notification events on or off. |
| REQ-USR-001 | Technical users SHALL invite users. Invitations expire after 48 hours. |
| REQ-USR-003 | Accounts SHALL be deactivated, not deleted. |
| REQ-USR-006 | User management actions SHALL be recorded in the audit log. |
| REQ-SET-002 | Technical users SHALL create, list and revoke API keys. |
| REQ-SET-003 | MFA, session and password rules SHALL be adjustable. |
| REQ-SET-004 | Reminder lead times SHALL be adjustable (default 14, 7 and 1 days). |
| REQ-SET-005 | The audit log SHALL be exportable as CSV. |

## 6. Statuses

### 6.1 Compliance items

| Status | Meaning |
|---|---|
| Pending | Nothing received; the due date has not passed |
| Submitted | A valid file waits for review |
| Validation Failed | The file did not match the expected columns or rules |
| Under Review | A reviewer is working on it |
| Approved | Accepted; a recurring item opens its next cycle |
| Rejected | Refused by a reviewer, with a reason of at least 20 characters |
| Pending Correction | The institution was asked for a corrected file |
| Overdue | The due date passed without an acceptable file. Shown until a file is approved |

**Overdue rule.** A valid file received on time is never shown as Overdue because of RSwitch's own review time.

**Documents on file** are also shown as On File, Expiring Soon, Expired or Missing, calculated from the expiry date.

### 6.2 Incidents

Open (logged; the owner may still be unassigned) → Under Investigation (owner acknowledged) → Remediation In Progress → Resolved → Closed (read-only).

### 6.3 Integrations

Healthy, Warning, Failed, Running, Queued, Paused, Not Configured.

## 7. Main workflow

1. An institution sends a file to RSwitch by the agreed channel.
2. A staff member (the maker) uploads it. RDIP checks type, size and personal data. A refused file is not stored.
3. Another Compliance user (the checker) starts the review, then approves or rejects with a reason.
4. After a rejection, staff contact the institution and upload the corrected file, linked to the rejected one.
5. Approval closes the cycle and opens the next. Every step is in the audit log.

## 8. Quality requirements

| Area | Requirement |
|---|---|
| Performance | 95% of dashboard and report requests SHALL answer in under 2 seconds with 100 users |
| Security | TLS in transit; stored credentials encrypted with AES-256-GCM; no open Critical or High findings at go-live |
| Accessibility | WCAG 2.1 level AA |
| Tests | At least 85% backend coverage; the main workflow automated in a browser |
| Files | Documents: PDF, DOCX, XLSX, CSV. Returns: CSV, XLSX, XML. 50 MB maximum |
| Recovery | At most 1 hour of data lost; service restored within 4 hours; restore tested every quarter |
| Audit | Audit events are never edited or deleted by the application |

## 9. Contradictions settled in v1.2

The audit note asks for twelve corrections but does not list them. These are the twelve found by comparing the sections of v1.1. **RSwitch should confirm each decision.**

| # | Contradiction in v1.1 | Decision |
|---|---|---|
| 1 | §2.3 and §7 list institutions as users; the revision history and §8.1 say there is no participant portal | Institutions do not log in |
| 2 | §4.1 defines compliance, business and technical; §10.5 adds "participant" | Three roles: Compliance, Technical, Management (read-only, replaces Business and Board) |
| 3 | §4.2 and §12.1 let Compliance view Standards & Mapping; REQ-MAP-009 says Technical only | Technical only |
| 4 | §12.1 gives Technical only "View" on reports; §14.2 lets Technical generate Integration Health | Rights are set per report; Technical generates Integration Health |
| 5 | §4.2 and §12.1 let only Business manage AI alerts; REQ-AI-006 includes Compliance | Compliance manages; the module is deferred |
| 6 | REQ-COMP-003 has six statuses; §9.2 has eight | Eight statuses (section 6.1) |
| 7 | REQ-COMP-002 has three frequencies; §10.3 adds Ad hoc | Four frequencies |
| 8 | REQ-INTG-003, §9.1 and §10.2 give three different integration status lists | One list (section 6.3) |
| 9 | REQ-COMP-005 and §8.4 notify the institution; §6.4 and §13 say staff contact it offline | Reminders may be emailed, subject to the internal-only switch. Rejections are followed up by staff |
| 10 | §9.2 calls a rejected item Rejected or Pending Correction; §8.4 says it stays Overdue | The workflow stage and the deadline are kept separately (section 6.1) |
| 11 | §11.5 fixes the risk weights; REQ-P360-011 says none are mandated | The §11.5 values are defaults, adjustable in Settings |
| 12 | §9.4 says an Open incident is unassigned; §6.2 notifies its assigned owner. Two sections are numbered 9.4, and §10.4 points to the wrong one | An owner may be set at creation or later; sections renumbered |

## 10. Open points for RSwitch

1. Confirm section 9 and the legal articles in section 3.
2. Decide whether internal-only email is on at go-live.
3. Confirm the institution type and required documents of each of the 22 members.
4. Name at least two Compliance users, so that maker-checker can work.

## 11. Glossary

| Term | Meaning |
|---|---|
| BNR | National Bank of Rwanda |
| HMAC | A signature made with a shared secret |
| Maker-checker | One person submits, a different person approves |
| MFA | A second sign-in step, here a 6-digit code |
| n8n | The workflow tool that receives RDIP events |
| PAN | Payment card number |
| SACCO | Savings and credit cooperative |
