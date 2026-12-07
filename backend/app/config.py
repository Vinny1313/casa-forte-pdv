from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuração lida das variáveis de ambiente (o docker-compose monta a partir do .env)."""

    database_url: str = "postgresql+psycopg://casaforte:casaforte@localhost:5432/casaforte"
    database_url_test: str = "postgresql+psycopg://casaforte:casaforte@localhost:5432/casaforte_test"
    tz_loja: str = "America/Manaus"


settings = Settings()
