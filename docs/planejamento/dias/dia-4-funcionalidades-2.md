# Dia 4 — Funcionalidades II (venda, cancelamento, fiado, resumo) (qui 10/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Implementar o coração do sistema: a venda transacional, o cancelamento, o fiado com extrato e o resumo do dia.

**Tarefas:** 8, 9, 10 e 11, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dia 3 concluído.
- [ ] Ter lido os §4.1, §4.3, §4.4 e §7 do documento mestre.

> **Folga:** Se o dia apertar, a Tarefa 11 (resumo do dia) passa para a manhã do Dia 5: nada do back-end depende dela.

---

### Tarefa 8: Venda (o coração do sistema)

**Arquivos:**
- Criar: `backend/app/schemas/venda.py`, `backend/app/services/vendas.py`, `backend/app/routers/vendas.py`
- Teste: `backend/tests/test_vendas.py`, `backend/tests/test_concorrencia.py`

**Interfaces:**
- Consome: `obter_vendedor_ativo`, `validar_quantidade`, `arredondar_dinheiro`, `Quantidade`.
- Produz:
  - `VendaCriar`: `vendedor_id: int`, `cliente_id: int | None`, `forma_pagamento: Literal["A_VISTA","A_PRAZO"]`, `itens: list[ItemCriar]` (mínimo 1), com `ItemCriar(produto_id: int, quantidade: Quantidade)`. A regra "a prazo exige cliente" é checada no início de `criar_venda` (levanta `CLIENTE_OBRIGATORIO`), não num validador Pydantic, para manter o código de erro próprio. O `CHECK` do banco é a barreira final.
  - `vendas.criar_venda(db, dados: VendaCriar, chave: UUID) -> ResultadoVenda`, onde `ResultadoVenda(venda: Venda, abaixo_do_minimo: list[Produto], nova: bool)`.
  - Rota `POST /vendas`: header `Idempotency-Key` obrigatório (UUID). Responde `201` se a venda é nova e `200` com a mesma venda se a chave já existia. O corpo é `VendaSaida` (venda + itens + `abaixo_do_minimo: [{id, nome, estoque_atual, estoque_minimo}]`).
  - `GET /vendas?de=&ate=&forma=&status=`: mais recente primeiro, com o nome do cliente e do vendedor. `GET /vendas/{id}`: detalhe com itens, usado no comprovante.
- Algoritmo de `criar_venda`, nesta ordem (§4.1):
  1. Buscar venda pela chave. Se existir, devolver com `nova=False`.
  2. `obter_vendedor_ativo`. Se for a prazo sem `cliente_id`, `CLIENTE_OBRIGATORIO`.
  3. Somar as quantidades por `produto_id`.
  4. `SELECT produtos WHERE id IN (...) ORDER BY id FOR UPDATE`.
  5. Para cada produto: se inativo, `PRODUTO_INATIVO`; depois `validar_quantidade`; se a quantidade passar do `estoque_atual`, `ESTOQUE_INSUFICIENTE`.
  6. Se for a prazo, `SELECT cliente FOR UPDATE` (404 se não existir).
  7. Inserir a venda e os itens, com `preco_unitario = produto.preco_venda` e `subtotal = arredondar_dinheiro(q × p)`. `total = Σ subtotais`.
  8. Baixar o estoque e gravar `SAIDA_VENDA` com saldo anterior/posterior.
  9. Se for a prazo, `saldo_devedor += total`.
  10. Commit.
  - Corrida na chave: se dois pedidos com a mesma chave chegam juntos, o segundo bate no `UNIQUE`. Capturar o `IntegrityError` da chave, fazer rollback e devolver a venda existente.

- [ ] **Passo 1:** testes que falham:

