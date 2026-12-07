"""Dados de partida dos critérios de aceite.

Idempotente: só grava em banco vazio (sem vendedores). Assim um produto renomeado pelo dono
não volta com o nome antigo e estoque de demonstração a cada reinício do container.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Cliente, Produto, Vendedor

VENDEDORES = ("Dono", "Ana", "Bruno", "Carlos")

PRODUTOS = (
    # nome, unidade, preço, estoque, mínimo, ativo
    ("Cimento CP-II 50kg", "SACO", "38.00", "20", "10", True),
    ("Fio 2,5mm", "M", "1.99", "100", "20", True),
    ("Areia Média", "KG", "0.15", "8", "10", True),  # já abaixo do mínimo (CA10)
    ("Tijolo 8 furos", "UN", "1.20", "500", "100", True),
    ("Argamassa AC-I", "SACO", "29.90", "15", "5", False),  # inativo (CA12)
)

CLIENTES = (("João Pedreiro", "92999990000"),)


def _existe(db: Session, modelo, nome: str) -> bool:
    return db.scalar(select(modelo.id).where(modelo.nome == nome)) is not None


def executar(db: Session) -> None:
    """Grava os dados em banco vazio e faz flush; quem chama decide o commit."""
    if db.scalar(select(Vendedor.id).limit(1)) is not None:
        return
    for nome in VENDEDORES:
        if not _existe(db, Vendedor, nome):
            db.add(Vendedor(nome=nome))
    for nome, unidade, preco, estoque, minimo, ativo in PRODUTOS:
        if not _existe(db, Produto, nome):
            db.add(
                Produto(
                    nome=nome,
                    unidade=unidade,
                    preco_venda=Decimal(preco),
                    estoque_atual=Decimal(estoque),
                    estoque_minimo=Decimal(minimo),
                    ativo=ativo,
                )
            )
    for nome, telefone in CLIENTES:
        if not _existe(db, Cliente, nome):
            db.add(Cliente(nome=nome, telefone=telefone))
    db.flush()


if __name__ == "__main__":
    from app.database import SessionLocal

    with SessionLocal() as sessao:
        executar(sessao)
        sessao.commit()
    print("Seed aplicado.")
