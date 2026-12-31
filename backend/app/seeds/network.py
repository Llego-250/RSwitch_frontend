"""The 22 RSwitch members and 30 simulated district SACCOs."""

import hashlib
from datetime import datetime, timedelta

from fpdf import FPDF
from sqlmodel import Session, select

from app.config import settings
from app.models.document import ComplianceDocument, RequiredDocumentType
from app.models.enums import InstitutionType
from app.models.participant import Participant
from app.services.compliance import APPROVED, today_for
from app.services.upload_guard import CLEAN
from app.storage import put_file

BANK, EMI = InstitutionType.commercial_bank.value, InstitutionType.e_money_issuer.value
MFI, SACCO = InstitutionType.mfi.value, InstitutionType.sacco.value
KIGALI = "Kigali City"

# Member codes and names from the RSwitch data requirements document.
# Institution types are our reading; RSwitch should confirm them.
FSPS = [
    ("010", "BCR", BANK), ("011", "Ecobank", BANK), ("015", "Access Bank", BANK), ("020", "AB Bank", BANK),
    ("035", "CBA", BANK), ("040", "BK Bank", BANK), ("043", "ITC", EMI), ("044", "BPR", BANK), ("052", "MVEND", EMI),
    ("060", "Centrika", EMI), ("070", "GTBank", BANK), ("073", "Airtel", EMI), ("075", "Zigama", SACCO), ("076", "BOA", BANK),
    ("078", "MTN", EMI), ("079", "Chipper", EMI), ("080", "Unguka", MFI), ("085", "Equity Bank", BANK),
    ("090", "Umwalimu SACCO", SACCO), ("408", "Letshego", MFI), ("421", "JALI SC", MFI), ("602", "Copedu", MFI),
]
PREFIXES = {BANK: ("CB", "Commercial Bank"), EMI: ("EM", "E-money Issuer"), MFI: ("MF", "Microfinance Institution"),
            SACCO: ("SC", "National SACCO")}
DISTRICTS = {
    KIGALI: ("Gasabo", "Kicukiro", "Nyarugenge"),
    "Northern Province": ("Burera", "Gakenke", "Gicumbi", "Musanze", "Rulindo"),
    "Southern Province": ("Gisagara", "Huye", "Kamonyi", "Muhanga", "Nyamagabe", "Nyanza", "Nyaruguru", "Ruhango"),
    "Eastern Province": ("Bugesera", "Gatsibo", "Kayonza", "Kirehe", "Ngoma", "Nyagatare", "Rwamagana"),
    "Western Province": ("Karongi", "Ngororero", "Nyabihu", "Nyamasheke", "Rubavu", "Rusizi", "Rutsiro"),
}
# Days until each document expires; None means missing.
EXPIRY_PLANS = [(300, 210), (180, 240), (25, 190), (150, 48), (320, 280), (-12, 90), (240, None), (200, 330)]


def institutions(anonymize: bool) -> list[tuple[str, str, str, str]]:
    """(code, name, type, region) of the 22 members."""
    if not anonymize:
        return [(code, name, kind, KIGALI) for code, name, kind in FSPS]
    seen: dict[str, int] = {}
    out = []
    for _, _, kind in FSPS:
        seen[kind] = seen.get(kind, 0) + 1
        prefix, label = PREFIXES[kind]
        out.append((f"{prefix}{seen[kind]:02d}", f"{label} {seen[kind]:02d}", kind, KIGALI))
    return out


def district_saccos() -> list[tuple[str, str, str, str]]:
    names = [(district, region) for region, districts in DISTRICTS.items() for district in districts]
    return [(f"DS{n:02d}", f"{district} District SACCO (simulated)", SACCO, region) for n, (district, region) in enumerate(names, 1)]


def _simulated_pdf() -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    pdf.multi_cell(0, 10, "SIMULATED DOCUMENT\nDemo data generated for RDIP. Not issued by any institution.")
    return bytes(pdf.output())


def _add_participant(session: Session, code: str, name: str, kind: str, region: str) -> Participant:
    joined = datetime.utcnow() - timedelta(days=200)
    participant = Participant(
        name=name, short_name=code, code=code, type=kind, region=region, registration_date=joined.date(), created_at=joined,
        primary_contact_name="Compliance Desk", primary_contact_email=f"compliance.{code.lower()}@example.org",
        expected_frequency_days=30)
    session.add(participant)
    session.flush()
    return participant


def seed(session: Session) -> None:
    existing = set(session.exec(select(Participant.code)).all())
    members = institutions(settings.demo_anonymize)
    simulated = (members if settings.demo_anonymize else []) + district_saccos()
    if not settings.demo_anonymize:
        for row in members:
            if row[0] not in existing:
                _add_participant(session, *row)

    types = {t.name: t for t in session.exec(select(RequiredDocumentType)).all()}
    today, content, key = today_for(session), _simulated_pdf(), "documents/simulated/demo.pdf"
    put_file(key, content, "application/pdf")
    checksum = hashlib.sha256(content).hexdigest()
    for index, row in enumerate(simulated):
        if row[0] in existing:
            continue
        participant = _add_participant(session, *row)
        licence, infosec = EXPIRY_PLANS[index % len(EXPIRY_PLANS)]
        for name, days in (("Operating licence", licence), ("Infosec certification", infosec), ("UAT sign-off", 0)):
            if days is None:
                continue
            uploaded = datetime.utcnow() - timedelta(days=90)
            session.add(ComplianceDocument(
                participant_id=participant.id, doc_type_id=types[name].id, filename=f"{participant.code}_{name.replace(' ', '_')}.pdf",
                storage_key=key, uploaded_at=uploaded, expiry_date=today + timedelta(days=days) if days else None,
                uploaded_by="Compliance Officer", review_status=APPROVED, reviewed_by="Head of Compliance",
                reviewed_at=uploaded + timedelta(days=1), checksum_sha256=checksum, pii_scan=CLEAN))
    session.commit()
