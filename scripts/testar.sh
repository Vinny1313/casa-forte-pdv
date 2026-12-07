#!/usr/bin/env bash
# Roda todos os testes do Casa Forte numa pilha Docker separada (projeto "casaforte-teste"),
# sem tocar no banco da demonstração.
#
#   bash scripts/testar.sh            # back-end + front-end + operação completa
#   bash scripts/testar.sh --rapido   # pula a operação completa (só pytest e npm test)
#
# Precisa de Docker. O npm test roda se houver Node no computador; senão é pulado com aviso.
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"
[ -f .env ] || cp .env.example .env

# No Git Bash do Windows, o Docker precisa do caminho no formato C:/...
CAMINHO_BACK="$( (cd backend && pwd -W 2>/dev/null) || (cd backend && pwd) )"
CAMINHO_SCRIPTS="$( (cd scripts && pwd -W 2>/dev/null) || (cd scripts && pwd) )"
PROJETO=casaforte-teste
export PORTA_API="${PORTA_API:-18000}"
COMPOSE=(docker compose -p "$PROJETO")
# python3 do Windows pode ser só o atalho da Microsoft Store: usa o primeiro que roda de verdade.
PYTHON=""
for candidato in python3 python py; do
  if command -v "$candidato" >/dev/null 2>&1 && "$candidato" -c "import sys; sys.exit(sys.version_info < (3, 10))" >/dev/null 2>&1; then
    PYTHON="$candidato"; break
  fi
done

titulo() { printf '\n\033[1m== %s ==\033[0m\n' "$1"; }
desligar() { "${COMPOSE[@]}" down -v --remove-orphans >/dev/null 2>&1 || true; }
trap desligar EXIT

titulo "Subindo banco e API de teste (porta $PORTA_API)"
"${COMPOSE[@]}" up -d --build --wait db backend

titulo "Back-end: pytest"
"${COMPOSE[@]}" run --rm --no-deps -v "$CAMINHO_BACK:/app" backend pytest -q

titulo "Front-end: npm test"
if command -v npm >/dev/null 2>&1; then
  (cd frontend && { [ -d node_modules ] || npm ci; } && npm test)
else
  echo "Node/npm não encontrado: testes do front pulados."
fi

if [ "${1:-}" != "--rapido" ]; then
  titulo "Operação completa (ponta a ponta)"
  if [ -n "$PYTHON" ]; then
    "$PYTHON" scripts/operacao_completa.py --api "http://localhost:$PORTA_API"
  else
    docker run --rm --network host -v "$RAIZ/scripts:/scripts" python:3.13-alpine \
      python /scripts/operacao_completa.py --api "http://localhost:$PORTA_API"
  fi
fi

titulo "Tudo verde"
