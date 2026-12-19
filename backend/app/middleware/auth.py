from functools import wraps
from flask import jsonify, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from ..extensions import db
from ..models import User, InstitutionAdmin, Institution


def role_required(*roles):
    """Verifies JWT, loads the user fresh from the DB (so deactivation is immediate) and checks role."""
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            verify_jwt_in_request()
            user = db.session.get(User, int(get_jwt_identity()))
            if not user or not user.is_active:
                return jsonify(error="Account unavailable"), 401
            if user.role.name not in roles:
                return jsonify(error="You do not have permission to access this resource"), 403
            g.user = user
            return fn(*a, **kw)
        return wrapper
    return deco


def institution_of(user):
    link = InstitutionAdmin.query.filter_by(user_id=user.id).first()
    return db.session.get(Institution, link.institution_id) if link else None


def institution_required(fn):
    """Institution role + approved + not suspended. Sets g.inst."""
    @wraps(fn)
    @role_required("institution")
    def wrapper(*a, **kw):
        inst = institution_of(g.user)
        if not inst or inst.approval_status != "approved" or not inst.is_active:
            return jsonify(error="Institution is not approved or has been suspended"), 403
        g.inst = inst
        return fn(*a, **kw)
    return wrapper
