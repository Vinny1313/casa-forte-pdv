"""Comprovante congelado: saldo devedor logo após a venda e unidade do item no momento da venda.

Revision ID: 0002
Revises: 0001
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("vendas", sa.Column("saldo_devedor_apos", sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column("itens_venda", sa.Column("unidade", sa.String(length=4), nullable=True))
    op.execute("UPDATE itens_venda SET unidade = p.unidade FROM produtos p WHERE p.id = itens_venda.produto_id")
    op.alter_column("itens_venda", "unidade", nullable=False)
    op.create_check_constraint(
        op.f("ck_itens_venda_unidade_valida"), "itens_venda", "unidade IN ('UN','KG','M','SACO')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_itens_venda_unidade_valida"), "itens_venda", type_="check")
    op.drop_column("itens_venda", "unidade")
    op.drop_column("vendas", "saldo_devedor_apos")
