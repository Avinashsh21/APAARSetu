"""Demo seed. ALL DATA IS SYNTHETIC. Run:  python seed.py   (drops & recreates all tables)"""
import random
from datetime import date
from app import create_app
from app.extensions import db
from app.models import (Role, User, Institution, InstitutionAdmin, AcademicYear, InstitutionIntake, Student,
                        StudentAcademicRecord as Rec, InstitutionSubmission, Notification)
from app.routes.auth import hash_pw
from app.services.validation_engine import run_validation
from app.services.anomaly_service import run_anomaly_detection

DEMO_PASSWORD = "Demo@12345"   # LOCAL DEMONSTRATION ONLY
FIRST = ["Aarav", "Diya", "Vihaan", "Anaya", "Reyansh", "Myra", "Kabir", "Ira", "Arjun", "Saanvi", "Rohan", "Navya", "Ishaan", "Tara", "Dev", "Meera", "Karan", "Riya", "Neel", "Pooja"]
LAST = ["Demokar", "Samplekar", "Mockwal", "Testani", "Synthwal", "Fictiva", "Placeholdar", "Exemplar"]
INSTS = [
    ("1-DEMO0001", "Aryabhata Demo Institute of Technology", "Karnataka", "Bengaluru Urban", "Engineering", "institution@apaarsetu.demo"),
    ("1-DEMO0002", "Nalanda Mock College of Engineering", "Maharashtra", "Pune", "Engineering", "inst2@apaarsetu.demo"),
    ("1-DEMO0003", "Takshashila Sample School of Management", "Delhi", "New Delhi", "Management", "inst3@apaarsetu.demo"),
    ("1-DEMO0004", "Vikram Test Institute of Computing", "Tamil Nadu", "Chennai", "Engineering", "inst4@apaarsetu.demo"),
    ("1-DEMO0005", "Saraswati Synthetic Institute of Technology", "Uttar Pradesh", "Lucknow", "Technology", "inst5@apaarsetu.demo"),
]
# (inst#, course, branch, year, approved intake, supernumerary seats, {category: count})
PLAN = [
    (1, "B.Tech", "Computer Science", "2025-26", 12, 2, {"General": 9, "NRI": 1, "OCI": 1, "Foreign National": 1}),
    (1, "B.Tech", "Electronics", "2025-26", 8, 1, {"General": 6, "Supernumerary": 1}),
    (1, "B.Tech", "Computer Science", "2024-25", 12, 2, {"General": 11}),
    (2, "B.Tech", "Mechanical", "2025-26", 8, 1, {"General": 9, "NRI": 2}),                      # exceeds intake
    (2, "B.Tech", "Civil", "2025-26", 10, 1, {"General": 8}),
    (2, "B.Tech", "Mechanical", "2024-25", 8, 1, {"General": 7}),
    (3, "PGDM", "Management", "2025-26", 20, 2, {"General": 14, "NRI": 2, "Foreign National": 3}),  # FN above supernumerary seats
    (3, "PGDM", "Management", "2024-25", 10, 2, {"General": 7}),                                 # enrolment spike
    (4, "B.Tech", "Computer Science", "2025-26", 10, 1, {"General": 8, "OCI": 1}),
    (4, "MCA", "Computer Applications", "2025-26", 6, 0, {"General": 5}),
    (4, "B.Tech", "Computer Science", "2023-24", 10, 1, {"General": 9}),
    (5, "B.Tech", "Information Technology", "2025-26", 10, 1, {"General": 8, "NRI": 1}),
    (5, "B.Tech", "Information Technology", "2024-25", 10, 1, {"General": 9}),
]


