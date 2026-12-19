"""All 19 tables. APAAR policy: one `students` identity row per APAAR ID (UNIQUE).
A second institution submitting the same APAAR ID gets a second academic record on the same
identity and is flagged as a potential cross-institution enrolment (never auto-merged)."""
from datetime import datetime, timezone
from .extensions import db


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(db.Model):
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    updated_at = db.Column(db.DateTime, default=now, onupdate=now, nullable=False)


class Role(Base):
    __tablename__ = "roles"
    name = db.Column(db.String(30), unique=True, nullable=False)


class User(Base):
    __tablename__ = "users"
    email = db.Column(db.String(190), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(15), unique=True, nullable=True)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    reset_token_hash = db.Column(db.String(100))
    reset_expires = db.Column(db.DateTime)
    last_login_at = db.Column(db.DateTime)
    role = db.relationship("Role")


class Institution(Base):
    __tablename__ = "institutions"
    aicte_id = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    state = db.Column(db.String(60), nullable=False, index=True)
    district = db.Column(db.String(60), nullable=False)
    address = db.Column(db.String(300))
    inst_type = db.Column(db.String(60), nullable=False)
    approval_status = db.Column(db.String(20), default="pending", nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)  # False = suspended
    flagged = db.Column(db.Boolean, default=False, nullable=False)
    flag_reason = db.Column(db.String(300))
    contact_email = db.Column(db.String(190))
    contact_phone = db.Column(db.String(20))
    admin_name = db.Column(db.String(150))


class InstitutionAdmin(Base):
    __tablename__ = "institution_admins"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)


class AcademicYear(Base):
    __tablename__ = "academic_years"
    label = db.Column(db.String(10), unique=True, nullable=False)  # e.g. 2025-26


class InstitutionIntake(Base):
    """Institution-level statistics live here, NOT repeated in every student row."""
    __tablename__ = "institution_intake"
    __table_args__ = (db.UniqueConstraint("institution_id", "academic_year_id", "course", "branch"),)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)
    course = db.Column(db.String(60), nullable=False)
    branch = db.Column(db.String(80), nullable=False)
    approved_intake = db.Column(db.Integer, nullable=False)
    supernumerary_seats = db.Column(db.Integer, default=0, nullable=False)
    academic_year = db.relationship("AcademicYear")


class Student(Base):
    """Person identity. apaar_id UNIQUE (nullable: missing IDs are flagged, not hidden)."""
    __tablename__ = "students"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=True)
    apaar_id = db.Column(db.String(20), unique=True, nullable=True, index=True)
    full_name = db.Column(db.String(150), nullable=False)
    dob = db.Column(db.Date)
    gender = db.Column(db.String(20))
    email = db.Column(db.String(190))
    mobile = db.Column(db.String(15))
    apaar_status = db.Column(db.String(20), default="pending", nullable=False)


class StudentAcademicRecord(Base):
    __tablename__ = "student_academic_records"
    __table_args__ = (
        db.UniqueConstraint("institution_id", "student_code"),
        db.UniqueConstraint("student_id", "institution_id"),
    )
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)
    student_code = db.Column(db.String(40), nullable=False)
    course = db.Column(db.String(60), nullable=False)
    branch = db.Column(db.String(80), nullable=False)
    admission_year = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.Integer, default=1)
    admission_date = db.Column(db.Date)
    admission_category = db.Column(db.String(30), nullable=False, default="General")
    nri_category = db.Column(db.String(40))
    oci_status = db.Column(db.Boolean, default=False, nullable=False)
    fn_status = db.Column(db.Boolean, default=False, nullable=False)
    enrollment_status = db.Column(db.String(20), default="Active", nullable=False)
    verification_status = db.Column(db.String(20), default="pending", nullable=False, index=True)
    validation_status = db.Column(db.String(10), default="unchecked", nullable=False)
    submission_status = db.Column(db.String(10), default="draft", nullable=False)
    student = db.relationship("Student", backref="records")
    institution = db.relationship("Institution")
    academic_year = db.relationship("AcademicYear")


