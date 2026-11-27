from datetime import date

from flask import request

from ..errors import ValidacaoError


def corpo_json(obrigatorio=True):
    d = request.get_json(silent=True)
    if d is None:
        if obrigatorio:
            raise ValidacaoError("O corpo da requisição deve ser um JSON válido.")
        return {}
    if not isinstance(d, dict):
        raise ValidacaoError("O corpo da requisição deve ser um objeto JSON.")
    return d


def texto(d, campo, minimo=1, maximo=255, obrigatorio=True, strip=True):
    v = d.get(campo)
    if v is None:
        if obrigatorio:
            raise ValidacaoError(f"O campo '{campo}' é obrigatório.", detalhes={"campo": campo})
        return None
    if not isinstance(v, str):
        raise ValidacaoError(f"O campo '{campo}' deve ser texto.", detalhes={"campo": campo})
    v = v.strip() if strip else v
    if not minimo <= len(v) <= maximo:
        raise ValidacaoError(f"O campo '{campo}' deve ter entre {minimo} e {maximo} caracteres.",
                             detalhes={"campo": campo})
    return v


def inteiro(d, campo, minimo=1, maximo=10_000, obrigatorio=True, padrao=None):
    v = d.get(campo)
    if v is None:
        if obrigatorio:
            raise ValidacaoError(f"O campo '{campo}' é obrigatório.", detalhes={"campo": campo})
        return padrao
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= maximo:
        raise ValidacaoError(f"O campo '{campo}' deve ser um inteiro entre {minimo} e {maximo}.",
                             detalhes={"campo": campo})
    return v


def booleano(d, campo, padrao=None):
    v = d.get(campo, padrao)
    if v is not None and not isinstance(v, bool):
        raise ValidacaoError(f"O campo '{campo}' deve ser booleano.", detalhes={"campo": campo})
    return v


def paginacao():
    pagina = max(request.args.get("pagina", 1, type=int), 1)
    por_pagina = min(max(request.args.get("por_pagina", 100, type=int), 1), 500)
    return pagina, por_pagina


def data_iso(valor, campo):
    try:
        return date.fromisoformat(valor)
    except (TypeError, ValueError):
        raise ValidacaoError(f"O campo '{campo}' deve estar no formato AAAA-MM-DD.", detalhes={"campo": campo})
