"""Modelo de dados (3FN). Ver ../docs/models/ARQUITETURA.md para o diagrama ER."""
from .clock import clock
from .domain import PRIORIDADE
from .extensions import db


def _iso(dt):
    return dt.isoformat() if dt else None


class User(db.Model):
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    login = db.Column(db.String(50), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(db.String(20), nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    criado_em = db.Column(db.DateTime, nullable=False, default=lambda: clock.now())
    __table_args__ = (db.CheckConstraint("perfil IN ('ATENDENTE','GESTOR')", name="ck_usuarios_perfil"),)

    def to_dict(self):  # nunca expõe senha_hash
        return {"id": self.id, "nome": self.nome, "login": self.login, "perfil": self.perfil,
                "ativo": self.ativo, "criado_em": _iso(self.criado_em)}


class Guiche(db.Model):
    __tablename__ = "guiches"
    numero = db.Column(db.Integer, primary_key=True, autoincrement=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {"numero": self.numero, "ativo": self.ativo}


class Ticket(db.Model):
    """Senha. Anônima: nenhum dado pessoal do cliente é armazenado (LGPD: minimização)."""
    __tablename__ = "senhas"
    id = db.Column(db.Integer, primary_key=True)
    data_ref = db.Column(db.Date, nullable=False)
    tipo = db.Column(db.String(2), nullable=False)
    sequencia = db.Column(db.Integer, nullable=False)
    numero = db.Column(db.String(16), nullable=False, unique=True)  # YYMMDD-PPSQ
    status = db.Column(db.String(20), nullable=False)
    emitida_em = db.Column(db.DateTime, nullable=False)
    atendente_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    guiche_numero = db.Column(db.Integer, db.ForeignKey("guiches.numero"))
    primeira_chamada_em = db.Column(db.DateTime)
    segunda_chamada_em = db.Column(db.DateTime)
    inicio_atendimento_em = db.Column(db.DateTime)
    fim_atendimento_em = db.Column(db.DateTime)
    tm_simulado_seg = db.Column(db.Integer)
    abandono_simulado = db.Column(db.Boolean, nullable=False, default=False)
    descartada_em = db.Column(db.DateTime)
    motivo_descarte = db.Column(db.String(30))
    atendente = db.relationship("User")

    __table_args__ = (
        db.UniqueConstraint("data_ref", "tipo", "sequencia", name="uq_senha_dia_tipo_seq"),
        db.Index("ix_senhas_fila", "data_ref", "status", "tipo", "sequencia"),
        db.Index("ix_senhas_atendente_status", "atendente_id", "status"),
        db.CheckConstraint("tipo IN ('SP','SG','SE')", name="ck_senhas_tipo"),
        db.CheckConstraint("status IN ('EMITIDA','AGUARDANDO','CHAMADA','CHAMADA_NOVAMENTE',"
                           "'EM_ATENDIMENTO','ATENDIDA','NAO_COMPARECEU')", name="ck_senhas_status"),
    )

    def publico(self):
        return {"id": self.id, "numero": self.numero, "tipo": self.tipo, "prioridade": PRIORIDADE[self.tipo],
                "sequencia": self.sequencia, "status": self.status, "emitida_em": _iso(self.emitida_em)}

    def interno(self):
        d = self.publico()
        d.update({"guiche": self.guiche_numero, "atendente_id": self.atendente_id,
                  "primeira_chamada_em": _iso(self.primeira_chamada_em),
                  "segunda_chamada_em": _iso(self.segunda_chamada_em),
                  "inicio_atendimento_em": _iso(self.inicio_atendimento_em),
                  "fim_atendimento_em": _iso(self.fim_atendimento_em),
                  "descartada_em": _iso(self.descartada_em), "motivo_descarte": self.motivo_descarte})
        return d


class Chamada(db.Model):
    __tablename__ = "chamadas"
    id = db.Column(db.Integer, primary_key=True)
    senha_id = db.Column(db.Integer, db.ForeignKey("senhas.id"), nullable=False)
    atendente_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    guiche_numero = db.Column(db.Integer, db.ForeignKey("guiches.numero"), nullable=False)
    ordem = db.Column(db.SmallInteger, nullable=False)  # 1 = primeira chamada, 2 = chamada novamente
    chamada_em = db.Column(db.DateTime, nullable=False)
    senha = db.relationship("Ticket")
    __table_args__ = (db.UniqueConstraint("senha_id", "ordem", name="uq_chamada_senha_ordem"),
                      db.Index("ix_chamadas_em", "chamada_em"))


class StatusHistory(db.Model):
    __tablename__ = "historico_status"
    id = db.Column(db.Integer, primary_key=True)
    senha_id = db.Column(db.Integer, db.ForeignKey("senhas.id"), nullable=False, index=True)
    de = db.Column(db.String(20))
    para = db.Column(db.String(20), nullable=False)
    em = db.Column(db.DateTime, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))


class QueueState(db.Model):
    """Estado da alternância SP → SE|SG por dia. Linha bloqueada (FOR UPDATE) a cada chamada."""
    __tablename__ = "estado_fila"
    data_ref = db.Column(db.Date, primary_key=True)
    proximo_slot = db.Column(db.String(6), nullable=False, default="SP")  # 'SP' | 'OUTROS'


class AccessLog(db.Model):
    """Registro de acesso (LGPD): quem, o quê, quando. IP mascarado."""
    __tablename__ = "log_acesso"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    metodo = db.Column(db.String(8), nullable=False)
    rota = db.Column(db.String(200), nullable=False)
    status_http = db.Column(db.Integer, nullable=False)
    ip_mascarado = db.Column(db.String(45))
    em = db.Column(db.DateTime, nullable=False)
