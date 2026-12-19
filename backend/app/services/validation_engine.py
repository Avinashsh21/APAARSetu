"""Explainable, rule-based validation engine. Every flag carries rule, category, severity,
reason and recommended action. Suspected duplicates are NEVER auto-merged."""
from collections import defaultdict
from datetime import date
from flask import current_app
from sqlalchemy import func
from ..extensions import db
from ..models import (StudentAcademicRecord as Rec, ValidationResult, DuplicateMatch, InstitutionIntake,
                      Institution)
from ..utils.helpers import norm_name, valid_academic_year, year_start
from .apaar_verification_service import validate_apaar_format


def issue(rule, category, severity, reason, action, record=None, inst_id=None):
    return dict(rule=rule, category=category, severity=severity, reason=reason, recommended_action=action,
                record_id=record.id if record else None, institution_id=inst_id or (record.institution_id if record else None))


def _record_issues(r, cfg, apaar_inst_map):
    s, out = r.student, []
    ok, msg = validate_apaar_format(s.apaar_id)
    if not s.apaar_id:
        out.append(issue("APAAR_MISSING", "APAAR ID", "error", "No APAAR ID on this record.",
                         "Collect the student's 12-digit APAAR ID and update the record.", r))
    elif not ok:
        out.append(issue("APAAR_FORMAT", "APAAR ID", "error", f"Invalid APAAR ID format: {msg}",
                         "Correct the APAAR ID to exactly 12 digits.", r))
    else:
        others = [i for i in apaar_inst_map.get(s.apaar_id, set()) if i != r.institution_id]
        if others:
            out.append(issue("CROSS_INSTITUTION", "Duplicate", "warning",
                             "This APAAR ID also appears in another institution's submission (details withheld). "
                             "Possible concurrent enrolment.", "Confirm the student's current enrolment status; AICTE will review.", r))
    if not (s.full_name or "").strip():
        out.append(issue("NAME_MISSING", "Consistency", "error", "Student name is missing.", "Enter the full name.", r))
    if s.dob and (s.dob > date.today() or s.dob.year < 1950):
        out.append(issue("DOB_INVALID", "Consistency", "error", f"Date of birth {s.dob} is implausible.", "Correct the date of birth.", r))
    if not s.dob:
        out.append(issue("DOB_MISSING", "Consistency", "warning", "Date of birth missing (needed for duplicate matching).", "Add date of birth.", r))
    if not (r.course or "").strip() or not (r.branch or "").strip():
        out.append(issue("COURSE_MISSING", "Consistency", "error", "Course or branch is missing.", "Enter course and branch.", r))
    if not valid_academic_year(r.academic_year.label):
        out.append(issue("YEAR_INVALID", "Consistency", "error", f"Academic year '{r.academic_year.label}' is not in YYYY-YY form.", "Use e.g. 2025-26.", r))
    elif r.admission_year > (year_start(r.academic_year.label) or 0):
        out.append(issue("YEAR_MISMATCH", "Consistency", "error", "Admission year is later than the academic year.", "Correct admission or academic year.", r))
    if r.admission_category not in cfg["ADMISSION_CATEGORIES"]:
        out.append(issue("CATEGORY_INVALID", "Consistency", "error", f"Unknown admission category '{r.admission_category}'.",
                         "Use one of: " + ", ".join(cfg["ADMISSION_CATEGORIES"]) + ".", r))
    if r.admission_category == "OCI" and not r.oci_status:
        out.append(issue("CATEGORY_FLAG", "Consistency", "warning", "Category is OCI but OCI status flag is not set.", "Set OCI status or fix the category.", r))
    if r.admission_category == "Foreign National" and not r.fn_status:
        out.append(issue("CATEGORY_FLAG", "Consistency", "warning", "Category is Foreign National but FN status flag is not set.", "Set FN status or fix the category.", r))
    if r.admission_category == "NRI" and not r.nri_category:
        out.append(issue("CATEGORY_FLAG", "Consistency", "info", "NRI admission without an NRI sub-category.", "Add the NRI category.", r))
    return out


