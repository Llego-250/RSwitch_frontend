"""Builders of the Option 1 audit reports."""

from collections import Counter, defaultdict
from datetime import date, datetime

from sqlmodel import select

from app.models.admin import ParticipantNote
from app.models.enums import UNRESOLVED_INCIDENT_STATUSES, DocumentStatus, IssueSeverity
from app.models.issue import Issue, RemediationAction
from app.models.user import User
from app.services import audit, compliance
from app.services.reporting import Context, Result, Table, _cols, _window

EXPIRED, EXPIRING = DocumentStatus.expired.value, DocumentStatus.expiring_soon.value
MISSING = DocumentStatus.missing.value
UNRESOLVED = {s.value for s in UNRESOLVED_INCIDENT_STATUSES}


def _rate(part: int, whole: int) -> float | None:
    return round(part / whole * 100, 1) if whole else None


def _percent(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}%"


def _days_left(expiry: date | None, today: date) -> int | None:
    return (expiry - today).days if expiry else None


def _local(ctx: Context, at: datetime | date) -> datetime | date:
    return ctx.local(at) if isinstance(at, datetime) else at


def _awaiting_review(row: dict) -> bool:
    latest = row["latest_upload"]
    return bool(latest) and latest["review_status"] in compliance.IN_REVIEW


def incident_summary(rows: list[dict]) -> list[tuple[str, str]]:
    by_severity = Counter(r["severity"] for r in rows)
    unresolved = sum(1 for r in rows if r["status"] in UNRESOLVED)
    return [("Incidents", str(len(rows))), ("Unresolved", str(unresolved)),
            *((severity.value, str(by_severity[severity.value])) for severity in IssueSeverity)]


def remediation_table(ctx: Context, incidents: list[dict]) -> Table:
    refs = {r["incident_id"]: r for r in incidents}
    owners = {u.id: u.full_name or u.email for u in ctx.session.exec(select(User)).all()}
    actions = ctx.session.exec(
        select(RemediationAction).where(RemediationAction.incident_id.in_(list(refs)))
        .order_by(RemediationAction.due_date, RemediationAction.id)
    ).all() if refs else []
    return Table("Remediation actions", list(_cols(
        ("incident", "Incident", 0.6), ("participant", "Participant", 1.3), ("action", "Action", 2.6),
        ("owner", "Owner", 1.1), ("due", "Due date", 0.8, "date"), ("status", "Status", 0.7, "status"),
        ("completed", "Completed", 0.9, "datetime"))), [
        {"incident": refs[a.incident_id]["ref"], "participant": refs[a.incident_id]["participant_name"],
         "action": a.description, "owner": owners.get(a.owner_id, ""), "due": a.due_date,
         "status": "Overdue" if a.status != "Completed" and a.due_date < ctx.today else a.status,
         "completed": ctx.local(a.completed_at)}
        for a in actions])


def _profile_table(ctx: Context, participant) -> Table:
    facts = [
        ("Institution", f"{participant.name} ({participant.code})"), ("Type", participant.type),
        ("Region", participant.region), ("Status", participant.status),
        ("Allowed to trade", participant.is_active), ("Registered", participant.registration_date),
        ("Primary contact", participant.primary_contact_name), ("Contact email", participant.primary_contact_email),
        ("Risk level", ctx.band(participant.id)),
    ]
    return Table("Institution profile", list(_cols(("item", "Item", 1.0), ("detail", "Detail", 3.0))),
                 [{"item": item, "detail": detail} for item, detail in facts])


def _integrity_table(ctx: Context) -> Table:
    chain = audit.verify_chain(ctx.session)
    facts = [("Audit log chain", "Verified" if chain["valid"] else "Broken"),
             ("Events checked", str(chain["events_checked"])), ("Last event hash (SHA-256)", chain["head_hash"])]
    if not chain["valid"]:
        facts.append(("First problem", f"Event {chain['broken_event_id']}: {chain['reason']}"))
    return Table("Audit log integrity", list(_cols(("item", "Item", 1.0), ("detail", "Detail", 3.0, "status"))),
                 [{"item": item, "detail": detail} for item, detail in facts])


