"""Foto do produto: caminho de um arquivo servido pelo front.

Revision ID: 0003
Revises: 0002
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("produtos", sa.Column("imagem", sa.String(length=120), nullable=True))


def downgrade() -> None:
    op.drop_column("produtos", "imagem")
