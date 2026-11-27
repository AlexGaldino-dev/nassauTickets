"""Especificação OpenAPI 3.0 da API (servida em /api/v1/openapi.json; UI em /api/docs)."""


def _json(s):
    return {"application/json": {"schema": s}}


def _ref(n):
    return {"$ref": f"#/components/schemas/{n}"}


def _obj(desc="OK", schema=None):
    return {"description": desc, "content": _json(schema or {"type": "object"})}


_ERROS = {"401": {"$ref": "#/components/responses/NaoAutenticado"}, "403": {"$ref": "#/components/responses/Proibido"}}
_ID = {"name": "senha_id", "in": "path", "required": True, "schema": {"type": "integer"}}
_PERIODO = [
    {"name": "periodo", "in": "query", "schema": {"type": "string", "enum": ["diario", "mensal"], "default": "diario"}},
    {"name": "data", "in": "query", "description": "AAAA-MM-DD (periodo=diario; padrão: hoje)", "schema": {"type": "string"}},
    {"name": "mes", "in": "query", "description": "AAAA-MM (periodo=mensal; padrão: mês atual)", "schema": {"type": "string"}},
]
_PAG = [{"name": "pagina", "in": "query", "schema": {"type": "integer", "default": 1}},
        {"name": "por_pagina", "in": "query", "schema": {"type": "integer", "default": 100, "maximum": 500}}]


def _op(tag, resumo, desc="", seguro=False, corpo=None, params=(), ok="200", resp=None, erros=("409",)):
    o = {"tags": [tag], "summary": resumo, "description": desc, "parameters": list(params),
         "responses": {ok: resp or _obj()}}
    if seguro:
        o["security"] = [{"bearerAuth": []}]
        o["responses"].update(_ERROS)
    if corpo:
        o["requestBody"] = {"required": True, "content": _json(corpo)}
        erros = tuple(erros) + ("422",)
    for e in erros:
        o["responses"][e] = {"$ref": f"#/components/responses/E{e}"}
    return o