def participant_audit_pack(ctx: Context) -> Result:
    participant = ctx.participants[ctx.filters["participant_id"]]
    start, end = _window(ctx, default_months=12)
    status = compliance.participant_compliance(ctx.session, participant.id)
    documents = []
    for row in status["documents"]:
        current, latest = row["document"], row["latest_upload"] or row["document"]
        documents.append({
            "document": row["doc_type"], "status": row["expiry_status"], "expiry_date": row["expiry_date"],
            "days_left": _days_left(row["expiry_date"], ctx.today), "reference": current["ref"] if current else "",
            "filename": current["filename"] if current else "", "review": (latest or {}).get("review_status") or "",
        })
    incidents = [i for i in compliance.incident_rows(ctx.session, {"participant_id": participant.id})
                 if i["status"] in UNRESOLVED or start <= ctx.local(i["raised_at"]).date() <= end]
    history = [{**e, "at": _local(ctx, e["at"])} for e in compliance.history(ctx.session, participant.id)]
    history = [e for e in history if start.isoformat() <= e["at"].isoformat()[:10] <= end.isoformat()]
    notes = ctx.session.exec(select(ParticipantNote).where(ParticipantNote.participant_id == participant.id)
                             .order_by(ParticipantNote.created_at.desc())).all()
    counts = Counter(d["status"] for d in documents)
    valid = len(documents) - counts[EXPIRED] - counts[MISSING]
    return Result(
        documents, heading="Required documents",
        summary=[("Document compliance", _percent(_rate(valid, len(documents)))), ("Expiring soon", str(counts[EXPIRING])),
                 ("Expired", str(counts[EXPIRED])), ("Missing", str(counts[MISSING])),
                 ("Overdue obligations", str(status["summary"]["overdue"])),
                 ("Unresolved incidents", str(sum(1 for i in incidents if i["status"] in UNRESOLVED)))],
        extra=[
            _profile_table(ctx, participant),
            Table("Compliance obligations", list(_cols(
                ("requirement", "Requirement", 2.0), ("reference", "Regulatory reference", 1.4),
                ("frequency", "Frequency", 0.8), ("due", "Due date", 0.8, "date"), ("status", "Status", 0.9, "status"))), [
                {"requirement": r["requirement_name"], "reference": r["regulatory_reference"], "frequency": r["frequency"],
                 "due": r["due_date"], "status": r["submission_status"]} for r in status["requirements"]]),
            Table("Incidents", list(_cols(
                ("ref", "Incident", 0.6), ("severity", "Severity", 0.6, "status"), ("description", "Description", 2.4),
                ("raised", "Raised", 0.9, "datetime"), ("owner", "Owner", 1.0), ("status", "Status", 0.9, "status"),
                ("resolution", "Resolution", 2.0))), [
                {"ref": i["ref"], "severity": i["severity"], "description": i["description"],
                 "raised": ctx.local(i["raised_at"]), "owner": i["owner"], "status": i["status"],
                 "resolution": i["resolution_summary"]} for i in incidents]),
            remediation_table(ctx, incidents),
            Table("Compliance history", list(_cols(
                ("at", "Date", 0.8, "datetime"), ("title", "Event", 2.2), ("detail", "Detail", 2.4),
                ("status", "Status", 0.8, "status"))), [
                {"at": e["at"], "title": e["title"],
                 "detail": e["detail"], "status": e["status"]} for e in reversed(history)]),
            Table("Notes", list(_cols(("at", "Date", 0.8, "datetime"), ("author", "Author", 1.0), ("note", "Note", 4.0))), [
                {"at": ctx.local(n.created_at), "author": n.author, "note": n.note} for n in notes]),
            _integrity_table(ctx),
        ],
        notes=[f"Incidents and compliance history cover {start} to {end}, plus any incident still unresolved; all other sections are as of {ctx.today}."],
    )


def network_compliance(ctx: Context) -> Result:
    scope = ctx.scope()
    by_participant: dict[int, list[dict]] = defaultdict(list)
    for row in compliance.document_rows(ctx.session, ctx.filters.get("participant_id")):
        if scope is None or row["participant_id"] in scope:
            by_participant[row["participant_id"]].append(row)
    incidents = Counter(ctx.session.exec(
        select(Issue.participant_id).where(Issue.status.in_(UNRESOLVED_INCIDENT_STATUSES))).all())
    rows, attention = [], []
    for participant_id, documents in by_participant.items():
        counts = Counter(d["expiry_status"] for d in documents)
        valid = len(documents) - counts[EXPIRED] - counts[MISSING]
        rows.append({
            "participant": ctx.name(participant_id), "type": ctx.participants[participant_id].type,
            "required": len(documents), "valid": valid, "expiring": counts[EXPIRING], "expired": counts[EXPIRED],
            "missing": counts[MISSING], "in_review": sum(map(_awaiting_review, documents)),
            "rate": _rate(valid, len(documents)), "open_incidents": incidents[participant_id],
        })
        attention += [{
            "participant": ctx.name(participant_id), "document": d["doc_type"], "status": d["expiry_status"],
            "expiry_date": d["expiry_date"], "days_left": _days_left(d["expiry_date"], ctx.today),
        } for d in documents if d["expiry_status"] in (EXPIRED, EXPIRING, MISSING)]
    rows.sort(key=lambda r: (r["rate"] is None, r["rate"] or 0, r["participant"]))
    attention.sort(key=lambda a: (a["expiry_date"] is None, a["expiry_date"] or date.max, a["participant"], a["document"]))
    total = {key: sum(r[key] for r in rows) for key in ("required", "valid", "expiring", "expired", "missing")}
    return Result(
        rows, heading="Compliance by institution",
        summary=[("Institutions", str(len(rows))), ("Network compliance", _percent(_rate(total["valid"], total["required"]))),
                 (f"Expiring within {compliance.expiring_soon_days(ctx.session)} days", str(total["expiring"])), ("Expired", str(total["expired"])),
                 ("Missing", str(total["missing"]))],
        extra=[Table("Documents needing attention", list(_cols(
            ("participant", "Participant", 1.8), ("document", "Document", 1.8), ("status", "Status", 0.9, "status"),
            ("expiry_date", "Expiry date", 0.8, "date"), ("days_left", "Days left", 0.6, "int"))), attention)],
        notes=["Compliance rate = valid documents / required documents. A document expiring soon is still valid. "
               "Lowest rate first."],
    )