def _intake_issues(inst_id, cfg):
    """Available = approved intake - enrolment (counted categories). Supernumerary handled by separate policy."""
    out = []
    rows = InstitutionIntake.query.filter_by(institution_id=inst_id).all()
    for row in rows:
        recs = Rec.query.filter_by(institution_id=inst_id, academic_year_id=row.academic_year_id,
                                   course=row.course, branch=row.branch).all()
        counted = sum(1 for r in recs if r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"])
        sup = sum(1 for r in recs if r.admission_category in cfg["SUPERNUMERARY_CATEGORIES"])
        label = f"{row.course} {row.branch} {row.academic_year.label}"
        if counted > row.approved_intake:
            out.append(issue("INTAKE_EXCEEDED", "Intake", "error",
                             f"{label}: {counted} admissions against approved intake {row.approved_intake} "
                             f"(excess {counted - row.approved_intake}).",
                             "Review admissions for this programme; excess admissions need AICTE justification.", inst_id=inst_id))
        if sup > row.supernumerary_seats:
            out.append(issue("SUPERNUMERARY_EXCEEDED", "Intake", "warning",
                             f"{label}: {sup} supernumerary-type admissions (Supernumerary/OCI/FN) vs {row.supernumerary_seats} sanctioned supernumerary seats.",
                             "Verify the supernumerary sanction or reclassify admissions.", inst_id=inst_id))
    enrolled = db.session.query(Rec.academic_year_id, Rec.course, Rec.branch).filter_by(institution_id=inst_id).distinct().all()
    known = {(r.academic_year_id, r.course, r.branch) for r in rows}
    for y, c, b in enrolled:
        if (y, c, b) not in known:
            out.append(issue("INTAKE_NOT_DEFINED", "Intake", "warning", f"No approved intake defined for {c} {b} (year id {y}).",
                             "Add approved intake in the Intake tab.", inst_id=inst_id))
    return out


def detect_duplicates():
    """Rebuilds auto-detected matches; keeps reviewer decisions. Returns number of open matches."""
    recs = Rec.query.all()
    by_student, by_namedob = defaultdict(list), defaultdict(list)
    for r in recs:
        by_student[r.student_id].append(r)
        if r.student.dob and norm_name(r.student.full_name):
            by_namedob[(norm_name(r.student.full_name), r.student.dob)].append(r)
    wanted = {}
    for lst in by_student.values():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                wanted[(lst[i].id, lst[j].id, "exact_apaar_cross_institution")] = 1.0
    for lst in by_namedob.values():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                if lst[i].student_id != lst[j].student_id:
                    wanted[(lst[i].id, lst[j].id, "name_dob_match")] = 0.8
    existing = {(m.record_a_id, m.record_b_id, m.match_type): m for m in DuplicateMatch.query.all()}
    for key, conf in wanted.items():
        if key not in existing:
            db.session.add(DuplicateMatch(record_a_id=key[0], record_b_id=key[1], match_type=key[2], confidence=conf))
    for key, m in existing.items():
        if key not in wanted and m.status == "open":
            db.session.delete(m)
    db.session.flush()
    return DuplicateMatch.query.filter_by(status="open").count()


def run_validation(institution_ids=None):
    """Re-runs all rules for the given institutions (or all). Persists ValidationResult rows."""
    cfg = current_app.config
    detect_duplicates()
    ids = institution_ids or [i.id for i in Institution.query.all()]
    apaar_inst = defaultdict(set)
    for r in Rec.query.all():
        if r.student.apaar_id:
            apaar_inst[r.student.apaar_id].add(r.institution_id)
    open_dups = defaultdict(list)
    for m in DuplicateMatch.query.filter_by(status="open").all():
        open_dups[m.record_a_id].append(m); open_dups[m.record_b_id].append(m)
    summary = {}
    for inst_id in ids:
        ValidationResult.query.filter_by(institution_id=inst_id).delete()
        found = _intake_issues(inst_id, cfg)
        for r in Rec.query.filter_by(institution_id=inst_id).all():
            found_r = _record_issues(r, cfg, apaar_inst)
            for m in open_dups.get(r.id, []):
                if m.match_type == "name_dob_match":
                    found_r.append(issue("POTENTIAL_DUPLICATE", "Duplicate", "warning",
                                         "Another record has the same normalised name and date of birth (not merged automatically).",
                                         "Compare the records; AICTE/institution reviewer decides.", r))
            sev = {x["severity"] for x in found_r}
            r.validation_status = "error" if "error" in sev else "warning" if "warning" in sev else "valid"
            # Reviewer-owned statuses are never overwritten; only an untouched 'pending' record is auto-flagged.
            if r.verification_status == "pending":
                if any(x["rule"] in ("APAAR_MISSING", "APAAR_FORMAT") for x in found_r):
                    r.verification_status = "needs_correction"
                elif any(x["category"] == "Duplicate" for x in found_r):
                    r.verification_status = "duplicate_suspected"
            found += found_r
        for f in found:
            db.session.add(ValidationResult(**f))
        summary[inst_id] = len(found)
    db.session.commit()
    return summary
