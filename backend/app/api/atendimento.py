from flask import Blueprint, g, jsonify

from ..domain import ATENDENTE
from ..security import autenticado
from ..services import queue_service as q
from .helpers import booleano, corpo_json, inteiro

bp = Blueprint("atendimento", __name__)


@bp.post("/chamar-proximo")
@autenticado(ATENDENTE)
def chamar_proximo():
    t = q.chamar_proximo(g.usuario, inteiro(corpo_json(), "guiche"))
    if t is None:
        return jsonify({"senha": None, "mensagem": "Não há senhas aguardando."})
    return jsonify({"senha": t.interno()})


@bp.get("/atual")
@autenticado(ATENDENTE)
def atual():
    t = q.senha_atual(g.usuario)
    return jsonify({"senha": t.interno() if t else None})


@bp.post("/<int:senha_id>/chamar-novamente")
@autenticado(ATENDENTE)
def chamar_novamente(senha_id):
    return jsonify({"senha": q.chamar_novamente(g.usuario, senha_id).interno()})


@bp.post("/<int:senha_id>/iniciar")
@autenticado(ATENDENTE)
def iniciar(senha_id):
    return jsonify({"senha": q.iniciar_atendimento(g.usuario, senha_id).interno()})


@bp.post("/<int:senha_id>/encerrar")
@autenticado(ATENDENTE)
def encerrar(senha_id):
    simular = bool(booleano(corpo_json(False), "simular_duracao", False))
    return jsonify({"senha": q.encerrar_atendimento(g.usuario, senha_id, simular).interno()})


@bp.post("/<int:senha_id>/nao-comparecimento")
@autenticado(ATENDENTE)
def nao_comparecimento(senha_id):
    return jsonify({"senha": q.nao_comparecimento(g.usuario, senha_id).interno()})
