"""Regras da fila: alternância, prioridade, chamadas e atendimento.

CONCORRÊNCIA (ver ../docs/models/ARQUITETURA.md, ADR-001) — defesa em 4 camadas:
 1. threading.Lock no processo (serializa chamadas no SQLite / worker único);
 2. SELECT ... FOR UPDATE na linha `estado_fila` do dia (serializa a alternância entre workers/processos no MySQL);
 3. SELECT ... FOR UPDATE SKIP LOCKED na senha candidata (nunca espera/entrega linha já travada);
 4. UPDATE condicional (compare-and-set: WHERE status='AGUARDANDO') — se rowcount == 0, outra chamada venceu.
"""
import threading
import time

from sqlalchemy.exc import IntegrityError, OperationalError

from .. import domain as d
from ..clock import clock
from ..errors import ConflitoError, NaoEncontradoError, ProibidoError
from ..extensions import db
from ..models import Chamada, Guiche, QueueState, Ticket
from .ticket_service import descartar_restantes, exigir_expediente, registrar_status

_LOCK = threading.Lock()
_GRUPOS = {"SP": (d.SP,), "OUTROS": (d.SE, d.SG)}  # dentro de OUTROS: SE > SG


def _estado_fila(hoje):
    e = db.session.get(QueueState, hoje, with_for_update=True)
    if e is None:
        e = QueueState(data_ref=hoje, proximo_slot="SP")
        db.session.add(e)
        db.session.flush()
    return e


def _primeiro_aguardando(tipo, hoje, agora):
    """Senha mais antiga do tipo. Senhas marcadas como abandono (~5%) são descartadas sem atendimento."""
    while True:
        t = (db.session.query(Ticket)
             .filter(Ticket.data_ref == hoje, Ticket.tipo == tipo, Ticket.status == d.AGUARDANDO,
                     Ticket.descartada_em.is_(None))
             .order_by(Ticket.sequencia).with_for_update(skip_locked=True).first())
        if t is None:
            return None
        if t.abandono_simulado:
            t.descartada_em, t.motivo_descarte = agora, "ABANDONO_SIMULADO"
            db.session.flush()
            continue
        return t


def _escolher(hoje, slot, agora):
    """Alternância [SP] → [SE|SG] → [SP] → ... Se o grupo da vez está vazio, atende o outro grupo
    sem consumir a vez (o slot só avança quando o seu próprio grupo é atendido)."""
    outro = "OUTROS" if slot == "SP" else "SP"
    for grupo in (slot, outro):
        for tipo in _GRUPOS[grupo]:
            t = _primeiro_aguardando(tipo, hoje, agora)
            if t:
                return t, grupo
    return None, None


