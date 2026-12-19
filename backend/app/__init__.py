from flask import Flask, jsonify
from .config import Config
from .extensions import db, migrate, jwt, cors, limiter


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)
    db.init_app(app); migrate.init_app(app, db); jwt.init_app(app); limiter.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from . import models  # noqa: F401
    from .routes import auth, student, institution, aicte, verification, common
    for m in (auth, student, institution, aicte, verification, common):
        app.register_blueprint(m.bp)

    @app.after_request
    def secure_headers(resp):
        resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                             "Cache-Control": "no-store"})
        return resp

    @app.errorhandler(404)
    def nf(_e): return jsonify(error="Not found"), 404

    @app.errorhandler(413)
    def big(_e): return jsonify(error="File too large (max 5 MB)"), 413

    @app.errorhandler(429)
    def rate(_e): return jsonify(error="Too many requests. Please wait and retry."), 429

    @app.errorhandler(500)
    def err(_e): return jsonify(error="Something went wrong. Please try again."), 500   # no stack traces leaked

    @jwt.unauthorized_loader
    def _u(_m): return jsonify(error="Authentication required"), 401

    @jwt.invalid_token_loader
    def _i(_m): return jsonify(error="Invalid token"), 401

    @jwt.expired_token_loader
    def _e(_h, _p): return jsonify(error="Session expired"), 401

    return app
