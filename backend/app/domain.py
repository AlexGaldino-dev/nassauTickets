"""Constantes de domínio, máquina de estados da senha e simulação de TM."""
import random

from .errors import TransicaoInvalida

SP, SG, SE = "SP", "SG", "SE"
TIPOS = (SP, SG, SE)
PRIORIDADE = {SP: 1, SE: 2, SG: 3}  # menor = mais prioritário (SP > SE > SG)

EMITIDA = "EMITIDA"
AGUARDANDO = "AGUARDANDO"
CHAMADA = "CHAMADA"
CHAMADA_NOVAMENTE = "CHAMADA_NOVAMENTE"
EM_ATENDIMENTO = "EM_ATENDIMENTO"
ATENDIDA = "ATENDIDA"
NAO_COMPARECEU = "NAO_COMPARECEU"
ESTADOS = (EMITIDA, AGUARDANDO, CHAMADA, CHAMADA_NOVAMENTE, EM_ATENDIMENTO, ATENDIDA, NAO_COMPARECEU)
ESTADOS_ATIVOS = (CHAMADA, CHAMADA_NOVAMENTE, EM_ATENDIMENTO)

TRANSICOES = {
    EMITIDA: {AGUARDANDO},
    AGUARDANDO: {CHAMADA},
    CHAMADA: {CHAMADA_NOVAMENTE, EM_ATENDIMENTO},
    CHAMADA_NOVAMENTE: {EM_ATENDIMENTO, NAO_COMPARECEU},
    EM_ATENDIMENTO: {ATENDIDA},
    ATENDIDA: set(),
    NAO_COMPARECEU: set(),
}

ATENDENTE, GESTOR = "ATENDENTE", "GESTOR"
PERFIS = (ATENDENTE, GESTOR)


def validar_transicao(de, para):
    if para not in TRANSICOES.get(de, set()):
        raise TransicaoInvalida(de, para)


def tm_simulado_seg(tipo, rng=random):
    """Tempo médio de atendimento simulado (segundos).
    SP 15±5 min · SG 5±3 min · SE 1 min (95%) ou 5 min (5%)."""
    if tipo == SP:
        return int(rng.uniform(10, 20) * 60)
    if tipo == SG:
        return int(rng.uniform(2, 8) * 60)
    return 60 if rng.random() < 0.95 else 300
