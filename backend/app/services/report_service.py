import io
import pandas as pd
from sqlalchemy import func
from ..models import (Institution, InstitutionIntake, StudentAcademicRecord as Rec, ValidationResult,
                      DuplicateMatch, Student, InstitutionSubmission)
from ..utils.helpers import mask_apaar

REPORT_TYPES = ["institution_enrolment", "intake_vs_enrolment", "apaar_verification_status", "duplicate_records",
                "missing_apaar_ids", "category_statistics", "validation_exceptions", "submission_status"]


def _recs(inst_id):
    q = Rec.query
    return q.filter_by(institution_id=inst_id).all() if inst_id else q.all()


def build(rtype, inst_id=None):
    from flask import current_app
    cfg = current_app.config
    recs = _recs(inst_id)
    if rtype == "institution_enrolment":
        rows = {}
        for r in recs:
            k = (r.institution.aicte_id, r.institution.name, r.institution.state, r.academic_year.label)
            rows[k] = rows.get(k, 0) + 1
        return pd.DataFrame([dict(aicte_id=k[0], institution=k[1], state=k[2], academic_year=k[3], enrolment=v) for k, v in rows.items()])
    if rtype == "intake_vs_enrolment":
        out = []
        q = InstitutionIntake.query
        for row in (q.filter_by(institution_id=inst_id) if inst_id else q).all():
            rs = [r for r in recs if r.institution_id == row.institution_id and r.academic_year_id == row.academic_year_id
                  and r.course == row.course and r.branch == row.branch]
            counted = sum(r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"] for r in rs)
            sup = len(rs) - counted
            out.append(dict(institution=Institution.query.get(row.institution_id).name, academic_year=row.academic_year.label,
                            course=row.course, branch=row.branch, approved_intake=row.approved_intake,
                            enrolment_counted_against_intake=counted, available_seats=row.approved_intake - counted,
                            supernumerary_seats=row.supernumerary_seats, supernumerary_type_admissions=sup,
                            status="EXCEEDS INTAKE" if counted > row.approved_intake else "Within intake"))
        return pd.DataFrame(out)
    if rtype == "apaar_verification_status":
        return pd.DataFrame([dict(institution=r.institution.name, student_id=r.student_code, apaar_masked=mask_apaar(r.student.apaar_id),
                                  verification_status=r.verification_status) for r in recs])
    if rtype == "missing_apaar_ids":
        return pd.DataFrame([dict(institution=r.institution.name, student_id=r.student_code, name=r.student.full_name,
                                  apaar_masked=mask_apaar(r.student.apaar_id), issue="missing" if not r.student.apaar_id else "invalid format")
                             for r in recs if not r.student.apaar_id or not (r.student.apaar_id.isdigit() and len(r.student.apaar_id) == 12)])
    if rtype == "category_statistics":
        rows = {}
        for r in recs:
            k = (r.institution.name, r.academic_year.label, r.admission_category); rows[k] = rows.get(k, 0) + 1
        return pd.DataFrame([dict(institution=k[0], academic_year=k[1], admission_category=k[2], students=v) for k, v in rows.items()])
    if rtype == "validation_exceptions":
        q = ValidationResult.query
        rows = (q.filter_by(institution_id=inst_id) if inst_id else q).all()
        return pd.DataFrame([dict(institution=Institution.query.get(v.institution_id).name, student_id=v.record.student_code if v.record else "",
                                  rule=v.rule, category=v.category, severity=v.severity, reason=v.reason,
                                  recommended_action=v.recommended_action, detected_at=v.created_at.isoformat()) for v in rows])
    if rtype == "duplicate_records":
        ids = {r.id for r in recs}
        out = []
        for m in DuplicateMatch.query.all():
            if inst_id and not ({m.record_a_id, m.record_b_id} & ids):
                continue
            a, b = m.record_a, m.record_b
            if inst_id:  # institutions must not see another institution's personal data
                out.append(dict(match_type=m.match_type, your_student_id=(a if a.institution_id == inst_id else b).student_code,
                                status=m.status, note="Counterpart details withheld"))
            else:
                out.append(dict(match_type=m.match_type, confidence=m.confidence, status=m.status,
                                a_institution=a.institution.name, a_student_id=a.student_code, a_name=a.student.full_name,
                                b_institution=b.institution.name, b_student_id=b.student_code, b_name=b.student.full_name))
        return pd.DataFrame(out)
    if rtype == "submission_status":
        q = InstitutionSubmission.query
        return pd.DataFrame([dict(institution=s.institution.name, submitted_at=s.created_at.isoformat(), total=s.total_records,
                                  submitted=s.submitted_records, held_back=s.held_back_records, status=s.status)
                             for s in (q.filter_by(institution_id=inst_id) if inst_id else q).all()])
    raise ValueError("Unknown report type")


def as_response(df, rtype, fmt):
    from flask import Response
    if df.empty:
        df = pd.DataFrame([{"info": "No rows"}])
    if fmt == "xlsx":
        b = io.BytesIO(); df.to_excel(b, index=False); 
        return Response(b.getvalue(), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f"attachment; filename={rtype}.xlsx"})
    return Response(df.to_csv(index=False), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={rtype}.csv"})
