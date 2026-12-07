"""Formato único de erro da API: {"erro": "<CODIGO>", "mensagem": "<texto para o atendente>"}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErroNegocio(Exception):
    """Regra de negócio violada (409) ou entrada inválida detectada no service (422)."""

    def __init__(self, codigo: str, mensagem: str, status: int = 409) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.status = status


# Tradução das mensagens mais comuns do Pydantic. O que não estiver aqui sai com a mensagem original.
_TRADUCOES = {
    "missing": "campo obrigatório",
    "greater_than": "deve ser maior que {gt}",
    "greater_than_equal": "deve ser maior ou igual a {ge}",
    "less_than_equal": "deve ser menor ou igual a {le}",
    "string_too_short": "deve ter pelo menos {min_length} caracteres",
    "string_too_long": "deve ter no máximo {max_length} caracteres",
    "decimal_max_places": "deve ter no máximo {decimal_places} casas decimais",
    "decimal_parsing": "deve ser um número",
    "int_parsing": "deve ser um número inteiro",
    "uuid_parsing": "deve ser um UUID válido",
    "literal_error": "valor não permitido",
    "too_short": "deve ter pelo menos {min_length} item(ns)",
    "decimal_max_digits": "deve ter no máximo {max_digits} dígitos",
    "decimal_whole_digits": "deve ter no máximo {whole_digits} dígitos antes da vírgula",
    "decimal_type": "deve ser um número",
    "string_pattern_mismatch": "formato inválido",
    "string_type": "deve ser um texto",
    "list_type": "deve ser uma lista",
    "dict_type": "deve ser um objeto",
    "model_type": "deve ser um objeto",
    "bool_parsing": "deve ser verdadeiro ou falso",
    "bool_type": "deve ser verdadeiro ou falso",
    "enum": "valor não permitido",
    "date_parsing": "deve ser uma data válida",
    "date_from_datetime_parsing": "deve ser uma data válida",
    "datetime_parsing": "deve ser uma data e hora válidas",
    "datetime_from_date_parsing": "deve ser uma data e hora válidas",
    "extra_forbidden": "campo não permitido",
    "float_parsing": "deve ser um número",
}

_HTTP = {
    404: ("NAO_ENCONTRADO", "Recurso não encontrado."),
    405: ("METODO_NAO_PERMITIDO", "Operação não permitida neste endereço."),
}


class _CtxSeguro(dict):
    """Formatação que não quebra se faltar uma chave no ctx do Pydantic."""

    def __missing__(self, chave: str) -> str:
        return "?"


def traduzir_validacao(erro: dict) -> str:
    """Primeira mensagem de validação do Pydantic, em português: '<campo>: <problema>.'"""
    tipo = erro.get("type", "")
    ctx = erro.get("ctx") or {}
    if tipo == "json_invalid":
        return "Requisição com JSON inválido."
    local = [str(p) for p in erro.get("loc", ()) if p not in ("body", "query", "path", "header")]
    campo = ".".join(local) or "requisição"
    if tipo == "value_error":
        texto = str(ctx.get("error") or erro.get("msg", "valor inválido")).removeprefix("Value error, ")
    elif tipo in _TRADUCOES:
        texto = _TRADUCOES[tipo].format_map(_CtxSeguro(ctx))
    else:
        texto = erro.get("msg", "valor inválido")
    return f"{campo}: {texto}."


def _corpo(codigo: str, mensagem: str) -> dict:
    return {"erro": codigo, "mensagem": mensagem}


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroNegocio)
    def _erro_negocio(_: Request, exc: ErroNegocio) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=_corpo(exc.codigo, exc.mensagem))

    @app.exception_handler(RequestValidationError)
    def _validacao(_: Request, exc: RequestValidationError) -> JSONResponse:
        erros = exc.errors()
        mensagem = traduzir_validacao(erros[0]) if erros else "Requisição inválida."
        return JSONResponse(status_code=422, content=_corpo("ENTRADA_INVALIDA", mensagem))

    @app.exception_handler(IntegrityError)
    def _integridade(_: Request, exc: IntegrityError) -> JSONResponse:
        diag = getattr(exc.orig, "diag", None)
        regra = getattr(diag, "constraint_name", None)
        detalhe = f"a regra {regra} do banco foi violada" if regra else "os dados violam uma regra do banco"
        return JSONResponse(status_code=409, content=_corpo("CONFLITO_DADOS", f"Operação recusada: {detalhe}."))

    @app.exception_handler(StarletteHTTPException)
    def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codigo, mensagem = _HTTP.get(exc.status_code, ("ERRO_HTTP", str(exc.detail)))
        return JSONResponse(status_code=exc.status_code, content=_corpo(codigo, mensagem), headers=exc.headers)

    @app.exception_handler(Exception)
    def _inesperado(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content=_corpo("ERRO_INTERNO", "Erro inesperado. Tente de novo."))
