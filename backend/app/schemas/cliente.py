import re
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator

from app.schemas.comum import Entrada, Saida, Texto


def _so_digitos(valor: object) -> object:
    return re.sub(r"\D", "", valor) if isinstance(valor, str) else valor


def _telefone(valor: object) -> object:
    valor = _so_digitos(valor)
    if isinstance(valor, str) and len(valor) not in (10, 11):
        raise ValueError("informe DDD e número (10 ou 11 dígitos)")
    return valor


def _cpf_cnpj(valor: object) -> object:
    valor = _so_digitos(valor)
    if valor == "":
        return None  # campo deixado em branco no formulário
    if isinstance(valor, str) and len(valor) not in (11, 14):
        raise ValueError("o CPF deve ter 11 números e o CNPJ, 14")
    return valor


Telefone = Annotated[str, BeforeValidator(_telefone)]
CpfCnpj = Annotated[str | None, BeforeValidator(_cpf_cnpj)]


class ClienteCriar(Entrada):
    nome: Texto(120)
    telefone: Telefone
    cpf_cnpj: CpfCnpj = None


class ClienteAtualizar(Entrada):
    """Sem saldo_devedor: o saldo só muda por venda a prazo, pagamento ou cancelamento."""

    nome: Texto(120) | None = None
    telefone: Telefone | None = None
    cpf_cnpj: CpfCnpj = None


class ClienteSaida(Saida):
    id: int
    nome: str
    telefone: str
    cpf_cnpj: str | None
    saldo_devedor: Decimal
    criado_em: datetime
