import io
from flask import Blueprint, request, jsonify, g, send_file, current_app
from ..extensions import db
from ..models import (Student, StudentAcademicRecord as Rec, StudentConsent, VerificationRequest, CorrectionRequest,
                      AuditLog, Notification, Institution, InstitutionAdmin)
from ..middleware.auth import role_required
from ..services import apaar_verification_service as apaar
from ..services.certificate_service import get_or_create_reference, build_pdf
from ..utils.helpers import audit, notify, mask_apaar, client_ip

bp = Blueprint("student", __name__, url_prefix="/api/student")
EDITABLE_FIELDS = ["full_name", "date_of_birth", "course", "branch", "academic_year", "admission_category", "semester", "other"]


def latest_consent(uid):
    return StudentConsent.query.filter_by(user_id=uid).order_by(StudentConsent.id.desc()).first()


def has_consent(uid):
    c = latest_consent(uid)
    return bool(c and c.status == "granted")


def linked_student(user): return Student.query.filter_by(user_id=user.id).first()


def rec_view(r):
    return dict(id=r.id, student_id=r.student_code, institution=r.institution.name, institution_id=r.institution.aicte_id,
                course=r.course, branch=r.branch, academic_year=r.academic_year.label, admission_year=r.admission_year,
                semester=r.semester, enrollment_status=r.enrollment_status, admission_category=r.admission_category,
                verification_status=r.verification_status, verification_label=apaar.get_verification_status(r.verification_status))


@bp.get("/profile")
@role_required("student")
def profile():
    u, s = g.user, linked_student(g.user)
    c = latest_consent(u.id)
    out = dict(name=u.full_name, email=u.email, mobile=u.mobile, onboarded=bool(s), consent_status=c.status if c else "none",
               consent_version=c.version if c else None, demo_notice=apaar.DEMO_NOTICE, record=None, records=[])
    if s:
        recs = Rec.query.filter_by(student_id=s.id).all()
        out.update(apaar_masked=mask_apaar(s.apaar_id), apaar_status=s.apaar_status,
                   apaar_status_label=apaar.get_verification_status(s.apaar_status), dob=s.dob.isoformat() if s.dob else None,
                   records=[rec_view(r) for r in recs], record=rec_view(recs[0]) if recs else None)
    checks = [u.full_name, u.email, u.mobile, bool(s), bool(s and s.apaar_status == "verified_demo"), bool(c and c.status == "granted")]
    out["profile_completion"] = int(100 * sum(bool(x) for x in checks) / len(checks))
    return jsonify(out)


@bp.get("/apaar")
@role_required("student")
def reveal_apaar():
    """Full APAAR ID only on explicit request by the owner, and only while consent is active. Audited."""
    s = linked_student(g.user)
    if not s or not has_consent(g.user.id): return jsonify(error="Not available"), 403
    audit(g.user, "APAAR_REVEALED", "student", s.id); db.session.commit()
    return jsonify(apaar_id=s.apaar_id)


@bp.get("/consent")
@role_required("student")
def consent_history():
    rows = StudentConsent.query.filter_by(user_id=g.user.id).order_by(StudentConsent.id.desc()).all()
    return jsonify(history=[dict(id=c.id, status=c.status, version=c.version, purpose=c.purpose, timestamp=c.created_at.isoformat()) for c in rows],
                   current_version=current_app.config["CONSENT_VERSION"], purpose=current_app.config["CONSENT_PURPOSE"])


@bp.post("/consent")
@role_required("student")
def set_consent():
    action = (request.get_json(silent=True) or {}).get("action")
    status = {"grant": "granted", "decline": "declined", "withdraw": "withdrawn"}.get(action)
    if not status: return jsonify(error="action must be grant, decline or withdraw"), 422
    db.session.add(StudentConsent(user_id=g.user.id, version=current_app.config["CONSENT_VERSION"],
                                  purpose=current_app.config["CONSENT_PURPOSE"], status=status, ip_address=client_ip()))
    audit(g.user, f"CONSENT_{status.upper()}", "user", g.user.id)
    notify(g.user.id, f"Consent {status}", "Your consent choice was recorded." + (" Records already submitted may be retained as required by law/regulation." if status == "withdrawn" else ""))
    db.session.commit()
    return jsonify(status=status)


