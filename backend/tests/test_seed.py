from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import seed
from app.models import Cliente, Produto, Vendedor


def _contagens(db: Session) -> tuple[int, int, int]:
    return tuple(db.scalar(select(func.count()).select_from(m)) for m in (Vendedor, Produto, Cliente))


def test_seed_cria_dados_dos_cas(db: Session) -> None:
    seed.executar(db)

    nomes = set(db.scalars(select(Vendedor.nome)))
    assert nomes == {"Dono", "Ana", "Bruno", "Carlos"}

    produtos = {p.nome: p for p in db.scalars(select(Produto))}
    esperado = {
        "Cimento CP-II 50kg": ("SACO", Decimal("38.00"), Decimal("20"), Decimal("10"), True),
        "Fio 2,5mm": ("M", Decimal("1.99"), Decimal("100"), Decimal("20"), True),
        "Areia Média": ("KG", Decimal("0.15"), Decimal("8"), Decimal("10"), True),
        "Tijolo 8 furos": ("UN", Decimal("1.20"), Decimal("500"), Decimal("100"), True),
    }
    for nome, (unidade, preco, estoque, minimo, ativo) in esperado.items():
        p = produtos[nome]
        assert (p.unidade, p.preco_venda, p.estoque_atual, p.estoque_minimo, p.ativo) == (
            unidade,
            preco,
            estoque,
            minimo,
            ativo,
        )

    # CA10: a areia já começa abaixo do mínimo. CA12: a argamassa é inativa.
    assert produtos["Areia Média"].estoque_atual < produtos["Areia Média"].estoque_minimo
    assert produtos["Argamassa AC-I"].unidade == "SACO"
    assert produtos["Argamassa AC-I"].ativo is False

    joao = db.scalar(select(Cliente).where(Cliente.nome == "João Pedreiro"))
    assert joao.telefone == "92999990000"
    assert joao.saldo_devedor == Decimal("0")


def test_seed_rodar_duas_vezes_nao_duplica(db: Session) -> None:
    seed.executar(db)
    primeira = _contagens(db)
    seed.executar(db)
    assert _contagens(db) == primeira == (4, 12, 1)


def test_seed_nao_sobrescreve_dado_alterado(db: Session) -> None:
    seed.executar(db)
    cimento = db.scalar(select(Produto).where(Produto.nome == "Cimento CP-II 50kg"))
    cimento.estoque_atual = Decimal("3")
    db.flush()
    seed.executar(db)
    db.refresh(cimento)
    assert cimento.estoque_atual == Decimal("3")


def test_fixture_seed_devolve_objetos_por_nome(seed: dict) -> None:
    assert seed["Ana"].id is not None
    assert seed["Cimento CP-II 50kg"].unidade == "SACO"
    assert seed["João Pedreiro"].telefone == "92999990000"


def test_seed_nao_recria_produto_renomeado(db: Session) -> None:
    seed.executar(db)
    cimento = db.scalar(select(Produto).where(Produto.nome == "Cimento CP-II 50kg"))
    cimento.nome = "Cimento CP-II 50kg Votoran"
    db.flush()
    seed.executar(db)
    assert db.scalar(select(Produto).where(Produto.nome == "Cimento CP-II 50kg")) is None
    assert _contagens(db) == (4, 12, 1)
