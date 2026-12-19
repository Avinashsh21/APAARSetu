# Architecture
Browser (React + TS + Vite + Tailwind) → `/api` (Vite proxy / Nginx) → Flask REST API → SQLAlchemy → MySQL 8.

Flow: Institution → upload (CSV/XLSX/form) → validation engine → submission → AICTE repository → analytics/anomalies → authorised verification.

Backend layout: `routes/` (auth, student, institution, aicte, verification, common), `services/` (apaar_verification_service [adapter + MOCK provider], validation_engine, anomaly_service, record_service, certificate_service, report_service), `middleware/auth.py` (role + ownership guards), `models.py` (19 tables), `config/` (policy settings).

Policies (assumptions, all in `config/__init__.py`): General+NRI consume approved intake; Supernumerary/OCI/Foreign National are counted against supernumerary seats and never silently added to intake; one identity row per APAAR ID, a second institution's record with the same ID is flagged "cross-institution" (never merged); suspected duplicates require human review; anomalies are review prompts, not findings. No ML model is included (rule-based only).
APAAR: format check ≠ internal match ≠ mock verification ≠ authoritative verification. Only a future authorised provider may be called "official".
