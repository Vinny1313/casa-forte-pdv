from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, criado_em
from app.models.cliente import Cliente
from app.models.produto import Produto
from app.models.vendedor import Vendedor


class Venda(Base):
    __tablename__ = "vendas"
    __table_args__ = (
        CheckConstraint("forma_pagamento IN ('A_VISTA','A_PRAZO')", name="forma_pagamento_valida"),
        CheckConstraint("status IN ('CONCLUIDA','CANCELADA')", name="status_valido"),
        CheckConstraint("total > 0", name="total_positivo"),
        CheckConstraint("forma_pagamento <> 'A_PRAZO' OR cliente_id IS NOT NULL", name="a_prazo_exige_cliente"),  # RN04
        CheckConstraint(  # RN10: cancelada sempre diz quando, quem e por quê
            "(status = 'CONCLUIDA' AND cancelada_em IS NULL AND cancelada_por IS NULL AND motivo_cancelamento IS NULL) "
            "OR (status = 'CANCELADA' AND cancelada_em IS NOT NULL AND cancelada_por IS NOT NULL "
            "AND char_length(trim(motivo_cancelamento)) > 0)",
            name="cancelamento_auditado",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    vendedor_id: Mapped[int] = mapped_column(ForeignKey("vendedores.id"))
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id"))
    forma_pagamento: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="CONCLUIDA", server_default="CONCLUIDA")
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    criado_em: Mapped[datetime] = criado_em()
    cancelada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelada_por: Mapped[int | None] = mapped_column(ForeignKey("vendedores.id"))
    motivo_cancelamento: Mapped[str | None] = mapped_column(Text)
    # Saldo do cliente logo depois desta venda: o comprovante reimpresso mostra o valor do dia, não o de hoje.
    saldo_devedor_apos: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    vendedor: Mapped[Vendedor] = relationship(foreign_keys=[vendedor_id])
    cancelador: Mapped[Vendedor | None] = relationship(foreign_keys=[cancelada_por])
    cliente: Mapped[Cliente | None] = relationship()
    itens: Mapped[list["ItemVenda"]] = relationship(
        back_populates="venda", order_by="ItemVenda.id", cascade="save-update, merge"  # nada é apagado
    )

    @property
    def vendedor_nome(self) -> str:
        return self.vendedor.nome

    @property
    def cliente_nome(self) -> str | None:
        return self.cliente.nome if self.cliente else None


class ItemVenda(Base):
    __tablename__ = "itens_venda"
    __table_args__ = (
        CheckConstraint("quantidade > 0", name="quantidade_positiva"),
        CheckConstraint("preco_unitario > 0", name="preco_positivo"),  # RN09
        CheckConstraint("subtotal > 0", name="subtotal_positivo"),  # sem linha de R$ 0,00 no comprovante
        CheckConstraint("unidade IN ('UN','KG','M','SACO')", name="unidade_valida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venda_id: Mapped[int] = mapped_column(ForeignKey("vendas.id"), index=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id"))
    quantidade: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # copiado do produto na venda (RN08)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    unidade: Mapped[str] = mapped_column(String(4))  # congelada na venda, como o preço

    venda: Mapped[Venda] = relationship(back_populates="itens")
    produto: Mapped[Produto] = relationship()

    @property
    def produto_nome(self) -> str:
        return self.produto.nome


Index("ix_vendas_criado_em", Venda.criado_em.desc())
Index("ix_vendas_cliente_id_criado_em", Venda.cliente_id, Venda.criado_em.desc())