```python
def test_ca02_venda_acima_do_estoque_bloqueada(client, seed): ...   # Cimento 10, pede 12 → 409 ESTOQUE_INSUFICIENTE,
    # mensagem == "Estoque insuficiente: Cimento CP-II 50kg — pedido 12, disponível 10."; estoque continua 10
def test_ca03_venda_baixa_estoque_e_aparece_na_listagem(client, seed): ...  # 50 → 45; GET /vendas tem total 190,00
def test_ca04_venda_fracionada_em_saco_recusada(client, seed): ...  # 422 QUANTIDADE_FRACIONADA
def test_ca05_venda_em_metros_aceita(client, seed): ...             # Fio 7.5 → estoque baixa 7.5
def test_ca06_a_prazo_sem_cliente_exige_cliente(client, seed): ...  # 422 CLIENTE_OBRIGATORIO
def test_ca07_a_prazo_gera_debito(client, seed): ...                # R$ 300,00 → saldo 300,00 e aparece em GET /fiado (Tarefa 10)
def test_ca11_preco_congelado(client, seed): ...                    # vende a 38, PUT preço 42 → item antigo continua 38,00
def test_ca12_produto_inativo_recusado_na_venda(client, seed): ...  # 409 PRODUTO_INATIVO
def test_rn02_registra_saida_venda(client, seed): ...               # uma SAIDA_VENDA por item, com saldo anterior/posterior
def test_mesmo_produto_duas_vezes_soma_antes_de_validar(client, seed): ...  # 6 + 6 com estoque 10 → 409
def test_subtotal_e_total_arredondados(client, seed): ...           # 7.333 m × 1,99 → subtotal 14,59; total = Σ subtotais
def test_retorna_itens_abaixo_do_minimo(client, seed): ...          # Cimento vendido até 4 → abaixo_do_minimo contém Cimento
def test_idempotencia_mesma_chave_uma_venda(client, seed): ...      # 2 POSTs → 201 e 200, mesmo id, estoque baixa 1 vez
def test_sem_idempotency_key_recusado(client, seed): ...            # sem header e "abc" → 422 (atenção 3)
def test_quantidade_com_4_casas_recusada_na_venda(client, seed): ...  # (atenção 1)
def test_venda_sem_vendedor_ativo_recusada(client, seed): ...
```

`test_concorrencia.py`:

```python
# fixture local `produto_com_1_unidade` (commit real, não a sessão do teste), limpeza no teardown
def test_dois_terminais_vendem_o_ultimo_item(produto_com_1_unidade):
    # duas threads, cada uma com sua Session e uma chave diferente, sincronizadas por threading.Barrier(2)
    # esperado: exatamente 1 sucesso e 1 ErroNegocio ESTOQUE_INSUFICIENTE; estoque_atual == 0;
    # exatamente 1 SAIDA_VENDA para o produto
```

- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar o schema, o service (algoritmo acima) e o router.
- [ ] **Passo 4:** rodar a suíte inteira. Esperado: verde. Rodar `for i in 1 2 3 4 5; do docker compose exec backend pytest tests/test_concorrencia.py -q; done`. Esperado: 5 de 5 verdes.
- [ ] **Passo 5:** commit `feat: registro de venda com bloqueio, idempotência e preço congelado`.

### Tarefa 9: Cancelamento (RN10)

**Arquivos:**
- Modificar: `backend/app/services/vendas.py`, `backend/app/routers/vendas.py`, `backend/app/schemas/venda.py`
- Teste: `backend/tests/test_cancelamento.py`

**Interfaces:**
- Produz:
  - `vendas.cancelar_venda(db, venda_id: int, vendedor_id: int, motivo: str) -> Venda`.
  - Rota `POST /vendas/{id}/cancelar {vendedor_id, motivo}`, com `motivo` de 5 a 200 caracteres.
- Ordem: `FOR UPDATE` na venda (se já estiver `CANCELADA`, `VENDA_JA_CANCELADA`) → produtos por `id` → cliente se for a prazo. Se for a prazo e `saldo_devedor < total`, `CANCELAMENTO_BLOQUEADO`. Depois: devolver o estoque com `ESTORNO_CANCELAMENTO`, abater `total` do saldo se for a prazo, e gravar `status`, `cancelada_em`, `cancelada_por` e `motivo_cancelamento`.

- [ ] **Passo 1:** testes `test_cancela_a_vista_devolve_estoque`, `test_cancela_a_prazo_abate_saldo`, `test_a_prazo_com_pagamento_parcial_bloqueia` (venda 300, paga 100, cancelar → 409 `CANCELAMENTO_BLOQUEADO`, estoque e saldo intactos), `test_cancelar_duas_vezes_da_409_sem_estorno_duplo` (atenção 2), `test_motivo_curto_recusado`, `test_cancelamento_sem_vendedor_ativo_recusado`, `test_venda_cancelada_aparece_no_filtro_status`.
- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde.
- [ ] **Passo 5:** commit `feat: cancelamento de venda com estorno de estoque e débito`.

### Tarefa 10: Fiado, extrato do cliente e invariante do saldo

