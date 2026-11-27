from flask import Blueprint, current_app, g, jsonify

from ..security import autenticado, autenticar, emitir_token
from .helpers import corpo_json, texto

bp = Blueprint("auth", __name__)


@bp.post("/login")
def login():
    d = corpo_json()
    user = autenticar(texto(d, "login", 3, 50), texto(d, "senha", 1, 128, strip=False))
    return jsonify({"access_token": emitir_token(user), "token_type": "Bearer",
                    "expires_in": current_app.config["JWT_EXPIRES_MINUTES"] * 60, "usuario": user.to_dict()})


@bp.get("/me")
@autenticado()
def me():
    return jsonify(g.usuario.to_dict())
