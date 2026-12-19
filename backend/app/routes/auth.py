import re, secrets, hashlib
from datetime import timedelta
import bcrypt
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (create_access_token, create_refresh_token, jwt_required, get_jwt, get_jwt_identity)
from ..extensions import db, limiter, jwt, BLOCKLIST
from ..models import User, Role, Institution, InstitutionAdmin, Student, StudentConsent
from ..utils.helpers import audit
from ..models import now

bp = Blueprint("auth", __name__, url_prefix="/api/auth")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_pw(p): return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()
def check_pw(p, h): return bcrypt.checkpw(p.encode(), h.encode())


def strong(p): return bool(p) and len(p) >= 8 and re.search(r"[A-Za-z]", p) and re.search(r"\d", p)


@jwt.token_in_blocklist_loader
def _blocked(_h, payload): return payload["jti"] in BLOCKLIST


def _tokens(user):
    claims = {"role": user.role.name}
    return dict(access_token=create_access_token(identity=str(user.id), additional_claims=claims),
                refresh_token=create_refresh_token(identity=str(user.id), additional_claims=claims),
                user=dict(id=user.id, name=user.full_name, email=user.email, role=user.role.name))


def _login(role):
    d = request.get_json(silent=True) or {}
    ident, pw = (d.get("email") or d.get("identifier") or "").strip().lower(), d.get("password") or ""
    user = User.query.filter((User.email == ident) | (User.mobile == ident)).first()
    # same message for every failure -> no account enumeration
    if not user or user.role.name != role or not check_pw(pw, user.password_hash):
        audit(user, "LOGIN_FAILED", "user", getattr(user, "id", None), f"portal={role}"); db.session.commit()
        return jsonify(error="Invalid credentials"), 401
    if not user.is_active:
        return jsonify(error="This account is disabled"), 403
    if role == "institution":
        link = InstitutionAdmin.query.filter_by(user_id=user.id).first()
        inst = db.session.get(Institution, link.institution_id) if link else None
        if not inst or inst.approval_status != "approved":
            return jsonify(error=f"Institution registration is {inst.approval_status if inst else 'incomplete'}; AICTE approval required"), 403
        if not inst.is_active:
            return jsonify(error="Institution account is suspended"), 403
    user.last_login_at = now(); audit(user, "LOGIN", "user", user.id, f"portal={role}"); db.session.commit()
    return jsonify(_tokens(user))


@bp.post("/student/login")
@limiter.limit("10 per minute")
def student_login(): return _login("student")


@bp.post("/institution/login")
@limiter.limit("10 per minute")
def institution_login(): return _login("institution")


@bp.post("/aicte/login")
@limiter.limit("10 per minute")
def aicte_login(): return _login("aicte")


@bp.post("/register")
@limiter.limit("5 per minute")
def register():
    d = request.get_json(silent=True) or {}
    role, email = d.get("role"), (d.get("email") or "").strip().lower()
    if role not in ("student", "institution"):
        return jsonify(error="Only student or institution self-registration is allowed"), 400
    if not EMAIL_RE.match(email): return jsonify(error="Valid email required"), 422
    if not (d.get("full_name") or "").strip(): return jsonify(error="Full name required"), 422
    if not strong(d.get("password")): return jsonify(error="Password needs 8+ characters with letters and digits"), 422
    mobile = (d.get("mobile") or "").strip() or None
    if mobile and not re.match(r"^\d{10}$", mobile): return jsonify(error="Mobile must be 10 digits"), 422
    if User.query.filter((User.email == email) | ((User.mobile == mobile) if mobile else False)).first():
        return jsonify(error="An account with these details already exists"), 409
    u = User(email=email, mobile=mobile, full_name=d["full_name"].strip(), password_hash=hash_pw(d["password"]),
             role_id=Role.query.filter_by(name=role).one().id)
    db.session.add(u); db.session.flush()
    if role == "institution":
        need = ["aicte_id", "institution_name", "state", "district", "inst_type"]
        if any(not (d.get(k) or "").strip() for k in need): db.session.rollback(); return jsonify(error="Institution details incomplete: " + ", ".join(need)), 422
        if Institution.query.filter_by(aicte_id=d["aicte_id"].strip()).first(): db.session.rollback(); return jsonify(error="AICTE ID already registered"), 409
        inst = Institution(aicte_id=d["aicte_id"].strip(), name=d["institution_name"].strip(), state=d["state"], district=d["district"],
                           address=d.get("address"), inst_type=d["inst_type"], approval_status="pending",
                           contact_email=email, contact_phone=mobile, admin_name=u.full_name)
        db.session.add(inst); db.session.flush()
        db.session.add(InstitutionAdmin(user_id=u.id, institution_id=inst.id))
    audit(u, "REGISTER", "user", u.id, f"role={role}"); db.session.commit()
    msg = "Registered. Awaiting AICTE approval before you can log in." if role == "institution" else "Registered. You can log in now."
    return jsonify(message=msg), 201


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    u = db.session.get(User, int(get_jwt_identity()))
    if not u or not u.is_active: return jsonify(error="Account unavailable"), 401
    return jsonify(access_token=create_access_token(identity=str(u.id), additional_claims={"role": u.role.name}))


@bp.post("/logout")
@jwt_required(verify_type=False)
def logout():
    BLOCKLIST.add(get_jwt()["jti"]); return jsonify(message="Logged out")


@bp.post("/forgot-password")
@limiter.limit("5 per minute")
def forgot():
    email = ((request.get_json(silent=True) or {}).get("email") or "").strip().lower()
    u = User.query.filter_by(email=email).first()
    out = {"message": "If the account exists, a reset link has been sent."}
    if u:
        token = secrets.token_urlsafe(24)
        u.reset_token_hash = hashlib.sha256(token.encode()).hexdigest(); u.reset_expires = now() + timedelta(minutes=15)
        audit(u, "PASSWORD_RESET_REQUESTED", "user", u.id); db.session.commit()
        if current_app.config["DEMO_MODE"]:  # no email server in the demo: token returned, clearly labelled
            out["demo_reset_token"] = token; out["demo_note"] = "DEMO ONLY: in production this token is emailed, never returned."
    return jsonify(out)


@bp.post("/reset-password")
@limiter.limit("5 per minute")
def reset():
    d = request.get_json(silent=True) or {}
    h = hashlib.sha256((d.get("token") or "").encode()).hexdigest()
    u = User.query.filter_by(reset_token_hash=h).first()
    if not u or not u.reset_expires or u.reset_expires < now(): return jsonify(error="Invalid or expired reset token"), 400
    if not strong(d.get("password")): return jsonify(error="Password needs 8+ characters with letters and digits"), 422
    u.password_hash = hash_pw(d["password"]); u.reset_token_hash = None; u.reset_expires = None
    audit(u, "PASSWORD_RESET", "user", u.id); db.session.commit()
    return jsonify(message="Password updated")
