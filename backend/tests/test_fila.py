from datetime import datetime

from app.clock import clock

from .conftest import acao, chamar, concluir, emitir


def test_numeracao_e_sequencia_por_tipo(client):
    assert emitir(client, "SP")["numero"] == "261123-SP001"
    assert emitir(client, "SP")["numero"] == "261123-SP002"
    assert emitir(client, "SG")["numero"] == "261123-SG001"
    assert emitir(client, "SE")["numero"] == "261123-SE001"


def test_sequencia_reinicia_no_dia_seguinte(client):
    emitir(client, "SG")
    with clock.fixed(datetime(2026, 11, 24, 9, 0, 0)):
        assert emitir(client, "SG")["numero"] == "261124-SG001"


def test_tipo_invalido(client):
    assert client.post("/api/v1/senhas", json={"tipo": "XX"}).status_code == 422
    assert client.post("/api/v1/senhas", json={}).status_code == 422


def test_alternancia_e_prioridade(client, atendente):
    for t in ["SG", "SG", "SE", "SP", "SP", "SE", "SG"]:
        emitir(client, t)
    ordem = []
    for _ in range(7):
        s = chamar(client, atendente)
        ordem.append(s["numero"].split("-")[1])
        concluir(client, atendente, s)
    # SP → SE|SG (SE antes de SG) → SP → SE|SG ... depois só sobram SG
    assert ordem == ["SP001", "SE001", "SP002", "SE002", "SG001", "SG002", "SG003"]


def test_fila_vazia_e_fallback(client, atendente):
    r = client.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": 1}, headers=atendente)
    assert r.status_code == 200 and r.get_json()["senha"] is None
    emitir(client, "SG")  # vez é de SP, mas não há SP: atende SG sem consumir a vez de SP
    s = chamar(client, atendente)
    assert s["tipo"] == "SG"
    concluir(client, atendente, s)
    emitir(client, "SG"); emitir(client, "SP")
    assert chamar(client, atendente)["tipo"] == "SP"


def test_maquina_de_estados_rejeita_transicoes_invalidas(client, atendente):
    s = emitir(client, "SG")
    assert acao(client, atendente, s["id"], "iniciar").status_code == 403  # ainda não é dele
    s = chamar(client, atendente)
    assert s["status"] == "CHAMADA"
    r = acao(client, atendente, s["id"], "encerrar", {})
    assert r.status_code == 409 and r.get_json()["erro"]["codigo"] == "TRANSICAO_INVALIDA"
    assert acao(client, atendente, s["id"], "nao-comparecimento").status_code == 409  # só após 2ª chamada
    assert acao(client, atendente, s["id"], "chamar-novamente").status_code == 200
    assert acao(client, atendente, s["id"], "chamar-novamente").status_code == 409
    assert acao(client, atendente, s["id"], "iniciar", {}).status_code == 200
    assert acao(client, atendente, s["id"], "encerrar", {}).status_code == 200
    assert acao(client, atendente, s["id"], "iniciar", {}).status_code == 409  # estado terminal


def test_duas_chamadas_sem_comparecimento_segue_para_proxima(client, atendente):
    emitir(client, "SG"); emitir(client, "SG")
    s1 = chamar(client, atendente)
    # não pode chamar outra com a senha atual em andamento
    r = client.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": 1}, headers=atendente)
    assert r.status_code == 409 and r.get_json()["erro"]["codigo"] == "ATENDIMENTO_EM_ANDAMENTO"
    acao(client, atendente, s1["id"], "chamar-novamente")
    s2 = chamar(client, atendente)  # 2 chamadas sem comparecer → NAO_COMPARECEU e segue
    assert s2["numero"].endswith("SG002")
    r = client.get("/api/v1/relatorios/detalhado", headers={})
    assert r.status_code == 401


def test_expediente(client, atendente):
    with clock.fixed(datetime(2026, 11, 23, 6, 59, 59)):
        r = client.post("/api/v1/senhas", json={"tipo": "SG"})
        assert r.status_code == 409 and r.get_json()["erro"]["codigo"] == "FORA_EXPEDIENTE"
    s = emitir(client, "SG"); emitir(client, "SG")
    s = chamar(client, atendente)
    acao(client, atendente, s["id"], "iniciar", {})
    with clock.fixed(datetime(2026, 11, 23, 17, 0, 0)):
        assert client.post("/api/v1/senhas", json={"tipo": "SG"}).status_code == 409
        # atendimento em curso pode ser concluído; não há nova chamada
        assert acao(client, atendente, s["id"], "encerrar", {}).status_code == 200
        r = client.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": 1}, headers=atendente)
        assert r.status_code == 409 and r.get_json()["erro"]["codigo"] == "FORA_EXPEDIENTE"
        # senha restante é descartada
        client.get("/api/v1/painel")
    from app.extensions import db
    from app.models import Ticket
    with client.application.app_context():
        restante = db.session.query(Ticket).filter_by(numero="261123-SG002").one()
        assert restante.descartada_em is not None and restante.motivo_descarte == "FIM_EXPEDIENTE"


def test_painel_mostra_5_ultimas_e_nunca_a_proxima(client, atendente):
    for _ in range(8):
        emitir(client, "SG")
    for _ in range(6):
        concluir(client, atendente, chamar(client, atendente))
    itens = client.get("/api/v1/painel").get_json()["ultimas_chamadas"]
    assert len(itens) == 5
    assert [i["senha"][-3:] for i in itens] == ["006", "005", "004", "003", "002"]
    assert itens[0]["mais_recente"] is True and not any(i["mais_recente"] for i in itens[1:])
    assert not any(i["ultima_chamada"] for i in itens)  # só há 1ª chamadas


def test_painel_segunda_chamada_marca_ultima_chamada(client, atendente):
    emitir(client, "SP")
    s = chamar(client, atendente)
    id1 = client.get("/api/v1/painel").get_json()["ultimas_chamadas"][0]["chamada_id"]
    acao(client, atendente, s["id"], "chamar-novamente")
    itens = client.get("/api/v1/painel").get_json()["ultimas_chamadas"]
    assert len(itens) == 1 and itens[0]["ultima_chamada"] is True and itens[0]["chamada"] == 2
    assert itens[0]["chamada_id"] != id1  # novo evento → o painel repete o áudio
    assert all(not i["senha"].endswith(("007", "008")) for i in itens)
