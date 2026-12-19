# APAARSetu — SIH 2026 (SIH26263) · Team Visiion
Connecting Academic Identities. Enabling Trust. Empowering Digital Education.
All data is synthetic. **Demo Verification — Not Connected to the Official APAAR Database.**

## 1. Install (Windows 11, PowerShell, VS Code)
Needs Python 3.11+, Node 18+, Git. MySQL 8 is optional for a quick start (SQLite works).

## 2. Backend
```powershell
cd APAARSetu\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
```
### 3. Database — choose ONE
**A. Quick start (SQLite)**: no setup. Run `seed.py` below; it creates `backend\instance\apaarsetu.db`.

**B. MySQL 8** (project default). In MySQL Workbench run:
```sql
CREATE DATABASE apaarsetu CHARACTER SET utf8mb4;
CREATE USER 'apaarsetu_user'@'localhost' IDENTIFIED BY 'ChangeMe_123';
GRANT ALL ON apaarsetu.* TO 'apaarsetu_user'@'localhost';
```
Then:
```powershell
copy ..\.env.example .env          # edit JWT_SECRET_KEY; DATABASE_URL is already the MySQL URL
```
(Using SQLite instead? put `DATABASE_URL=sqlite:///apaarsetu.db` in `.env`, or skip `.env`.)

### 4. Seed and run
```powershell
python seed.py          # creates tables + synthetic data (drops existing tables!)
python run.py           # API on http://127.0.0.1:5000
```
## 5. Frontend (second terminal)
```powershell
cd APAARSetu\frontend
npm install
npm run dev             # http://localhost:5173
```
## 6. Demo accounts (password for ALL — local demo only: `Demo@12345`)
| Portal | Login |
|---|---|
| Student | student@apaarsetu.demo (APAAR to enter: `900000000001`) · student2@apaarsetu.demo |
| Institution | institution@apaarsetu.demo (Aryabhata Demo Institute) · inst2…inst5@apaarsetu.demo |
| AICTE | admin@apaarsetu.demo |
| Pending institution (AICTE can approve) | pending@apaarsetu.demo |
Re-run `python seed.py` to reset the demo.

## 7. Demo script
* **Student:** Student Login → enter `900000000001` → read consent, tick box, "I Agree" → demo verification → dashboard (masked APAAR, history, consent, corrections, PDF summary).
* **Institution:** Add student; Bulk Upload → download template, upload CSV, Preview, Import; Validation (explanations); Approved Intake; Submissions; Students → certificate icon (PDF with QR).
* **AICTE:** Dashboard filters/charts; Institutions (approve pending, flag/suspend); Duplicates; Anomalies; Verification Queue; Reports (CSV/XLSX); Audit Logs.
* **Security:** log in as student then open `/aicte` (redirected); Audit Logs show consent and views; APAAR IDs are masked.
* Public QR check: `/verify/<reference>` (shows only validity + institution).

## 8. Tests
```powershell
cd backend; python -m pytest -q
```
## 9. Docker (optional)
`docker compose up --build` → http://localhost:5173
## Troubleshooting
* `cryptography`/MySQL auth error → keep `cryptography` installed (in requirements).
* Frontend shows network error → backend must be running on port 5000.
* Port busy → stop the other process or change the port in `vite.config.ts`/`run.py`.
See `docs/`, `CHECKLIST.md` for what is implemented, tested and pending.
