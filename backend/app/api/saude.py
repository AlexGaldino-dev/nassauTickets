"""Health checks (liveness/readiness) para orquestradores e para o front end."""
from flask import Blueprint, jsonify
from sqlalchemy import text

from ..clock import clock
from ..extensions import db
from ..services.ticket_service import expediente_aberto

bp = Blueprint("saude", __name__)


@bp.get("/saude")
def liveness():
    return jsonify({"status": "ok", "hora_servidor": clock.now().isoformat()})


@bp.get("/saude/pronto")
def readiness():
    try:
        db.session.execute(text("SELECT 1"))
        banco = "ok"
    except Exception:
        db.session.rollback()
        banco = "indisponivel"
    corpo = {"status": "ok" if banco == "ok" else "degradado", "banco": banco,
             "expediente_aberto": expediente_aberto() if banco == "ok" else None}
    resp = jsonify(corpo)
    resp.status_code = 200 if banco == "ok" else 503
    if banco != "ok":
        resp.headers["Retry-After"] = "5"
    return resp
