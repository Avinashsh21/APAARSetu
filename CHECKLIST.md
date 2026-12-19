# Development checklist
| Module | Built | Tested |
|---|---|---|
| Auth (3 portals, register, refresh, logout, forgot/reset) | yes | API tests |
| Student onboarding, consent history, mock APAAR, dashboard | yes | API tests; UI compiled, not click-tested |
| Institution: dashboard, CRUD, bulk upload, intake, submissions, corrections, certificate | yes | API tests |
| Validation engine + explainable results | yes | API tests |
| Anomaly detection (rule-based) | yes | API tests |
| AICTE: dashboard, institutions, monitoring, queue, duplicates, anomalies, reports, audit | yes | API tests |
| Verification (public minimal + authorised) + QR/PDF | yes | API tests |
| MySQL | schema/migration generated | NOT run against MySQL here (tested on SQLite) |
| Frontend tests (Vitest/Playwright) | PENDING | — |
| Optional ML anomaly model | PENDING | — |
| Employer UI (API exists) | PENDING | — |
