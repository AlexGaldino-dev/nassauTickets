"""Demonstração de concorrência: N atendentes chamando AO MESMO TEMPO nunca recebem a mesma senha."""
import threading
from datetime import datetime

from app.clock import clock

from .conftest import SEG_10H, emitir, login


def test_chamadas_simultaneas_sem_duplicidade(app, client):
    n_senhas = 5
    for _ in range(n_senhas):
        emitir(client, "SG")
    headers = [login(client, f"atendente{i}") for i in range(1, 6)]
    barreira = threading.Barrier(len(headers))
    resultados, erros = [], []

    def worker(i):
        clock.set_override(SEG_10H)
        c = app.test_client()
        barreira.wait()  # todos disparam no mesmo instante
        r = c.post("/api/v1/atendimentos/chamar-proximo", json={"guiche": i + 1}, headers=headers[i])
        (resultados if r.status_code == 200 else erros).append(r.get_json())

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(len(headers))]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not erros, erros
    numeros = [r["senha"]["numero"] for r in resultados if r["senha"]]
    assert len(numeros) == n_senhas
    assert len(set(numeros)) == n_senhas, f"DUPLICIDADE: {numeros}"


def test_mais_atendentes_que_senhas(app, client):
    emitir(client, "SP"); emitir(client, "SE")
    headers = [login(client, f"atendente{i}") for i in range(1, 6)]
    barreira = threading.Barrier(5)
    saidas = []

    def worker(i):
        clock.set_override(SEG_10H)
        barreira.wait()
        r = app.test_client().post("/api/v1/atendimentos/chamar-proximo", json={"guiche": i + 1}, headers=headers[i])
        saidas.append(r.get_json()["senha"])

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    entregues = [s["numero"] for s in saidas if s]
    assert sorted(entregues) == ["261123-SE001", "261123-SP001"]
    assert sum(s is None for s in saidas) == 3
