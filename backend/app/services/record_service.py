from flask import current_app
from ..extensions import db
from ..models import Student, StudentAcademicRecord as Rec, AcademicYear
from ..utils.helpers import parse_date, valid_academic_year, mask_apaar
from .apaar_verification_service import validate_apaar_format

MANDATORY = ["full_name", "dob", "apaar_id", "student_id", "course", "branch",
             "academic_year", "admission_year", "admission_category"]
OPTIONAL = ["gender", "email", "mobile", "semester", "admission_date", "nri_category",
            "oci_status", "fn_status", "enrollment_status"]
ALL_COLUMNS = MANDATORY + OPTIONAL
TRUE = {"1", "true", "yes", "y", "t"}


def clean(data):
    """Normalises one input row. Returns (clean_dict, errors[]). Never raises."""
    d = {k: ("" if v is None or str(v).lower() in ("nan", "nat", "none") else str(v).strip()) for k, v in data.items()}
    errs = [f"'{f}' is required" for f in MANDATORY if not d.get(f)]
    if d.get("apaar_id"):
        ok, msg = validate_apaar_format(d["apaar_id"])
        if not ok:
            errs.append(msg)
    if d.get("academic_year") and not valid_academic_year(d["academic_year"]):
        errs.append("academic_year must look like 2025-26")
    cats = {c.lower(): c for c in current_app.config["ADMISSION_CATEGORIES"]}
    if d.get("admission_category"):
        if d["admission_category"].lower() in cats:
            d["admission_category"] = cats[d["admission_category"].lower()]
        else:
            errs.append("admission_category must be one of " + ", ".join(cats.values()))
    for f in ("dob", "admission_date"):
        try:
            d[f] = parse_date(d.get(f))
        except ValueError as e:
            errs.append(f"{f}: {e}"); d[f] = None
    for f in ("admission_year", "semester"):
        if d.get(f):
            try:
                d[f] = int(float(d[f]))
            except ValueError:
                errs.append(f"{f} must be a number"); d[f] = None
    if d.get("admission_year") and not (1990 <= int(d["admission_year"]) <= 2100):
        errs.append("admission_year out of range")
    for f in ("oci_status", "fn_status"):
        d[f] = d.get(f, "").lower() in TRUE
    return d, errs


def get_year(label):
    y = AcademicYear.query.filter_by(label=label).first()
    if not y:
        y = AcademicYear(label=label); db.session.add(y); db.session.flush()
    return y


def create_record(inst, d):
    """d must already be cleaned/valid. Returns (record, error_message)."""
    if Rec.query.filter_by(institution_id=inst.id, student_code=d["student_id"]).first():
        return None, f"Student ID '{d['student_id']}' already exists in your institution"
    s = Student.query.filter_by(apaar_id=d["apaar_id"]).first()
    if s and Rec.query.filter_by(student_id=s.id, institution_id=inst.id).first():
        return None, "This APAAR ID is already registered at your institution (duplicate)"
    if not s:
        s = Student(apaar_id=d["apaar_id"], full_name=d["full_name"], dob=d["dob"], gender=d.get("gender") or None,
                    email=d.get("email") or None, mobile=d.get("mobile") or None)
        db.session.add(s); db.session.flush()
    y = get_year(d["academic_year"])
    r = Rec(student_id=s.id, institution_id=inst.id, academic_year_id=y.id, student_code=d["student_id"],
            course=d["course"], branch=d["branch"], admission_year=d["admission_year"], semester=d.get("semester") or 1,
            admission_date=d.get("admission_date"), admission_category=d["admission_category"],
            nri_category=d.get("nri_category") or None, oci_status=d["oci_status"], fn_status=d["fn_status"],
            enrollment_status=d.get("enrollment_status") or "Active")
    db.session.add(r); db.session.flush()
    return r, None


def update_record(r, data):
    """Institution may update its own record. Identity fields shared with other institutions are protected."""
    notes = []
    for f in ("course", "branch", "admission_category", "nri_category", "enrollment_status"):
        if data.get(f) not in (None, ""):
            setattr(r, f, data[f])
    for f in ("semester", "admission_year"):
        if data.get(f) not in (None, ""):
            setattr(r, f, int(data[f]))
    for f in ("oci_status", "fn_status"):
        if f in data:
            setattr(r, f, bool(data[f]))
    if data.get("admission_date"):
        r.admission_date = parse_date(data["admission_date"])
    if data.get("academic_year") and valid_academic_year(data["academic_year"]):
        r.academic_year_id = get_year(data["academic_year"]).id
    shared = len(r.student.records) > 1
    ident = ("full_name", "dob", "gender", "email", "mobile", "apaar_id")
    if any(k in data for k in ident):
        if shared:
            notes.append("Personal details/APAAR ID of a student enrolled at several institutions are locked; contact AICTE.")
        else:
            s = r.student
            for f in ("full_name", "gender", "email", "mobile"):
                if data.get(f):
                    setattr(s, f, data[f])
            if data.get("dob"):
                s.dob = parse_date(data["dob"])
            if data.get("apaar_id") and data["apaar_id"] != s.apaar_id:
                ok, msg = validate_apaar_format(data["apaar_id"])
                if not ok:
                    raise ValueError(msg)
                other = Student.query.filter_by(apaar_id=data["apaar_id"]).first()
                if other and other.id != s.id:
                    raise ValueError("That APAAR ID is already registered to another student record")
                s.apaar_id = data["apaar_id"]; s.apaar_status = "pending"
    if data.get("student_id") and data["student_id"] != r.student_code:
        if Rec.query.filter_by(institution_id=r.institution_id, student_code=data["student_id"]).first():
            raise ValueError("Student ID already exists in your institution")
        r.student_code = data["student_id"]
    r.validation_status = "unchecked"; r.submission_status = "draft"
    return notes


def serialize(r, full=False):
    s = r.student
    out = {
        "id": r.id, "student_id": r.student_code, "full_name": s.full_name, "apaar_masked": mask_apaar(s.apaar_id),
        "course": r.course, "branch": r.branch, "academic_year": r.academic_year.label, "admission_year": r.admission_year,
        "semester": r.semester, "admission_category": r.admission_category, "enrollment_status": r.enrollment_status,
        "verification_status": r.verification_status, "validation_status": r.validation_status,
        "submission_status": r.submission_status, "institution_id": r.institution_id,
        "institution": r.institution.name, "updated_at": r.updated_at.isoformat(),
    }
    if full:
        out.update(apaar_id=s.apaar_id, dob=s.dob.isoformat() if s.dob else None, gender=s.gender, email=s.email,
                   mobile=s.mobile, admission_date=r.admission_date.isoformat() if r.admission_date else None,
                   nri_category=r.nri_category, oci_status=r.oci_status, fn_status=r.fn_status)
    return out
