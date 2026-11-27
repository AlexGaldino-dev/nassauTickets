from app.extensions import db
from app.models import User

from .conftest import SENHA


def test_login_invalido_mensagem_generica(client):
    a = client.post("/api/v1/auth/login", json={"login": "atendente1", "senha": "errada"})
    b = client.post("/api/v1/auth/login", json={"login": "naoexiste", "senha": "errada"})
    assert a.status_code == b.status_code == 401
    assert a.get_json()["erro"]["mensagem"] == b.get_json()["erro"]["mensagem"]


def test_senha_armazenada_com_hash(app):
    with app.app_context():
        u = db.session.query(User).filter_by(login="atendente1").one()
        assert u.senha_hash != SENHA and u.senha_hash.startswith(("scrypt:", "pbkdf2:"))


def test_controle_por_perfil(client, atendente, gestor):
    assert client.get("/api/v1/relatorios/quantitativo-geral").status_code == 401
    assert client.get("/api/v1/relatorios/quantitativo-geral", headers=atendente).status_code == 403
    assert client.get("/api/v1/relatorios/quantitativo-geral", headers=gestor).status_code == 200
    assert client.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": 1}, headers=gestor).status_code == 403
    assert client.get("/api/v1/gestao/usuarios", headers=atendente).status_code == 403
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_gestor_cadastra_usuario_e_valida_entrada(client, gestor):
    r = client.post("/api/v1/gestao/usuarios", headers=gestor,
                    json={"nome": "Nova", "login": "nova.pessoa", "senha": "fraca"})
    assert r.status_code == 422
    r = client.post("/api/v1/gestao/usuarios", headers=gestor,
                    json={"nome": "Nova", "login": "nova.pessoa", "senha": "Forte@1234"})
    assert r.status_code == 201 and "senha_hash" not in r.get_json()
    r = client.post("/api/v1/gestao/usuarios", headers=gestor,
                    json={"nome": "Nova", "login": "nova.pessoa", "senha": "Forte@1234"})
    assert r.status_code == 409


def test_bloqueio_por_tentativas(client):
    for _ in range(5):
        client.post("/api/v1/auth/login", json={"login": "atendente2", "senha": "x"})
    r = client.post("/api/v1/auth/login", json={"login": "atendente2", "senha": SENHA})
    assert r.status_code == 429


def test_registro_de_acesso_lgpd(client, atendente, app):
    from app.models import AccessLog
    client.get("/api/v1/auth/me", headers=atendente, environ_base={"REMOTE_ADDR": "200.10.20.30"})
    with app.app_context():
        log = db.session.query(AccessLog).order_by(AccessLog.id.desc()).first()
        assert log.rota == "/api/v1/auth/me" and log.ip_mascarado == "200.10.20.0"


def test_saude_e_erro_padronizado(client):
    assert client.get("/saude").status_code == 200
    assert client.get("/saude/pronto").get_json()["banco"] == "ok"
    r = client.get("/api/v1/rota-inexistente")
    assert r.status_code == 404 and "codigo" in r.get_json()["erro"]
    assert client.get("/api/v1/openapi.json").get_json()["openapi"].startswith("3.")


def test_token_expira_no_futuro_em_tempo_real(client):
    """Regressão: o exp do JWT deve usar UTC real, independente do relógio local/simulado."""
    import time

    import jwt
    r = client.post("/api/v1/auth/login", json={"login": "atendente1", "senha": SENHA}).get_json()
    exp = jwt.decode(r["access_token"], options={"verify_signature": False})["exp"]
    assert 3000 < exp - time.time() <= 3600


def test_gestor_unico_e_guiches_ativos(client, gestor, atendente):
    r = client.post("/api/v1/gestao/usuarios", headers=gestor,
                    json={"nome": "Outro Gestor", "login": "gestor2", "senha": "Forte@1234", "perfil": "GESTOR"})
    assert r.status_code == 409 and r.get_json()["erro"]["codigo"] == "GESTOR_UNICO"
    me = client.get("/api/v1/auth/me", headers=gestor).get_json()
    assert client.patch(f"/api/v1/gestao/usuarios/{me['id']}", headers=gestor, json={"perfil": "ATENDENTE"}).status_code == 409
    g = client.get("/api/v1/guiches", headers=atendente).get_json()["itens"]
    assert [x["numero"] for x in g] == [1, 2, 3, 4, 5]
    assert client.get("/api/v1/guiches").status_code == 401
