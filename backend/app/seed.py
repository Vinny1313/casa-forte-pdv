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
    # nome, unidade, preço, estoque, mínimo, ativo, imagem
    # Os 5 primeiros são os dos critérios de aceite: não mude sem rever os testes.
    ("Cimento CP-II 50kg", "SACO", "38.00", "20", "10", True, "/produtos/cimento-cp2.jpg"),
    ("Fio 2,5mm", "M", "1.99", "100", "20", True, "/produtos/fio-2-5mm.jpg"),
    ("Areia Média", "KG", "0.15", "8", "10", True, "/produtos/areia-media.jpg"),  # já abaixo do mínimo (CA10)
    ("Tijolo 8 furos", "UN", "1.20", "500", "100", True, "/produtos/tijolo-8-furos.jpg"),
    ("Argamassa AC-I", "SACO", "29.90", "15", "5", False, "/produtos/argamassa-ac1.jpg"),  # inativo (CA12)
    # Base de demonstração: 3 produtos por unidade, todos acima do mínimo para não mexer no CA10.
    ("Cal Hidratada 20kg", "SACO", "18.50", "25", "5", True, "/produtos/cal-hidratada.jpg"),
    ("Mangueira de Jardim 1/2\"", "M", "3.50", "80", "10", True, "/produtos/mangueira-jardim.jpg"),
    ("Corda de Nylon 10mm", "M", "2.80", "60", "10", True, "/produtos/corda-nylon.jpg"),
    ("Brita 1", "KG", "0.12", "500", "100", True, "/produtos/brita-1.jpg"),
    ("Prego 17x27", "KG", "24.90", "25", "5", True, "/produtos/prego-17x27.jpg"),
    ("Bloco de Concreto 14x19x39", "UN", "3.90", "300", "50", True, "/produtos/bloco-concreto.jpg"),
    ("Telha Colonial", "UN", "2.10", "400", "100", True, "/produtos/telha-colonial.jpg"),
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
    for nome, unidade, preco, estoque, minimo, ativo, imagem in PRODUTOS:
        if not _existe(db, Produto, nome):
            db.add(
                Produto(
                    nome=nome,
                    unidade=unidade,
                    preco_venda=Decimal(preco),
                    estoque_atual=Decimal(estoque),
                    estoque_minimo=Decimal(minimo),
                    ativo=ativo,
                    imagem=imagem,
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
