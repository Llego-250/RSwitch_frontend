# User Acceptance Test: Option 1

**Status: not yet carried out.** RSwitch users fill in the results and signatures. The development team leaves them empty.

## Before you start

- Use a test installation with demo data, never real institution files.
- Two Compliance users (A and B), one Technical user and one Management user are needed.
- Prepare one clean PDF, and one PDF containing a **made-up** 16-digit ID number such as `1 1990 8 0012345 0 12`.

| | |
|---|---|
| Date | |
| Version (Git commit) | |
| Test installation | |

## Steps

Write **Pass** or **Fail**, with a note for each failure.

| # | User | Action | Expected result | Requirement | Result | Note |
|---|---|---|---|---|---|---|
| 1 | A | Sign in with password and authenticator code | The dashboard opens | REQ-AUTH-001, 002 | | |
| 2 | Management | Sign in and look for upload, review and edit buttons | None are offered | REQ-AUTH-008 | | |
| 3 | A | Open Compliance, Documents and choose an institution | Its required documents are listed with a status | REQ-COMP-001, REQ-CTL-001 | | |
| 4 | A | Upload the PDF with the ID number | It is refused; the message names the kind of data, not the number | REQ-CTL-007 | | |
| 5 | A | Upload the clean PDF | It is accepted and waits for review | REQ-INTG-007 | | |
| 6 | A | Try to review that file | It is refused: another user must do it | REQ-CTL-003 | | |
| 7 | B | Reject it with a reason | It moves to follow-up with the reason | REQ-COMP-003 | | |
| 8 | A, then B | Upload a corrected file, then approve it | The document shows On File | REQ-COMP-003, 009 | | |
| 9 | A | Look for an overdue item in the register | It is shown in red | REQ-COMP-005 | | |
| 10 | A | Log an incident, set an owner and add a remediation action | The owner is notified | REQ-COMP-006, 010 | | |
| 11 | B | Generate the audit pack of the institution in PDF and Excel | Both open and match the screen | REQ-RPT-001, 003 | | |
| 12 | B | Open the audit log | It says Chain Verified and shows the steps above | REQ-CTL-010 | | |
| 13 | Technical | Turn on internal-only email, then create an incident | Only RDIP users receive email | REQ-CTL-004 | | |
| 14 | Technical | Change the expiry period in Settings | The Expiring Soon list changes | REQ-CTL-002 | | |
| 15 | Technical | Invite a user, then deactivate them | The person can no longer sign in | REQ-USR-001, 003 | | |

Steps 13 and 14 need the new switches on the Settings screen (task A5). Until then a Technical user can make the change through the API.

## Findings

| # | Step | Description | Severity | Owner | Resolved on |
|---|---|---|---|---|---|
| | | | | | |

Acceptance needs every step passed, or each failure accepted in writing by RSwitch, with no Critical or High finding open.

## Decision

- [ ] Accepted
- [ ] Accepted with the open findings above
- [ ] Not accepted

| Role | Name | Signature | Date |
|---|---|---|---|
| RSwitch Compliance | | | |
| RSwitch Technical | | | |
| RSwitch Management | | | |
| Project team | | | |
