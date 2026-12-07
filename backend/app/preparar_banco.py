"""Cria o banco de testes (casaforte_test) se ele ainda não existir. Chamado pelo entrypoint.sh."""

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

from app.config import settings


def criar_banco_se_nao_existir(url_sqlalchemy: str) -> bool:
    """Devolve True se criou o banco, False se ele já existia."""
    url = make_url(url_sqlalchemy)
    nome = url.database
    conexao_admin = url.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(conexao_admin, autocommit=True) as con:
        existe = con.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nome,)).fetchone()
        if existe:
            return False
        con.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(nome)))
        return True


if __name__ == "__main__":
    criado = criar_banco_se_nao_existir(settings.database_url_test)
    print(f"Banco de testes {'criado' if criado else 'já existe'}.")
