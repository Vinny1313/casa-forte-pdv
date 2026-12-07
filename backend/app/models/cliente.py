from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Index, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, criado_em


class Cliente(Base):
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint("saldo_devedor >= 0", name="saldo_nao_negativo"),  # RN06
        CheckConstraint("telefone ~ '^[0-9]+$'", name="telefone_so_digitos"),
        CheckConstraint("cpf_cnpj ~ '^([0-9]{11}|[0-9]{14})$'", name="cpf_cnpj_formato"),  # NULL passa
        # Único só quando informado: vários clientes sem CPF/CNPJ convivem.
        Index("uq_clientes_cpf_cnpj", "cpf_cnpj", unique=True, postgresql_where=text("cpf_cnpj IS NOT NULL")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    telefone: Mapped[str] = mapped_column(String(20))
    cpf_cnpj: Mapped[str | None] = mapped_column(String(14))
    saldo_devedor: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"), server_default="0")
    criado_em: Mapped[datetime] = criado_em()
