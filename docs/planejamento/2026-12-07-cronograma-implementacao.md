# Casa Forte PDV — Cronograma de Implementação (1 semana)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este plano tarefa por tarefa. Os passos usam checkbox (`- [ ]`) para acompanhamento.

**Objetivo:** implementar o Casa Forte PDV descrito no documento mestre v3, de dentro para fora, em 7 dias, terminando com o CA13 ensaiado e a entrega pronta.

**Arquitetura:** três containers (`db`, `backend`, `frontend`) num Docker Compose. As regras de negócio ficam nos `services/` do FastAPI, protegidas por `CHECK` constraints no PostgreSQL. O Next.js repassa `/api/*` para o back-end, então tudo fica numa origem só.

**Stack:** PostgreSQL 17 · Python 3.13, FastAPI 0.165.2 (endpoints `def`), SQLAlchemy 2.1.10, psycopg 3.3.9, Alembic 1.20.1, Pydantic 2.14.4, Pytest 9.2.0 + httpx · Node 24 LTS, Next.js 16.5.0, React 19.3.1, Tailwind 4.3.5 · GitHub Actions.

**Especificação:** [`docs/arquitetura/documento-mestre-v3.md`](../arquitetura/documento-mestre-v3.md). As seções citadas (§) são desse documento. Em caso de dúvida, a especificação manda.

---

## Visão da semana

| Dia | Data | Fase | Tarefas | Pronto quando |
|---|---|---|---|---|
| 1 | seg 07/12 | Fundação da infraestrutura | 1, 2 | `docker compose up` sobe os 3 containers; `pytest` roda contra o Postgres; CI roda |
| 2 | ter 08/12 | Modelagem do banco | 3, 4 | Migração com todas as tabelas, constraints e índices; seed com os dados dos CAs |
| 3 | qua 09/12 | Funcionalidades I | 5, 6, 7 | Vendedores, produtos (com entrada e extrato) e clientes pela API, CA01/04/10/12 verdes |
| 4 | qui 10/12 | Funcionalidades II | 8, 9, 10, 11 | Venda, cancelamento, fiado, extrato e resumo do dia, CA02–CA09/CA11 verdes, concorrência e invariante provadas |
| 5 | sex 11/12 | Modelagem do front-end | 12, 13 | Layout, seletor de vendedor e telas de cadastro funcionando contra a API |
| 6 | sáb 12/12 | Integração | 14, 15, 16 | PDV, histórico, fiado, extrato, comprovante e resumo do dia de ponta a ponta |
| 7 | dom 13/12 | Refatoração, testes e entrega | 17, 18, 19 | Suíte completa verde no CI, README pronto, CA13 ensaiado numa pasta limpa |

**Folga:** os dias 3 e 4 são os mais densos. Se o dia 4 atrasar, a Tarefa 11 (resumo do dia) pode passar para a manhã do dia 5, porque nenhuma tarefa do back-end depende dela.

**Diário de bordo:** ao fim de cada dia, e sempre que o autor revisar ou aprovar uma atividade, criar ou atualizar o arquivo do dia em [`docs/arquitetura/diario-bordo/`](../arquitetura/diario-bordo/README.md) (`DD-MM-AAAA.md`, a partir do [`_modelo.md`](../arquitetura/diario-bordo/_modelo.md)).

---

## Restrições globais

- Versões fixadas com `==` em `backend/requirements.txt`, exatamente as da §2.2. `pydantic-settings` também fixado, na versão mais recente no dia. `package-lock.json` versionado.
- Imagens: `postgres:17-alpine` (fixada por digest), `python:3.13-slim`, `node:24-alpine`.
- Quantidade é `NUMERIC(10,3)` e dinheiro é `NUMERIC(10,2)`. No Python, sempre `Decimal`, nunca `float`.
- Subtotal = `quantidade × preco_unitario` arredondado com `ROUND_HALF_UP` para 2 casas e gravado. Total = soma dos subtotais arredondados (§3.3).
- Ordem de bloqueio (§7.1): venda → produtos por `id` crescente → cliente. Nenhuma operação bloqueia fora dessa ordem.
- Formato único de erro: `{"erro": "<CODIGO>", "mensagem": "<texto para o atendente>"}`. `422` para entrada inválida, `409` para regra de negócio violada, `404` para registro inexistente (§6.3).
- Venda, entrada de estoque, pagamento e cancelamento exigem `vendedor_id` de um vendedor **ativo** (§4.0).
- O campo de estoque se chama `estoque_atual` em todo o projeto.
- Busca: termo com no máximo 100 caracteres, `%` e `_` escapados antes do `ILIKE` (§8).
- Sem login, sem `NEXT_PUBLIC_*`, sem `dangerouslySetInnerHTML`. O front chama `/api` por caminho relativo.
- Textos de interface e mensagens de erro em português, dizendo produto, valor pedido e disponível (§10).
- O código fica na raiz do repositório (`desafio_davi/`), ao lado de `docs/`, com a estrutura da §2.3.

## Códigos de erro (fixados para todas as tarefas)

