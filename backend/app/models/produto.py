from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Numeric, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, criado_em

UNIDADES = ("UN", "KG", "M", "SACO")
UNIDADES_INTEIRAS = ("UN", "SACO")


class Produto(Base):
    __tablename__ = "produtos"
    __table_args__ = (
        CheckConstraint("unidade IN ('UN','KG','M','SACO')", name="unidade_valida"),
        CheckConstraint("preco_venda > 0", name="preco_positivo"),  # RN09
        CheckConstraint("estoque_atual >= 0", name="estoque_nao_negativo"),  # RN01
        CheckConstraint("estoque_minimo >= 0", name="minimo_nao_negativo"),
        CheckConstraint(  # RN03
            "unidade NOT IN ('UN','SACO') "
            "OR (estoque_atual = trunc(estoque_atual) AND estoque_minimo = trunc(estoque_minimo))", name="inteiro_por_unidade"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    unidade: Mapped[str] = mapped_column(String(4))
    preco_venda: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    estoque_atual: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=Decimal("0"), server_default="0")
    estoque_minimo: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=Decimal("0"), server_default="0")
    ativo: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Caminho da foto servida pelo front (frontend/public/produtos/). Sem foto, a tela mostra um quadro vazio.
    imagem: Mapped[str | None] = mapped_column(String(120), default=None)
    criado_em: Mapped[datetime] = criado_em()