def seed_demo(reset=True):
    rnd = random.Random(2026)
    if reset:
        db.drop_all()
    db.create_all()
    roles = {n: Role(name=n) for n in ("student", "institution", "aicte", "employer")}
    db.session.add_all(roles.values()); db.session.flush()
    pw = hash_pw(DEMO_PASSWORD)

    def user(email, name, role, mobile=None):
        u = User(email=email, full_name=name, role_id=roles[role].id, password_hash=pw, mobile=mobile)
        db.session.add(u); db.session.flush(); return u

    admin = user("admin@apaarsetu.demo", "AICTE Demo Administrator", "aicte")
    user("employer@apaarsetu.demo", "Demo Employer Verifier", "employer")
    insts = {}
    for n, (aid, name, state, dist, typ, email) in enumerate(INSTS, 1):
        i = Institution(aicte_id=aid, name=name, state=state, district=dist, inst_type=typ, approval_status="approved",
                        address=f"{n} Synthetic Campus Road, {dist}", contact_email=email, contact_phone=f"90000000{n:02d}", admin_name=f"Demo Registrar {n}")
        db.session.add(i); db.session.flush(); insts[n] = i
        u = user(email, f"Demo Registrar {n}", "institution", f"90000010{n:02d}")
        db.session.add(InstitutionAdmin(user_id=u.id, institution_id=i.id))
    pend = Institution(aicte_id="1-DEMO0006", name="Pending Demo College of Applied Sciences", state="Kerala", district="Kochi", inst_type="Technology",
                       approval_status="pending", contact_email="pending@apaarsetu.demo", admin_name="Pending Registrar")
    db.session.add(pend); db.session.flush()
    db.session.add(InstitutionAdmin(user_id=user("pending@apaarsetu.demo", "Pending Registrar", "institution").id, institution_id=pend.id))

    years = {}
    for lbl in ("2023-24", "2024-25", "2025-26"):
        years[lbl] = AcademicYear(label=lbl); db.session.add(years[lbl])
    db.session.flush()

    user("student@apaarsetu.demo", "Aarav Demokar", "student", "9100000001")
    user("student2@apaarsetu.demo", "Diya Samplekar", "student", "9100000002")

    n, recs = 0, []
    for inst_no, course, branch, ylabel, intake, sup, cats in PLAN:
        db.session.add(InstitutionIntake(institution_id=insts[inst_no].id, academic_year_id=years[ylabel].id, course=course, branch=branch,
                                         approved_intake=intake, supernumerary_seats=sup))
        ystart = int(ylabel[:4])
        for cat, cnt in cats.items():
            for _ in range(cnt):
                n += 1
                name = "Aarav Demokar" if n == 1 else f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"
                s = Student(apaar_id=f"9000000{n:05d}", full_name=name, dob=date(rnd.randint(2002, 2007), rnd.randint(1, 12), rnd.randint(1, 28)),
                            gender=rnd.choice(["Male", "Female"]), email=f"student{n}@demo.apaarsetu.test", mobile=f"92000{n:05d}")
                db.session.add(s); db.session.flush()
                vs = "pending" if n == 1 else rnd.choices(["verified_demo", "pending", "manual_review"], [0.62, 0.30, 0.08])[0]
                r = Rec(student_id=s.id, institution_id=insts[inst_no].id, academic_year_id=years[ylabel].id,
                        student_code=f"I{inst_no}-{course[:2].upper()}{branch[:3].upper()}-{n:04d}", course=course, branch=branch,
                        admission_year=ystart, semester=rnd.randint(1, 2) if ystart == 2025 else rnd.randint(3, 6),
                        admission_date=date(ystart, rnd.randint(6, 9), rnd.randint(1, 28)), admission_category=cat,
                        nri_category="NRI Sponsored" if cat == "NRI" else None, oci_status=cat == "OCI", fn_status=cat == "Foreign National",
                        verification_status=vs)
                db.session.add(r); db.session.flush(); recs.append(r)

    # ---- deliberate data-quality scenarios (for the demo) ----
    inst2 = [r for r in recs if r.institution_id == insts[2].id]
    inst3 = [r for r in recs if r.institution_id == insts[3].id]
    inst5 = [r for r in recs if r.institution_id == insts[5].id]
    for r in (inst2[3], inst3[5], inst5[2]):               # missing APAAR IDs
        r.student.apaar_id = None
    for r, bad in ((inst2[5], "12345"), (inst3[8], "90000A000123"), (inst5[6], "9000000123")):   # invalid formats
        r.student.apaar_id = bad
    def extra(student, inst_no, course, branch, ylabel, code):
        r = Rec(student_id=student.id, institution_id=insts[inst_no].id, academic_year_id=years[ylabel].id, student_code=code, course=course,
                branch=branch, admission_year=int(ylabel[:4]), semester=1, admission_date=date(int(ylabel[:4]), 8, 5),
                admission_category="General", verification_status="pending")
        db.session.add(r); db.session.flush(); return r
    i4 = [r for r in recs if r.institution_id == insts[4].id and r.academic_year_id == years["2025-26"].id]
    i1e = [r for r in recs if r.institution_id == insts[1].id and r.branch == "Electronics"]
    extra(i4[0].student, 5, "B.Tech", "Information Technology", "2025-26", "I5-XDUP-0001")        # same APAAR at two institutions
    extra(i1e[0].student, 2, "B.Tech", "Civil", "2025-26", "I2-XDUP-0002")
    for src, inst_no, code, apaar in ((i4[-1], 3, "I3-NDUP-0001", None), (i1e[1], 1, "I1-NDUP-0002", "900000099991")):   # same name+DOB, different identity row
        s = Student(apaar_id=apaar, full_name=src.student.full_name.upper(), dob=src.student.dob, email=None)
        db.session.add(s); db.session.flush()
        extra(s, inst_no, "PGDM" if inst_no == 3 else "B.Tech", "Management" if inst_no == 3 else "Electronics", "2025-26", code)

    # Institutions 4 and 5 have already submitted (clean) records
    for k in (4, 5):
        cnt = 0
        for r in Rec.query.filter_by(institution_id=insts[k].id):
            r.submission_status = "submitted"; cnt += 1
        db.session.add(InstitutionSubmission(institution_id=insts[k].id, submitted_by=User.query.filter_by(email=INSTS[k - 1][5]).one().id,
                                             total_records=cnt, submitted_records=cnt, held_back_records=0))
    for u in User.query.all():
        db.session.add(Notification(user_id=u.id, title="Welcome to APAARSetu (demo)", body="All data in this environment is synthetic."))
    db.session.commit()
    run_validation(); run_anomaly_detection()
    return admin


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_demo()
        print(f"Seeded {Student.query.count()} students / {Rec.query.count()} records / {Institution.query.count()} institutions.")
        print(f"Demo password (LOCAL ONLY): {DEMO_PASSWORD}")
