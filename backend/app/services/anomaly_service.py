"""Transparent rule-based anomaly detection. Alerts are review prompts, never findings of fraud.
(An optional ML model could be added behind this same interface; it must not make final decisions.)"""
from flask import current_app
from ..extensions import db
from ..models import (AnomalyAlert, Institution, InstitutionIntake, StudentAcademicRecord as Rec,
                      AcademicYear, DuplicateMatch)

NOTE = " This is a prompt for human review, not a finding of violation."


def _upsert(inst_id, year_id, atype, scope, severity, text):
    a = AnomalyAlert.query.filter_by(institution_id=inst_id, academic_year_id=year_id, anomaly_type=atype, scope=scope).first()
    if a:
        a.explanation, a.severity = text + NOTE, severity   # keep reviewer's review_status
    else:
        db.session.add(AnomalyAlert(institution_id=inst_id, academic_year_id=year_id, anomaly_type=atype,
                                    scope=scope, severity=severity, explanation=text + NOTE))


def run_anomaly_detection():
    cfg = current_app.config
    years = {y.id: y for y in AcademicYear.query.all()}
    for inst in Institution.query.filter_by(approval_status="approved").all():
        recs = Rec.query.filter_by(institution_id=inst.id).all()
        per_year = {}
        for r in recs:
            per_year.setdefault(r.academic_year_id, []).append(r)
        # 1) admissions above approved intake
        for row in InstitutionIntake.query.filter_by(institution_id=inst.id).all():
            rs = [r for r in per_year.get(row.academic_year_id, []) if r.course == row.course and r.branch == row.branch]
            counted = sum(1 for r in rs if r.admission_category in cfg["INTAKE_COUNTED_CATEGORIES"])
            sup = sum(1 for r in rs if r.admission_category in cfg["SUPERNUMERARY_CATEGORIES"])
            scope = f"{row.course}-{row.branch}"
            if counted > row.approved_intake:
                ratio = counted / max(row.approved_intake, 1)
                _upsert(inst.id, row.academic_year_id, "INTAKE_EXCEEDED", scope, "high" if ratio > 1.25 else "medium",
                        f"{scope}: {counted} admissions vs approved intake {row.approved_intake} ({ratio:.0%}).")
            if sup > row.supernumerary_seats:
                _upsert(inst.id, row.academic_year_id, "SUPERNUMERARY_PATTERN", scope, "medium",
                        f"{scope}: {sup} supernumerary-type admissions against {row.supernumerary_seats} sanctioned seats.")
        # 2) unusual enrolment growth year-on-year
        ordered = sorted(per_year.items(), key=lambda kv: years[kv[0]].label)
        for (py, prev), (cy, cur) in zip(ordered, ordered[1:]):
            if len(prev) >= 3 and (len(cur) - len(prev)) * 100 / len(prev) > cfg["ENROLMENT_SPIKE_PCT"]:
                _upsert(inst.id, cy, "ENROLMENT_SPIKE", "", "medium",
                        f"Enrolment rose from {len(prev)} ({years[py].label}) to {len(cur)} ({years[cy].label}), "
                        f"+{(len(cur)-len(prev))*100/len(prev):.0f}% (threshold {cfg['ENROLMENT_SPIKE_PCT']}%).")
        # 3) unexpected NRI/OCI/FN share
        for yid, rs in per_year.items():
            foreign = sum(1 for r in rs if r.admission_category in ("NRI", "OCI", "Foreign National"))
            if len(rs) >= 5 and foreign * 100 / len(rs) > cfg["FOREIGN_SHARE_PCT"]:
                _upsert(inst.id, yid, "NRI_OCI_FN_PATTERN", "", "low",
                        f"NRI/OCI/FN admissions are {foreign} of {len(rs)} ({foreign*100/len(rs):.0f}%), above the {cfg['FOREIGN_SHARE_PCT']}% review threshold.")
        # 4) repeated duplicate submissions
        ids = {r.id for r in recs}
        dups = DuplicateMatch.query.filter(DuplicateMatch.status == "open",
                                           (DuplicateMatch.record_a_id.in_(ids)) | (DuplicateMatch.record_b_id.in_(ids))).count() if ids else 0
        if dups >= cfg["REPEAT_DUPLICATE_THRESHOLD"] and per_year:
            _upsert(inst.id, max(per_year), "REPEATED_DUPLICATES", "", "medium",
                    f"{dups} open duplicate matches involve this institution's records.")
    db.session.commit()
    return AnomalyAlert.query.count()
