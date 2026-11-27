"""Cadastros (usuários, guichês) e simulação — perfil GESTOR."""
import re
from datetime import date

from flask import Blueprint, current_app, g, jsonify, request

from .. import domain as d
from ..clock import clock
from ..errors import ConflitoError, NaoEncontradoError, ValidacaoError
from ..extensions import db
from ..models import Guiche, User
from ..security import autenticado, hash_senha, validar_forca_senha
from ..services.simulation_service import simular_dia
from .helpers import booleano, corpo_json, data_iso, inteiro, texto

bp = Blueprint("gestao", __name__)
_LOGIN = re.compile(r"^[a-z0-9._-]{3,50}$")


def _perfil(dados, obrigatorio=False):
    p = texto(dados, "perfil", 1, 20, obrigatorio=obrigatorio)
    if p is not None and p not in d.PERFIS:
        raise ValidacaoError("perfil deve ser ATENDENTE ou GESTOR.", detalhes={"campo": "perfil"})
    return p


def _gestor_unico(perfil, ativo, ignorar_id=None):
    """Doc. de requisitos v06: o perfil de gestor é único (um só gestor ativo)."""
    if perfil == d.GESTOR and ativo:
        q = User.query.filter_by(perfil=d.GESTOR, ativo=True)
        if ignorar_id:
            q = q.filter(User.id != ignorar_id)
        if q.first():
            raise ConflitoError("Já existe um gestor ativo. O perfil de gestor é único.", codigo="GESTOR_UNICO")


@bp.get("/usuarios")
@autenticado(d.GESTOR)
def listar_usuarios():
    return jsonify({"itens": [u.to_dict() for u in User.query.order_by(User.id).all()]})


@bp.post("/usuarios")
@autenticado(d.GESTOR)
def criar_usuario():
    dados = corpo_json()
    login = texto(dados, "login", 3, 50).lower()
    if not _LOGIN.match(login):
        raise ValidacaoError("login deve usar apenas letras minúsculas, números, '.', '_' ou '-'.")
    senha = texto(dados, "senha", 8, 128, strip=False)
    validar_forca_senha(senha)
    if User.query.filter_by(login=login).first():
        raise ConflitoError("Já existe um usuário com este login.", codigo="LOGIN_DUPLICADO")
    perfil = _perfil(dados) or d.ATENDENTE
    _gestor_unico(perfil, True)
    u = User(nome=texto(dados, "nome", 2, 120), login=login, senha_hash=hash_senha(senha), perfil=perfil)
    db.session.add(u)
    db.session.commit()
    return jsonify(u.to_dict()), 201


@bp.patch("/usuarios/<int:uid>")
@autenticado(d.GESTOR)
def atualizar_usuario(uid):
    u = db.session.get(User, uid) or (_ for _ in ()).throw(NaoEncontradoError("Usuário não encontrado."))
    dados = corpo_json()
    if "nome" in dados:
        u.nome = texto(dados, "nome", 2, 120)
    if "senha" in dados:
        senha = texto(dados, "senha", 8, 128, strip=False)
        validar_forca_senha(senha)
        u.senha_hash = hash_senha(senha)
    novo_perfil, novo_ativo = u.perfil, u.ativo
    if "perfil" in dados:
        novo_perfil = _perfil(dados, True)
        if u.id == g.usuario.id and novo_perfil != u.perfil:
            raise ConflitoError("Você não pode alterar o próprio perfil.")
    if "ativo" in dados:
        novo_ativo = booleano(dados, "ativo")
        if u.id == g.usuario.id and not novo_ativo:
            raise ConflitoError("Você não pode desativar o próprio usuário.")
    _gestor_unico(novo_perfil, novo_ativo, u.id)
    u.perfil, u.ativo = novo_perfil, novo_ativo
    db.session.commit()
    return jsonify(u.to_dict())


@bp.get("/guiches")
@autenticado(d.GESTOR)
def listar_guiches():
    return jsonify({"itens": [x.to_dict() for x in Guiche.query.order_by(Guiche.numero).all()]})


@bp.post("/guiches")
@autenticado(d.GESTOR)
def criar_guiche():
    n = inteiro(corpo_json(), "numero", 1, 999)
    if db.session.get(Guiche, n):
        raise ConflitoError("Guichê já cadastrado.", codigo="GUICHE_DUPLICADO")
    x = Guiche(numero=n, ativo=True)
    db.session.add(x)
    db.session.commit()
    return jsonify(x.to_dict()), 201


@bp.patch("/guiches/<int:numero>")
@autenticado(d.GESTOR)
def atualizar_guiche(numero):
    x = db.session.get(Guiche, numero)
    if not x:
        raise NaoEncontradoError("Guichê não encontrado.")
    x.ativo = booleano(corpo_json(), "ativo")
    db.session.commit()
    return jsonify(x.to_dict())


@bp.post("/simulacao")
@autenticado(d.GESTOR)
def simulacao():
    """Gera um dia simulado (usa as regras reais) para popular relatórios e indicadores."""
    if not current_app.config["ENABLE_SIMULATION"]:
        raise NaoEncontradoError("Simulação desabilitada neste ambiente.")
    dados = corpo_json()
    dia = data_iso(dados.get("data"), "data")
    if dia >= clock.now().date() and not current_app.config["TESTING"]:
        raise ValidacaoError("A simulação só é permitida para datas anteriores a hoje.", detalhes={"campo": "data"})
    r = simular_dia(dia, inteiro(dados, "total_senhas", 1, 500, False, 80), inteiro(dados, "guiches", 1, 10, False, 3),
                    dados.get("seed"))
    return jsonify(r), 201
