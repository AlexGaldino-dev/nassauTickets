import sqlite3

from flask import Flask
from flask_cors import CORS
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .clock import clock
from .config import Config
from .errors import register_error_handlers
from .extensions import db, migrate
from .observability import init_observability
from .security import registrar_acesso


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(conn, _):
    if isinstance(conn, sqlite3.Connection):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    if app.config["APP_ENV"] == "production" and not app.config["JWT_SECRET_FROM_ENV"]:
        raise RuntimeError("JWT_SECRET_KEY é obrigatório em produção.")

    clock.configure(app.config["TIMEZONE_OFFSET_HOURS"])
    db.init_app(app)
    from . import models  # noqa: F401  (registra os modelos para o Alembic)
    migrate.init_app(app, db, directory="database/migrations")
    if app.config["CORS_ORIGINS"]:
        CORS(app, origins=app.config["CORS_ORIGINS"], allow_headers=["Authorization", "Content-Type"])

    init_observability(app)
    register_error_handlers(app)
    app.after_request(registrar_acesso)

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-store")
        from flask import request
        if request.path.startswith("/api/v1"):
            resp.headers.setdefault("Cache-Control", "no-store")
            resp.headers.setdefault("Content-Security-Policy", "default-src 'none'")
        return resp

    from .api import register_blueprints
    register_blueprints(app)
    from .cli import register_cli
    register_cli(app)
    return app
