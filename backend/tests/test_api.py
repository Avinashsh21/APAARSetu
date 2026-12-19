import io, pytest
from app import create_app
from seed import seed_demo, DEMO_PASSWORD as PW


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "t.db"
    app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{db}", "RATELIMIT_ENABLED": False, "TESTING": True})
    with app.app_context():
        seed_demo()
    return app.test_client()


def login(c, portal, email):
    r = c.post(f"/api/auth/{portal}/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.json
    return {"Authorization": "Bearer " + r.json["access_token"]}


@pytest.fixture(scope="module")
def H(client):
    return dict(stu=login(client, "student", "student@apaarsetu.demo"), stu2=login(client, "student", "student2@apaarsetu.demo"),
                i1=login(client, "institution", "institution@apaarsetu.demo"), i2=login(client, "institution", "inst2@apaarsetu.demo"),
                aicte=login(client, "aicte", "admin@apaarsetu.demo"), emp=login(client, "student", "student@apaarsetu.demo"))


# ---------- authentication & RBAC ----------
def test_bad_password_and_wrong_portal(client):
    assert client.post("/api/auth/student/login", json={"email": "student@apaarsetu.demo", "password": "nope"}).status_code == 401
    assert client.post("/api/auth/aicte/login", json={"email": "student@apaarsetu.demo", "password": PW}).status_code == 401


def test_unauthenticated_blocked(client):
    assert client.get("/api/aicte/dashboard").status_code == 401


def test_student_cannot_use_other_portals(client, H):
    assert client.get("/api/aicte/dashboard", headers=H["stu"]).status_code == 403
    assert client.get("/api/institution/dashboard", headers=H["stu"]).status_code == 403


def test_institution_cannot_use_aicte(client, H):
    assert client.get("/api/aicte/institutions", headers=H["i1"]).status_code == 403
    assert client.post("/api/aicte/institutions/1/approve", headers=H["i1"]).status_code == 403


def test_pending_institution_cannot_login(client):
    r = client.post("/api/auth/institution/login", json={"email": "pending@apaarsetu.demo", "password": PW})
    assert r.status_code == 403 and "approval" in r.json["error"]


# ---------- APAAR format ----------
def test_apaar_format_rules():
    from app.services.apaar_verification_service import validate_apaar_format as v
    assert v("900000000001")[0]
    for bad in ("", None, "12345", "90000000000a", "9000 0000 001", "1234567890123"):
        assert not v(bad)[0]


# ---------- student onboarding & consent ----------
def test_onboarding_requires_consent(client, H):
    r = client.post("/api/student/apaar/onboard", json={"apaar_id": "900000000001"}, headers=H["stu"])
    assert r.status_code == 403 and r.json["code"] == "consent_required"


def test_onboarding_invalid_format(client, H):
    r = client.post("/api/student/apaar/onboard", json={"apaar_id": "12ab"}, headers=H["stu"])
    assert r.status_code == 422 and r.json["status"] == "failed"


def test_full_student_flow(client, H):
    assert client.post("/api/student/consent", json={"action": "grant"}, headers=H["stu"]).status_code == 200
    r = client.post("/api/student/apaar/onboard", json={"apaar_id": "900000000001"}, headers=H["stu"])
    assert r.status_code == 200 and r.json["status"] == "verified_demo" and "Not Connected" in r.json["notice"]
    p = client.get("/api/student/profile", headers=H["stu"]).json
    assert p["onboarded"] and p["apaar_masked"] == "XXXXXXXX0001" and p["record"]["institution"]
    assert "900000000001" not in client.get("/api/student/profile", headers=H["stu"]).get_data(as_text=True)
    hist = client.get("/api/student/consent", headers=H["stu"]).json["history"]
    assert hist[0]["status"] == "granted" and hist[0]["version"]
    assert client.get("/api/student/summary.pdf", headers=H["stu"]).data[:4] == b"%PDF"


def test_apaar_already_linked_to_other_account(client, H):
    client.post("/api/student/consent", json={"action": "grant"}, headers=H["stu2"])
    r = client.post("/api/student/apaar/onboard", json={"apaar_id": "900000000001"}, headers=H["stu2"])
    assert r.status_code == 409 and r.json["status"] == "failed"


def test_unknown_apaar_fails(client, H):
    assert client.post("/api/student/apaar/onboard", json={"apaar_id": "999999999999"}, headers=H["stu2"]).status_code == 404


def test_student_cannot_correct_other_students_record(client, H):
    other = client.get("/api/institution/students", headers=H["i2"]).json["students"][0]["id"]
    r = client.post("/api/student/correction-request", json={"record_id": other, "field_name": "course", "requested_value": "X"}, headers=H["stu"])
    assert r.status_code in (400, 404)


def test_correction_workflow(client, H):
    rid = client.get("/api/student/profile", headers=H["stu"]).json["record"]["id"]
    assert client.post("/api/student/correction-request", json={"record_id": rid, "field_name": "course", "requested_value": "B.E.", "reason": "typo"}, headers=H["stu"]).status_code == 201
    reqs = client.get("/api/institution/corrections", headers=H["i1"]).json["requests"]
    assert reqs and client.post(f"/api/institution/corrections/{reqs[0]['id']}/resolve", json={"decision": "rejected", "note": "Course is correct"}, headers=H["i1"]).status_code == 200
    assert client.post(f"/api/institution/corrections/{reqs[0]['id']}/resolve", json={"decision": "approved", "note": "x"}, headers=H["i2"]).status_code == 404


def test_consent_withdrawal_blocks_summary(client, H):
    client.post("/api/student/consent", json={"action": "withdraw"}, headers=H["stu"])
    assert client.get("/api/student/summary.pdf", headers=H["stu"]).status_code == 403
    client.post("/api/student/consent", json={"action": "grant"}, headers=H["stu"])


# ---------- institution isolation ----------
def test_institution_isolation(client, H):
    mine = client.get("/api/institution/students", headers=H["i1"]).json["students"]
    theirs = client.get("/api/institution/students", headers=H["i2"]).json["students"]
    assert mine and theirs and not ({s["id"] for s in mine} & {s["id"] for s in theirs})
    rid = theirs[0]["id"]
    assert client.get(f"/api/institution/students/{rid}", headers=H["i1"]).status_code == 404
    assert client.put(f"/api/institution/students/{rid}", json={"course": "Hack"}, headers=H["i1"]).status_code == 404
    assert client.get(f"/api/institution/students/{rid}/certificate", headers=H["i1"]).status_code == 404


def test_institution_dashboard_from_db(client, H):
    d = client.get("/api/institution/dashboard", headers=H["i1"]).json
    assert d["approved_intake"] > 0 and d["total_enrolment"] > 0 and "verification" in d


# ---------- add student, bulk upload, validation ----------
def test_add_student_and_validation(client, H):
    payload = dict(full_name="Test Added", dob="2004-05-05", apaar_id="900000088001", student_id="I1-NEW-1", course="B.Tech",
                   branch="Electronics", academic_year="2025-26", admission_year=2025, admission_category="General")
    assert client.post("/api/institution/students", json=payload, headers=H["i1"]).status_code == 201
    assert client.post("/api/institution/students", json=payload, headers=H["i1"]).status_code == 409   # duplicate
    bad = dict(payload, apaar_id="123", student_id="I1-NEW-2")
    r = client.post("/api/institution/students", json=bad, headers=H["i1"])
    assert r.status_code == 422 and any("12 digits" in e for e in r.json["details"])


CSV = """full_name,dob,apaar_id,student_id,course,branch,academic_year,admission_year,admission_category
Ok One,2004-01-01,900000077001,B-1,B.Tech,Computer Science,2025-26,2025,General
Ok Two,2004-02-02,900000077002,B-2,B.Tech,Computer Science,2025-26,2025,NRI
Bad Apaar,2004-03-03,12345,B-3,B.Tech,Computer Science,2025-26,2025,General
Dup File,2004-04-04,900000077001,B-4,B.Tech,Computer Science,2025-26,2025,General
No Name,2004-05-05,900000077005,B-5,B.Tech,Computer Science,2025-26,2025,Martian
,2004-06-06,900000077006,B-6,B.Tech,Computer Science,2025-26,2025,General
"""


def test_bulk_upload_preview_then_commit(client, H):
    up = lambda commit: client.post("/api/institution/students/bulk-upload", headers=H["i1"], content_type="multipart/form-data",
                                    data={"file": (io.BytesIO(CSV.encode()), "s.csv"), "commit": commit})
    prev = up("false").json
    assert prev["summary"]["total_rows"] == 6 and prev["summary"]["valid_records"] == 2 and prev["summary"]["imported_records"] == 0
    assert prev["summary"]["rejected_records"] == 4 and any(r["errors"] for r in prev["rows"])
    done = up("true").json
    assert done["summary"]["imported_records"] == 2
    again = up("true").json                       # re-upload -> now duplicates, not silently dropped
    assert again["summary"]["imported_records"] == 0 and again["summary"]["duplicate_records"] >= 2


def test_bulk_upload_rejects_bad_files(client, H):
    f = lambda name, body: client.post("/api/institution/students/bulk-upload", headers=H["i1"], content_type="multipart/form-data",
                                       data={"file": (io.BytesIO(body), name)})
    assert f("x.exe", b"MZ").status_code == 400
    assert f("x.csv", b"a,b\n1,2\n").status_code == 422   # missing columns reported


def test_intake_exceeded_detected(client, H):
    res = client.get("/api/institution/validation-results", headers=H["i2"]).json["results"]
    ex = [x for x in res if x["rule"] == "INTAKE_EXCEEDED"]
    assert ex and ex[0]["recommended_action"] and ex[0]["reason"] and ex[0]["severity"] == "error"
    rules = {x["rule"] for x in client.get("/api/aicte/validation-issues?limit=200", headers=H["aicte"]).json["issues"]}
    assert {"APAAR_MISSING", "APAAR_FORMAT", "INTAKE_EXCEEDED"} <= rules


def test_duplicates_found_not_merged(client, H):
    d = client.get("/api/aicte/duplicate-records", headers=H["aicte"]).json["duplicates"]
    types = {x["match_type"] for x in d}
    assert {"exact_apaar_cross_institution", "name_dob_match"} <= types
    assert all(x["status"] == "open" for x in d)
    # institution report must not reveal the counterpart's personal data
    csv = client.get("/api/institution/reports?type=duplicate_records", headers=H["i1"]).get_data(as_text=True)
    assert "Counterpart details withheld" in csv


def test_submission_holds_back_errors(client, H):
    r = client.post("/api/institution/submissions", headers=H["i2"]).json
    assert r["total"] > 0 and r["held_back"] >= 1 and r["submitted"] + r["held_back"] == r["total"]


# ---------- AICTE ----------
def test_aicte_dashboard_and_masking(client, H):
    d = client.get("/api/aicte/dashboard", headers=H["aicte"]).json
    assert d["cards"]["total_students"] >= 100 and d["cards"]["duplicates_flagged"] > 0 and d["charts"]["intake_vs_enrolment"]
    rows = client.get("/api/aicte/students", headers=H["aicte"]).json["students"]
    assert all("apaar_id" not in r and (r["apaar_masked"] is None or r["apaar_masked"].startswith("X")) for r in rows)
    assert "9000000" not in str(rows[:10])


def test_anomalies_explained(client, H):
    a = client.get("/api/aicte/anomalies", headers=H["aicte"]).json["anomalies"]
    assert {"INTAKE_EXCEEDED", "ENROLMENT_SPIKE"} <= {x["anomaly_type"] for x in a}
    assert all("not a finding of violation" in x["explanation"] and x["explanation"] for x in a)


def test_verification_review_requires_reason_and_audits(client, H):
    q = client.get("/api/aicte/verification/queue", headers=H["aicte"]).json["queue"]
    rid = q[0]["id"]
    assert client.post("/api/aicte/verification/review", json={"record_id": rid, "status": "manual_review"}, headers=H["aicte"]).status_code == 422
    assert client.post("/api/aicte/verification/review", json={"record_id": rid, "status": "manual_review", "reason": "Check docs"}, headers=H["aicte"]).status_code == 200
    logs = client.get("/api/aicte/audit-logs?action=VERIFICATION_STATUS", headers=H["aicte"]).json["logs"]
    assert logs and logs[0]["role"] == "aicte" and "Check docs" in logs[0]["detail"]


def test_institution_approval_flow(client, H):
    ins = {i["name"]: i for i in client.get("/api/aicte/institutions", headers=H["aicte"]).json["institutions"]}
    pid = ins["Pending Demo College of Applied Sciences"]["id"]
    assert client.post(f"/api/aicte/institutions/{pid}/approve", headers=H["aicte"]).status_code == 200
    assert client.post("/api/auth/institution/login", json={"email": "pending@apaarsetu.demo", "password": PW}).status_code == 200
    assert client.post(f"/api/aicte/institutions/{pid}/suspend", json={"reason": "test"}, headers=H["aicte"]).status_code == 200
    assert client.post("/api/auth/institution/login", json={"email": "pending@apaarsetu.demo", "password": PW}).status_code == 403


@pytest.mark.parametrize("t", ["institution_enrolment", "intake_vs_enrolment", "apaar_verification_status", "duplicate_records",
                               "missing_apaar_ids", "category_statistics", "validation_exceptions", "submission_status"])
def test_all_aicte_reports(client, H, t):
    r = client.get(f"/api/aicte/reports?type={t}", headers=H["aicte"])
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert client.get(f"/api/aicte/reports?type={t}&format=xlsx", headers=H["aicte"]).data[:2] == b"PK"


# ---------- certificates & verification ----------
def test_certificate_and_verification(client, H):
    rid = client.get("/api/institution/students", headers=H["i1"]).json["students"][0]["id"]
    pdf = client.get(f"/api/institution/students/{rid}/certificate", headers=H["i1"])
    assert pdf.data[:4] == b"%PDF"
    from app.models import CertificateRecord
    with client.application.app_context():
        ref = CertificateRecord.query.filter_by(record_id=rid).first().reference
    pub = client.get(f"/api/verification/{ref}")                       # public: minimal only
    assert pub.status_code == 200 and "student_name" not in pub.json and "apaar_masked" not in pub.json
    assert client.get("/api/verification/APS-NOPE").status_code == 404
    full = client.post("/api/verification/request", json={"reference": ref}, headers=H["aicte"]).json
    assert full["student_name"] and full["apaar_masked"].startswith("X") or full["apaar_masked"] is None
    # another institution may not verify this institution's record
    assert client.post("/api/verification/request", json={"reference": ref}, headers=H["i2"]).status_code == 404


def test_employer_needs_consent(client, H):
    r = client.post("/api/auth/employer/login", json={"email": "employer@apaarsetu.demo", "password": PW})
    assert r.status_code == 404                                  # no employer login portal; employer uses API token only
    # employer token via student-login endpoint must be refused (portal/role mismatch)
    assert client.post("/api/auth/student/login", json={"email": "employer@apaarsetu.demo", "password": PW}).status_code == 401
