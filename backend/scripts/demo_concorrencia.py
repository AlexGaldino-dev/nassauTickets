"""Demonstração ao vivo da concorrência contra a API em execução (sem dependências externas).
Uso: python scripts/demo_concorrencia.py [URL] [SENHA_DOS_USUARIOS]
Requer: API rodando, `flask seed` executado e expediente aberto (ou IGNORAR_EXPEDIENTE=true)."""
import json
import sys
import threading
import urllib.error
import urllib.request

URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000").rstrip("/") + "/api/v1"
SENHA = sys.argv[2] if len(sys.argv) > 2 else "Lab@2026!"


def post(caminho, corpo, token=None):
    req = urllib.request.Request(URL + caminho, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


tokens = [post("/auth/login", {"login": f"atendente{i}", "senha": SENHA})["access_token"] for i in range(1, 6)]
emitidas = [post("/senhas", {"tipo": "SG"})["senha"]["numero"] for _ in range(5)]
print("Emitidas:", emitidas)
barreira, saidas = threading.Barrier(5), []


def worker(i):
    barreira.wait()
    r = post("/atendimentos/chamar-proximo", {"guiche": i + 1}, tokens[i])
    if "erro" in r:
        print("ERRO inesperado:", r["erro"])
    saidas.append((i + 1, (r.get("senha") or {}).get("numero")))


ts = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
[t.start() for t in ts]
[t.join() for t in ts]
for g, n in sorted(saidas):
    print(f"  guichê {g} recebeu {n}")
nums = [n for _, n in saidas if n]
print("RESULTADO:", "OK — nenhuma duplicidade" if nums and len(nums) == len(set(nums)) else "FALHA (duplicidade ou nenhuma senha entregue)")
