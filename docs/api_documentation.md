# API documentation

Base URL `http://127.0.0.1:5000`. All endpoints except login/register/health/public verification need `Authorization: Bearer <access_token>`.
Role is enforced server-side on every request; ownership is enforced in the query (e.g. an institution can only load its own records).

| Method | Path | Handler |
|---|---|---|
| GET | `/api/aicte/anomalies` | aicte.anomalies |
| POST | `/api/aicte/anomalies/<int:aid>/review` | aicte.anomaly_review |
| POST | `/api/aicte/anomalies/run` | aicte.anomalies_run |
| GET | `/api/aicte/audit-logs` | aicte.audit_logs |
| GET | `/api/aicte/dashboard` | aicte.dashboard |
| GET | `/api/aicte/duplicate-records` | aicte.duplicates |
| POST | `/api/aicte/duplicate-records/<int:mid>/review` | aicte.review_duplicate |
| GET | `/api/aicte/filters` | aicte.filters |
| GET | `/api/aicte/institutions` | aicte.institutions |
| POST | `/api/aicte/institutions/<int:iid>/<action>` | aicte.inst_action |
| POST | `/api/aicte/institutions/<int:iid>/approve` | aicte.approve |
| GET | `/api/aicte/reports` | aicte.reports |
| GET | `/api/aicte/students` | aicte.students |
| GET | `/api/aicte/students/<int:rid>` | aicte.student_detail |
| GET | `/api/aicte/submissions` | aicte.submissions |
| GET | `/api/aicte/validation-issues` | aicte.validation_issues |
| POST | `/api/aicte/validation/run` | aicte.revalidate_all |
| GET | `/api/aicte/verification/queue` | aicte.queue |
| POST | `/api/aicte/verification/review` | aicte.review |
| POST | `/api/auth/aicte/login` | auth.aicte_login |
| POST | `/api/auth/forgot-password` | auth.forgot |
| POST | `/api/auth/institution/login` | auth.institution_login |
| POST | `/api/auth/logout` | auth.logout |
| POST | `/api/auth/refresh` | auth.refresh |
| POST | `/api/auth/register` | auth.register |
| POST | `/api/auth/reset-password` | auth.reset |
| POST | `/api/auth/student/login` | auth.student_login |
| GET | `/api/health` | common.health |
| GET | `/api/institution/bulk-upload/template` | institution.template |
| GET | `/api/institution/corrections` | institution.corrections |
| POST | `/api/institution/corrections/<int:cid>/resolve` | institution.resolve_correction |
| GET | `/api/institution/dashboard` | institution.dashboard |
| GET | `/api/institution/intake` | institution.get_intake |
| PUT | `/api/institution/intake` | institution.put_intake |
| GET | `/api/institution/profile` | institution.profile |
| GET | `/api/institution/reports` | institution.reports |
| GET | `/api/institution/students` | institution.list_students |
| POST | `/api/institution/students` | institution.add_student |
| GET | `/api/institution/students/<int:rid>` | institution.get_student |
| PUT | `/api/institution/students/<int:rid>` | institution.update_student |
| GET | `/api/institution/students/<int:rid>/certificate` | institution.certificate |
| POST | `/api/institution/students/bulk-upload` | institution.bulk_upload |
| GET | `/api/institution/submissions` | institution.list_submissions |
| POST | `/api/institution/submissions` | institution.submit |
| GET | `/api/institution/validation-results` | institution.validation_results |
| POST | `/api/institution/validation/run` | institution.revalidate |
| GET | `/api/notifications` | common.notifications |
| POST | `/api/notifications/read` | common.mark_read |
| GET | `/api/student/academic-records` | student.academic_records |
| GET | `/api/student/access-history` | student.access_history |
| GET | `/api/student/apaar` | student.reveal_apaar |
| POST | `/api/student/apaar/onboard` | student.onboard |
| GET | `/api/student/consent` | student.consent_history |
| POST | `/api/student/consent` | student.set_consent |
| POST | `/api/student/correction-request` | student.correction_request |
| GET | `/api/student/correction-requests` | student.my_corrections |
| GET | `/api/student/notifications` | student.notifications |
| GET | `/api/student/profile` | student.profile |
| GET | `/api/student/summary.pdf` | student.summary_pdf |
| GET | `/api/student/verification-history` | student.verification_history |
| GET | `/api/verification/<reference>` | verification.public_lookup |
| GET | `/api/verification/history` | verification.history |
| POST | `/api/verification/request` | verification.request_verification |

## Conventions
- Errors: `{ "error": "message" }` (+ `details` list for validation). 401 unauthenticated, 403 wrong role/consent, 404 not found (also used for records you don't own), 409 conflict, 422 validation, 429 rate limited.
- Bulk upload: `POST /api/institution/students/bulk-upload` multipart `file` + `commit=false|true` (preview first, then commit).
- Reports: `GET /api/aicte/reports?type=<type>&format=csv|xlsx` (types: institution_enrolment, intake_vs_enrolment, apaar_verification_status, duplicate_records, missing_apaar_ids, category_statistics, validation_exceptions, submission_status).
- `GET /api/verification/<reference>` is public and returns only validity, institution and issue date.