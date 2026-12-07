"""Achado 3 da revisão: o schema do casaforte_test é recriado a cada sessão, sem sobras de rodadas antigas."""

from sqlalchemy import text

from tests.conftest import engine_test, recriar_schema_de_teste


def test_recriar_schema_remove_sobras_e_reaplica_migracoes():
    with engine_test.begin() as con:
        con.execute(text("CREATE TABLE sobra_antiga (id int)"))

    recriar_schema_de_teste()

    with engine_test.connect() as con:
        assert con.execute(text("SELECT to_regclass('public.sobra_antiga')")).scalar() is None
        assert con.execute(text("SELECT to_regclass('public.alembic_version')")).scalar() == "alembic_version"


def test_testes_nunca_usam_o_banco_principal() -> None:
    from sqlalchemy.engine import make_url

    from app.config import settings
    from tests.conftest import engine_test

    assert engine_test.url.database.endswith("_test")
    assert make_url(settings.database_url).database != engine_test.url.database
