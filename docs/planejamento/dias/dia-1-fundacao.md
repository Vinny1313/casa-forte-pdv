# Dia 1 — Fundação da infraestrutura (seg 07/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Deixar o repositório, os containers e a esteira de testes funcionando antes de qualquer regra de negócio.

**Tarefas:** 1 e 2, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Docker Desktop instalado e rodando (`docker compose version` mostra v2).
- [ ] Git instalado.
- [ ] Ter lido o §2 e o §11 do documento mestre.

---

### Tarefa 1: Repositório, Compose e esqueleto do back-end

**Arquivos:**
- Criar: `.gitignore`, `.env.example`, `docker-compose.yml`
- Criar: `backend/Dockerfile`, `backend/entrypoint.sh`, `backend/requirements.txt`
- Criar: `backend/app/main.py`, `backend/app/config.py`, `backend/app/database.py`, `backend/app/errors.py`
- Criar: `backend/tests/conftest.py`, `backend/tests/test_saude.py`

**Interfaces:**
- Produz:
  - `config.settings: Settings` com `database_url: str`, `database_url_test: str`, `tz_loja: str = "America/Manaus"`.
  - `database.engine`, `database.SessionLocal`, `database.get_db() -> Iterator[Session]` (sessão por request, `commit` explícito nos services).
  - `errors.ErroNegocio(Exception)` com `__init__(self, codigo: str, mensagem: str, status: int = 409)`.
  - Handlers em `main.py`: `ErroNegocio` → `{"erro","mensagem"}` com o status dele; `RequestValidationError` → `422 ENTRADA_INVALIDA`; `sqlalchemy.exc.IntegrityError` → `409 CONFLITO_DADOS`.
  - `GET /saude` → `{"status": "ok"}` (healthcheck do container).
  - Fixtures do pytest: `db` (sessão no `casaforte_test`, tabelas truncadas entre testes) e `client` (`TestClient` com `get_db` sobrescrito).

- [ ] **Passo 1:** `git init`, criar `.gitignore` (`.env`, `__pycache__/`, `node_modules/`, `.next/`, `.pytest_cache/`) e `.env.example` com `POSTGRES_USER=casaforte`, `POSTGRES_PASSWORD=casaforte`, `POSTGRES_DB=casaforte`, `TZ_LOJA=America/Manaus`.
- [ ] **Passo 2:** escrever `docker-compose.yml`: `db` com healthcheck `pg_isready` e volume nomeado; `backend` com `depends_on: db: condition: service_healthy`, porta `8000`, healthcheck em `/saude`; `frontend` reservado para a Tarefa 12.
- [ ] **Passo 3:** escrever o teste que falha:

```python
def test_saude(client):
    r = client.get("/saude")
    assert r.status_code == 200 and r.json() == {"status": "ok"}

def test_erro_negocio_formato(client):
    # rota de teste registrada só no conftest, que levanta ErroNegocio("X", "msg", 409)
    r = client.get("/_teste/erro")
    assert r.status_code == 409 and r.json() == {"erro": "X", "mensagem": "msg"}
```

- [ ] **Passo 4:** `docker compose up -d --build db` e `docker compose run --rm --entrypoint pytest backend tests/test_saude.py -v`. Esperado: FAIL (app inexistente).
- [ ] **Passo 5:** implementar `config.py`, `database.py`, `errors.py` e `main.py` com as interfaces acima. `entrypoint.sh`: cria `casaforte_test` se não existir (`psql ... -tc "SELECT 1 FROM pg_database WHERE datname='casaforte_test'"`), depois `alembic upgrade head` (vazio por enquanto), seed (vazio) e `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- [ ] **Passo 6:** `docker compose up -d --build` e depois `docker compose exec backend pytest -v`. Esperado: 2 passed. `curl localhost:8000/saude` devolve `{"status":"ok"}`.
- [ ] **Passo 7:** commit `chore: fundação do repositório, compose e esqueleto do back-end`.

### Tarefa 2: Alembic e CI

**Arquivos:**
- Criar: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/` (vazio)
- Criar: `.github/workflows/ci.yml`
- Modificar: `backend/tests/conftest.py` (aplicar `alembic upgrade head` no `casaforte_test` uma vez por sessão)

**Interfaces:**
- Consome: `config.settings.database_url_test`.
- Produz: job `backend` (Postgres 17 como serviço → `pip install` → `alembic upgrade head` → `pytest`) e job `frontend` (`npm ci` → `npm run build`, ativado a partir da Tarefa 12).

- [ ] **Passo 1:** configurar o Alembic lendo a URL de `settings` (nunca do `alembic.ini`) e com `target_metadata = Base.metadata`.
- [ ] **Passo 2:** no `conftest.py`, fixture de sessão que roda `command.upgrade(cfg, "head")` contra `casaforte_test`.
- [ ] **Passo 3:** `docker compose exec backend pytest -v`. Esperado: 2 passed, com a migração aplicada sem erro.
- [ ] **Passo 4:** escrever o `ci.yml`. No job `frontend`, cada passo depois do checkout leva `if: hashFiles('frontend/package.json') != ''`. O GitHub não aceita `hashFiles` no `if` do job (correção da revisão do Dia 1).
- [ ] **Passo 5:** commit `ci: alembic e pipeline do GitHub Actions`. Quando houver repositório remoto, conferir o CI verde.

---

## Fim do dia

- [ ] `docker compose up -d --build` sobe `db` e `backend` saudáveis.
- [ ] `docker compose exec backend pytest -v` → 2 passed.
- [ ] `curl localhost:8000/saude` → `{"status":"ok"}`.
- [ ] Um erro de teste sai no formato `{"erro","mensagem"}`.
- [ ] `ci.yml` versionado (verde quando houver remoto).
- [ ] 2 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/07-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** `get_db`, `ErroNegocio`, os handlers de erro e as fixtures `db` e `client`. Todo o resto da semana usa esses quatro.

**Próximo:** [Dia 2](dia-2-banco.md)
