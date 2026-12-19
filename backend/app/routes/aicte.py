from collections import Counter
from flask import Blueprint, request, jsonify, g
from ..extensions import db
from ..models import (Institution, InstitutionIntake, StudentAcademicRecord as Rec, Student, AcademicYear, ValidationResult,
                      DuplicateMatch, AnomalyAlert, InstitutionSubmission, AuditLog, VerificationRequest, InstitutionAdmin)
from ..middleware.auth import role_required
from ..services import record_service as rs
from ..services.anomaly_service import run_anomaly_detection
from ..services.validation_engine import run_validation
from ..services.report_service import build, as_response, REPORT_TYPES
from ..services.apaar_verification_service import get_verification_status
from ..utils.helpers import audit, notify, paginate, mask_apaar

bp = Blueprint("aicte", __name__, url_prefix="/api/aicte")
VSTATUS = ["pending", "verified_demo", "rejected", "needs_correction", "manual_review", "duplicate_suspected"]


def filtered_records():
    a = request.args
    q = Rec.query.join(Institution, Rec.institution_id == Institution.id).join(AcademicYear, Rec.academic_year_id == AcademicYear.id)
    for p, col in (("state", Institution.state), ("district", Institution.district), ("inst_type", Institution.inst_type),
                   ("institution_id", Institution.id), ("academic_year", AcademicYear.label), ("course", Rec.course),
                   ("verification_status", Rec.verification_status)):
        if a.get(p): q = q.filter(col == a[p])
    return q


@bp.get("/filters")
@role_required("aicte")
def filters():
    return jsonify(states=sorted({i.state for i in Institution.query}), districts=sorted({i.district for i in Institution.query}),
                   inst_types=sorted({i.inst_type for i in Institution.query}), institutions=[dict(id=i.id, name=i.name) for i in Institution.query.filter_by(approval_status="approved")],
                   academic_years=[y.label for y in AcademicYear.query.order_by(AcademicYear.label)], courses=sorted({r[0] for r in db.session.query(Rec.course)}),
                   verification_statuses=VSTATUS)