class StudentConsent(Base):
    """Append-only consent history."""
    __tablename__ = "student_consents"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    version = db.Column(db.String(10), nullable=False)
    purpose = db.Column(db.String(300), nullable=False)
    status = db.Column(db.String(12), nullable=False)  # granted / declined / withdrawn
    ip_address = db.Column(db.String(45))


class VerificationRequest(Base):
    __tablename__ = "verification_requests"
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    requester_role = db.Column(db.String(20), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"))
    record_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"))
    kind = db.Column(db.String(20), nullable=False)  # onboarding / review / external
    status = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(300))


class ValidationResult(Base):
    __tablename__ = "validation_results"
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    record_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"), nullable=True, index=True)
    rule = db.Column(db.String(40), nullable=False)
    category = db.Column(db.String(30), nullable=False)
    severity = db.Column(db.String(10), nullable=False)  # error / warning / info
    reason = db.Column(db.String(400), nullable=False)
    recommended_action = db.Column(db.String(300), nullable=False)
    record = db.relationship("StudentAcademicRecord")


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"
    __table_args__ = (db.UniqueConstraint("record_a_id", "record_b_id", "match_type"),)
    record_a_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"), nullable=False)
    record_b_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"), nullable=False)
    match_type = db.Column(db.String(40), nullable=False)
    confidence = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default="open", nullable=False)  # open/confirmed/dismissed
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    review_note = db.Column(db.String(300))
    record_a = db.relationship("StudentAcademicRecord", foreign_keys=[record_a_id])
    record_b = db.relationship("StudentAcademicRecord", foreign_keys=[record_b_id])


class AnomalyAlert(Base):
    __tablename__ = "anomaly_alerts"
    __table_args__ = (db.UniqueConstraint("institution_id", "academic_year_id", "anomaly_type", "scope"),)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)
    anomaly_type = db.Column(db.String(40), nullable=False)
    scope = db.Column(db.String(80), default="", nullable=False)
    severity = db.Column(db.String(10), nullable=False)
    explanation = db.Column(db.String(500), nullable=False)
    review_status = db.Column(db.String(20), default="open", nullable=False)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    review_note = db.Column(db.String(300))
    institution = db.relationship("Institution")
    academic_year = db.relationship("AcademicYear")


class InstitutionSubmission(Base):
    __tablename__ = "institution_submissions"
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    submitted_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    total_records = db.Column(db.Integer, default=0)
    submitted_records = db.Column(db.Integer, default=0)
    held_back_records = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="submitted", nullable=False)
    institution = db.relationship("Institution")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    user_role = db.Column(db.String(20))
    action = db.Column(db.String(60), nullable=False, index=True)
    entity = db.Column(db.String(40))
    entity_id = db.Column(db.Integer)
    detail = db.Column(db.String(400))
    ip_address = db.Column(db.String(45))


class Notification(Base):
    __tablename__ = "notifications"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    body = db.Column(db.String(400))
    is_read = db.Column(db.Boolean, default=False, nullable=False)


class CorrectionRequest(Base):
    __tablename__ = "correction_requests"
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    record_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"), nullable=False)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False, index=True)
    field_name = db.Column(db.String(60), nullable=False)
    requested_value = db.Column(db.String(200), nullable=False)
    reason = db.Column(db.String(400))
    status = db.Column(db.String(12), default="open", nullable=False)
    resolution_note = db.Column(db.String(300))
    resolved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    student = db.relationship("Student")


class CertificateRecord(Base):
    __tablename__ = "certificate_records"
    record_id = db.Column(db.Integer, db.ForeignKey("student_academic_records.id"), nullable=False, index=True)
    reference = db.Column(db.String(30), unique=True, nullable=False)
    issued_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    kind = db.Column(db.String(20), default="certificate")
    record = db.relationship("StudentAcademicRecord")


class ExternalVerificationLog(Base):
    __tablename__ = "external_verification_logs"
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    requester_role = db.Column(db.String(20))
    reference = db.Column(db.String(30), nullable=False)
    outcome = db.Column(db.String(30), nullable=False)
    ip_address = db.Column(db.String(45))
