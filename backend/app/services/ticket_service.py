"""Emissão de senhas, expediente, descarte e painel."""
import random
from datetime import timedelta

from flask import current_app
from sqlalchemy.exc import IntegrityError

from .. import domain as d
from ..clock import clock
from ..errors import ConflitoError, ForaExpedienteError, ValidacaoError
from ..extensions import db
from ..models import Chamada, StatusHistory, Ticket


def expediente_aberto(agora=None) -> bool:
    cfg = current_app.config
    if cfg["IGNORAR_EXPEDIENTE"]:
        return True
    return cfg["EXPEDIENTE_INICIO"] <= (agora or clock.now()).time() < cfg["EXPEDIENTE_FIM"]


def exigir_expediente():
    if not expediente_aberto():
        cfg = current_app.config
        raise ForaExpedienteError(
            f"Fora do expediente ({cfg['EXPEDIENTE_INICIO']:%H:%M} às {cfg['EXPEDIENTE_FIM']:%H:%M}): "
            "não há emissão nem chamada de senhas.")


def registrar_status(ticket, novo, usuario_id=None, agora=None):
    """Única porta de mudança de estado: valida a transição e grava o histórico."""
    d.validar_transicao(ticket.status, novo)
    db.session.add(StatusHistory(senha_id=ticket.id, de=ticket.status, para=novo,
                                 em=agora or clock.now(), usuario_id=usuario_id))
    ticket.status = novo


def emitir(tipo, rng=random) -> Ticket:
    """Emite senha anônima YYMMDD-PPSQ. Sequência por tipo, reiniciada a cada dia.
    A unicidade (data, tipo, sequência) é garantida pelo banco; em corrida, tenta novamente."""
    if tipo not in d.TIPOS:
        raise ValidacaoError("Tipo de senha inválido. Use SP, SG ou SE.", detalhes={"campo": "tipo"})
    exigir_expediente()
    agora = clock.now()
    hoje = agora.date()
    for _ in range(5):
        ultimo = db.session.query(db.func.max(Ticket.sequencia)).filter_by(data_ref=hoje, tipo=tipo).scalar() or 0
        seq = ultimo + 1
        t = Ticket(data_ref=hoje, tipo=tipo, sequencia=seq, numero=f"{agora:%y%m%d}-{tipo}{seq:03d}",
                   status=d.EMITIDA, emitida_em=agora,
                   abandono_simulado=rng.random() < current_app.config["TAXA_DESCARTE"])
        db.session.add(t)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            continue
        db.session.add(StatusHistory(senha_id=t.id, de=None, para=d.EMITIDA, em=agora))
        registrar_status(t, d.AGUARDANDO, agora=agora)
        db.session.commit()
        return t
    raise ConflitoError("Não foi possível gerar a senha. Tente novamente.", codigo="CONCORRENCIA_EMISSAO")


def descartar_restantes() -> int:
    """Descarta senhas AGUARDANDO após o fim do expediente (ou de dias anteriores). Idempotente."""
    cfg = current_app.config
    agora = clock.now()
    hoje = agora.date()
    fechou = (not cfg["IGNORAR_EXPEDIENTE"]) and agora.time() >= cfg["EXPEDIENTE_FIM"]
    limite = hoje if fechou else hoje - timedelta(days=1)
    n = (db.session.query(Ticket)
         .filter(Ticket.data_ref <= limite, Ticket.status == d.AGUARDANDO, Ticket.descartada_em.is_(None))
         .update({"descartada_em": agora, "motivo_descarte": "FIM_EXPEDIENTE"}, synchronize_session=False))
    db.session.commit()
    return n


def painel(limite=5):
    """Últimas senhas chamadas (nunca a próxima). `ultima_chamada`=2ª chamada; `chamada_id` identifica o evento."""
    hoje = clock.now().date()
    linhas = (db.session.query(Chamada, Ticket).join(Ticket, Chamada.senha_id == Ticket.id)
              .filter(Ticket.data_ref == hoje)
              .order_by(Chamada.chamada_em.desc(), Chamada.id.desc()).limit(limite * 2).all())
    vistos, itens = set(), []
    for ch, t in linhas:
        if t.id in vistos:
            continue
        vistos.add(t.id)
        itens.append({"chamada_id": ch.id, "senha": t.numero, "tipo": t.tipo, "prioridade": d.PRIORIDADE[t.tipo],
                      "sequencia": t.sequencia, "guiche": ch.guiche_numero, "chamada": ch.ordem,
                      "chamada_em": ch.chamada_em.isoformat(),
                      "ultima_chamada": ch.ordem == 2,  # 2ª chamada: o áudio é precedido por "Última chamada"
                      "mais_recente": not itens})
        if len(itens) == limite:
            break
    return itens


def resumo_fila():
    hoje = clock.now().date()
    linhas = (db.session.query(Ticket.tipo, db.func.count(Ticket.id))
              .filter(Ticket.data_ref == hoje, Ticket.status == d.AGUARDANDO, Ticket.descartada_em.is_(None))
              .group_by(Ticket.tipo).all())
    r = {t: 0 for t in d.TIPOS}
    r.update(dict(linhas))
    return {"aguardando": r, "total": sum(r.values()), "expediente_aberto": expediente_aberto()}
