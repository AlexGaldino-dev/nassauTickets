from flask import Blueprint, jsonify
from flask_swagger_ui import get_swaggerui_blueprint

from ..openapi import construir_spec
from .atendimento import bp as atendimento_bp
from .auth import bp as auth_bp
from .gestao import bp as gestao_bp
from .publico import bp as publico_bp
from .relatorios import bp as relatorios_bp
from .saude import bp as saude_bp

V1 = "/api/v1"


def register_blueprints(app):
    app.register_blueprint(saude_bp)
    app.register_blueprint(auth_bp, url_prefix=f"{V1}/auth")
    app.register_blueprint(publico_bp, url_prefix=V1)
    app.register_blueprint(atendimento_bp, url_prefix=f"{V1}/atendimentos")
    app.register_blueprint(gestao_bp, url_prefix=f"{V1}/gestao")
    app.register_blueprint(relatorios_bp, url_prefix=f"{V1}/relatorios")

    docs = Blueprint("docs", __name__)

    @docs.get(f"{V1}/openapi.json")
    def openapi():
        return jsonify(construir_spec())

    app.register_blueprint(docs)
    app.register_blueprint(get_swaggerui_blueprint("/api/docs", f"{V1}/openapi.json",
                                                   config={"app_name": "Lab - Controle de Atendimento"}),
                           url_prefix="/api/docs")
