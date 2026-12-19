import io
import pandas as pd
from flask import Blueprint, request, jsonify, g, send_file, Response, current_app
from sqlalchemy import func
from ..extensions import db
from ..models import (StudentAcademicRecord as Rec, ValidationResult, InstitutionIntake, AcademicYear, InstitutionSubmission,
                      CorrectionRequest, Student, DuplicateMatch, Notification)
from ..middleware.auth import institution_required
from ..services import record_service as rs
from ..services.validation_engine import run_validation
from ..services.certificate_service import get_or_create_reference, build_pdf
from ..services.report_service import build, as_response, REPORT_TYPES
from ..utils.helpers import audit, notify, paginate, valid_academic_year

bp = Blueprint("institution", __name__, url_prefix="/api/institution")


def own_record(rid):
    return Rec.query.filter_by(id=rid, institution_id=g.inst.id).first()   # ownership enforced in the query


@bp.get("/profile")
@institution_required
def profile():
    i = g.inst
    return jsonify({k: getattr(i, k) for k in ("id", "aicte_id", "name", "state", "district", "address", "inst_type",
                                                "approval_status", "contact_email", "contact_phone", "admin_name")})


@bp.get("/dashboard")
@institution_required
def dashboard():
    cfg, iid = current_app.config, g.inst.id
    year = request.args.get("academic_year")
    q = Rec.query.filter_by(institution_id=iid)
    iq = InstitutionIntake.query.filter_by(institution_id=iid)
    if year:
        y = AcademicYear.query.filter_by(label=year).first()
        q, iq = q.filter_by(academic_year_id=y.id if y else -1), iq.filter_by(academic_year_id=y.id if y else -1)
    recs, intakes = q.all(), iq.all()
    counted = sum(r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"] for r in recs)
    approved = sum(i.approved_intake for i in intakes)
    count_by = lambda f: {k: sum(1 for r in recs if f(r) == k) for k in {f(r) for r in recs}}
    vr = ValidationResult.query.filter_by(institution_id=iid).all()
    prog = []
    for i in intakes:
        enr = sum(1 for r in recs if (r.academic_year_id, r.course, r.branch) == (i.academic_year_id, i.course, i.branch) and r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"])
        prog.append(dict(programme=f"{i.course} {i.branch}", year=i.academic_year.label, approved=i.approved_intake, enrolled=enr))
    ids = {r.id for r in recs}
    return jsonify(
        approved_intake=approved, total_enrolment=len(recs), counted_enrolment=counted, available_seats=approved - counted,
        supernumerary_seats=sum(i.supernumerary_seats for i in intakes),
        nri=sum(r.admission_category == "NRI" for r in recs), oci=sum(r.admission_category == "OCI" or r.oci_status for r in recs),
        foreign_nationals=sum(r.admission_category == "Foreign National" or r.fn_status for r in recs),
        duplicates=DuplicateMatch.query.filter(DuplicateMatch.status == "open", (DuplicateMatch.record_a_id.in_(ids)) | (DuplicateMatch.record_b_id.in_(ids))).count() if ids else 0,
        validation_errors=sum(v.severity == "error" for v in vr), validation_warnings=sum(v.severity == "warning" for v in vr),
        verification=count_by(lambda r: r.verification_status), categories=count_by(lambda r: r.admission_category),
        submissions=count_by(lambda r: r.submission_status), programmes=prog,
        academic_years=[y.label for y in AcademicYear.query.order_by(AcademicYear.label).all()])


@bp.get("/students")
@institution_required
def list_students():
    q = Rec.query.filter_by(institution_id=g.inst.id).join(Student)
    a = request.args
    if a.get("q"):
        like = f"%{a['q'].strip()}%"
        q = q.filter((Student.apaar_id.like(like)) | (Rec.student_code.like(like)) | (Student.full_name.like(like)))
    for param, col in (("course", Rec.course), ("branch", Rec.branch), ("admission_category", Rec.admission_category),
                       ("validation_status", Rec.validation_status), ("submission_status", Rec.submission_status)):
        if a.get(param): q = q.filter(col == a[param])
    if a.get("academic_year"): q = q.join(AcademicYear, Rec.academic_year_id == AcademicYear.id).filter(AcademicYear.label == a["academic_year"])
    total, rows = paginate(q.order_by(Rec.id.desc()))
    filters = dict(courses=sorted({r[0] for r in db.session.query(Rec.course).filter_by(institution_id=g.inst.id)}),
                   branches=sorted({r[0] for r in db.session.query(Rec.branch).filter_by(institution_id=g.inst.id)}))
    return jsonify(total=total, students=[rs.serialize(r) for r in rows], filters=filters)


@bp.get("/students/<int:rid>")
@institution_required
def get_student(rid):
    r = own_record(rid)
    if not r: return jsonify(error="Not found"), 404
    audit(g.user, "VIEW_RECORD", "record", r.id); db.session.commit()
    d = rs.serialize(r, full=True)
    d["issues"] = [dict(rule=v.rule, category=v.category, severity=v.severity, reason=v.reason, recommended_action=v.recommended_action,
                        detected_at=v.created_at.isoformat()) for v in ValidationResult.query.filter_by(record_id=r.id)]
    return jsonify(d)


@bp.post("/students")
@institution_required
def add_student():
    data, errs = rs.clean(request.get_json(silent=True) or {})
    if errs: return jsonify(error="Validation failed", details=errs), 422
    r, err = rs.create_record(g.inst, data)
    if err: db.session.rollback(); return jsonify(error=err), 409
    audit(g.user, "STUDENT_ADDED", "record", r.id); db.session.commit()
    run_validation([g.inst.id])
    return jsonify(rs.serialize(r)), 201


@bp.put("/students/<int:rid>")
@institution_required
def update_student(rid):
    r = own_record(rid)
    if not r: return jsonify(error="Not found"), 404
    try:
        notes = rs.update_record(r, request.get_json(silent=True) or {})
    except ValueError as e:
        db.session.rollback(); return jsonify(error=str(e)), 422
    audit(g.user, "STUDENT_UPDATED", "record", r.id); db.session.commit()
    run_validation([g.inst.id])
    return jsonify(record=rs.serialize(r), notes=notes)


@bp.get("/bulk-upload/template")
@institution_required
def template():
    sample = "Aarav Sample,2005-04-12,900000099001,CSE-NEW-001,B.Tech,Computer Science,2025-26,2025,1,2025-08-01,General,Male,aarav@demo.test,9000000001,,no,no,Active"
    return Response(",".join(rs.ALL_COLUMNS) + "\n" + sample + "\n", mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=apaarsetu_student_template.csv"})


@bp.post("/students/bulk-upload")
@institution_required
def bulk_upload():
    f = request.files.get("file")
    if not f or not f.filename: return jsonify(error="No file uploaded"), 400
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("csv", "xlsx"): return jsonify(error="Only .csv or .xlsx files are accepted"), 400
    try:
        df = pd.read_csv(f, dtype=str, keep_default_na=False) if ext == "csv" else pd.read_excel(f, dtype=str, keep_default_na=False)
    except Exception:
        return jsonify(error="File could not be read. Check that it is a valid CSV/XLSX."), 400
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in rs.MANDATORY if c not in df.columns]
    if missing: return jsonify(error="Missing required columns", missing_columns=missing, expected_columns=rs.ALL_COLUMNS), 422
    if len(df) > 2000: return jsonify(error="Maximum 2000 rows per upload"), 422
    commit = request.form.get("commit", "false").lower() == "true"
    seen_apaar, seen_code, rows_out, counts = {}, {}, [], dict(valid=0, invalid=0, duplicate=0, imported=0)
    for idx, row in df.iterrows():
        n = idx + 2  # spreadsheet row number (header = 1)
        data, errs = rs.clean(row.to_dict())
        status = "valid"
        if data.get("apaar_id") in seen_apaar: errs.append(f"Duplicate APAAR ID in file (also row {seen_apaar[data['apaar_id']]})"); status = "duplicate"
        if data.get("student_id") in seen_code: errs.append(f"Duplicate Student ID in file (also row {seen_code[data['student_id']]})"); status = "duplicate"
        if data.get("apaar_id"): seen_apaar.setdefault(data["apaar_id"], n)
        if data.get("student_id"): seen_code.setdefault(data["student_id"], n)
        if not errs:
            if Rec.query.filter_by(institution_id=g.inst.id, student_code=data["student_id"]).first():
                errs.append("Student ID already exists in your institution"); status = "duplicate"
            else:
                s = Student.query.filter_by(apaar_id=data["apaar_id"]).first()
                if s and Rec.query.filter_by(student_id=s.id, institution_id=g.inst.id).first():
                    errs.append("APAAR ID already registered at your institution"); status = "duplicate"
        if errs:
            status = status if status == "duplicate" else "invalid"
            counts["duplicate" if status == "duplicate" else "invalid"] += 1
            rows_out.append(dict(row=n, student_id=data.get("student_id"), name=data.get("full_name"), status=status, errors=errs))
            continue
        counts["valid"] += 1
        if commit:
            r, err = rs.create_record(g.inst, data)
            if err: counts["valid"] -= 1; counts["invalid"] += 1; rows_out.append(dict(row=n, status="invalid", errors=[err])); continue
            counts["imported"] += 1
        rows_out.append(dict(row=n, student_id=data["student_id"], name=data["full_name"], status="valid", errors=[]))
    if commit:
        audit(g.user, "BULK_UPLOAD", "institution", g.inst.id, f"{counts['imported']} imported of {len(df)}"); db.session.commit()
        run_validation([g.inst.id])
    else:
        db.session.rollback()
    rejected = counts["invalid"] + counts["duplicate"]
    return jsonify(committed=commit, summary=dict(total_rows=len(df), valid_records=counts["valid"], invalid_records=counts["invalid"],
                   duplicate_records=counts["duplicate"], imported_records=counts["imported"], rejected_records=rejected), rows=rows_out[:500])


@bp.get("/validation-results")
@institution_required
def validation_results():
    q = ValidationResult.query.filter_by(institution_id=g.inst.id)
    if request.args.get("severity"): q = q.filter_by(severity=request.args["severity"])
    total, rows = paginate(q.order_by(ValidationResult.id.desc()), default=200)
    return jsonify(total=total, results=[dict(
        id=v.id, rule=v.rule, category=v.category, severity=v.severity, reason=v.reason, recommended_action=v.recommended_action,
        student_id=v.record.student_code if v.record else None, student_name=v.record.student.full_name if v.record else None,
        record_id=v.record_id, detected_at=v.created_at.isoformat()) for v in rows])


@bp.post("/validation/run")
@institution_required
def revalidate():
    run_validation([g.inst.id]); audit(g.user, "VALIDATION_RUN", "institution", g.inst.id); db.session.commit()
    return jsonify(message="Validation complete")


@bp.get("/intake")
@institution_required
def get_intake():
    rows = InstitutionIntake.query.filter_by(institution_id=g.inst.id).all()
    return jsonify(intake=[dict(id=i.id, academic_year=i.academic_year.label, course=i.course, branch=i.branch,
                                approved_intake=i.approved_intake, supernumerary_seats=i.supernumerary_seats) for i in rows])


@bp.put("/intake")
@institution_required
def put_intake():
    """Institution declares intake per programme; AICTE sees the figures and any discrepancy against actual enrolment."""
    d = request.get_json(silent=True) or {}
    if not valid_academic_year(d.get("academic_year")) or not d.get("course") or not d.get("branch"):
        return jsonify(error="academic_year (YYYY-YY), course and branch are required"), 422
    try:
        ai, ss = int(d["approved_intake"]), int(d.get("supernumerary_seats", 0))
        assert ai >= 0 and ss >= 0
    except Exception:
        return jsonify(error="Intake numbers must be non-negative integers"), 422
    y = rs.get_year(d["academic_year"])
    row = InstitutionIntake.query.filter_by(institution_id=g.inst.id, academic_year_id=y.id, course=d["course"], branch=d["branch"]).first()
    if not row:
        row = InstitutionIntake(institution_id=g.inst.id, academic_year_id=y.id, course=d["course"], branch=d["branch"], approved_intake=ai); db.session.add(row)
    row.approved_intake, row.supernumerary_seats = ai, ss
    audit(g.user, "INTAKE_UPDATED", "institution", g.inst.id, f"{d['course']} {d['branch']} {d['academic_year']}={ai}"); db.session.commit()
    run_validation([g.inst.id])
    return jsonify(message="Saved")


@bp.get("/submissions")
@institution_required
def list_submissions():
    rows = InstitutionSubmission.query.filter_by(institution_id=g.inst.id).order_by(InstitutionSubmission.id.desc()).all()
    draft = Rec.query.filter_by(institution_id=g.inst.id, submission_status="draft").count()
    return jsonify(draft_records=draft, submissions=[dict(id=s.id, total=s.total_records, submitted=s.submitted_records,
                   held_back=s.held_back_records, status=s.status, timestamp=s.created_at.isoformat()) for s in rows])


@bp.post("/submissions")
@institution_required
def submit():
    """Re-validates, then submits only records with no error-level issue. Others are held back with reasons."""
    run_validation([g.inst.id])
    drafts = Rec.query.filter_by(institution_id=g.inst.id, submission_status="draft").all()
    ok = [r for r in drafts if r.validation_status != "error"]
    for r in ok: r.submission_status = "submitted"
    sub = InstitutionSubmission(institution_id=g.inst.id, submitted_by=g.user.id, total_records=len(drafts),
                                submitted_records=len(ok), held_back_records=len(drafts) - len(ok))
    db.session.add(sub); audit(g.user, "SUBMISSION", "institution", g.inst.id, f"{len(ok)}/{len(drafts)} submitted")
    from ..models import User, Role
    for a in User.query.join(Role).filter(Role.name == "aicte").all():
        notify(a.id, "New institutional submission", f"{g.inst.name}: {len(ok)} records submitted, {len(drafts)-len(ok)} held back.")
    db.session.commit()
    return jsonify(total=len(drafts), submitted=len(ok), held_back=len(drafts) - len(ok))


@bp.get("/reports")
@institution_required
def reports():
    t = request.args.get("type")
    if t not in REPORT_TYPES: return jsonify(error="Unknown report", available=REPORT_TYPES), 400
    audit(g.user, "REPORT_DOWNLOAD", "institution", g.inst.id, t); db.session.commit()
    return as_response(build(t, g.inst.id), t, request.args.get("format", "csv"))


@bp.get("/corrections")
@institution_required
def corrections():
    rows = CorrectionRequest.query.filter_by(institution_id=g.inst.id).order_by(CorrectionRequest.id.desc()).all()
    return jsonify(requests=[dict(id=c.id, student_name=c.student.full_name, record_id=c.record_id, field_name=c.field_name,
                                  requested_value=c.requested_value, reason=c.reason, status=c.status,
                                  resolution_note=c.resolution_note, timestamp=c.created_at.isoformat()) for c in rows])


@bp.post("/corrections/<int:cid>/resolve")
@institution_required
def resolve_correction(cid):
    c = CorrectionRequest.query.filter_by(id=cid, institution_id=g.inst.id).first()
    d = request.get_json(silent=True) or {}
    if not c: return jsonify(error="Not found"), 404
    if d.get("decision") not in ("approved", "rejected") or not (d.get("note") or "").strip():
        return jsonify(error="decision (approved/rejected) and a note are required"), 422
    c.status, c.resolution_note, c.resolved_by = d["decision"], d["note"][:300], g.user.id
    audit(g.user, f"CORRECTION_{c.status.upper()}", "record", c.record_id, c.field_name)
    if c.student.user_id: notify(c.student.user_id, f"Correction request {c.status}", c.resolution_note)
    db.session.commit()
    return jsonify(status=c.status)


@bp.get("/students/<int:rid>/certificate")
@institution_required
def certificate(rid):
    r = own_record(rid)
    if not r: return jsonify(error="Not found"), 404
    cert = get_or_create_reference(r, g.user.id)
    audit(g.user, "CERTIFICATE_GENERATED", "record", r.id, cert.reference); db.session.commit()
    return send_file(io.BytesIO(build_pdf(r, cert, "Student Record Certificate")), mimetype="application/pdf",
                     as_attachment=True, download_name=f"{cert.reference}-DEMO.pdf")
