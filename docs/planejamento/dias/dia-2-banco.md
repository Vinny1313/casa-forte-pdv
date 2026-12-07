# Dia 2 — Modelagem do banco (ter 08/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Criar as 7 tabelas com as constraints que garantem as regras críticas mesmo com bug no código, e os dados de partida dos CAs.

**Tarefas:** 3 e 4, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dia 1 concluído (suíte verde, Alembic configurado).
- [ ] Ter lido o §3 do documento mestre.

---

### Tarefa 3: Modelos e migração inicial

**Arquivos:**
- Criar: `backend/app/models/__init__.py`, `base.py`, `vendedor.py`, `produto.py`, `cliente.py`, `venda.py` (Venda e ItemVenda), `pagamento.py`, `movimentacao.py`
- Criar: `backend/alembic/versions/0001_schema_inicial.py`
- Teste: `backend/tests/test_constraints.py`

**Interfaces:**
- Produz os modelos SQLAlchemy com os campos exatos da §3.2: `Vendedor`, `Produto`, `Cliente`, `Venda`, `ItemVenda`, `PagamentoFiado`, `MovimentacaoEstoque`. Tipos: quantidades `Numeric(10,3)`, dinheiro `Numeric(10,2)`, datas `DateTime(timezone=True)` com `server_default=func.now()`. `Venda.itens` é um relationship ordenado por `id`.
- Constraints (todas nomeadas, prefixo `ck_`): as da tabela da §3.2, incluindo `ck_produtos_inteiro_por_unidade`: `unidade NOT IN ('UN','SACO') OR estoque_atual = trunc(estoque_atual)`.
- Índices da §3.4, mais o `UNIQUE` parcial de `clientes.cpf_cnpj WHERE cpf_cnpj IS NOT NULL`.

- [ ] **Passo 1:** escrever os testes que falham. Cada um insere direto pelo ORM e espera `IntegrityError`:

```python
def test_estoque_negativo_recusado(db): ...       # estoque_atual = -1
def test_preco_zero_recusado(db): ...             # preco_venda = 0
def test_saco_fracionado_recusado(db): ...        # unidade SACO, estoque_atual = 2.5
def test_metro_fracionado_aceito(db): ...         # unidade M, estoque_atual = 7.5 → sem erro
def test_a_prazo_sem_cliente_recusado(db): ...    # forma A_PRAZO, cliente_id None
def test_saldo_negativo_recusado(db): ...         # saldo_devedor = -0.01
def test_idempotency_key_duplicada_recusada(db): ...
def test_cpf_cnpj_duplicado_recusado_mas_nulos_permitidos(db): ...
```

- [ ] **Passo 2:** `docker compose exec backend pytest tests/test_constraints.py -v`. Esperado: FAIL (modelos inexistentes).
- [ ] **Passo 3:** escrever os modelos e gerar `0001_schema_inicial.py` com `alembic revision --autogenerate`. Revisar à mão: constraints nomeadas, índice `DESC` e índice parcial (o autogenerate não cria esses dois sozinho).
- [ ] **Passo 4:** `docker compose exec backend pytest -v`. Esperado: todos passam. Conferir `alembic downgrade base && alembic upgrade head` sem erro.
- [ ] **Passo 5:** commit `feat(db): modelos e migração inicial com constraints`.

### Tarefa 4: Seed idempotente

**Arquivos:**
- Criar: `backend/app/seed.py`
- Modificar: `backend/entrypoint.sh` (chamar `python -m app.seed`)
- Teste: `backend/tests/test_seed.py`

**Interfaces:**
- Produz: `seed.executar(db: Session) -> None`. Cria só o que não existe, buscando pelo nome.
- Produz: fixture `seed` no `conftest.py`, que roda `seed.executar(db)` e devolve um dicionário `{nome: objeto}` com vendedores, produtos e cliente. As tarefas seguintes usam essa fixture.
- Dados fixos:
  - Vendedores "Dono", "Ana", "Bruno" e "Carlos".
  - "Cimento CP-II 50kg" (`SACO`, R$ 38,00, estoque 20, mínimo 10).
  - "Fio 2,5mm" (`M`, R$ 1,99, estoque 100, mínimo 20).
  - "Areia Média" (`KG`, R$ 0,15, estoque 8, mínimo 10), já abaixo do mínimo para o CA10.
  - "Tijolo 8 furos" (`UN`, R$ 1,20, estoque 500, mínimo 100).
  - "Argamassa AC-I" (`SACO`, inativo, para o CA12).
  - Cliente "João Pedreiro" (telefone `92999990000`, saldo 0).

- [ ] **Passo 1:** testes `test_seed_cria_dados_dos_cas` (confere nomes, unidades e estoques acima) e `test_seed_rodar_duas_vezes_nao_duplica` (contagens iguais após 2 execuções).
- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar `seed.executar` e o `if __name__ == "__main__"` com a própria sessão.
- [ ] **Passo 4:** rodar a suíte e conferir `docker compose down -v && docker compose up -d --build` subindo com os dados. Esperado: tudo verde.
- [ ] **Passo 5:** commit `feat(db): seed idempotente com os dados dos critérios de aceite`.

---

## Fim do dia

- [ ] `alembic downgrade base && alembic upgrade head` roda sem erro.
- [ ] `test_constraints.py` e `test_seed.py` verdes.
- [ ] `docker compose down -v && docker compose up -d --build` sobe com os dados do seed.
- [ ] 2 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/08-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** Os modelos SQLAlchemy e a fixture `seed`. As tarefas de funcionalidade testam em cima deles.

**Próximo:** [Dia 3](dia-3-funcionalidades-1.md)
