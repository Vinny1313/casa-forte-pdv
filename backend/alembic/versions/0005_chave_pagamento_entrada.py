"""Chave de idempotência no pagamento do fiado e na entrada de estoque (revisão de 07/12).

Resposta perdida + segundo clique não pode abater a dívida nem somar o estoque duas vezes.
A coluna é opcional: quem não manda a chave continua funcionando como antes.

Revision ID: 0005
Revises: 0004
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABELAS = ("pagamentos_fiado", "movimentacoes_estoque")


def upgrade() -> None:
    for tabela in TABELAS:
        op.add_column(tabela, sa.Column("idempotency_key", sa.String(length=64), nullable=True))
        op.create_unique_constraint(f"uq_{tabela}_idempotency_key", tabela, ["idempotency_key"])


def downgrade() -> None:
    for tabela in TABELAS:
        op.drop_constraint(f"uq_{tabela}_idempotency_key", tabela, type_="unique")
        op.drop_column(tabela, "idempotency_key")
