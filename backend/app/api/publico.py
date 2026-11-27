"""Endpoints do totem (cliente anônimo) e do painel — sem autenticação."""
from flask import Blueprint, jsonify

from ..models import Guiche
from ..security import autenticado
from ..services import ticket_service as ts
from .helpers import corpo_json, texto

bp = Blueprint("publico", __name__)


@bp.post("/senhas")
def emitir_senha():
    """Totem: emite SP/SG/SE. Nenhum dado do cliente é solicitado ou armazenado."""
    t = ts.emitir(texto(corpo_json(), "tipo", 2, 2).upper())
    return jsonify({"senha": t.publico()}), 201


@bp.get("/painel")
def painel():
    ts.descartar_restantes()
    return jsonify({"ultimas_chamadas": ts.painel(5), "expediente_aberto": ts.expediente_aberto()})


@bp.get("/fila/resumo")
@autenticado()
def fila_resumo():
    return jsonify(ts.resumo_fila())


@bp.get("/guiches")
@autenticado()
def guiches_ativos():
    """Guichês ativos (para o atendente escolher onde está)."""
    return jsonify({"itens": [g.to_dict() for g in Guiche.query.filter_by(ativo=True).order_by(Guiche.numero)]})
