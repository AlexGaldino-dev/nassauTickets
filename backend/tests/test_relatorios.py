from datetime import date

from .conftest import acao, chamar, concluir, emitir


def test_relatorios_fluxo_manual(client, atendente, gestor):
    emitir(client, "SP"); emitir(client, "SG"); emitir(client, "SE")
    for _ in range(2):
        concluir(client, atendente, chamar(client, atendente, 2))
    g = client.get("/api/v1/relatorios/quantitativo-geral?data=2026-11-23", headers=gestor).get_json()["quantitativo"]
    assert g["emitidas"] == 3 and g["atendidas"] == 2
    t = client.get("/api/v1/relatorios/quantitativo-por-tipo", headers=gestor).get_json()["por_tipo"]
    assert t["SP"]["atendidas"] == 1 and t["SE"]["atendidas"] == 1 and t["SG"]["atendidas"] == 0
    det = client.get("/api/v1/relatorios/detalhado", headers=gestor).get_json()
    assert det["total"] == 3 and det["itens"][0]["numero"] == "261123-SP001" and det["itens"][0]["guiche"] == 2
    aud = client.get("/api/v1/relatorios/auditoria", headers=gestor).get_json()["itens"]
    assert len(aud) == 2 and aud[0]["atendente_login"] == "atendente1" and aud[0]["primeira_chamada_em"]
    m = client.get("/api/v1/relatorios/quantitativo-geral?periodo=mensal&mes=2026-11", headers=gestor)
    assert m.get_json()["quantitativo"]["emitidas"] == 3
    assert client.get("/api/v1/relatorios/tm", headers=gestor).status_code == 200
    assert client.get("/api/v1/relatorios/quantitativo-geral?data=xx", headers=gestor).status_code == 422


def test_simulacao_dia_e_consistencia_dos_relatorios(client, gestor):
    r = client.post("/api/v1/gestao/simulacao", headers=gestor,
                    json={"data": "2026-11-20", "total_senhas": 120, "guiches": 3, "seed": 7})
    assert r.status_code == 201, r.get_json()
    q = client.get("/api/v1/relatorios/quantitativo-geral?data=2026-11-20", headers=gestor).get_json()["quantitativo"]
    assert q["emitidas"] == 120
    assert q["atendidas"] > 0 and q["nao_compareceu"] >= 0
    # toda senha termina atendida, não compareceu ou descartada
    assert q["atendidas"] + q["nao_compareceu"] + q["descartadas"] == q["emitidas"]
    tm = client.get("/api/v1/relatorios/tm?data=2026-11-20", headers=gestor).get_json()["por_tipo"]
    assert 8 <= tm["SP"]["tm_atendimento_min"] <= 21
    assert 1.5 <= tm["SG"]["tm_atendimento_min"] <= 8.5
    assert tm["SE"]["tm_atendimento_min"] < 2.5
    ind = client.get("/api/v1/relatorios/desempenho?periodo=mensal&mes=2026-11", headers=gestor).get_json()["indicadores"]
    assert ind["taxa_descarte_pct"] >= 0 and ind["atendimentos_por_guiche"]
    assert client.post("/api/v1/gestao/simulacao", headers=gestor, json={"data": "2026-11-20"}).status_code == 409