def _chamar_proximo_tx(usuario, guiche_numero):
    agora = clock.now()
    hoje = agora.date()
    g = db.session.get(Guiche, guiche_numero)
    if not g or not g.ativo:
        raise NaoEncontradoError(f"Guichê {guiche_numero} inexistente ou inativo.")

    pend = (db.session.query(Ticket).filter(Ticket.atendente_id == usuario.id, Ticket.status.in_(d.ESTADOS_ATIVOS))
            .with_for_update().first())
    if pend:
        if pend.status == d.CHAMADA_NOVAMENTE:  # 2 chamadas sem comparecimento → segue para a próxima
            registrar_status(pend, d.NAO_COMPARECEU, usuario.id, agora)
        else:
            raise ConflitoError("Conclua o atendimento da senha atual antes de chamar a próxima.",
                                codigo="ATENDIMENTO_EM_ANDAMENTO",
                                detalhes={"senha": pend.numero, "status": pend.status})
    ocupado = (db.session.query(Ticket.id).filter(Ticket.guiche_numero == guiche_numero,
               Ticket.atendente_id != usuario.id, Ticket.status.in_(d.ESTADOS_ATIVOS)).first())
    if ocupado:
        raise ConflitoError(f"Guichê {guiche_numero} em uso por outro atendente.", codigo="GUICHE_OCUPADO")

    estado = _estado_fila(hoje)
    for _ in range(5):
        t, grupo = _escolher(hoje, estado.proximo_slot, agora)
        if t is None:
            db.session.commit()
            return None
        d.validar_transicao(d.AGUARDANDO, d.CHAMADA)
        venceu = (db.session.query(Ticket)
                  .filter(Ticket.id == t.id, Ticket.status == d.AGUARDANDO, Ticket.descartada_em.is_(None))
                  .update({"status": d.CHAMADA, "atendente_id": usuario.id, "guiche_numero": guiche_numero,
                           "primeira_chamada_em": agora}, synchronize_session=False))
        if venceu == 0:  # compare-and-set perdeu: outra chamada levou esta senha
            db.session.expire(t)
            continue
        db.session.refresh(t)
        from ..models import StatusHistory
        db.session.add(StatusHistory(senha_id=t.id, de=d.AGUARDANDO, para=d.CHAMADA, em=agora, usuario_id=usuario.id))
        db.session.add(Chamada(senha_id=t.id, atendente_id=usuario.id, guiche_numero=guiche_numero, ordem=1,
                               chamada_em=agora))
        if grupo == estado.proximo_slot:
            estado.proximo_slot = "OUTROS" if grupo == "SP" else "SP"
        db.session.commit()
        return t
    db.session.rollback()
    raise ConflitoError("Disputa pela fila. Tente novamente.", codigo="CONCORRENCIA_FILA")


def chamar_proximo(usuario, guiche_numero):
    exigir_expediente()
    descartar_restantes()
    with _LOCK:
        for tentativa in range(4):
            try:
                return _chamar_proximo_tx(usuario, guiche_numero)
            except (OperationalError, IntegrityError):  # deadlock / lock wait / corrida na criação do estado
                db.session.rollback()
                if tentativa == 3:
                    raise
                time.sleep(0.05 * (tentativa + 1))


def _carregar(usuario, senha_id):
    t = db.session.get(Ticket, senha_id, with_for_update=True)
    if t is None:
        raise NaoEncontradoError("Senha não encontrada.")
    if t.atendente_id != usuario.id:
        raise ProibidoError("Esta senha está vinculada a outro atendente.")
    return t


def chamar_novamente(usuario, senha_id):
    t = _carregar(usuario, senha_id)
    agora = clock.now()
    registrar_status(t, d.CHAMADA_NOVAMENTE, usuario.id, agora)
    t.segunda_chamada_em = agora
    db.session.add(Chamada(senha_id=t.id, atendente_id=usuario.id, guiche_numero=t.guiche_numero, ordem=2,
                           chamada_em=agora))
    db.session.commit()
    return t


def iniciar_atendimento(usuario, senha_id):
    t = _carregar(usuario, senha_id)
    agora = clock.now()
    registrar_status(t, d.EM_ATENDIMENTO, usuario.id, agora)
    t.inicio_atendimento_em = agora
    t.tm_simulado_seg = d.tm_simulado_seg(t.tipo)
    db.session.commit()
    return t


def encerrar_atendimento(usuario, senha_id, simular_duracao=False):
    """`simular_duracao`: fim = início + TM simulado do tipo (útil em demonstrações sem esperar)."""
    from datetime import timedelta
    t = _carregar(usuario, senha_id)
    agora = clock.now()
    registrar_status(t, d.ATENDIDA, usuario.id, agora)
    t.fim_atendimento_em = t.inicio_atendimento_em + timedelta(seconds=t.tm_simulado_seg) if simular_duracao else agora
    db.session.commit()
    return t


def nao_comparecimento(usuario, senha_id):
    t = _carregar(usuario, senha_id)
    registrar_status(t, d.NAO_COMPARECEU, usuario.id)  # só é válido a partir de CHAMADA_NOVAMENTE
    db.session.commit()
    return t


def senha_atual(usuario):
    return (db.session.query(Ticket).filter(Ticket.atendente_id == usuario.id, Ticket.status.in_(d.ESTADOS_ATIVOS))
            .order_by(Ticket.id.desc()).first())
