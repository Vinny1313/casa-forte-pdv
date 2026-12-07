from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app import seed as seed_dados
from app.config import settings
from app.database import get_db
from app.errors import ErroNegocio
from app.main import app
from app.models import Cliente, Produto, Vendedor
from app.models.base import Base

# Os testes apagam e recriam o schema: nunca podem apontar para o banco da loja.
_url_teste = make_url(settings.database_url_test)
if not _url_teste.database.endswith("_test") or _url_teste.database == make_url(settings.database_url).database:
    raise RuntimeError(f"DATABASE_URL_TEST precisa apontar para um banco *_test, não para '{_url_teste.database}'.")
engine_test = create_engine(settings.database_url_test)
SessionTest = sessionmaker(bind=engine_test, autoflush=False, expire_on_commit=False)


# Rotas usadas só pelos testes do formato de erro.
_rotas_teste = APIRouter(prefix="/_teste")


class _CorpoTeste(BaseModel):
    valor: int = Field(gt=0)
    preco: Decimal | None = Field(default=None, max_digits=10, decimal_places=3)
    telefone: str | None = Field(default=None, pattern=r"^\d+$")
    nome: str | None = None
    itens: list[int] | None = None

    @field_validator("nome")
    @classmethod
    def _nome_longo(cls, v: str | None) -> str | None:
        if v is not None and len(v) < 2:
            raise ValueError("nome curto demais")
        return v


@_rotas_teste.get("/erro")
def _erro():
    raise ErroNegocio("X", "msg", 409)


@_rotas_teste.post("/validacao")
def _validacao(corpo: _CorpoTeste):
    return corpo


@_rotas_teste.get("/conflito")
def _conflito():
    raise IntegrityError("INSERT ...", {}, Exception("violação"))


@_rotas_teste.get("/integridade-real")
def _integridade_real(db: Session = Depends(get_db)):
    db.execute(text("CREATE TEMP TABLE IF NOT EXISTS _dup (id int PRIMARY KEY)"))
    db.execute(text("INSERT INTO _dup VALUES (1)"))
    db.execute(text("INSERT INTO _dup VALUES (1)"))


@_rotas_teste.get("/estoque-negativo")
def _estoque_negativo(db: Session = Depends(get_db)):
    db.add(Produto(nome="X", unidade="KG", preco_venda=Decimal("1"), estoque_atual=Decimal("-1")))
    db.flush()


@_rotas_teste.get("/valor-grande")
def _valor_grande(db: Session = Depends(get_db)):
    db.add(Produto(nome="X", unidade="KG", preco_venda=Decimal("100000000")))  # NUMERIC(10,2) vai até 99.999.999,99
    db.flush()


@_rotas_teste.get("/consulta")
def _consulta(db: Session = Depends(get_db)):
    return {"ok": db.execute(text("SELECT 1")).scalar()}


@_rotas_teste.get("/explode")
def _explode():
    raise RuntimeError("falha inesperada")


app.include_router(_rotas_teste)


def recriar_schema_de_teste() -> None:
    """Apaga o schema public do casaforte_test e reaplica todas as migrações.

    Assim uma migração editada depois de aplicada (ex.: 0001 ajustada à mão) nunca deixa schema velho.
    """
    with engine_test.begin() as con:
        con.execute(text("DROP SCHEMA public CASCADE"))
        con.execute(text("CREATE SCHEMA public"))
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.attributes["url"] = settings.database_url_test
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session", autouse=True)
def _migrar_banco_de_teste() -> None:
    """Recria o schema do casaforte_test e aplica 'alembic upgrade head' uma vez, antes da suíte."""
    recriar_schema_de_teste()


def _truncar_tudo() -> None:
    tabelas = [t.name for t in Base.metadata.sorted_tables]
    if tabelas:
        with engine_test.begin() as con:
            con.execute(text(f"TRUNCATE {', '.join(tabelas)} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db() -> Iterator[Session]:
    sessao = SessionTest()
    try:
        yield sessao
    finally:
        sessao.rollback()
        sessao.close()
        _truncar_tudo()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    def _db_do_teste() -> Iterator[Session]:
        # Como o get_db real: se a requisição falhar, desfaz a transação para a próxima funcionar.
        try:
            yield db
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[get_db] = _db_do_teste
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def seed(db: Session) -> dict:
    """Aplica o seed e devolve {nome: objeto} com vendedores, produtos e cliente.

    Commita, como no sistema real: um erro de negócio no meio do teste faz rollback e não pode apagar o seed.
    A fixture db limpa as tabelas no fim.
    """
    seed_dados.executar(db)
    db.commit()
    objetos: dict = {}
    for modelo in (Vendedor, Produto, Cliente):
        objetos.update({o.nome: o for o in db.scalars(select(modelo))})
    return objetos
