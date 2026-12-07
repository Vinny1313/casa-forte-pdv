# Arquitetura — Resumo

Sistema web de balcão, estoque e fiado para a **Casa Forte Materiais de Construção**, feito para o desafio técnico da SyncForge ([enunciado](../desafio/)).

O documento completo é o [**documento mestre v3**](documento-mestre-v3.md). Esta página resume o essencial.

## Em uma frase

Um sistema simples de usar no balcão, com as regras de dinheiro e estoque garantidas no banco, que sobe com um comando e não depende de nenhum serviço externo.

## O que entrega

* **Os 4 módulos pedidos:** produtos e estoque, clientes, vendas, fiado.
* **As regras RN01–RN09 do enunciado e a RN10** (cancelamento de venda a prazo), com os critérios de aceite CA01–CA13.
* **Os 6 diferenciais:** testes, docker-compose, histórico de movimentação de estoque, resumo do dia, busca e filtros, cancelamento que devolve o estoque.
* **2 extras ligados às dores do dono:** extrato do cliente e comprovante de retirada para imprimir.

## Como é montado

```mermaid
flowchart LR
  U[Navegador no balcão] -->|HTTP| F[Next.js<br/>telas + rewrite /api]
  F -->|/api/*| B[FastAPI<br/>routers → services]
  B -->|SQLAlchemy + psycopg 3| D[(PostgreSQL<br/>schema public)]
```

| Camada | Tecnologia |
|---|---|
| Banco | PostgreSQL 17 |
| Back-end | Python 3.13, FastAPI (endpoints síncronos), SQLAlchemy 2.1, psycopg 3, Alembic, Pydantic 2 |
| Front-end | Node 24 LTS, Next.js 16, React 19, Tailwind 4 |
| Ambiente | Docker Compose: `db`, `backend`, `frontend` |
| Qualidade | Pytest contra PostgreSQL real e CI no GitHub Actions |

## As decisões que mais importam

1. **Sem login, com seletor de vendedor.** O enunciado dispensa login. O seletor registra "quem vendeu" sem atrito. Por isso o sistema roda só na rede da loja.
2. **Dinheiro e metragem exatos.** `NUMERIC` no banco, `Decimal` no Python e arredondamento por item.
3. **Nada de vender o mesmo item duas vezes.** Bloqueio de linha com ordem fixa e chave de idempotência na venda.
4. **O banco é a última barreira.** `CHECK` constraints impedem estoque e saldo negativos, mesmo com bug no código.
5. **O fiado sempre bate.** O saldo do cliente é guardado e um teste confere que ele é igual a vendas a prazo menos pagamentos.

A lista completa, com contexto e consequência, está em [`decisoes.md`](decisoes.md).

## O que ficou de fora, de propósito

Login, deploy, relatórios gerenciais, nota fiscal e multiempresa. O motivo está no [ADR-012](adr/ADR-012-enxugamento.md). O plano para produção está no §14 do documento mestre.

## Nesta pasta

| Arquivo / pasta | Para quê |
|---|---|
| [`documento-mestre-v3.md`](documento-mestre-v3.md) | Especificação completa: dados, fluxos, regras, API, testes, execução |
| [`diario-bordo/`](diario-bordo/README.md) | O que foi feito, quando e por quê: um arquivo por dia |
| [`decisoes.md`](decisoes.md) | Decisões curtas (D01–D11) |
| [`adr/`](adr/) | Decisões completas, com opções e trade-offs (ADR-012) |
| [`diagramas/`](diagramas/README.md) | Visão geral, modelo de dados e fluxo da venda |
| [`historico/`](historico/arquitetura-robusta/README.md) | Arquitetura robusta descontinuada (v1, v2) e quando retomá-la |
