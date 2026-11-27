"""Relatórios diários/mensais, auditoria e indicadores de desempenho."""
from collections import defaultdict
from datetime import date, timedelta

from .. import domain as d
from ..clock import clock
from ..errors import ValidacaoError
from ..extensions import db
from ..models import Ticket, User

REFERENCIA_TM = {"SP": "15 min (±5)", "SG": "5 min (±3)", "SE": "1 min em 95% dos casos; 5 min em 5%"}


def intervalo(periodo="diario", data=None, mes=None):
    """Retorna (inicio, fim_exclusivo, rotulo). diario → ?data=AAAA-MM-DD · mensal → ?mes=AAAA-MM."""
    try:
        if periodo == "diario":
            dia = date.fromisoformat(data) if data else clock.now().date()
            return dia, dia + timedelta(days=1), dia.isoformat()
        if periodo == "mensal":
            ano, m = (int(x) for x in mes.split("-")) if mes else (clock.now().year, clock.now().month)
            ini = date(ano, m, 1)
            fim = date(ano + (m == 12), m % 12 + 1, 1)
            return ini, fim, f"{ano:04d}-{m:02d}"
    except (ValueError, AttributeError):
        raise ValidacaoError("Data inválida. Use ?data=AAAA-MM-DD (diário) ou ?mes=AAAA-MM (mensal).")
    raise ValidacaoError("periodo deve ser 'diario' ou 'mensal'.")


def _base(ini, fim):
    return db.session.query(Ticket).filter(Ticket.data_ref >= ini, Ticket.data_ref < fim)


def _media(valores):
    return round(sum(valores) / len(valores), 1) if valores else None


def _contagens(tickets):
    return {"emitidas": len(tickets),
            "atendidas": sum(t.status == d.ATENDIDA for t in tickets),
            "nao_compareceu": sum(t.status == d.NAO_COMPARECEU for t in tickets),
            "descartadas": sum(t.descartada_em is not None for t in tickets)}


def quantitativo_geral(ini, fim):
    return _contagens(_base(ini, fim).all())


def quantitativo_por_tipo(ini, fim):
    ts = _base(ini, fim).all()
    return {tipo: _contagens([t for t in ts if t.tipo == tipo]) for tipo in d.TIPOS}


def detalhado(ini, fim, pagina, por_pagina):
    q = _base(ini, fim)
    total = q.count()
    itens = q.order_by(Ticket.id).limit(por_pagina).offset((pagina - 1) * por_pagina).all()
    return {"total": total, "pagina": pagina, "por_pagina": por_pagina, "itens": [
        {"numero": t.numero, "tipo": t.tipo, "status": t.status, "emitida_em": t.emitida_em.isoformat(),
         "inicio_atendimento_em": t.inicio_atendimento_em and t.inicio_atendimento_em.isoformat(),
         "fim_atendimento_em": t.fim_atendimento_em and t.fim_atendimento_em.isoformat(),
         "guiche": t.guiche_numero, "descartada_em": t.descartada_em and t.descartada_em.isoformat()}
        for t in itens]}


def _dur(a, b):
    return (b - a).total_seconds() if a and b else None


def tm(ini, fim):
    ts = _base(ini, fim).all()

    def calc(lista):
        atend = [x for x in (_dur(t.inicio_atendimento_em, t.fim_atendimento_em) for t in lista
                             if t.status == d.ATENDIDA) if x is not None]
        espera = [x for x in (_dur(t.emitida_em, t.primeira_chamada_em) for t in lista) if x is not None]
        return {"atendimentos": len(atend), "tm_atendimento_seg": _media(atend),
                "tm_atendimento_min": round(_media(atend) / 60, 2) if atend else None,
                "minimo_seg": min(atend) if atend else None, "maximo_seg": max(atend) if atend else None,
                "tm_espera_seg": _media(espera)}
    r = {"por_tipo": {}, "geral": calc(ts)}
    for tipo in d.TIPOS:
        r["por_tipo"][tipo] = calc([t for t in ts if t.tipo == tipo])
        r["por_tipo"][tipo]["referencia_simulada"] = REFERENCIA_TM[tipo]
    return r


def auditoria(ini, fim, pagina, por_pagina):
    q = (db.session.query(Ticket, User).join(User, Ticket.atendente_id == User.id)
         .filter(Ticket.data_ref >= ini, Ticket.data_ref < fim, Ticket.primeira_chamada_em.isnot(None)))
    total = q.count()
    linhas = q.order_by(Ticket.primeira_chamada_em, Ticket.id).limit(por_pagina).offset((pagina - 1) * por_pagina).all()
    iso = lambda x: x.isoformat() if x else None  # noqa: E731
    return {"total": total, "pagina": pagina, "por_pagina": por_pagina, "itens": [
        {"atendente": u.nome, "atendente_login": u.login, "guiche": t.guiche_numero, "senha": t.numero,
         "primeira_chamada_em": iso(t.primeira_chamada_em), "segunda_chamada_em": iso(t.segunda_chamada_em),
         "inicio_atendimento_em": iso(t.inicio_atendimento_em), "fim_atendimento_em": iso(t.fim_atendimento_em),
         "status": t.status} for t, u in linhas]}


def desempenho(ini, fim):
    """Indicadores propostos: espera, atendimento, taxas e produtividade por guichê/atendente/hora."""
    ts = _base(ini, fim).all()
    chamadas = [t for t in ts if t.primeira_chamada_em]
    atend = [t for t in ts if t.status == d.ATENDIDA]
    por_guiche, por_atendente, por_hora = defaultdict(int), defaultdict(int), defaultdict(int)
    nomes = {u.id: u.nome for u in db.session.query(User).all()}
    for t in atend:
        por_guiche[str(t.guiche_numero)] += 1
        por_atendente[nomes.get(t.atendente_id, "?")] += 1
        por_hora[f"{t.inicio_atendimento_em:%H}h"] += 1
    esperas = [_dur(t.emitida_em, t.primeira_chamada_em) for t in chamadas]
    atds = [_dur(t.inicio_atendimento_em, t.fim_atendimento_em) for t in atend]
    pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
    return {
        "tempo_medio_espera_seg": _media(esperas),
        "tempo_medio_atendimento_seg": _media([x for x in atds if x is not None]),
        "maior_espera_seg": max(esperas) if esperas else None,
        "taxa_atendimento_pct": pct(len(atend), len(ts)),
        "taxa_nao_comparecimento_pct": pct(sum(t.status == d.NAO_COMPARECEU for t in ts), len(chamadas)),
        "taxa_descarte_pct": pct(sum(t.descartada_em is not None for t in ts), len(ts)),
        "atendimentos_por_guiche": dict(sorted(por_guiche.items())),
        "atendimentos_por_atendente": dict(sorted(por_atendente.items())),
        "atendimentos_por_hora": dict(sorted(por_hora.items())),
    }
