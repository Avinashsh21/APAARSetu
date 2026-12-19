from datetime import date
from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from ..extensions import db, limiter
from ..models import CertificateRecord, ExternalVerificationLog, User, Student
from ..middleware.auth import role_required, institution_of
from ..services.apaar_verification_service import get_verification_status, DEMO_NOTICE
from ..utils.helpers import audit, mask_apaar, mask_name, client_ip
from .student import has_consent

bp = Blueprint("verification", __name__, url_prefix="/api/verification")


def _log(ref, outcome, user=None):
    db.session.add(ExternalVerificationLog(requester_id=getattr(user, "id", None), requester_role=getattr(getattr(user, "role", None), "name", "public"),
                                           reference=ref[:30], outcome=outcome, ip_address=client_ip()))


def _minimal(c):
    r = c.record
    return dict(valid=True, reference=c.reference, institution=r.institution.name, issue_date=c.created_at.date().isoformat(),
                status=get_verification_status(r.verification_status), notice=DEMO_NOTICE + " Demo records only.")


@bp.get("/<reference>")
@limiter.limit("30 per minute")
def public_lookup(reference):
    """Public QR target. Returns ONLY: is this reference valid, which institution, when issued. No personal data."""
    c = CertificateRecord.query.filter_by(reference=reference.strip().upper()).first()
    if not c:
        _log(reference, "not_found"); db.session.commit(); return jsonify(valid=False, message="Reference not found"), 404
    _log(reference, "public_minimal"); db.session.commit()
    return jsonify(_minimal(c))


@bp.post("/request")
@role_required("institution", "aicte", "employer")
@limiter.limit("30 per minute")
def request_verification():
    ref = ((request.get_json(silent=True) or {}).get("reference") or "").strip().upper()
    c = CertificateRecord.query.filter_by(reference=ref).first()
    if not c:
        _log(ref, "not_found", g.user); db.session.commit(); return jsonify(valid=False, message="Reference not found"), 404
    r, role = c.record, g.user.role.name
    if role == "institution":
        inst = institution_of(g.user)
        if not inst or inst.id != r.institution_id:
            _log(ref, "denied_not_owner", g.user); db.session.commit(); return jsonify(valid=False, message="Reference not found"), 404
    if role == "employer":   # external stakeholders need active student consent
        s = r.student
        if not s.user_id or not has_consent(s.user_id):
            _log(ref, "denied_no_consent", g.user); db.session.commit()
            return jsonify(valid=False, code="consent_required", message="The student has not authorised verification by external parties."), 403
    out = _minimal(c)   # data minimisation: only what is needed
    if role in ("aicte", "institution"):
        out.update(student_name=r.student.full_name, apaar_masked=mask_apaar(r.student.apaar_id), student_id=r.student_code,
                   course=f"{r.course} — {r.branch}", academic_year=r.academic_year.label)
    else:
        out.update(student_name=mask_name(r.student.full_name), apaar_masked=mask_apaar(r.student.apaar_id), course=r.course, academic_year=r.academic_year.label)
    _log(ref, "verified", g.user)
    audit(g.user, "VERIFICATION_REQUEST", "record", r.id, ref); db.session.commit()
    return jsonify(out)


@bp.get("/history")
@role_required("institution", "aicte", "employer")
def history():
    rows = ExternalVerificationLog.query.filter_by(requester_id=g.user.id).order_by(ExternalVerificationLog.id.desc()).limit(50).all()
    return jsonify(history=[dict(reference=x.reference, outcome=x.outcome, timestamp=x.created_at.isoformat()) for x in rows])
