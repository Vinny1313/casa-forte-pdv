from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, criado_em
from app.models.cliente import Cliente
from app.models.vendedor import Vendedor


class PagamentoFiado(Base):
    __tablename__ = "pagamentos_fiado"
    __table_args__ = (CheckConstraint("valor > 0", name="valor_positivo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    vendedor_id: Mapped[int] = mapped_column(ForeignKey("vendedores.id"))  # quem recebeu
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    criado_em: Mapped[datetime] = criado_em()
    idempotency_key: Mapped[str | None] = mapped_column(String(64), unique=True)  # segundo clique não paga duas vezes

    cliente: Mapped[Cliente] = relationship()
    vendedor: Mapped[Vendedor] = relationship()
