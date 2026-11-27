"""Logs estruturados (JSON), request-id e métricas simples no formato Prometheus."""
import json
import logging
import threading
import time
import uuid
from collections import defaultdict

from flask import Response, g, request

_lock = threading.Lock()
_contagem = defaultdict(int)
_duracao = defaultdict(float)


class JsonFormatter(logging.Formatter):
    def format(self, r):
        d = {"ts": self.formatTime(r, "%Y-%m-%dT%H:%M:%S"), "nivel": r.levelname, "logger": r.name,
             "msg": r.getMessage()}
        d.update(getattr(r, "ctx", {}) or {})
        if r.exc_info:
            d["excecao"] = self.formatException(r.exc_info)
        return json.dumps(d, ensure_ascii=False)


def init_observability(app):
    h = logging.StreamHandler()
    h.setFormatter(JsonFormatter())
    raiz = logging.getLogger()
    raiz.handlers = [h]
    raiz.setLevel(app.config["LOG_LEVEL"])
    log = logging.getLogger("lab.http")

    @app.before_request
    def _inicio():
        g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        g.t0 = time.perf_counter()

    @app.after_request
    def _fim(resp):
        dur = time.perf_counter() - g.get("t0", time.perf_counter())
        rota = request.url_rule.rule if request.url_rule else "desconhecida"
        with _lock:
            _contagem[(request.method, rota, resp.status_code)] += 1
            _duracao[(request.method, rota)] += dur
        resp.headers["X-Request-ID"] = g.get("request_id", "")
        if not app.testing:
            log.info("requisicao", extra={"ctx": {"request_id": g.get("request_id"), "metodo": request.method,
                                                    "rota": rota, "status": resp.status_code,
                                                    "duracao_ms": round(dur * 1000, 1)}})
        return resp

    @app.get("/metricas")
    def metricas():
        linhas = ["# TYPE http_requisicoes_total counter"]
        with _lock:
            for (m, r, s), n in sorted(_contagem.items()):
                linhas.append(f'http_requisicoes_total{{metodo="{m}",rota="{r}",status="{s}"}} {n}')
            linhas.append("# TYPE http_duracao_segundos_total counter")
            for (m, r), d in sorted(_duracao.items()):
                linhas.append(f'http_duracao_segundos_total{{metodo="{m}",rota="{r}"}} {d:.4f}')
        return Response("\n".join(linhas) + "\n", mimetype="text/plain")