**Arquivos:**
- Criar: `backend/app/schemas/fiado.py`, `backend/app/services/fiado.py`, `backend/app/routers/fiado.py`
- Modificar: `backend/app/routers/clientes.py` (extrato)
- Teste: `backend/tests/test_fiado.py`, `backend/tests/test_invariante.py`

**Interfaces:**
- Produz:
  - `fiado.registrar_pagamento(db, cliente_id: int, valor: Decimal, vendedor_id: int) -> PagamentoFiado`. Faz `FOR UPDATE` no cliente. Se `valor > saldo_devedor`, `PAGAMENTO_MAIOR_QUE_SALDO`.
  - `fiado.listar_devedores(db, ordem: Literal["valor","data"] = "valor") -> list[Devedor]`, com `Devedor(cliente_id, nome, telefone, saldo_devedor, ultima_compra: datetime | None, ultimo_pagamento: datetime | None)`.
  - `fiado.extrato_cliente(db, cliente_id: int) -> list[Lancamento]`, com `Lancamento(data, tipo: Literal["VENDA","PAGAMENTO","CANCELAMENTO"], venda_id: int | None, descricao: str, itens: list[ItemResumo], valor: Decimal, saldo_apos: Decimal)`, em ordem cronológica. O `saldo_apos` é calculado acumulando os lançamentos.
  - Rotas `GET /fiado?ordem=`, `POST /fiado/pagamentos {cliente_id, valor, vendedor_id}` → 201, `GET /clientes/{id}/extrato`.

- [ ] **Passo 1:** testes que falham:

```python
def test_ca07_devedor_aparece_em_contas_a_receber(client, seed): ...   # saldo 300,00 em GET /fiado
def test_ca08_pagamento_parcial(client, seed): ...       # 300 − 100 → 200,00
def test_ca09_pagamento_maior_que_saldo_recusado(client, seed): ...
    # 409, mensagem == "Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00"; saldo continua 200,00
def test_pagamento_zero_recusado(client, seed): ...
def test_extrato_mostra_materiais_e_saldo_apos(client, seed): ...
    # venda a prazo (2 itens), pagamento, venda cancelada → 4 lançamentos, saldo_apos coerente, último == saldo_devedor
```

`test_invariante.py`: uma sequência fixa de 10 operações (vendas a prazo, pagamentos, cancelamentos, incluindo um bloqueado) e, depois de cada uma, `assert saldo_devedor == Σ total(A_PRAZO, CONCLUIDA) − Σ pagamentos`.

- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde, incluindo o `test_ca07` da Tarefa 8.
- [ ] **Passo 5:** commit `feat: fiado, extrato do cliente e teste de invariante do saldo`.

### Tarefa 11: Resumo do dia

**Arquivos:**
- Criar: `backend/app/services/dashboard.py`, `backend/app/routers/dashboard.py`
- Teste: `backend/tests/test_dashboard.py`

**Interfaces:**
- Produz:
  - `dashboard.resumo_do_dia(db, agora: datetime) -> ResumoDia`, com `ResumoDia(data: date, total_vendido: Decimal, qtd_vendas: int, total_a_receber: Decimal, estoque_baixo: list[ProdutoResumo])`.
  - "Hoje" é o dia de `agora` convertido para `settings.tz_loja`. Só conta vendas `CONCLUIDA`.
  - Rota `GET /dashboard`, que passa `datetime.now(UTC)`.

- [ ] **Passo 1:** testes `test_soma_so_vendas_concluidas_de_hoje`, `test_total_a_receber_e_soma_dos_saldos` e `test_venda_as_21h_de_manaus_conta_no_dia_local` (venda com `criado_em = 2026-12-11 01:00 UTC`, `agora = 2026-12-11 02:00 UTC` → `data == date(2026,12,10)` e a venda entra no total; atenção 4).
- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar, filtrando por `criado_em` entre o início e o fim do dia local, convertidos para UTC.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde.
- [ ] **Passo 5:** commit `feat: resumo do dia`.

---

## Fim do dia

- [ ] `test_ca02` a `test_ca09` e `test_ca11` verdes.
- [ ] Teste de concorrência verde 5 vezes seguidas.
- [ ] Teste de invariante do saldo verde.
- [ ] Pontos de atenção 2, 3 e 4 com teste verde.
- [ ] Back-end completo: toda a §6.3 respondendo.
- [ ] 4 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/10-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** A API completa. A partir daqui o front só consome, sem mudar regra.

**Próximo:** [Dia 5](dia-5-front-end.md)
