"""Relatórios diários e mensais — perfil GESTOR."""
from flask import Blueprint, jsonify, request

from ..domain import GESTOR
from ..security import autenticado
from ..services import report_service as r
from ..services.ticket_service import descartar_restantes
from .helpers import paginacao

bp = Blueprint("relatorios", __name__)


def _periodo():
    descartar_restantes()
    ini, fim, rotulo = r.intervalo(request.args.get("periodo", "diario"), request.args.get("data"),
                                   request.args.get("mes"))
    return ini, fim, {"periodo": request.args.get("periodo", "diario"), "referencia": rotulo}


def _resp(meta, **dados):
    return jsonify({**meta, **dados})


@bp.get("/quantitativo-geral")
@autenticado(GESTOR)
def quantitativo_geral():
    ini, fim, meta = _periodo()
    return _resp(meta, quantitativo=r.quantitativo_geral(ini, fim))


@bp.get("/quantitativo-por-tipo")
@autenticado(GESTOR)
def quantitativo_por_tipo():
    ini, fim, meta = _periodo()
    return _resp(meta, por_tipo=r.quantitativo_por_tipo(ini, fim))


@bp.get("/detalhado")
@autenticado(GESTOR)
def detalhado():
    ini, fim, meta = _periodo()
    return _resp(meta, **r.detalhado(ini, fim, *paginacao()))


@bp.get("/tm")
@autenticado(GESTOR)
def tm():
    ini, fim, meta = _periodo()
    return _resp(meta, **r.tm(ini, fim))


@bp.get("/auditoria")
@autenticado(GESTOR)
def auditoria():
    ini, fim, meta = _periodo()
    return _resp(meta, **r.auditoria(ini, fim, *paginacao()))


@bp.get("/desempenho")
@autenticado(GESTOR)
def desempenho():
    ini, fim, meta = _periodo()
    return _resp(meta, indicadores=r.desempenho(ini, fim))
