"""Checks uploads before storage; findings are counts, never values."""

import hashlib
import io
import re
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Iterator

from fastapi import Request, UploadFile
from sqlmodel import Session

from app.core.errors import problem, validation_error
from app.models.user import User
from app.services import audit
from app.services.settings_store import get_setting

DOCUMENT_TYPES = ("pdf", "docx", "xlsx", "csv")
RETURN_TYPES = ("csv", "xlsx", "xml")
_ZIP_MARKERS = {"docx": "word/", "xlsx": "xl/"}
MAX_UNPACKED_BYTES = 300 * 1024 * 1024
MAX_PDF_PAGES = 300
_WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

NATIONAL_ID, PAYMENT_CARD, PHONE = "national_id", "payment_card", "phone"
LABELS = {NATIONAL_ID: "national ID number", PAYMENT_CARD: "payment card number", PHONE: "phone number"}
BLOCK, FLAG = "block", "flag"
CLEAN, FLAGGED, NOT_READABLE = "Clean", "Flagged", "Not readable"

# Holder type, birth year, sex, serial, issue, check digits.
_NATIONAL_ID = re.compile(r"(?<![\d.])[1-3][ -]?(?:19|20)\d{2}[ -]?[78][ -]?\d{7}[ -]?\d[ -]?\d{2}(?![\d.]*\d)")
_PHONE = re.compile(r"(?<![\d.])(?:(?:\+|00)?250[ -]?|0)7[2389]\d[ -]?\d{3}[ -]?\d{3}(?![\d.]*\d)")
# Lookahead also finds a card starting inside another match.
_CARD = re.compile(r"(?<![\d.])(?=(\d{13,19}|\d{4}([ -])\d{4}\2\d{4}\2\d{4}|3[47]\d{2}([ -])\d{6}\3\d{5})(?![\d.]*\d))")
_XML_COMMENT = re.compile(r"<!--(.*?)-->", re.S)
_CARD_ISSUER = re.compile(r"4\d{12}(?:\d{3}){0,2}|(?:5[1-5]\d{2}|222[1-9]|22[3-9]\d|2[3-6]\d{2}|27[01]\d|2720)\d{12}"
                          r"|3[47]\d{13}|6(?:011|5\d{2})\d{12}|62\d{14,17}")


class PersonalDataBlocked(Exception):
    """The message lists counts per kind, never values."""


@dataclass
class Inspection:
    checksum: str
    findings: dict[str, int] = field(default_factory=dict)
    readable: bool = True

    @property
    def scan(self) -> str:
        if self.findings:
            return FLAGGED
        return CLEAN if self.readable else NOT_READABLE


def safe_filename(name: str) -> str:
    """The base name only, without characters unsafe in paths or headers."""
    base = PurePosixPath((name or "").replace("\\", "/")).name
    return re.sub(r"[^\w.\- ()]", "_", base)[-150:].lstrip(".") or "file"


def _extension(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def _is_text(data: bytes) -> bool:
    return b"\x00" not in data and not data.startswith((b"%PDF-", b"PK\x03\x04", b"MZ", b"\x89PNG", b"\xff\xd8\xff"))


def _is_office(data: bytes, extension: str) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, ValueError):
        return False
    names = {e.filename for e in entries}
    return ("[Content_Types].xml" in names and any(n.startswith(_ZIP_MARKERS[extension]) for n in names)
            and sum(e.file_size for e in entries) <= MAX_UNPACKED_BYTES)


def matches_type(extension: str, data: bytes) -> bool:
    if extension == "pdf":
        return data.startswith(b"%PDF-")
    if extension in _ZIP_MARKERS:
        return _is_office(data, extension)
    return _is_text(data)


def _pdf_text(data: bytes) -> Iterator[str]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError("too many pages to scan")
    for page in reader.pages:
        yield page.extract_text() or ""


def _docx_text(data: bytes) -> Iterator[str]:
    from defusedxml import ElementTree

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.startswith("word/") and name.endswith(".xml"):
                for paragraph in ElementTree.fromstring(archive.read(name)).iter(f"{_WORD}p"):
                    yield "".join(t.text or "" for t in paragraph.iter(f"{_WORD}t"))


