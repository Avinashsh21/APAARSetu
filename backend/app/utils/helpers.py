import re
from datetime import datetime, date
from flask import request
from ..extensions import db
from ..models import AuditLog, Notification

ACADEMIC_YEAR_RE = re.compile(r"^(20\d{2})-(\d{2})$")


def mask_apaar(apaar):
    if not apaar:
        return None
    return "X" * max(len(apaar) - 4, 0) + apaar[-4:]


def mask_name(name):
    return " ".join(p[0] + "*" * (len(p) - 1) for p in (name or "").split())


def norm_name(name):
    return re.sub(r"[^a-z ]", "", (name or "").lower()).strip()


def parse_date(value):
    """Accepts YYYY-MM-DD or DD-MM-YYYY / DD/MM/YYYY. Returns date or None (raises ValueError if bad)."""
    if value in (None, "", "nan", "NaT"):
        return None
    if isinstance(value, (datetime, date)):
        return value.date() if isinstance(value, datetime) else value
    s = str(value).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Invalid date '{value}' (use YYYY-MM-DD)")


def client_ip():
    return request.remote_addr if request else None


def audit(user, action, entity=None, entity_id=None, detail=None):
    """Adds an audit row to the current session (caller commits, so it is part of the same transaction)."""
    db.session.add(AuditLog(
        user_id=getattr(user, "id", None), user_role=getattr(getattr(user, "role", None), "name", None),
        action=action, entity=entity, entity_id=entity_id, detail=(detail or "")[:400], ip_address=client_ip()))


def notify(user_id, title, body=""):
    if user_id:
        db.session.add(Notification(user_id=user_id, title=title, body=body[:400]))


def year_start(label):
    m = ACADEMIC_YEAR_RE.match(label or "")
    return int(m.group(1)) if m else None


def valid_academic_year(label):
    m = ACADEMIC_YEAR_RE.match(label or "")
    return bool(m) and (int(m.group(1)) + 1) % 100 == int(m.group(2))


def paginate(query, default=50, maximum=200):
    limit = min(int(request.args.get("limit", default)), maximum)
    offset = max(int(request.args.get("offset", 0)), 0)
    return query.count(), query.limit(limit).offset(offset).all()
