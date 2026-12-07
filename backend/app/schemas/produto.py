from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import StringConstraints, computed_field

from app.schemas.comum import Dinheiro, Entrada, Id, Quantidade, QuantidadeOuZero, Saida, Texto
from app.schemas.vendedor import VendedorSaida

Unidade = Literal["UN", "KG", "M", "SACO"]
# Só fotos guardadas no próprio front: nada de endereço externo (o sistema funciona sem internet).
Imagem = Annotated[str, StringConstraints(max_length=120, pattern=r"^/produtos/[a-z0-9-]+\.(jpg|png|webp)$")]


class ProdutoCriar(Entrada):
    nome: Texto(120)
    unidade: Unidade
    preco_venda: Dinheiro
    estoque_minimo: QuantidadeOuZero = Decimal("0.000")
    estoque_inicial: QuantidadeOuZero = Decimal("0.000")
    imagem: Imagem | None = None
    vendedor_id: Id | None = None  # obrigatório quando há estoque inicial (vira uma ENTRADA)


class ProdutoAtualizar(Entrada):
    """Sem estoque_atual: o estoque só muda por entrada, venda ou cancelamento."""

    nome: Texto(120) | None = None
    unidade: Unidade | None = None
    preco_venda: Dinheiro | None = None
    estoque_minimo: QuantidadeOuZero | None = None
    ativo: bool | None = None
    imagem: Imagem | None = None


class ProdutoSaida(Saida):
    id: int
    nome: str
    unidade: str
    preco_venda: Decimal
    estoque_atual: Decimal
    estoque_minimo: Decimal
    ativo: bool
    imagem: str | None

    @computed_field
    @property
    def estoque_baixo(self) -> bool:  # CA10
        return self.estoque_atual <= self.estoque_minimo


class EntradaEstoque(Entrada):
    quantidade: Quantidade
    vendedor_id: Id


class MovimentacaoSaida(Saida):
    id: int
    tipo: str
    quantidade: Decimal
    saldo_anterior: Decimal
    saldo_posterior: Decimal
    vendedor: VendedorSaida
    venda_id: int | None
    criado_em: datetime
