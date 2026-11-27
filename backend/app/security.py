"""Autenticação (JWT), hash de senha, controle por perfil, registro de acesso (LGPD)."""
import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request
from werkzeug.security import check_password_hash, generate_password_hash

from .clock import clock
from .errors import AppError, NaoAutenticadoError, ProibidoError, ValidacaoError
from .extensions import db
from .models import AccessLog, User

_DUMMY_HASH = generate_password_hash("senha-fantasma")  # iguala o tempo quando o login não existe
_falhas, _lock = {}, threading.Lock()


def hash_senha(senha: str) -> str:
    return generate_password_hash(senha)  # scrypt + salt (werkzeug)


def validar_forca_senha(senha: str):
    if len(senha) < 8 or not re.search(r"[A-Za-z]", senha) or not re.search(r"\d", senha):
        raise ValidacaoError("A senha deve ter ao menos 8 caracteres, com letras e números.")


def _bloqueado(login):
    with _lock:
        n, ate = _falhas.get(login, (0, 0))
        return ate > time.time()


def _registrar_falha(login):
    cfg = current_app.config
    with _lock:
        n, ate = _falhas.get(login, (0, 0))
        n = 0 if ate and ate <= time.time() else n
        n += 1
        ate = time.time() + cfg["LOGIN_BLOQUEIO_SEG"] if n >= cfg["LOGIN_MAX_TENTATIVAS"] else 0
        _falhas[login] = (n, ate)


def autenticar(login: str, senha: str) -> User:
    if _bloqueado(login):
        raise AppError("Muitas tentativas. Aguarde alguns minutos.", status=429, codigo="MUITAS_TENTATIVAS")
    user = User.query.filter_by(login=login).first()
    ok = check_password_hash(user.senha_hash if user else _DUMMY_HASH, senha)
    if not (user and ok and user.ativo):
        _registrar_falha(login)
        raise NaoAutenticadoError("Login ou senha inválidos.")  # mensagem única: não revela qual falhou
    with _lock:
        _falhas.pop(login, None)
    return user


def emitir_token(user: User) -> str:
    agora = datetime.now(timezone.utc)  # JWT usa UTC real (não o relógio local/simulado)
    exp = timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])
    payload = {"sub": str(user.id), "perfil": user.perfil, "iat": agora, "exp": agora + exp, "jti": uuid.uuid4().hex}
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def autenticado(*perfis):
    """Exige token Bearer válido e, se informado, um dos perfis. O perfil é revalidado no banco."""
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            cab = request.headers.get("Authorization", "")
            if not cab.startswith("Bearer "):
                raise NaoAutenticadoError("Token de acesso ausente.")
            try:
                payload = jwt.decode(cab[7:], current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"],
                                     options={"verify_exp": True, "verify_iat": False})
                user = db.session.get(User, int(payload["sub"]))
            except (jwt.PyJWTError, KeyError, ValueError):
                raise NaoAutenticadoError("Token inválido ou expirado.")
            if not user or not user.ativo:
                raise NaoAutenticadoError("Usuário inexistente ou inativo.")
            g.usuario = user
            if perfis and user.perfil not in perfis:
                raise ProibidoError("Seu perfil não tem permissão para esta operação.")
            return f(*a, **kw)
        return wrapper
    return deco


def _mascarar_ip(ip):
    if not ip:
        return None
    if ":" in ip:
        return ":".join(ip.split(":")[:3]) + "::"
    return ".".join(ip.split(".")[:3] + ["0"])


def registrar_acesso(response):
    """after_request: grava o acesso de usuários autenticados (finalidade: auditoria/segurança)."""
    user = g.get("usuario")
    if user is not None:
        try:
            db.session.add(AccessLog(usuario_id=user.id, metodo=request.method, rota=request.path[:200],
                                     status_http=response.status_code, ip_mascarado=_mascarar_ip(request.remote_addr),
                                     em=clock.now()))
            db.session.commit()
        except Exception:  # o log de acesso nunca derruba a resposta
            db.session.rollback()
    return response