@bp.get("/dashboard")
@role_required("aicte")
def dashboard():
    recs = filtered_records().all()
    insts = Institution.query.all()
    cfg = __import__("flask").current_app.config
    by = lambda f: dict(Counter(f(r) for r in recs))
    state = by(lambda r: r.institution.state)
    inst_stats = Counter(r.institution.name for r in recs)
    # approved intake vs actual (counted categories) per institution
    ivs = []
    for i in Institution.query.filter_by(approval_status="approved"):
        rows = InstitutionIntake.query.filter_by(institution_id=i.id)
        if request.args.get("academic_year"):
            rows = rows.join(AcademicYear).filter(AcademicYear.label == request.args["academic_year"])
        approved = sum(x.approved_intake for x in rows)
        enrolled = sum(1 for r in recs if r.institution_id == i.id and r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"])
        ivs.append(dict(institution=i.name, approved=approved, enrolled=enrolled))
    months = Counter(r.admission_date.strftime("%Y-%m") for r in recs if r.admission_date)
    issues = Counter(v.category for v in ValidationResult.query.all())
    discrepancy = {v.institution_id for v in ValidationResult.query.filter_by(rule="INTAKE_EXCEEDED")}
    pending_sub = {r.institution_id for r in Rec.query.filter_by(submission_status="draft")}
    return jsonify(cards=dict(
        registered_institutions=len(insts), approved_institutions=sum(i.approval_status == "approved" for i in insts),
        total_students=len(recs), apaar_linked=sum(1 for r in recs if r.student.apaar_id and len(r.student.apaar_id) == 12 and r.student.apaar_id.isdigit()),
        pending_verification=sum(r.verification_status == "pending" for r in recs), verified_demo=sum(r.verification_status == "verified_demo" for r in recs),
        duplicates_flagged=DuplicateMatch.query.filter_by(status="open").count(), intake_discrepancies=len(discrepancy),
        pending_submissions=len(pending_sub), open_anomalies=AnomalyAlert.query.filter_by(review_status="open").count()),
        charts=dict(state_enrolment=[dict(name=k, value=v) for k, v in state.items()],
                    institution_admissions=[dict(name=k, value=v) for k, v in inst_stats.items()], intake_vs_enrolment=ivs,
                    verification=[dict(name=get_verification_status(k), value=v) for k, v in by(lambda r: r.verification_status).items()],
                    categories=[dict(name=k, value=v) for k, v in by(lambda r: r.admission_category).items()],
                    monthly=[dict(name=k, value=v) for k, v in sorted(months.items())],
                    issues=[dict(name=k, value=v) for k, v in issues.items()]))


@bp.get("/institutions")
@role_required("aicte")
def institutions():
    out = []
    for i in Institution.query.order_by(Institution.id):
        recs = Rec.query.filter_by(institution_id=i.id).count()
        approved = db.session.query(db.func.coalesce(db.func.sum(InstitutionIntake.approved_intake), 0)).filter_by(institution_id=i.id).scalar()
        out.append(dict(id=i.id, aicte_id=i.aicte_id, name=i.name, state=i.state, district=i.district, inst_type=i.inst_type,
                        approval_status=i.approval_status, is_active=i.is_active, flagged=i.flagged, flag_reason=i.flag_reason,
                        students=recs, approved_intake=int(approved), admin_name=i.admin_name, contact_email=i.contact_email, address=i.address,
                        pending_submission=Rec.query.filter_by(institution_id=i.id, submission_status="draft").count()))
    return jsonify(institutions=out)


ACTIONS = {"approve", "reject", "suspend", "reactivate", "flag", "unflag"}


def _inst_action(iid, action):
    i = db.session.get(Institution, iid)
    if not i: return jsonify(error="Not found"), 404
    reason = ((request.get_json(silent=True) or {}).get("reason") or "").strip()
    if action in ("reject", "suspend", "flag") and not reason: return jsonify(error="A reason is required"), 422
    if action == "approve": i.approval_status, i.is_active = "approved", True
    elif action == "reject": i.approval_status = "rejected"
    elif action == "suspend": i.is_active = False
    elif action == "reactivate": i.is_active = True
    elif action == "flag": i.flagged, i.flag_reason = True, reason[:300]
    elif action == "unflag": i.flagged, i.flag_reason = False, None
    audit(g.user, f"INSTITUTION_{action.upper()}", "institution", i.id, reason)
    for a in InstitutionAdmin.query.filter_by(institution_id=i.id).all():
        notify(a.user_id, f"Institution {action}", reason or f"Your institution was {action}d by AICTE.")
    db.session.commit()
    return jsonify(id=i.id, approval_status=i.approval_status, is_active=i.is_active, flagged=i.flagged)


@bp.post("/institutions/<int:iid>/approve")
@role_required("aicte")
def approve(iid): return _inst_action(iid, "approve")


@bp.post("/institutions/<int:iid>/<action>")
@role_required("aicte")
def inst_action(iid, action):
    if action not in ACTIONS: return jsonify(error="Unknown action"), 400
    return _inst_action(iid, action)


@bp.get("/students")
@role_required("aicte")
def students():
    q = filtered_records().join(Student, Rec.student_id == Student.id)
    s = request.args.get("q")
    if s: q = q.filter((Student.full_name.like(f"%{s}%")) | (Rec.student_code.like(f"%{s}%")) | (Student.apaar_id.like(f"%{s}%")))
    total, rows = paginate(q.order_by(Rec.id.desc()))
    return jsonify(total=total, students=[rs.serialize(r) for r in rows])   # masked APAAR only


@bp.get("/students/<int:rid>")
@role_required("aicte")
def student_detail(rid):
    r = db.session.get(Rec, rid)
    if not r: return jsonify(error="Not found"), 404
    audit(g.user, "VIEW_RECORD", "record", r.id); db.session.commit()
    d = rs.serialize(r)
    d["issues"] = [dict(rule=v.rule, category=v.category, severity=v.severity, reason=v.reason, recommended_action=v.recommended_action) for v in ValidationResult.query.filter_by(record_id=r.id)]
    d["audit"] = [dict(action=a.action, role=a.user_role, detail=a.detail, timestamp=a.created_at.isoformat())
                  for a in AuditLog.query.filter_by(entity="record", entity_id=r.id).order_by(AuditLog.id.desc()).limit(30)]
    d["reviews"] = [dict(status=v.status, reason=v.reason, role=v.requester_role, timestamp=v.created_at.isoformat())
                    for v in VerificationRequest.query.filter_by(record_id=r.id).order_by(VerificationRequest.id.desc()).limit(20)]
    return jsonify(d)


@bp.get("/validation-issues")
@role_required("aicte")
def validation_issues():
    q = ValidationResult.query
    for p in ("severity", "category", "institution_id"):
        if request.args.get(p): q = q.filter(getattr(ValidationResult, p) == request.args[p])
    total, rows = paginate(q.order_by(ValidationResult.id.desc()), default=200)
    return jsonify(total=total, issues=[dict(id=v.id, institution=Institution.query.get(v.institution_id).name, rule=v.rule, category=v.category,
                   severity=v.severity, reason=v.reason, recommended_action=v.recommended_action, student_id=v.record.student_code if v.record else None,
                   detected_at=v.created_at.isoformat()) for v in rows])


@bp.post("/validation/run")
@role_required("aicte")
def revalidate_all():
    run_validation(); run_anomaly_detection(); audit(g.user, "VALIDATION_RUN_ALL"); db.session.commit()
    return jsonify(message="Validation and anomaly detection complete")


@bp.get("/duplicate-records")
@role_required("aicte")
def duplicates():
    out = []
    for m in DuplicateMatch.query.order_by(DuplicateMatch.id.desc()).all():
        a, b = m.record_a, m.record_b
        side = lambda r: dict(record_id=r.id, institution=r.institution.name, student_id=r.student_code, name=r.student.full_name, apaar=mask_apaar(r.student.apaar_id), dob=r.student.dob.isoformat() if r.student.dob else None)
        out.append(dict(id=m.id, match_type=m.match_type, confidence=m.confidence, status=m.status, review_note=m.review_note, a=side(a), b=side(b)))
    return jsonify(duplicates=out)


@bp.post("/duplicate-records/<int:mid>/review")
@role_required("aicte")
def review_duplicate(mid):
    m, d = db.session.get(DuplicateMatch, mid), request.get_json(silent=True) or {}
    if not m: return jsonify(error="Not found"), 404
    if d.get("status") not in ("confirmed", "dismissed") or not (d.get("reason") or "").strip(): return jsonify(error="status (confirmed/dismissed) and reason required"), 422
    m.status, m.review_note, m.reviewed_by = d["status"], d["reason"][:300], g.user.id   # never auto-merged
    audit(g.user, f"DUPLICATE_{m.status.upper()}", "duplicate_match", m.id, d["reason"]); db.session.commit()
    return jsonify(status=m.status)


@bp.get("/anomalies")
@role_required("aicte")
def anomalies():
    rows = AnomalyAlert.query.order_by(AnomalyAlert.id.desc()).all()
    return jsonify(anomalies=[dict(id=a.id, anomaly_type=a.anomaly_type, institution=a.institution.name, academic_year=a.academic_year.label,
                                   severity=a.severity, explanation=a.explanation, review_status=a.review_status, review_note=a.review_note) for a in rows])


@bp.post("/anomalies/run")
@role_required("aicte")
def anomalies_run():
    n = run_anomaly_detection(); audit(g.user, "ANOMALY_RUN"); db.session.commit(); return jsonify(total=n)


@bp.post("/anomalies/<int:aid>/review")
@role_required("aicte")
def anomaly_review(aid):
    a, d = db.session.get(AnomalyAlert, aid), request.get_json(silent=True) or {}
    if not a: return jsonify(error="Not found"), 404
    if d.get("review_status") not in ("under_review", "explained", "escalated", "dismissed") or not (d.get("note") or "").strip():
        return jsonify(error="review_status and a note are required"), 422
    a.review_status, a.review_note, a.reviewed_by = d["review_status"], d["note"][:300], g.user.id
    audit(g.user, "ANOMALY_REVIEWED", "anomaly", a.id, f"{a.review_status}: {d['note']}"); db.session.commit()
    return jsonify(review_status=a.review_status)


@bp.get("/verification/queue")
@role_required("aicte")
def queue():
    q = filtered_records()
    status = request.args.get("status") or None
    if status: q = q.filter(Rec.verification_status == status)
    else: q = q.filter(Rec.verification_status != "verified_demo")
    total, rows = paginate(q.order_by(Rec.id.desc()))
    return jsonify(total=total, queue=[rs.serialize(r) for r in rows], statuses=VSTATUS)


@bp.post("/verification/review")
@role_required("aicte")
def review():
    d = request.get_json(silent=True) or {}
    r = db.session.get(Rec, d.get("record_id") or 0)
    if not r: return jsonify(error="Record not found"), 404
    if d.get("status") not in VSTATUS or not (d.get("reason") or "").strip(): return jsonify(error="Valid status and a reason are required"), 422
    old, r.verification_status = r.verification_status, d["status"]
    db.session.add(VerificationRequest(requester_id=g.user.id, requester_role="aicte", student_id=r.student_id, record_id=r.id, kind="review",
                                       status=d["status"], reason=d["reason"][:300]))
    audit(g.user, "VERIFICATION_STATUS_CHANGED", "record", r.id, f"{old} -> {d['status']}: {d['reason']}")
    if r.student.user_id: notify(r.student.user_id, "Verification status updated", get_verification_status(d["status"]))
    db.session.commit()
    return jsonify(id=r.id, verification_status=r.verification_status)


@bp.get("/submissions")
@role_required("aicte")
def submissions():
    rows = InstitutionSubmission.query.order_by(InstitutionSubmission.id.desc()).all()
    return jsonify(submissions=[dict(id=s.id, institution=s.institution.name, total=s.total_records, submitted=s.submitted_records,
                                     held_back=s.held_back_records, status=s.status, timestamp=s.created_at.isoformat()) for s in rows])


@bp.get("/reports")
@role_required("aicte")
def reports():
    t = request.args.get("type")
    if t not in REPORT_TYPES: return jsonify(error="Unknown report", available=REPORT_TYPES), 400
    inst = request.args.get("institution_id", type=int)
    audit(g.user, "REPORT_DOWNLOAD", "report", None, t); db.session.commit()
    return as_response(build(t, inst), t, request.args.get("format", "csv"))


@bp.get("/audit-logs")
@role_required("aicte")
def audit_logs():
    q = AuditLog.query
    if request.args.get("action"): q = q.filter(AuditLog.action.like(f"%{request.args['action']}%"))
    total, rows = paginate(q.order_by(AuditLog.id.desc()), default=100)
    return jsonify(total=total, logs=[dict(id=a.id, user_id=a.user_id, role=a.user_role, action=a.action, entity=a.entity, entity_id=a.entity_id,
                                           detail=a.detail, ip=a.ip_address, timestamp=a.created_at.isoformat()) for a in rows])
