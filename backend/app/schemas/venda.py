from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StringConstraints

from app.schemas.comum import SEM_BYTE_NULO, Entrada, Id, Quantidade, Saida

FormaPagamento = Literal["A_VISTA", "A_PRAZO"]
StatusVenda = Literal["CONCLUIDA", "CANCELADA"]


class ItemCriar(Entrada):
    produto_id: Id
    quantidade: Quantidade


class VendaCriar(Entrada):
    vendedor_id: Id
    cliente_id: Id | None = None
    forma_pagamento: FormaPagamento
    itens: list[ItemCriar] = Field(min_length=1, max_length=100)
    # "A prazo exige cliente" fica no service, para responder com o código próprio CLIENTE_OBRIGATORIO.


class CancelamentoCriar(Entrada):
    vendedor_id: Id
    motivo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=200, pattern=SEM_BYTE_NULO)]


class VendedorResumo(Saida):
    id: int
    nome: str


class ClienteResumo(Saida):
    id: int
    nome: str
    telefone: str
    saldo_devedor: Decimal


class ItemVendaSaida(Saida):
    id: int
    produto_id: int
    produto_nome: str
    unidade: str
    quantidade: Decimal
    preco_unitario: Decimal  # congelado na venda (RN08)
    subtotal: Decimal


class VendaSaida(Saida):
    """Detalhe da venda: tudo o que o comprovante de retirada mostra."""

    model_config = ConfigDict(from_attributes=True, validate_by_name=True, validate_by_alias=True)

    id: int
    criado_em: datetime
    forma_pagamento: str
    status: str
    total: Decimal
    vendedor: VendedorResumo
    cliente: ClienteResumo | None
    itens: list[ItemVendaSaida]
    cancelada_em: datetime | None
    cancelada_por: VendedorResumo | None = Field(validation_alias="cancelador")
    motivo_cancelamento: str | None
    saldo_devedor_apos: Decimal | None  # saldo do cliente logo depois desta venda (comprovante)


class ProdutoAbaixoDoMinimo(Saida):
    id: int
    nome: str
    unidade: str
    estoque_atual: Decimal
    estoque_minimo: Decimal


class VendaCriada(VendaSaida):
    abaixo_do_minimo: list[ProdutoAbaixoDoMinimo]


class VendaResumo(Saida):
    """Linha do histórico de vendas."""

    id: int
    criado_em: datetime
    cliente_nome: str | None
    vendedor_nome: str
    total: Decimal
    forma_pagamento: str
    status: str
