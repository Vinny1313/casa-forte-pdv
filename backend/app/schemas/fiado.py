from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.schemas.comum import Dinheiro, Entrada, Id, Saida
from app.schemas.venda import VendedorResumo


class PagamentoCriar(Entrada):
    cliente_id: Id
    valor: Dinheiro
    vendedor_id: Id  # quem recebeu


class PagamentoSaida(BaseModel):
    id: int
    cliente_id: int
    valor: Decimal
    vendedor: VendedorResumo
    criado_em: datetime
    saldo_devedor: Decimal  # saldo do cliente depois do pagamento


class Devedor(BaseModel):
    cliente_id: int
    nome: str
    telefone: str
    saldo_devedor: Decimal
    ultima_compra: datetime | None
    ultimo_pagamento: datetime | None


class ItemResumo(Saida):
    produto_nome: str
    quantidade: Decimal
    unidade: str
    preco_unitario: Decimal
    subtotal: Decimal


class Lancamento(BaseModel):
    """Linha do extrato do cliente. valor > 0 aumenta a dívida; valor < 0 abate."""

    data: datetime
    tipo: Literal["VENDA", "PAGAMENTO", "CANCELAMENTO"]
    venda_id: int | None
    descricao: str
    itens: list[ItemResumo]
    valor: Decimal
    saldo_apos: Decimal
