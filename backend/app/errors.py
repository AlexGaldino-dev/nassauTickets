"""Erros de domínio e respostas de erro padronizadas.

Formato: {"erro": {"codigo", "mensagem", "detalhes", "requisicao_id"}}
"""
import logging

from flask import g, jsonify
from sqlalchemy.exc import InterfaceError, OperationalError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

log = logging.getLogger("lab.erros")


class AppError(Exception):
    status = 400
    codigo = "ERRO_REQUISICAO"

    def __init__(self, mensagem, *, codigo=None, status=None, detalhes=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        if codigo:
            self.codigo = codigo
        if status:
            self.status = status
        self.detalhes = detalhes


class ValidacaoError(AppError):
    status, codigo = 422, "VALIDACAO"


class NaoAutenticadoError(AppError):
    status, codigo = 401, "NAO_AUTENTICADO"


class ProibidoError(AppError):
    status, codigo = 403, "ACESSO_NEGADO"


class NaoEncontradoError(AppError):
    status, codigo = 404, "NAO_ENCONTRADO"


class ConflitoError(AppError):
    status, codigo = 409, "CONFLITO"


class ForaExpedienteError(ConflitoError):
    codigo = "FORA_EXPEDIENTE"


class TransicaoInvalida(ConflitoError):
    codigo = "TRANSICAO_INVALIDA"

    def __init__(self, de, para):
        super().__init__(f"Transição de estado inválida: {de} → {para}.", detalhes={"de": de, "para": para})


def _resposta(status, codigo, mensagem, detalhes=None, headers=None):
    corpo = {"erro": {"codigo": codigo, "mensagem": mensagem, "detalhes": detalhes,
                      "requisicao_id": getattr(g, "request_id", None)}}
    resp = jsonify(corpo)
    resp.status_code = status
    for k, v in (headers or {}).items():
        resp.headers[k] = v
    return resp


def register_error_handlers(app):
    from .extensions import db

    @app.errorhandler(AppError)
    def _app_error(e):
        db.session.rollback()
        return _resposta(e.status, e.codigo, e.mensagem, e.detalhes)

    @app.errorhandler(HTTPException)
    def _http(e):
        return _resposta(e.code, e.name.upper().replace(" ", "_"), e.description)

    def _indisponivel(e):
        """Falha de conexão/banco: 503 padronizado + orientação ao front end e ao painel."""
        db.session.rollback()
        log.error("banco_indisponivel", extra={"ctx": {"erro": type(e).__name__}})
        return _resposta(
            503, "BANCO_INDISPONIVEL",
            "Serviço temporariamente indisponível. Tente novamente em instantes.",
            {"retentar_em_segundos": 5,
             "orientacao_front": "Totem/atendente: exibir 'Sistema temporariamente indisponível' e repetir a "
                                 "requisição com backoff. Painel: manter as últimas 5 senhas em cache e exibir "
                                 "aviso de instabilidade."},
            headers={"Retry-After": "5"})

    app.errorhandler(OperationalError)(_indisponivel)
    app.errorhandler(InterfaceError)(_indisponivel)

    @app.errorhandler(SQLAlchemyError)
    def _db(e):
        db.session.rollback()
        log.exception("erro_banco")
        return _resposta(500, "ERRO_BANCO", "Erro ao processar a operação no banco de dados.")

    @app.errorhandler(Exception)
    def _inesperado(e):
        db.session.rollback()
        log.exception("erro_inesperado")
        return _resposta(500, "ERRO_INTERNO", "Erro interno inesperado.")
