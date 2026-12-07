"""Foto dos produtos da base em bancos criados antes da 0003.

A 0003 criou a coluna `imagem` vazia, e o seed só grava em banco novo. Quem já tinha o banco
ficou com os produtos da base sem foto. Esta migração preenche a foto só onde ela está vazia e o
nome é o da base: foto escolhida pelo dono e produto cadastrado pela loja não mudam.

A lista é uma cópia congelada de `app/seed.py` (migração não importa código da aplicação).

Revision ID: 0004
Revises: 0003
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

IMAGENS = {
    "Cimento CP-II 50kg": "/produtos/cimento-cp2.jpg",
    "Fio 2,5mm": "/produtos/fio-2-5mm.jpg",
    "Areia Média": "/produtos/areia-media.jpg",
    "Tijolo 8 furos": "/produtos/tijolo-8-furos.jpg",
    "Argamassa AC-I": "/produtos/argamassa-ac1.jpg",
    "Cal Hidratada 20kg": "/produtos/cal-hidratada.jpg",
    'Mangueira de Jardim 1/2"': "/produtos/mangueira-jardim.jpg",
    "Corda de Nylon 10mm": "/produtos/corda-nylon.jpg",
    "Brita 1": "/produtos/brita-1.jpg",
    "Prego 17x27": "/produtos/prego-17x27.jpg",
    "Bloco de Concreto 14x19x39": "/produtos/bloco-concreto.jpg",
    "Telha Colonial": "/produtos/telha-colonial.jpg",
}


def preencher_imagens(conexao) -> None:
    comando = sa.text("UPDATE produtos SET imagem = :imagem WHERE nome = :nome AND imagem IS NULL")
    for nome, imagem in IMAGENS.items():
        conexao.execute(comando, {"nome": nome, "imagem": imagem})


def upgrade() -> None:
    preencher_imagens(op.get_bind())


def downgrade() -> None:
    # Sem volta: não dá para saber quais fotos vieram desta migração e quais o dono escolheu.
    pass