def construir_spec():
    sid = [_ID]
    rel = lambda r, extra=(), d="": _op("Relatórios", r, d, True, params=list(_PERIODO) + list(extra), erros=("422",))  # noqa
    paths = {
        "/auth/login": {"post": _op("Autenticação", "Login de atendente/gestor", corpo=_ref("LoginReq"),
                                     resp=_obj("Token JWT", _ref("LoginResp")), erros=("401",))},
        "/auth/me": {"get": _op("Autenticação", "Usuário autenticado", seguro=True)},
        "/senhas": {"post": _op("Totem (cliente anônimo)", "Emitir senha (SP, SG ou SE)",
                                "Sem login e sem dados pessoais. Fora do expediente (07h–17h) retorna 409 FORA_EXPEDIENTE.",
                                corpo=_ref("EmitirReq"), ok="201", resp=_obj("Senha emitida", _ref("SenhaResp")))},
        "/painel": {"get": _op("Painel", "5 últimas senhas chamadas",
                               "Nunca expõe a próxima senha. `chamada_id` identifica cada evento de chamada; `ultima_chamada=true` indica 2ª chamada (áudio precedido por \"Última chamada\"); `mais_recente` destaca a senha atual.",
                               resp=_obj("Painel", _ref("Painel")))},
        "/guiches": {"get": _op("Atendimento", "Guichês ativos", seguro=True)},
        "/fila/resumo": {"get": _op("Atendimento", "Quantidade aguardando por tipo", seguro=True)},
        "/atendimentos/chamar-proximo": {"post": _op(
            "Atendimento", "Chamar próxima senha (alternância SP → SE|SG)",
            "Thread-safe: nunca entrega a mesma senha a dois guichês. Fila vazia → `senha: null`.",
            True, {"type": "object", "required": ["guiche"], "properties": {"guiche": {"type": "integer"}}})},
        "/atendimentos/atual": {"get": _op("Atendimento", "Senha em andamento do atendente", seguro=True)},
        "/atendimentos/{senha_id}/chamar-novamente": {"post": _op("Atendimento", "2ª chamada", seguro=True, params=sid)},
        "/atendimentos/{senha_id}/iniciar": {"post": _op("Atendimento", "Iniciar atendimento", seguro=True, params=sid)},
        "/atendimentos/{senha_id}/encerrar": {"post": _op(
            "Atendimento", "Encerrar atendimento", "`simular_duracao=true` define fim = início + TM simulado do tipo.",
            True, {"type": "object", "properties": {"simular_duracao": {"type": "boolean"}}}, params=sid)},
        "/atendimentos/{senha_id}/nao-comparecimento": {"post": _op(
            "Atendimento", "Registrar não comparecimento", "Somente após a 2ª chamada.", True, params=sid)},
        "/gestao/usuarios": {
            "get": _op("Gestão", "Listar usuários", seguro=True),
            "post": _op("Gestão", "Cadastrar usuário", seguro=True, corpo=_ref("UsuarioReq"), ok="201")},
        "/gestao/usuarios/{uid}": {"patch": _op("Gestão", "Atualizar usuário (nome, senha, perfil, ativo)", seguro=True,
                                                corpo={"type": "object"}, params=[{**_ID, "name": "uid"}])},
        "/gestao/guiches": {
            "get": _op("Gestão", "Listar guichês", seguro=True),
            "post": _op("Gestão", "Cadastrar guichê", seguro=True,
                        corpo={"type": "object", "properties": {"numero": {"type": "integer"}}}, ok="201")},
        "/gestao/guiches/{numero}": {"patch": _op("Gestão", "Ativar/desativar guichê", seguro=True,
                                                  corpo={"type": "object", "properties": {"ativo": {"type": "boolean"}}},
                                                  params=[{**_ID, "name": "numero"}])},
        "/gestao/simulacao": {"post": _op("Gestão", "Simular um dia de expediente", "Usa as regras reais. Data anterior a hoje.",
                                          True, {"type": "object", "required": ["data"], "properties": {
                                              "data": {"type": "string"}, "total_senhas": {"type": "integer"},
                                              "guiches": {"type": "integer"}, "seed": {"type": "integer"}}}, ok="201")},
        "/relatorios/quantitativo-geral": {"get": rel("Quantitativo geral (emitidas/atendidas)")},
        "/relatorios/quantitativo-por-tipo": {"get": rel("Quantitativo por tipo")},
        "/relatorios/detalhado": {"get": rel("Detalhado por senha", _PAG)},
        "/relatorios/tm": {"get": rel("Tempo médio (TM) por tipo")},
        "/relatorios/auditoria": {"get": rel("Auditoria (AA, guichê, senha, chamadas, início/fim)", _PAG)},
        "/relatorios/desempenho": {"get": rel("Indicadores de desempenho")},
    }
    erro = lambda d: {"description": d, "content": _json(_ref("Erro"))}  # noqa: E731
    return {
        "openapi": "3.0.3",
        "info": {"title": "Sistema de Controle de Atendimento — Laboratório de Análises Clínicas", "version": "1.0.0",
                 "description": "Back end do projeto final (Back End Frameworks). Erros seguem o formato `Erro`."},
        "servers": [{"url": "/api/v1"}],
        "paths": paths,
        "components": {
            "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}},
            "schemas": {
                "Erro": {"type": "object", "properties": {"erro": {"type": "object", "properties": {
                    "codigo": {"type": "string"}, "mensagem": {"type": "string"}, "detalhes": {},
                    "requisicao_id": {"type": "string"}}}}},
                "LoginReq": {"type": "object", "required": ["login", "senha"],
                             "properties": {"login": {"type": "string"}, "senha": {"type": "string"}}},
                "LoginResp": {"type": "object", "properties": {"access_token": {"type": "string"},
                              "token_type": {"type": "string"}, "expires_in": {"type": "integer"}, "usuario": {"type": "object"}}},
                "EmitirReq": {"type": "object", "required": ["tipo"],
                              "properties": {"tipo": {"type": "string", "enum": ["SP", "SG", "SE"]}}},
                "SenhaResp": {"type": "object", "properties": {"senha": {"type": "object", "properties": {
                    "id": {"type": "integer"}, "numero": {"type": "string", "example": "261123-SP001"},
                    "tipo": {"type": "string"}, "prioridade": {"type": "integer"}, "sequencia": {"type": "integer"},
                    "status": {"type": "string"}, "emitida_em": {"type": "string", "format": "date-time"}}}}},
                "Painel": {"type": "object", "properties": {"expediente_aberto": {"type": "boolean"},
                          "ultimas_chamadas": {"type": "array", "items": {"type": "object", "properties": {
                              "chamada_id": {"type": "integer"}, "mais_recente": {"type": "boolean"},
                              "senha": {"type": "string"}, "tipo": {"type": "string"}, "prioridade": {"type": "integer"},
                              "sequencia": {"type": "integer"}, "guiche": {"type": "integer"},
                              "chamada": {"type": "integer"}, "chamada_em": {"type": "string"},
                              "ultima_chamada": {"type": "boolean"}}}}}},
                "UsuarioReq": {"type": "object", "required": ["nome", "login", "senha"], "properties": {
                    "nome": {"type": "string"}, "login": {"type": "string"}, "senha": {"type": "string"},
                    "perfil": {"type": "string", "enum": ["ATENDENTE", "GESTOR"]}}},
            },
            "responses": {
                "NaoAutenticado": erro("Token ausente/inválido (NAO_AUTENTICADO)"),
                "Proibido": erro("Perfil sem permissão (ACESSO_NEGADO)"),
                "E409": erro("Conflito de regra de negócio: FORA_EXPEDIENTE, TRANSICAO_INVALIDA, "
                             "ATENDIMENTO_EM_ANDAMENTO, GUICHE_OCUPADO..."),
                "E422": erro("Validação de entrada (VALIDACAO)"),
                "E401": erro("Credenciais inválidas"),
            },
        },
    }
