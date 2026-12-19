"""APAAR verification adapter layer.

Four DISTINCT levels (never conflated):
  1. format validation          -> validate_apaar_format()
  2. internal record matching   -> check_demo_record()
  3. mock verification          -> MockApaarProvider  (this file; DEMO ONLY)
  4. authoritative verification -> a future OfficialApaarProvider that implements ApaarProvider.

DEMO NOTICE: "Demo Verification - Not Connected to the Official APAAR Database."
This module makes NO network calls and stores NO government credentials.
"""
import re
from abc import ABC, abstractmethod

DEMO_NOTICE = "Demo Verification — Not Connected to the Official APAAR Database."
APAAR_RE = re.compile(r"^\d{12}$")


def validate_apaar_format(apaar_id):
    """Returns (ok, message). Format only - says NOTHING about whether the ID is real."""
    if apaar_id is None or str(apaar_id).strip() == "":
        return False, "APAAR ID is required."
    s = str(apaar_id)
    if not s.isdigit() and re.search(r"[A-Za-z]", s):
        return False, "APAAR ID must contain digits only (no letters)."
    if re.search(r"\s", s):
        return False, "APAAR ID must not contain spaces."
    if not APAAR_RE.match(s):
        return False, f"APAAR ID must be exactly 12 digits (you entered {len(s)} characters)."
    return True, "Format is valid (this is not an identity verification)."


def check_demo_record(apaar_id):
    """Internal matching against the demonstration database only."""
    from ..models import Student
    return Student.query.filter_by(apaar_id=apaar_id).first()


class ApaarProvider(ABC):
    name = "abstract"
    authoritative = False

    @abstractmethod
    def verify_authorized_identity(self, apaar_id, claimed_name=None) -> dict: ...


class MockApaarProvider(ApaarProvider):
    name = "mock-demo"
    authoritative = False

    def verify_authorized_identity(self, apaar_id, claimed_name=None):
        ok, msg = validate_apaar_format(apaar_id)
        if not ok:
            return {"status": "failed", "reason": msg}
        student = check_demo_record(apaar_id)
        if not student:
            return {"status": "failed", "reason": "No matching record found in the demonstration database."}
        if claimed_name:
            a = {w for w in re.sub(r"[^a-z ]", "", claimed_name.lower()).split() if w}
            b = {w for w in re.sub(r"[^a-z ]", "", student.full_name.lower()).split() if w}
            if not (a & b):
                return {"status": "manual_review", "reason": "Name on your account does not match the record; manual review required."}
        return {"status": "verified_demo", "reason": "Matched a demonstration record."}


_provider = MockApaarProvider()   # swap for an authorised official provider in future


def get_provider():
    return _provider


def verify_authorized_identity(apaar_id, claimed_name=None):
    res = get_provider().verify_authorized_identity(apaar_id, claimed_name)
    res.update(provider=get_provider().name, authoritative=get_provider().authoritative, notice=DEMO_NOTICE)
    return res


STATUS_LABELS = {
    "pending": "Pending Verification", "format_valid": "Format Valid",
    "verified_demo": "Verified in Demo Environment", "failed": "Verification Failed",
    "manual_review": "Manual Review Required", "rejected": "Rejected",
    "needs_correction": "Needs Correction", "duplicate_suspected": "Duplicate Suspected",
}


def get_verification_status(status):
    """Human label. 'Officially verified' is intentionally unreachable while the provider is a mock."""
    return STATUS_LABELS.get(status, status)