def _xlsx_text(data: bytes) -> Iterator[str]:
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        for sheet in book.worksheets:
            sheet.reset_dimensions()  # the stated size may hide cells
            for row in sheet.iter_rows(values_only=True):
                for value in row:
                    if value is not None:
                        yield str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)
    finally:
        book.close()


def _xml_text(data: bytes) -> Iterator[str]:
    from defusedxml import ElementTree

    try:
        root = ElementTree.fromstring(data)
    except Exception:  # malformed: search the raw text instead
        yield from _plain_text(data)
        raise
    for element in root.iter():
        yield "\n".join(filter(None, (element.text, element.tail, *element.attrib.values())))
    yield "\n".join(_XML_COMMENT.findall("".join(_plain_text(data))))


def _plain_text(data: bytes) -> Iterator[str]:
    yield data.decode("utf-8-sig", errors="replace")


_READERS = {"pdf": _pdf_text, "docx": _docx_text, "xlsx": _xlsx_text, "xml": _xml_text}


def _luhn(digits: str) -> bool:
    total = sum(int(d) for d in digits[-1::-2])
    total += sum(sum(divmod(int(d) * 2, 10)) for d in digits[-2::-2])
    return total % 10 == 0


def find_personal_data(text: str) -> Counter:
    found = Counter({NATIONAL_ID: len(_NATIONAL_ID.findall(text)), PHONE: len(_PHONE.findall(text))})
    for match in _CARD.finditer(_NATIONAL_ID.sub(" # ", text)):
        digits = re.sub(r"\D", "", match.group(1))
        if _CARD_ISSUER.fullmatch(digits) and _luhn(digits):
            found[PAYMENT_CARD] += 1
    return +found


def _scan(extension: str, data: bytes) -> tuple[Counter, bool]:
    """(findings, readable). A scanned image has no text to check."""
    found, has_text = Counter(), False
    try:
        for text in _READERS.get(extension, _plain_text)(data):
            has_text = has_text or bool(text.strip())
            found += find_personal_data(text)
    except Exception:  # damaged or encrypted: a reviewer must look
        return found, False
    return found, has_text


def inspect(session: Session, filename: str, data: bytes, allowed: tuple[str, ...]) -> Inspection:
    """Raises 422 for a wrong type, PersonalDataBlocked for blocked data."""
    extension = _extension(filename)
    if extension not in allowed:
        raise validation_error([problem("file", "type", f"File type must be {', '.join(a.upper() for a in allowed)}.")])
    if not matches_type(extension, data):
        raise validation_error([problem("file", "content", f"The content of this file is not {extension.upper()}.")])
    return scan(session, filename, data)


def scan(session: Session, filename: str, data: bytes) -> Inspection:
    """Raises PersonalDataBlocked when the policy refuses a finding."""
    found, readable = _scan(_extension(filename), data)
    found += find_personal_data(filename)
    policy = get_setting(session, "upload_guard")
    blocked = {kind: count for kind, count in found.items() if policy.get(kind, BLOCK) == BLOCK}
    if blocked:
        raise PersonalDataBlocked(describe(blocked))
    return Inspection(hashlib.sha256(data).hexdigest(), dict(found), readable)


def describe(findings: dict[str, int]) -> str:
    return ", ".join(f"{count} {LABELS[kind]}{'s' if count != 1 else ''}" for kind, count in sorted(findings.items()))


def check(session: Session, file: UploadFile, data: bytes, allowed: tuple[str, ...], user: User, request: Request) -> Inspection:
    """inspect() for an API upload; a blocked file is audited."""
    try:
        return inspect(session, file.filename or "", data, allowed)
    except PersonalDataBlocked as blocked:
        audit.record(session, "UPLOAD_BLOCKED", f"{request.url.path}: {blocked}", user, request, status="WARNING")
        raise validation_error([problem("file", "personal_data", f"Upload blocked: the file contains {blocked}. "
                                        "Ask the institution for a version without personal data (Law 058/2021).")])
