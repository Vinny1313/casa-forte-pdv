from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import get_db
from app.errors import ErroNegocio
from app.main import app
from app.models.base import Base

engine_test = create_engine(settings.database_url_test)
SessionTest = sessionmaker(bind=engine_test, autoflush=False, expire_on_commit=False)


# Rotas usadas só pelos testes do formato de erro.
_rotas_teste = APIRouter(prefix="/_teste")


class _CorpoTeste(BaseModel):
    valor: int = Field(gt=0)


@_rotas_teste.get("/erro")
def _erro():
    raise ErroNegocio("X", "msg", 409)


@_rotas_teste.post("/validacao")
def _validacao(corpo: _CorpoTeste):
    return corpo


@_rotas_teste.get("/conflito")
def _conflito():
    raise IntegrityError("INSERT ...", {}, Exception("violação"))


app.include_router(_rotas_teste)


@pytest.fixture(scope="session", autouse=True)
def _migrar_banco_de_teste() -> None:
    """Aplica 'alembic upgrade head' no casaforte_test uma vez, antes da suíte."""
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.attributes["url"] = settings.database_url_test
    command.upgrade(cfg, "head")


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
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
