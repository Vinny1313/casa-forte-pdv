from sqlalchemy import text


def test_migracoes_aplicadas_no_banco_de_teste(db):
    # a fixture de sessão roda "alembic upgrade head" no casaforte_test antes da suíte
    tabela = db.execute(text("SELECT to_regclass('public.alembic_version')")).scalar()
    assert tabela == "alembic_version"
