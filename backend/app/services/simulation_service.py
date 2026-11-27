"""Simula um dia de expediente completo usando as MESMAS regras do sistema (sem atalhos no banco).
Útil para popular relatórios/indicadores e para a demonstração."""
import random
from datetime import datetime, timedelta

from .. import domain as d
from ..clock import clock
from ..errors import ConflitoError, ForaExpedienteError, ValidacaoError
from ..models import Guiche, Ticket, User
from . import queue_service as q
from . import ticket_service as ts


def simular_dia(dia, total_senhas=80, guiches=3, seed=None):
    if not 1 <= total_senhas <= 500 or not 1 <= guiches <= 10:
        raise ValidacaoError("total_senhas deve estar entre 1 e 500 e guiches entre 1 e 10.")
    if Ticket.query.filter_by(data_ref=dia).first():
        raise ConflitoError(f"Já existem senhas em {dia.isoformat()}. Escolha outra data.", codigo="DIA_COM_DADOS")
    rng = random.Random(seed)
    atendentes = User.query.filter_by(perfil=d.ATENDENTE, ativo=True).order_by(User.id).limit(guiches).all()
    numeros = [g.numero for g in Guiche.query.filter_by(ativo=True).order_by(Guiche.numero).limit(guiches).all()]
    n = min(len(atendentes), len(numeros))
    if n == 0:
        raise ConflitoError("É necessário ao menos 1 atendente e 1 guichê ativos (rode 'flask seed').")
    par = list(zip(atendentes[:n], numeros[:n]))
    abre = datetime.combine(dia, datetime.min.time()).replace(hour=7)
    fecha = abre.replace(hour=17)
    chegadas = sorted((abre + timedelta(seconds=rng.uniform(0, 9.5 * 3600)),
                       rng.choices(d.TIPOS, weights=[20, 50, 30])[0]) for _ in range(total_senhas))
    chegadas = [(a.replace(microsecond=0), tp) for a, tp in chegadas]
    livre = {u.id: abre for u, _ in par}
    i = 0
    while True:
        u, guiche = min(par, key=lambda p: livre[p[0].id])
        t = livre[u.id]
        if t >= fecha:
            break
        while i < len(chegadas) and chegadas[i][0] <= t:
            with clock.fixed(chegadas[i][0]):
                ts.emitir(chegadas[i][1], rng)
            i += 1
        try:
            with clock.fixed(t):
                senha = q.chamar_proximo(u, guiche)
        except ForaExpedienteError:
            break
        if senha is None:
            if i >= len(chegadas):
                break
            livre[u.id] = chegadas[i][0]
            continue
        if rng.random() < 0.05:  # cliente não comparece: 2 chamadas e segue
            with clock.fixed(t + timedelta(seconds=30)):
                q.chamar_novamente(u, senha.id)
            with clock.fixed(t + timedelta(seconds=60)):
                q.nao_comparecimento(u, senha.id)
            livre[u.id] = t + timedelta(seconds=60)
            continue
        inicio = t + timedelta(seconds=rng.randint(10, 40))
        with clock.fixed(inicio):
            q.iniciar_atendimento(u, senha.id)
        with clock.fixed(inicio):
            r = q.encerrar_atendimento(u, senha.id, simular_duracao=True)
        livre[u.id] = r.fim_atendimento_em
    with clock.fixed(fecha + timedelta(seconds=1)):
        descartadas = ts.descartar_restantes()
    return {"data": dia.isoformat(), "emitidas": len(chegadas), "descartadas_fim_expediente": descartadas,
            "guiches_usados": n}
