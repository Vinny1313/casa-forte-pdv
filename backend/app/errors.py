"""Formato único de erro da API: {"erro": "<CODIGO>", "mensagem": "<texto para o atendente>"}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import psycopg.errors
from sqlalchemy.exc import DataError, IntegrityError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException


_log = logging.getLogger(__name__)


class ErroNegocio(Exception):
    """Regra de negócio violada (409) ou entrada inválida detectada no service (422)."""

    def __init__(self, codigo: str, mensagem: str, status: int = 409) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.status = status


def regra_violada(erro: Exception) -> str | None:
    """Nome da constraint que o PostgreSQL recusou (None se não for violação de constraint)."""
    return getattr(getattr(getattr(erro, "orig", None), "diag", None), "constraint_name", None)


def nao_encontrado(entidade: str) -> ErroNegocio:
    """404 no formato único: '<Entidade> não encontrado.'"""
    return ErroNegocio("NAO_ENCONTRADO", f"{entidade} não encontrado.", 404)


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
    "finite_number": "deve ser um número",
    "int_type": "deve ser um número inteiro",
    "int_from_float": "deve ser um número inteiro",
    "model_attributes_type": "deve ser um objeto",
}

_HTTP = {
    404: ("NAO_ENCONTRADO", "Recurso não encontrado."),
    405: ("METODO_NAO_PERMITIDO", "Operação não permitida neste endereço."),
}


# Texto para o atendente quando o banco recusa uma operação (CONFLITO_DADOS).
# Um teste garante que toda constraint dos modelos tem entrada aqui.
_VENDEDOR = "o vendedor informado não existe"
_PRODUTO = "o produto informado não existe"
_CLIENTE = "o cliente informado não existe"
_VENDA = "a venda informada não existe"
MENSAGENS_DO_BANCO = {
    "ck_clientes_saldo_nao_negativo": "o saldo devedor do cliente não pode ficar negativo",
    "ck_clientes_telefone_so_digitos": "o telefone deve ter só números",
    "uq_clientes_cpf_cnpj": "já existe um cliente com este CPF/CNPJ",
    "ck_produtos_estoque_nao_negativo": "o estoque não pode ficar negativo",
    "ck_produtos_inteiro_por_unidade": "produtos em UN ou SACO precisam de estoque e estoque mínimo inteiros",
    "ck_clientes_cpf_cnpj_formato": "o CPF deve ter 11 números e o CNPJ, 14",
    "ck_vendas_cancelamento_auditado": "venda cancelada precisa de data, responsável e motivo",
    "ck_itens_venda_unidade_valida": "a unidade do item deve ser UN, KG, M ou SACO",
    "ck_itens_venda_subtotal_positivo": "o subtotal do item ficou em R$ 0,00; aumente a quantidade",
    "ck_movimentacoes_estoque_saldos_nao_negativos": "o estoque não pode ficar negativo",
    "ck_movimentacoes_estoque_saldo_confere": "a movimentação não fecha com o saldo do estoque",
    "ck_movimentacoes_estoque_venda_conforme_tipo": "a movimentação não corresponde ao tipo informado",
    "ck_produtos_minimo_nao_negativo": "o estoque mínimo não pode ser negativo",
    "ck_produtos_preco_positivo": "o preço de venda deve ser maior que zero",
    "ck_produtos_unidade_valida": "a unidade deve ser UN, KG, M ou SACO",
    "ck_pagamentos_fiado_valor_positivo": "o valor do pagamento deve ser maior que zero",
    "fk_pagamentos_fiado_cliente_id_clientes": _CLIENTE,
    "fk_pagamentos_fiado_vendedor_id_vendedores": _VENDEDOR,
    "ck_vendas_a_prazo_exige_cliente": "venda a prazo precisa de um cliente",
    "ck_vendas_forma_pagamento_valida": "a forma de pagamento deve ser à vista ou a prazo",
    "ck_vendas_status_valido": "o status da venda é inválido",
    "ck_vendas_total_positivo": "o total da venda deve ser maior que zero",
    "fk_vendas_cancelada_por_vendedores": _VENDEDOR,
    "fk_vendas_cliente_id_clientes": _CLIENTE,
    "fk_vendas_vendedor_id_vendedores": _VENDEDOR,
    "uq_vendas_idempotency_key": "esta venda já foi registrada",
    "uq_pagamentos_fiado_idempotency_key": "este pagamento já foi registrado",
    "uq_movimentacoes_estoque_idempotency_key": "esta entrada já foi registrada",
    "ck_itens_venda_preco_positivo": "o preço do item deve ser maior que zero",
    "ck_itens_venda_quantidade_positiva": "a quantidade do item deve ser maior que zero",
    "fk_itens_venda_produto_id_produtos": _PRODUTO,
    "fk_itens_venda_venda_id_vendas": _VENDA,
    "ck_movimentacoes_estoque_quantidade_positiva": "a quantidade movimentada deve ser maior que zero",
    "ck_movimentacoes_estoque_tipo_valido": "o tipo de movimentação é inválido",
    "fk_movimentacoes_estoque_produto_id_produtos": _PRODUTO,
    "fk_movimentacoes_estoque_venda_id_vendas": _VENDA,
    "fk_movimentacoes_estoque_vendedor_id_vendedores": _VENDEDOR,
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
        _log.warning("Validação sem tradução: %s (%s)", tipo, erro.get("msg"))
        texto = "valor inválido"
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
        detalhe = MENSAGENS_DO_BANCO.get(regra or "", "os dados violam uma regra do banco")
        # Regra do banco recusada costuma ser bug (o service deveria ter barrado antes): fica no log.
        _log.warning("CONFLITO_DADOS: constraint %s recusou a operação", regra, exc_info=exc)
        return JSONResponse(status_code=409, content=_corpo("CONFLITO_DADOS", f"Operação recusada: {detalhe}."))

    @app.exception_handler(DataError)
    def _dado_fora_do_limite(_: Request, exc: DataError) -> JSONResponse:
        # Número maior que a coluna aceita (NUMERIC 10,2) ou texto longo demais.
        mensagem = "Operação recusada: um valor passa do limite permitido."
        _log.warning("ENTRADA_INVALIDA: valor fora do limite da coluna", exc_info=exc)
        return JSONResponse(status_code=422, content=_corpo("ENTRADA_INVALIDA", mensagem))

    @app.exception_handler(OperationalError)
    def _banco_ocupado(request: Request, exc: OperationalError) -> JSONResponse:
        # lock_timeout / statement_timeout (database.py): outro caixa segura o mesmo produto ou cliente.
        if isinstance(exc.orig, (psycopg.errors.LockNotAvailable, psycopg.errors.QueryCanceled)):
            _log.warning("SISTEMA_OCUPADO em %s %s: %s", request.method, request.url.path, exc.orig)
            mensagem = "O sistema está ocupado com outra operação neste item. Aguarde alguns segundos e tente de novo."
            return JSONResponse(status_code=503, content=_corpo("SISTEMA_OCUPADO", mensagem))
        return _inesperado(request, exc)

    @app.exception_handler(StarletteHTTPException)
    def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codigo, mensagem = _HTTP.get(exc.status_code, ("ERRO_HTTP", str(exc.detail)))
        return JSONResponse(status_code=exc.status_code, content=_corpo(codigo, mensagem), headers=exc.headers)

    @app.exception_handler(Exception)
    def _inesperado(request: Request, exc: Exception) -> JSONResponse:
        _log.error("ERRO_INTERNO em %s %s", request.method, request.url.path, exc_info=exc)
        return JSONResponse(status_code=500, content=_corpo("ERRO_INTERNO", "Erro inesperado. Tente de novo."))
