"""Migração 0004: bancos criados antes da 0003 ficaram com os produtos da base sem foto."""

import importlib.util
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.models import Produto
from app.seed import PRODUTOS

ARQUIVO = Path(__file__).parents[1] / "alembic" / "versions" / "0004_imagens_da_base.py"


def _migracao():
    spec = importlib.util.spec_from_file_location("migracao_0004", ARQUIVO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _produto(db, nome, imagem=None):
    p = Produto(nome=nome, unidade="UN", preco_venda=Decimal("1.00"), estoque_atual=Decimal("1"),
                estoque_minimo=Decimal("0"), ativo=True, imagem=imagem)
    db.add(p)
    db.flush()
    return p


def _imagem(db, nome):
    return db.scalar(select(Produto.imagem).where(Produto.nome == nome))


def test_produto_da_base_sem_foto_ganha_a_foto_da_base(db):
    _produto(db, "Tijolo 8 furos")
    _produto(db, "Areia Média")

    _migracao().preencher_imagens(db.connection())

    assert _imagem(db, "Tijolo 8 furos") == "/produtos/tijolo-8-furos.jpg"
    assert _imagem(db, "Areia Média") == "/produtos/areia-media.jpg"


def test_foto_escolhida_pelo_dono_nao_e_trocada(db):
    _produto(db, "Cimento CP-II 50kg", imagem="/produtos/brita-1.jpg")

    _migracao().preencher_imagens(db.connection())

    assert _imagem(db, "Cimento CP-II 50kg") == "/produtos/brita-1.jpg"


def test_produto_que_nao_e_da_base_continua_sem_foto(db):
    _produto(db, "Parafuso Sextavado")

    _migracao().preencher_imagens(db.connection())

    assert _imagem(db, "Parafuso Sextavado") is None


def test_migracao_cobre_todos_os_produtos_da_base():
    da_base = {nome: imagem for nome, *_, imagem in PRODUTOS}
    assert _migracao().IMAGENS == da_base
