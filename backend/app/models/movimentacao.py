from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, criado_em
from app.models.produto import Produto
from app.models.vendedor import Vendedor

TIPOS = ("ENTRADA", "SAIDA_VENDA", "ESTORNO_CANCELAMENTO")


class MovimentacaoEstoque(Base):
    __tablename__ = "movimentacoes_estoque"
    __table_args__ = (
        CheckConstraint("tipo IN ('ENTRADA','SAIDA_VENDA','ESTORNO_CANCELAMENTO')", name="tipo_valido"),
        CheckConstraint("quantidade > 0", name="quantidade_positiva"),
        CheckConstraint("saldo_anterior >= 0 AND saldo_posterior >= 0", name="saldos_nao_negativos"),
        CheckConstraint(
            "(tipo = 'SAIDA_VENDA' AND saldo_posterior = saldo_anterior - quantidade) "
            "OR (tipo <> 'SAIDA_VENDA' AND saldo_posterior = saldo_anterior + quantidade)",
            name="saldo_confere",
        ),
        # Saída e estorno vêm de uma venda; entrada não.
        CheckConstraint("(tipo = 'ENTRADA') = (venda_id IS NULL)", name="venda_conforme_tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id"))
    tipo: Mapped[str] = mapped_column(String(24))
    quantidade: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    saldo_anterior: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    saldo_posterior: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    vendedor_id: Mapped[int] = mapped_column(ForeignKey("vendedores.id"))
    venda_id: Mapped[int | None] = mapped_column(ForeignKey("vendas.id"))
    criado_em: Mapped[datetime] = criado_em()
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True)  # só nas entradas manuais

    produto: Mapped[Produto] = relationship()
    vendedor: Mapped[Vendedor] = relationship()


Index("ix_movimentacoes_estoque_produto_id_criado_em", MovimentacaoEstoque.produto_id, MovimentacaoEstoque.criado_em.desc())