| Código | HTTP | Mensagem (modelo) |
|---|---|---|
| `ENTRADA_INVALIDA` | 422 | Primeira mensagem de validação do Pydantic, traduzida |
| `NAO_ENCONTRADO` | 404 | `"<Entidade> não encontrado."` |
| `METODO_NAO_PERMITIDO` | 405 | `"Operação não permitida neste endereço."` |
| `ERRO_INTERNO` | 500 | `"Erro inesperado. Tente de novo."` (qualquer exceção não tratada) |
| `VENDEDOR_INVALIDO` | 422 | `"Escolha um vendedor ativo no topo da tela."` |
| `QUANTIDADE_FRACIONADA` | 422 | `"<Produto> é vendido em <unidade>: informe uma quantidade inteira."` |
| `ESTOQUE_INSUFICIENTE` | 409 | `"Estoque insuficiente: <Produto> — pedido <q>, disponível <d>."` |
| `PRODUTO_INATIVO` | 409 | `"<Produto> está inativo e não pode ser vendido."` |
| `CLIENTE_OBRIGATORIO` | 422 | `"Venda a prazo exige um cliente."` |
| `PAGAMENTO_MAIOR_QUE_SALDO` | 409 | `"Pagamento de R$ <v> maior que o saldo devedor de R$ <s>"` |
| `VENDA_JA_CANCELADA` | 409 | `"Esta venda já foi cancelada."` |
| `CANCELAMENTO_BLOQUEADO` | 409 | `"Cliente já pagou parte deste valor. Registre a devolução manualmente."` |
| `CONFLITO_DADOS` | 409 | `"Operação recusada: <regra violada>."` (violação de `CHECK`/`UNIQUE` que escapou do service) |

Valores em reais nas mensagens no formato brasileiro (`R$ 1.250,00`), quantidades com vírgula (`7,5`).

## Pontos de atenção na revisão

Situações que a especificação implica, mas que nenhum CA testa. Cada uma ganhou um teste na tarefa dona do código.

1. **Quantidade com mais de 3 casas** (`7.3335` metros): o Postgres arredondaria em silêncio. A API deve recusar com `422 ENTRADA_INVALIDA`. Teste na Tarefa 6 e na Tarefa 8.
2. **Cancelar a mesma venda duas vezes** (duplo clique, duas abas): o segundo pedido deve dar `409 VENDA_JA_CANCELADA`, sem devolver o estoque de novo. Teste na Tarefa 9.
3. **Venda sem o header `Idempotency-Key`, ou com um valor que não é UUID:** `422 ENTRADA_INVALIDA`, nunca uma venda criada sem chave. Teste na Tarefa 8.
4. **Resumo do dia perto da meia-noite:** a loja fica em Manaus (UTC−4). Uma venda às 21h locais (01h UTC do dia seguinte) conta no dia local. Fuso configurável por `TZ_LOJA=America/Manaus`. Teste na Tarefa 11.
5. **Editar a unidade de um produto com estoque fracionado** (Fio com `7,5` m mudado para `SACO`): o `CHECK` do banco recusa. A API deve devolver `409 CONFLITO_DADOS`, não `500`. Teste na Tarefa 6.

---

# Tarefas por dia

Cada dia tem um arquivo próprio em [`dias/`](dias/), com pré-requisitos, as tarefas passo a passo e o checklist de fim do dia.

| Dia | Arquivo | Tarefas |
|---|---|---|
| 1 — seg 07/12 | [Fundação da infraestrutura](dias/dia-1-fundacao.md) | 1 e 2 |
| 2 — ter 08/12 | [Modelagem do banco](dias/dia-2-banco.md) | 3 e 4 |
| 3 — qua 09/12 | [Funcionalidades I (cadastros e estoque)](dias/dia-3-funcionalidades-1.md) | 5, 6 e 7 |
| 4 — qui 10/12 | [Funcionalidades II (venda, cancelamento, fiado, resumo)](dias/dia-4-funcionalidades-2.md) | 8, 9, 10 e 11 |
| 5 — sex 11/12 | [Modelagem do front-end](dias/dia-5-front-end.md) | 12 e 13 |
| 6 — sáb 12/12 | [Integração](dias/dia-6-integracao.md) | 14, 15 e 16 |
| 7 — dom 13/12 | [Refatoração, testes e entrega](dias/dia-7-entrega.md) | 17, 18 e 19 |

## Cobertura da especificação

| Especificação | Tarefa |
|---|---|
| §2 Arquitetura, compose, rewrite, versões | 1, 2, 12 |
| §3 Modelo de dados, precisão, índices | 3, 5 |
| §4.0 Seletor de vendedor | 5, 12 |
| §4.1 Venda | 8, 14 |
| §4.2 Estoque | 6, 13 |
| §4.3 Fiado, extrato, comprovante | 10, 15 |
| §4.4 Cancelamento | 9, 15 |
| §5 RN01–RN10, CA01–CA12 | 3, 6–10 |
| CA13 | 19 |
| §6.1 Diferenciais (testes, compose, movimentações, resumo, busca/filtros, cancelamento) | 1, 6, 8–11, 13, 15, 16 |
| §6.3 API e formato de erro | 1, 5–11 |
| §7 Bloqueio, idempotência, invariante | 8, 9, 10 |
| §8 Segurança proporcional | 1, 5, 6, 12 |
| §9 Testes e CI | 2, 8, 10, 18 |
| §10 Usabilidade | 12–16 |
| §11 Execução local | 1, 4, 19 |