@bp.post("/apaar/onboard")
@role_required("student")
def onboard():
    apaar_id = str((request.get_json(silent=True) or {}).get("apaar_id", "")).strip()
    ok, msg = apaar.validate_apaar_format(apaar_id)
    if not ok: return jsonify(status="failed", status_label="Verification Failed", error=msg, notice=apaar.DEMO_NOTICE), 422
    if not has_consent(g.user.id):  # no APAAR-linked processing without consent
        return jsonify(error="Consent is required before your APAAR ID can be processed", code="consent_required"), 403
    if linked_student(g.user): return jsonify(error="Your account is already linked"), 409
    s = apaar.check_demo_record(apaar_id)
    if s and s.user_id and s.user_id != g.user.id:
        db.session.add(VerificationRequest(requester_id=g.user.id, requester_role="student", kind="onboarding", status="failed", reason="APAAR already linked to another account"))
        audit(g.user, "APAAR_LINK_REFUSED", "user", g.user.id, "already linked"); db.session.commit()
        return jsonify(status="failed", status_label="Verification Failed", error="This APAAR ID is already linked to another account. Contact your institution.", notice=apaar.DEMO_NOTICE), 409
    res = apaar.verify_authorized_identity(apaar_id, g.user.full_name)
    if res["status"] == "failed":
        db.session.add(VerificationRequest(requester_id=g.user.id, requester_role="student", kind="onboarding", status="failed", reason=res["reason"]))
        audit(g.user, "APAAR_VERIFY_FAILED", "user", g.user.id); db.session.commit()
        return jsonify(status="failed", status_label="Verification Failed", error=res["reason"], notice=apaar.DEMO_NOTICE), 404
    s.user_id, s.apaar_status = g.user.id, res["status"]
    recs = Rec.query.filter_by(student_id=s.id).all()
    for r in recs:
        if res["status"] == "verified_demo" and r.verification_status == "pending":
            r.verification_status = "verified_demo"
        db.session.add(VerificationRequest(requester_id=g.user.id, requester_role="student", student_id=s.id, record_id=r.id,
                                           kind="onboarding", status=res["status"], reason=res["reason"]))
    audit(g.user, "APAAR_LINKED", "student", s.id, f"status={res['status']}")
    notify(g.user.id, "APAAR linked (demo)", res["reason"])
    db.session.commit()
    return jsonify(status=res["status"], status_label=apaar.get_verification_status(res["status"]), reason=res["reason"], notice=apaar.DEMO_NOTICE)


@bp.get("/academic-records")
@role_required("student")
def academic_records():
    s = linked_student(g.user)
    if not s: return jsonify(records=[])
    audit(g.user, "VIEW_OWN_RECORDS", "student", s.id); db.session.commit()
    return jsonify(records=[rec_view(r) for r in Rec.query.filter_by(student_id=s.id).all()])


@bp.get("/verification-history")
@role_required("student")
def verification_history():
    s = linked_student(g.user)
    rows = VerificationRequest.query.filter((VerificationRequest.requester_id == g.user.id) | (VerificationRequest.student_id == (s.id if s else -1))) \
        .order_by(VerificationRequest.id.desc()).limit(50).all()
    return jsonify(history=[dict(id=v.id, kind=v.kind, status=v.status, label=apaar.get_verification_status(v.status), reason=v.reason,
                                 by_role=v.requester_role, timestamp=v.created_at.isoformat()) for v in rows])


@bp.get("/access-history")
@role_required("student")
def access_history():
    s = linked_student(g.user)
    if not s: return jsonify(history=[])
    recs = [r.id for r in Rec.query.filter_by(student_id=s.id).all()]
    rows = AuditLog.query.filter(AuditLog.user_id != g.user.id, ((AuditLog.entity == "student") & (AuditLog.entity_id == s.id)) |
                                 ((AuditLog.entity == "record") & (AuditLog.entity_id.in_(recs)))).order_by(AuditLog.id.desc()).limit(50).all()
    return jsonify(history=[dict(action=a.action, by_role=a.user_role, timestamp=a.created_at.isoformat()) for a in rows])


@bp.get("/notifications")
@role_required("student")
def notifications():
    rows = Notification.query.filter_by(user_id=g.user.id).order_by(Notification.id.desc()).limit(30).all()
    return jsonify(notifications=[dict(id=n.id, title=n.title, body=n.body, is_read=n.is_read, timestamp=n.created_at.isoformat()) for n in rows])


@bp.post("/correction-request")
@role_required("student")
def correction_request():
    d = request.get_json(silent=True) or {}
    s = linked_student(g.user)
    if not s: return jsonify(error="Link your APAAR ID first"), 400
    r = Rec.query.filter_by(id=d.get("record_id"), student_id=s.id).first()   # ownership check
    if not r: return jsonify(error="Record not found"), 404
    if d.get("field_name") not in EDITABLE_FIELDS or not (d.get("requested_value") or "").strip():
        return jsonify(error="Choose a field and enter the corrected value"), 422
    cr = CorrectionRequest(student_id=s.id, record_id=r.id, institution_id=r.institution_id, field_name=d["field_name"],
                           requested_value=d["requested_value"].strip()[:200], reason=(d.get("reason") or "")[:400])
    db.session.add(cr)
    for a in InstitutionAdmin.query.filter_by(institution_id=r.institution_id).all():
        notify(a.user_id, "New correction request", f"A student requested a change to '{cr.field_name}'.")
    audit(g.user, "CORRECTION_REQUESTED", "record", r.id, cr.field_name); db.session.commit()
    return jsonify(id=cr.id, status="open"), 201


@bp.get("/correction-requests")
@role_required("student")
def my_corrections():
    s = linked_student(g.user)
    rows = CorrectionRequest.query.filter_by(student_id=s.id).order_by(CorrectionRequest.id.desc()).all() if s else []
    return jsonify(requests=[dict(id=c.id, field_name=c.field_name, requested_value=c.requested_value, status=c.status,
                                  resolution_note=c.resolution_note, timestamp=c.created_at.isoformat()) for c in rows])


@bp.get("/summary.pdf")
@role_required("student")
def summary_pdf():
    s = linked_student(g.user)
    if not s or not has_consent(g.user.id): return jsonify(error="Consent and a linked record are required"), 403
    r = Rec.query.filter_by(student_id=s.id).first()
    cert = get_or_create_reference(r, g.user.id, "summary")
    audit(g.user, "SUMMARY_DOWNLOADED", "record", r.id); db.session.commit()
    return send_file(io.BytesIO(build_pdf(r, cert)), mimetype="application/pdf", as_attachment=True, download_name="student-record-summary-DEMO.pdf")
