# Dia 3 — Funcionalidades I (cadastros e estoque) (qua 09/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Entregar pela API os cadastros (vendedores, produtos, clientes), a entrada de mercadoria e o extrato do produto.

**Tarefas:** 5, 6 e 7, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dia 2 concluído (modelos e seed).
- [ ] Ter lido os §4.0, §4.2, §5 e §8 do documento mestre e a tabela de códigos de erro do cronograma.

---

### Tarefa 5: Utilitários de domínio e vendedores

**Arquivos:**
- Criar: `backend/app/services/numeros.py`, `backend/app/services/busca.py`, `backend/app/services/vendedores.py`
- Criar: `backend/app/schemas/vendedor.py`, `backend/app/routers/vendedores.py`
- Teste: `backend/tests/test_numeros.py`, `backend/tests/test_vendedores.py`

**Interfaces:**
- Produz:
  - `numeros.arredondar_dinheiro(valor: Decimal) -> Decimal` (`quantize(Decimal("0.01"), ROUND_HALF_UP)`).
  - `numeros.validar_quantidade(produto_nome: str, unidade: str, quantidade: Decimal) -> None`. Levanta `QUANTIDADE_FRACIONADA` (422) se a unidade for `UN`/`SACO` e a quantidade não for inteira.
  - `numeros.formatar_reais(valor: Decimal) -> str` → `"R$ 1.250,00"`. `numeros.formatar_qtd(q: Decimal) -> str` → `"7,5"`.
  - Tipos Pydantic reutilizáveis em `schemas/comum.py`: `Quantidade` (Decimal > 0, no máximo 3 casas), `Dinheiro` (Decimal > 0, no máximo 2 casas), `Texto(max)`.
  - `busca.escapar_like(termo: str) -> str` (escapa `\`, `%`, `_`; o chamador usa `ilike(f"%{t}%", escape="\\")`).
  - `vendedores.obter_vendedor_ativo(db, vendedor_id: int) -> Vendedor`. Levanta `VENDEDOR_INVALIDO` se não existir ou estiver inativo.
  - Rotas `GET /vendedores?ativo=`, `POST /vendedores {nome}`, `PUT /vendedores/{id} {nome?, ativo?}`.

- [ ] **Passo 1:** testes que falham:

```python
def test_arredonda_half_up():
    assert arredondar_dinheiro(Decimal("7.333") * Decimal("1.99")) == Decimal("14.59")
    assert arredondar_dinheiro(Decimal("0.005")) == Decimal("0.01")

def test_saco_recusa_fracionado():
    with pytest.raises(ErroNegocio) as e:
        validar_quantidade("Cimento CP-II 50kg", "SACO", Decimal("2.5"))
    assert e.value.codigo == "QUANTIDADE_FRACIONADA" and e.value.status == 422

def test_metro_aceita_fracionado():
    validar_quantidade("Fio 2,5mm", "M", Decimal("7.5"))  # não levanta

def test_escapar_like():
    assert escapar_like("50%_x") == "50\\%\\_x"

def test_vendedor_inativo_recusado(db): ...   # obter_vendedor_ativo → VENDEDOR_INVALIDO
def test_crud_vendedores(client): ...         # POST, GET ?ativo=true, PUT ativo=false some da lista de ativos
```

- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar as interfaces acima.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde.
- [ ] **Passo 5:** commit `feat: utilitários de domínio e cadastro de vendedores`.

### Tarefa 6: Produtos, entrada de estoque e extrato do produto

**Arquivos:**
- Criar: `backend/app/schemas/produto.py`, `backend/app/services/produtos.py`, `backend/app/routers/produtos.py`
- Teste: `backend/tests/test_produtos.py`

**Interfaces:**
- Consome: `validar_quantidade`, `escapar_like`, `obter_vendedor_ativo`, `Quantidade`, `Dinheiro`.
- Produz:
  - `produtos.listar(db, q: str | None, estoque_baixo: bool | None, ativo: bool | None) -> list[Produto]`, ordenado por nome. Estoque baixo é `estoque_atual <= estoque_minimo`.
  - `produtos.registrar_entrada(db, produto_id: int, quantidade: Decimal, vendedor_id: int) -> MovimentacaoEstoque`. Faz `FOR UPDATE` no produto, soma a quantidade e grava `ENTRADA` com saldo anterior/posterior.
  - `ProdutoSaida` inclui `estoque_baixo: bool` (calculado).
  - Rotas: `GET /produtos`, `POST /produtos`, `PUT /produtos/{id}` (inclui `ativo`), `POST /produtos/{id}/entradas {quantidade, vendedor_id}` → 201, `GET /produtos/{id}/movimentacoes` (mais recente primeiro).
  - `PUT` não altera `estoque_atual`: estoque só muda por entrada, venda ou cancelamento.

- [ ] **Passo 1:** testes que falham:

```python
def test_ca01_entrada_soma_estoque(client, seed): ...      # Cimento 20 + 30 → 50; uma ENTRADA com 20→50 e vendedor
def test_ca04_entrada_fracionada_em_saco_recusada(client, seed): ...   # 2.5 → 422 QUANTIDADE_FRACIONADA
def test_ca10_estoque_baixo_destacado(client, seed): ...   # Areia 8 ≤ 10 → estoque_baixo True; filtro ?estoque_baixo=true só traz ela
def test_ca12_inativo_fora_da_busca_de_venda(client, seed): ...   # ?ativo=true não traz Argamassa
def test_busca_com_porcento_nao_retorna_tudo(client, seed): ...   # ?q=% → []
def test_busca_maior_que_100_caracteres_recusada(client): ...     # 422
def test_entrada_sem_vendedor_ativo_recusada(client, seed): ...   # 422 VENDEDOR_INVALIDO
def test_entrada_zero_ou_negativa_recusada(client, seed): ...     # 422
def test_quantidade_com_4_casas_recusada(client, seed): ...       # 7.3335 → 422 ENTRADA_INVALIDA (atenção 1)
def test_mudar_unidade_com_estoque_fracionado_da_409(client, seed): ...   # Fio 7,5 → SACO → 409 CONFLITO_DADOS (atenção 5)
```

- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar o schema, o service e o router.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde.
- [ ] **Passo 5:** commit `feat: produtos, entrada de estoque e extrato do produto`.

### Tarefa 7: Clientes

**Arquivos:**
- Criar: `backend/app/schemas/cliente.py`, `backend/app/services/clientes.py`, `backend/app/routers/clientes.py`
- Teste: `backend/tests/test_clientes.py`

**Interfaces:**
- Produz:
  - `clientes.listar(db, q: str | None, com_debito: bool | None) -> list[Cliente]`. Busca por nome ou telefone.
  - Rotas `GET /clientes`, `POST /clientes`, `PUT /clientes/{id}`. `telefone` é normalizado para só dígitos, com 10 ou 11 dígitos. `cpf_cnpj` é opcional, só dígitos, com 11 ou 14. `saldo_devedor` é só leitura.
  - `GET /clientes/{id}/extrato` fica para a Tarefa 10.

- [ ] **Passo 1:** testes `test_cadastra_e_normaliza_telefone` (`"(92) 99999-0000"` → `"92999990000"`), `test_cpf_cnpj_duplicado_da_409`, `test_filtro_com_debito`, `test_saldo_nao_editavel_pelo_put`.
- [ ] **Passo 2:** rodar. Esperado: FAIL.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** rodar a suíte. Esperado: verde.
- [ ] **Passo 5:** commit `feat: cadastro de clientes`.

---

## Fim do dia

- [ ] `test_ca01`, `test_ca04` (entrada), `test_ca10` e `test_ca12` (busca) verdes.
- [ ] Busca com `%` não retorna tudo; termo acima de 100 caracteres recusado.
- [ ] Pontos de atenção 1 e 5 com teste verde.
- [ ] 3 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/09-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** `validar_quantidade`, `arredondar_dinheiro`, `obter_vendedor_ativo`, `escapar_like` e os tipos `Quantidade`/`Dinheiro`, usados pela venda no Dia 4.

**Próximo:** [Dia 4](dia-4-funcionalidades-2.md)
