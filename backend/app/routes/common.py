from flask import Blueprint, jsonify, g, request
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import Notification
from ..middleware.auth import role_required

bp = Blueprint("common", __name__, url_prefix="/api")


@bp.get("/health")
def health(): return jsonify(status="ok", service="APAARSetu API", demo=True)


@bp.get("/notifications")
@role_required("student", "institution", "aicte", "employer")
def notifications():
    rows = Notification.query.filter_by(user_id=g.user.id).order_by(Notification.id.desc()).limit(30).all()
    return jsonify(unread=sum(not n.is_read for n in rows), notifications=[dict(id=n.id, title=n.title, body=n.body, is_read=n.is_read,
                   timestamp=n.created_at.isoformat()) for n in rows])


@bp.post("/notifications/read")
@role_required("student", "institution", "aicte", "employer")
def mark_read():
    Notification.query.filter_by(user_id=g.user.id, is_read=False).update({"is_read": True}); db.session.commit()
    return jsonify(ok=True)
