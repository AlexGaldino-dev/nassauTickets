from datetime import datetime

import pytest

from app import create_app
from app.clock import clock
from app.extensions import db
from app.models import Guiche, User
from app.security import hash_senha

SENHA = "Teste@123"
SEG_10H = datetime(2026, 11, 23, 10, 0, 0)  # segunda-feira, dentro do expediente


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path/'t.db'}",
                      "TAXA_DESCARTE": 0.0, "SQLALCHEMY_ENGINE_OPTIONS": {}})
    with app.app_context():
        db.create_all()
        db.session.add(User(login="gestor1", nome="Gestor", perfil="GESTOR", senha_hash=hash_senha(SENHA)))
        for i in range(1, 6):
            db.session.add(User(login=f"atendente{i}", nome=f"Atendente {i}", perfil="ATENDENTE",
                                senha_hash=hash_senha(SENHA)))
            db.session.add(Guiche(numero=i, ativo=True))
        db.session.commit()
    clock.set_override(SEG_10H)
    yield app
    clock.set_override(None)


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, usuario):
    r = client.post("/api/v1/auth/login", json={"login": usuario, "senha": SENHA})
    assert r.status_code == 200, r.get_json()
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@pytest.fixture()
def atendente(client):
    return login(client, "atendente1")


@pytest.fixture()
def gestor(client):
    return login(client, "gestor1")


def emitir(client, tipo):
    r = client.post("/api/v1/senhas", json={"tipo": tipo})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["senha"]


def chamar(client, headers, guiche=1):
    r = client.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": guiche}, headers=headers)
    assert r.status_code == 200, r.get_json()
    return r.get_json()["senha"]


def acao(client, headers, senha_id, nome, json=None):
    return client.post(f"/api/v1/atendimentos/{senha_id}/{nome}", json=json, headers=headers)


def concluir(client, headers, senha):
    assert acao(client, headers, senha["id"], "iniciar", {}).status_code == 200
    assert acao(client, headers, senha["id"], "encerrar", {}).status_code == 200
