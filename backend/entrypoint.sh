#!/bin/sh
# Sobe o back-end: prepara o banco de testes e inicia a API.
# Com argumentos (ex.: "docker compose run backend pytest"), executa o comando no lugar da API.
set -e

python -m app.preparar_banco
# Tarefa 2: alembic upgrade head
# Tarefa 4: python -m app.seed

if [ "$#" -gt 0 ]; then
  exec "$@"
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
