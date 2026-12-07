from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

# Ninguém espera um bloqueio para sempre: se um caixa travar segurando o produto, os outros recebem
# "sistema ocupado" em 5 s em vez de ficarem presos (e prenderem conexões do pool).
OPCOES_CONEXAO = {"options": "-c lock_timeout=5s -c statement_timeout=15s"}
engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=OPCOES_CONEXAO)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Uma sessão por request. Os services fazem o commit explicitamente."""
    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.close()
