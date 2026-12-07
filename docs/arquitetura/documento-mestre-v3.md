# Desafio Técnico — SyncForge (Documento Mestre do Projeto)

> **Versão 3 — 06/12/2026.** Versão enxuta, baseada no [`ADR-012`](adr/ADR-012-enxugamento.md). A arquitetura robusta anterior (v1 e v2) está arquivada em [`historico/arquitetura-robusta/`](historico/arquitetura-robusta/README.md), com a projeção de quando retomar cada peça. As mudanças estão resumidas no §13.

## 1. Contexto e Estrutura da Empresa

A **Casa Forte Materiais de Construção** é uma loja de bairro em Manaus, com **3 funcionários + o dono**.

Hoje o controle é manual (caderno e planilhas): estoque, vendas realizadas, **quem vendeu** e contas a receber ("fiado").

### Dores da Operação

* **Venda sem estoque:** vende um produto esgotado porque a planilha não foi atualizada.
* **Perda de controle do "fiado":** muitas vendas a prazo para pedreiros e empreiteiros, sem registro preciso **dos materiais retirados** nem do saldo devedor.
* **Confusão nas unidades de medida:** produtos em `SACO`, `M`, `KG` e `UN` geram erros na baixa de estoque.

### Diretriz Principal do Dono

Um **sistema web simples e de alta usabilidade**, que os funcionários consigam operar no balcão sem treinamento.

### Filosofia da Entrega

O enunciado pede um sistema **simples** e diz que **não precisa** de login, deploy, nota fiscal, multiempresa nem layout elaborado. Por isso este projeto não tenta ganhar pela quantidade de ferramentas. Ele busca ser **melhor do que o pedido** de três formas:

1. **Funcionar de primeira:** `docker compose up` e todos os critérios de aceite passando.
2. **Provar a qualidade:** cada regra e cada critério tem um teste automatizado, incluindo concorrência, com CI verde no GitHub.
3. **Entender o negócio:** além dos 6 diferenciais, dois recursos pequenos que atacam a dor do fiado: **extrato do cliente** e **comprovante de retirada**.

Regra de corte: **cada peça precisa responder a uma dor do dono ou a um critério de aceite.** O que não responde ficou de fora e está listado no §14, com o que eu faria em produção.

---

## 2. Arquitetura e Stack Tecnológica

### 2.1. Visão Geral

```mermaid
flowchart LR
  U[Navegador no balcão] -->|HTTP| F[Next.js<br/>telas + rewrite /api]
  F -->|/api/*| B[FastAPI<br/>routers → services]
  B -->|SQLAlchemy + psycopg 3| D[(PostgreSQL<br/>schema public)]
```

**3 containers** (`db`, `backend`, `frontend`), **nenhum serviço externo** e **um comando** para subir.

* **Next.js** cuida das telas. Ele repassa `/api/*` para o FastAPI (rewrite), então o navegador fala com uma origem só e não há CORS para configurar.
* **FastAPI** concentra as regras de negócio nos `services/`. Os `routers/` só recebem e devolvem dados.
* **PostgreSQL** é a fonte da verdade e garante as regras críticas com constraints, mesmo que haja um bug no código.

### 2.2. Stack e Justificativa

Versões conferidas no npm/PyPI em 06/12/2026.

| Camada | Tecnologia | Versão | Por que esta escolha |
| ----- | ----- | ----- | ----- |
| **Banco** | PostgreSQL | `17` (`postgres:17-alpine`, fixado por digest) | `NUMERIC` exato para dinheiro e metragem, `SELECT … FOR UPDATE` para concorrência e `CHECK` constraints como última barreira. |
| **Back-end** | Python + FastAPI + Uvicorn | `3.13` / `0.165.2` / `0.55.0` | `decimal.Decimal` nativo e validação automática com Pydantic. Endpoints **síncronos** (`def`): simples e corretos para o volume de uma loja. |
| **Dados** | SQLAlchemy + psycopg 3 + Alembic | `2.1.10` / `3.3.9` / `1.20.1` | Transações explícitas, `with_for_update()` e schema versionado numa migração inicial. |
| **Validação** | Pydantic | `2.14.4` | Tipos `Decimal`, limites de tamanho e mensagens de erro claras. |
| **Testes** | Pytest + httpx | `9.2.0` | Testes contra um PostgreSQL real, porque `FOR UPDATE`, `NUMERIC` e `CHECK` não se comportam igual no SQLite. |
| **Front-end** | Node + Next.js (App Router, JSX) + React | `24 LTS` / `16.5.0` / `19.3.1` | A tela de PDV precisa de um front reativo: carrinho, validação ao digitar, alertas. É a stack que eu domino. |
| **Estilo** | Tailwind CSS | `4.3.5` | Interface legível (fontes grandes, alto contraste) sem escrever CSS do zero. |
| **Ambiente** | Docker Compose v2 | Engine 27+ | Um comando para subir tudo, sem instalar Python ou Node na máquina. |
| **CI** | GitHub Actions | — | Roda os testes contra um PostgreSQL a cada push e mostra o badge no README. |

**Dependências Python (9):** `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `pydantic`, `pydantic-settings`, `pytest`, `httpx`. Todas fixadas com `==`. O `package-lock.json` vai versionado. Antes da entrega, rodar `pip-audit` e `npm audit`.

### 2.3. Estrutura de Pastas

```
casa-forte-pdv/
├── .github/workflows/ci.yml     # PostgreSQL + migração + pytest, e build do front, a cada push
├── docker-compose.yml           # db, backend, frontend
├── .env.example                 # Valores padrão que funcionam localmente
├── .gitignore
├── README.md                    # Como rodar (CA13), stack e porquê, o que ficou de fora, link para docs/
├── docs/
│   ├── README.md                # Índice da documentação
│   ├── desafio/                 # Enunciado original (PDF)
│   └── arquitetura/
│       ├── README.md            # Resumo da arquitetura
│       ├── documento-mestre-v3.md   # Este documento
│       ├── diario-bordo/        # Diário de bordo: um arquivo por dia (DD-MM-AAAA.md)
│       ├── decisoes.md          # Decisões curtas (§12)
│       ├── adr/                 # ADRs completos (ADR-012)
│       ├── diagramas/           # Mermaid: visão geral, modelo de dados, fluxo da venda
│       └── historico/           # Arquitetura robusta arquivada (v1, v2, avaliação)
├── backend/
│   ├── Dockerfile               # python:3.13-slim
│   ├── entrypoint.sh            # alembic upgrade head → seed idempotente → uvicorn
│   ├── requirements.txt
│   ├── alembic/                 # Uma migração inicial (tabelas, constraints, índices)
│   ├── app/
│   │   ├── main.py              # FastAPI, routers, tratamento de erros
│   │   ├── config.py            # Leitura do .env
│   │   ├── database.py          # Engine, sessão por request
│   │   ├── seed.py              # Dados dos critérios de aceite + vendedores (idempotente)
│   │   ├── models/              # Entidades SQLAlchemy
│   │   ├── schemas/             # Pydantic (entrada e saída)
│   │   ├── services/            # Regras RN01–RN10, locks, extrato, resumo do dia
│   │   └── routers/             # /produtos, /clientes, /vendas, /fiado, /vendedores, /dashboard
│   └── tests/                   # Regras, CAs, concorrência, idempotência, invariante do saldo
└── frontend/
    ├── Dockerfile               # node:24-alpine
    ├── next.config.mjs          # Rewrite /api/* → backend, headers básicos
    ├── package.json
    └── src/
        ├── app/
        │   ├── page.jsx                       # Resumo do dia
        │   ├── vendas/nova/page.jsx           # Balcão / PDV
        │   ├── vendas/page.jsx                # Histórico, filtros, cancelamento
        │   ├── vendas/[id]/comprovante/page.jsx  # Comprovante de retirada (impressão)
        │   ├── produtos/page.jsx              # Estoque, filtros, destaque de estoque baixo, entrada, extrato
        │   ├── clientes/page.jsx              # Cadastro, busca, edição
        │   ├── clientes/[id]/page.jsx         # Extrato do cliente
        │   ├── fiado/page.jsx                 # Devedores, saldos, registro de pagamento
        │   └── vendedores/page.jsx            # Lista simples: adicionar e inativar vendedor
        ├── components/SeletorVendedor.jsx     # "Vendedor: Ana ▾" no topo de todas as telas
        └── services/api.js                    # fetch relativo a /api
```

---

## 3. Modelo de Dados

### 3.1. Diagrama Entidade-Relacionamento

```mermaid
erDiagram
  VENDEDORES ||--o{ VENDAS : registra
  CLIENTES |o--o{ VENDAS : compra
  VENDAS ||--|{ ITENS_VENDA : contem
  PRODUTOS ||--o{ ITENS_VENDA : vendido_em
  PRODUTOS ||--o{ MOVIMENTACOES_ESTOQUE : movimenta
  VENDAS |o--o{ MOVIMENTACOES_ESTOQUE : origina
  VENDEDORES ||--o{ MOVIMENTACOES_ESTOQUE : responsavel
  CLIENTES ||--o{ PAGAMENTOS_FIADO : paga
  VENDEDORES ||--o{ PAGAMENTOS_FIADO : recebe
```

### 3.2. Tabelas e Constraints

Um schema só (`public`). As tabelas de venda, pagamento e movimentação **são** a trilha de auditoria: registram o quê, quanto, quando e quem, e nada é apagado.

| Tabela | Campos principais | Constraints que garantem regras |
|---|---|---|
| `vendedores` | `nome`, `ativo` | — |
| `produtos` | `nome`, `unidade`, `preco_venda`, `estoque_atual`, `estoque_minimo`, `ativo` | `unidade IN ('UN','KG','M','SACO')`, `preco_venda > 0` (RN09), `estoque_atual >= 0` (RN01), `estoque_minimo >= 0`. Para `UN`/`SACO`: `estoque_atual = trunc(estoque_atual)` (RN03) |
| `clientes` | `nome`, `telefone` (só dígitos), `cpf_cnpj` (opcional, único quando informado), `saldo_devedor` | `saldo_devedor >= 0` (RN06) |
| `vendas` | `idempotency_key` (único), `vendedor_id`, `cliente_id`, `forma_pagamento`, `status`, `total`, `criado_em`, `cancelada_em`, `cancelada_por`, `motivo_cancelamento` | `forma_pagamento IN ('A_VISTA','A_PRAZO')`, `status IN ('CONCLUIDA','CANCELADA')`, `total > 0`, `forma_pagamento <> 'A_PRAZO' OR cliente_id IS NOT NULL` (RN04) |
| `itens_venda` | `venda_id`, `produto_id`, `quantidade`, `preco_unitario`, `subtotal` | `quantidade > 0`, `preco_unitario > 0` (RN09). Preço copiado do produto na venda (RN08) |
| `pagamentos_fiado` | `cliente_id`, `vendedor_id` (quem recebeu), `valor`, `criado_em` | `valor > 0` |
| `movimentacoes_estoque` | `produto_id`, `tipo`, `quantidade`, `saldo_anterior`, `saldo_posterior`, `vendedor_id`, `venda_id`, `criado_em` | `tipo IN ('ENTRADA','SAIDA_VENDA','ESTORNO_CANCELAMENTO')` |

> O campo "quantidade em estoque" do enunciado é `estoque_atual` em todo o projeto.

### 3.3. Precisão e Arredondamento

* Quantidade: `NUMERIC(10,3)`, até 3 casas (ex.: `7,5 m`, `2,350 kg`).
* Dinheiro: `NUMERIC(10,2)`.
* **Subtotal do item** = `quantidade × preco_unitario`, arredondado para 2 casas com `ROUND_HALF_UP` e **gravado**. Exemplo: 7,333 m × R$ 1,99 = 14,59267 → **R$ 14,59**.
* **Total da venda** = soma dos subtotais já arredondados. O total sempre bate com a soma das linhas do comprovante.

### 3.4. Índices

Só os que têm uso claro:

* `vendas (idempotency_key)` único, para evitar venda duplicada.
* `vendas (criado_em DESC)` para o histórico e o resumo do dia.
* `vendas (cliente_id, criado_em DESC)` para o extrato do cliente.
* `movimentacoes_estoque (produto_id, criado_em DESC)` para o extrato do produto.

A busca de produtos usa `ILIKE` simples. Com algumas centenas de produtos, responde em milissegundos sem índice especial.

---

## 4. Fluxos Operacionais

### 4.0. Seletor de Vendedor ("quem vendeu", sem login)

O balcão tem um computador compartilhado. Pedir login a cada atendimento seria atrito, e todos que usam o sistema são funcionários. O risco real é **registrar a operação no nome errado**, então:

* O topo de todas as telas mostra **"Vendedor: Ana ▾"**. O último vendedor escolhido fica salvo no navegador (`localStorage`) daquele terminal.
* Venda, entrada de mercadoria, pagamento de fiado e cancelamento **exigem** um vendedor ativo. A API recusa a operação sem ele.
* O seed cria "Dono", "Ana", "Bruno" e "Carlos". A tela `/vendedores` permite adicionar e inativar.

### 4.1. Fluxo Principal: a Venda no Balcão (Mito Fundador)

*Começa com o atendimento no balcão e termina com o cliente retirando o material.*

1. **Abertura:** o atendente confere o vendedor no topo e clica em **"Nova Venda"**. O front gera um `Idempotency-Key` (UUID) para essa venda. A busca mostra só produtos **ativos** (RN07).
2. **Itens:**
   * **Unidade (RN03):** o campo aceita **vírgula** (`7,5`) e mostra a unidade ao lado ("sacos", "metros"). Para `UN` e `SACO`, a tela recusa decimais, e a API valida de novo com a unidade lida do banco.
   * **Estoque (RN01):** a tela mostra o disponível e avisa se a quantidade passar dele. A decisão final é da API, dentro da transação.
   * **Mesmo produto duas vezes:** as quantidades são **somadas** antes de validar o estoque.
3. **Pagamento (RN04):** à vista, o cliente é opcional. A prazo, o cliente é obrigatório, com cadastro rápido na mesma tela.
4. **Fechamento:** "Finalizar Venda" fica desabilitado com "Salvando…" até a resposta. A API executa tudo numa transação:

```mermaid
sequenceDiagram
  actor A as Atendente
  participant F as Next.js
  participant B as FastAPI (VendaService)
  participant D as PostgreSQL
  A->>F: Finalizar Venda (botão desabilitado)
  F->>B: POST /api/vendas com Idempotency-Key
  B->>D: BEGIN
  B->>D: Venda com essa chave já existe? Se sim, devolve a mesma
  B->>D: SELECT produtos ... ORDER BY id FOR UPDATE
  B->>B: Valida RN07 (ativo), RN03 (inteiro), RN01 (estoque, itens somados)
  alt Alguma regra falhou
    B->>D: ROLLBACK
    B-->>F: 409 ou 422 com mensagem clara
  else Tudo certo
    B->>D: SELECT cliente FOR UPDATE (se a prazo)
    B->>D: INSERT vendas e itens_venda (preço congelado, RN08)
    B->>D: UPDATE estoque e INSERT movimentacoes SAIDA_VENDA (RN02)
    B->>D: UPDATE saldo_devedor do cliente (RN05, se a prazo)
    B->>D: COMMIT
    B-->>F: 201 com a venda e os itens que ficaram abaixo do mínimo
  end
```

5. **Confirmação:** a tela mostra o resumo, o alerta de estoque baixo quando houver ("Cimento CP-II ficou com 4 sacos, mínimo 10") e o botão **"Imprimir comprovante"**.

Exemplo de mensagem de erro (RN01): *"Estoque insuficiente: Cimento CP-II 50kg — pedido 12, disponível 10."*

### 4.2. Fluxo do Estoque

1. **Cadastro e edição de produto:** nome, unidade, preço, estoque inicial e estoque mínimo.
2. **Entrada de mercadoria:** quantidade maior que zero (RN09) e inteira para `UN`/`SACO` (RN03). A linha do produto é bloqueada, a quantidade é somada e o sistema grava a `ENTRADA` com saldo anterior/posterior e o vendedor responsável.
3. **Destaque de estoque baixo:** `estoque_atual <= estoque_minimo` aparece destacado na listagem e no resumo do dia (CA10).
4. **Inativação:** o produto some da venda (RN07), mas continua no histórico.
5. **Extrato do produto:** modal com todas as movimentações.

### 4.3. Fluxo do Fiado

1. **Contas a receber:** clientes com saldo maior que zero, com a data da última compra e do último pagamento, ordenáveis por valor ou por data.
2. **Pagamento (RN06):** a linha do cliente é bloqueada (`FOR UPDATE`). Se o valor passar do saldo, a API recusa: *"Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00"* (CA09). O pagamento registra quem recebeu.
3. **Extrato do cliente** (`/clientes/[id]`): em ordem cronológica, cada venda a prazo **com os materiais retirados**, cada pagamento, cada cancelamento e o saldo após cada lançamento.
4. **Comprovante de retirada** (`/vendas/[id]/comprovante`): página feita para impressão (`window.print()`) com data, vendedor, cliente, itens (quantidade, unidade, preço, subtotal), total, forma de pagamento, saldo devedor após a compra e a linha *"Recebi os materiais acima: ________"*. Resolve a discussão "eu não levei isso".

### 4.4. Cancelamento de Venda (RN10)

Bloqueia a venda, os produtos (por ID) e o cliente, nessa ordem. Exige o **vendedor** e um **motivo** (mínimo de 5 caracteres), gravados na venda.

* **À vista:** devolve os itens ao estoque (`ESTORNO_CANCELAMENTO`) e marca a venda como `CANCELADA`. O dinheiro é devolvido fora do sistema.
* **A prazo:** só é permitido se `saldo_devedor >= total da venda`. Nesse caso, devolve o estoque, abate o total do saldo e marca como `CANCELADA`. Se o saldo for menor, o cliente já pagou parte desse valor, e a API recusa: *"Cliente já pagou parte deste valor. Registre a devolução manualmente."*

> Os pagamentos abatem o saldo total, sem vínculo com uma venda específica. Por isso a única medida verificável de "esta venda já foi paga" é o saldo. Essa regra nunca deixa o saldo negativo.

---

## 5. Escopo Obrigatório, Regras de Negócio e Critérios de Aceite

### 5.1. Módulos Obrigatórios

1. **Produtos e Estoque:** cadastrar, editar, listar, inativar, registrar entrada e destacar estoque baixo.
2. **Clientes:** cadastrar, editar e listar (`nome`, `telefone`, `cpf_cnpj` opcional).
3. **Vendas:** registrar venda (1+ itens, cliente opcional, à vista ou a prazo) com o vendedor, e listar o histórico (data, cliente, total, forma de pagamento, status).
4. **Contas a Receber (Fiado):** listar devedores e saldos e registrar pagamentos totais ou parciais.

### 5.2. Regras de Negócio

| Regra | Descrição | Onde é garantida |
|---|---|---|
| **RN01** | Venda bloqueada se algum item passar do estoque disponível. | Service (após `FOR UPDATE`, com itens somados) + `CHECK (estoque_atual >= 0)` |
| **RN02** | Baixa automática do estoque ao finalizar. | Service, na mesma transação, com `SAIDA_VENDA` registrada |
| **RN03** | `UN`/`SACO` só inteiros; `KG`/`M` aceitam decimais. | Tela + service (unidade lida do banco) + `CHECK` no produto |
| **RN04** | A prazo exige cliente; à vista pode ser sem cliente. | Pydantic + `CHECK` em `vendas` |
| **RN05** | Venda a prazo gera débito no valor total. | Service, na mesma transação |
| **RN06** | Pagamento não pode passar do saldo devedor. | Service (após `FOR UPDATE` no cliente) + `CHECK (saldo_devedor >= 0)` |
| **RN07** | Produto inativo não aparece para venda, mas fica no histórico. | Busca filtra `ativo` + service recusa produto inativo |
| **RN08** | Preço congelado na venda. | `itens_venda.preco_unitario` copiado na venda |
| **RN09** | Preços e quantidades nunca negativos nem zero. | Pydantic + `CHECK (> 0)` |
| **RN10** *(extensão)* | Cancelamento devolve estoque, registra estorno e abate o débito. A prazo, só se `saldo_devedor >= total`. Exige vendedor e motivo. | Service (§4.4) |

### 5.3. Critérios de Aceite

Cada CA tem um teste automatizado correspondente (`test_ca01_...` a `test_ca12_...`), e o seed cria exatamente os dados de partida ("Cimento CP-II 50kg", "Fio 2,5mm", "João Pedreiro"…), para o avaliador testar sem cadastrar nada.

| ID | Dado | Quando | Então |
| ----- | ----- | ----- | ----- |
| **CA01** | "Cimento CP-II 50kg" (`SACO`), estoque `20` | Registro entrada de `30` sacos | Estoque passa a `50` |
| **CA02** | Cimento com `10` em estoque | Tento vender `12` sacos | Venda bloqueada com mensagem clara; estoque continua `10` |
| **CA03** | Cimento com `50` em estoque | Finalizo venda de `5` sacos | Estoque passa a `45` e a venda aparece na listagem com o total correto |
| **CA04** | Produto em `SACO` | Informo `2,5` | Sistema recusa: só aceita inteiro |
| **CA05** | "Fio 2,5mm" em `M` | Vendo `7,5` metros | Venda aceita e estoque baixa `7,5` |
| **CA06** | Venda sem cliente | Escolho a prazo | Sistema exige cliente antes de finalizar |
| **CA07** | "João Pedreiro" sem débitos | Venda a prazo de R$ 300,00 | Aparece em contas a receber devendo R$ 300,00 |
| **CA08** | João devendo R$ 300,00 | Pagamento de R$ 100,00 | Saldo passa a R$ 200,00 |
| **CA09** | João devendo R$ 200,00 | Pagamento de R$ 250,00 | Sistema recusa e o saldo continua R$ 200,00 |
| **CA10** | Estoque mínimo `10`, atual `8` | Abro a listagem de produtos | Produto destacado como estoque baixo |
| **CA11** | Venda antiga do cimento a R$ 38,00 | Altero o preço para R$ 42,00 | Venda antiga continua com R$ 38,00 |
| **CA12** | Produto inativado | Abro a nova venda | Produto não aparece para seleção |
| **CA13** | Repositório clonado em máquina limpa | Sigo só o README | Projeto sobe e funciona sem perguntas (§11) |

---

## 6. Diferenciais e Extras

### 6.1. Os 6 Diferenciais do Enunciado

1. **Testes automatizados:** RN01, RN02 e RN06 em destaque, mais todos os CAs, concorrência, idempotência e invariante do saldo (§9).
2. **Docker Compose com um comando:** `docker compose up -d --build` sobe banco, API e front, aplica a migração e o seed.
3. **Histórico de movimentação de estoque:** `movimentacoes_estoque` + modal de extrato por produto.
4. **Resumo do dia:** total vendido hoje, total a receber e produtos com estoque baixo (com atalho para dar entrada).
5. **Busca e filtros:** busca em produtos, clientes e no PDV. Filtros: produtos (*estoque baixo*, *ativos/inativos*), clientes (*com débito*), vendas (*período*, *à vista/a prazo*, *concluída/cancelada*).
6. **Cancelamento com devolução ao estoque:** §4.4.

### 6.2. Extras Ligados às Dores do Dono

| Extra | Dor que resolve | Custo |
|---|---|---|
| **Extrato do cliente** | "Perco o controle dos materiais retirados e de quem deve quanto" | Uma consulta + uma tela |
| **Comprovante de retirada** | Discussão sobre o que foi levado no fiado | Uma página com CSS de impressão |
| **Seletor de vendedor** | "Quem vendeu?" | Uma tabela + um componente |
| **CI com badge** | (Para o avaliador) prova de que os testes passam | Um arquivo YAML |

### 6.3. API

| Método e rota | Uso |
|---|---|
| `GET /produtos?q=&estoque_baixo=&ativo=` · `POST /produtos` · `PUT /produtos/{id}` | Listagem, cadastro e edição (incluindo inativar) |
| `POST /produtos/{id}/entradas` · `GET /produtos/{id}/movimentacoes` | Entrada de mercadoria e extrato |
| `GET /clientes?q=&com_debito=` · `POST /clientes` · `PUT /clientes/{id}` · `GET /clientes/{id}/extrato` | Clientes e extrato |
| `POST /vendas` (header `Idempotency-Key`) · `GET /vendas?de=&ate=&forma=&status=` · `GET /vendas/{id}` | Venda, histórico e detalhe (usado no comprovante) |
| `POST /vendas/{id}/cancelar` | Cancelamento (vendedor + motivo) |
| `GET /fiado` · `POST /fiado/pagamentos` | Devedores e pagamento |
| `GET /vendedores` · `POST /vendedores` · `PUT /vendedores/{id}` | Vendedores |
| `GET /dashboard` | Resumo do dia |

Erros seguem um formato único: `{"erro": "ESTOQUE_INSUFICIENTE", "mensagem": "Estoque insuficiente: …"}`, com `422` para entrada inválida e `409` para regra de negócio violada.

---

## 7. Integridade e Concorrência

### 7.1. Bloqueio com Ordem Fixa

Toda operação que altera estoque ou saldo bloqueia as linhas com `SELECT ... FOR UPDATE`, **sempre na mesma ordem**, o que evita deadlock:

| Operação | Ordem de bloqueio |
|---|---|
| Venda | produtos (por `id` crescente) → cliente (se a prazo) |
| Entrada de estoque | produto |
| Pagamento de fiado | cliente |
| Cancelamento | venda → produtos (por `id` crescente) → cliente (se a prazo) |

Se dois terminais venderem o último saco ao mesmo tempo, o segundo espera o primeiro confirmar, lê o saldo atualizado e recebe o erro da RN01. Isso é provado por teste (§9).

### 7.2. Idempotência

O botão desabilitado não basta: se a rede travar e o atendente recarregar, a venda pode ser enviada de novo. O front gera um `Idempotency-Key` ao abrir a venda, e `vendas.idempotency_key` é `UNIQUE`. Se a chave já existir, a API devolve **a venda já criada** em vez de criar outra.

### 7.3. Invariante do Saldo

`clientes.saldo_devedor` é um acumulador, mantido para leitura rápida. A regra que ele precisa cumprir sempre:

```
saldo_devedor = Σ total das vendas A_PRAZO com status CONCLUIDA − Σ pagamentos
```

Um teste executa sequências de vendas, pagamentos e cancelamentos e confere essa igualdade.

---

## 8. Segurança (proporcional ao escopo)

**Sem login, por decisão.** O enunciado dispensa login, e o terminal do balcão é compartilhado (§4.0). A consequência é que **o sistema deve rodar só na rede da loja e nunca ficar exposto na internet**. Isso está escrito no README.

O que foi mantido, porque é barato e evita erros reais:

* **Validação de entrada** com Pydantic: tipos `Decimal`, valores maiores que zero, tamanhos máximos e telefone só com dígitos.
* **Queries parametrizadas** do SQLAlchemy em todas as consultas (sem SQL injection).
* **Busca:** termo com no máximo 100 caracteres e curingas `%` e `_` escapados antes do `ILIKE`.
* **Constraints no banco** (§3.2) como última barreira contra bugs.
* **Front:** o React escapa o conteúdo, e `dangerouslySetInnerHTML` não é usado. Headers básicos no `next.config.mjs` (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`).
* **Segredos:** `.env` no `.gitignore`. O `.env.example` só tem valores locais. O front não usa nenhuma variável `NEXT_PUBLIC_`, porque chama `/api` com caminho relativo.

O que eu faria em produção está no §14.

---

## 9. Testes e CI

**Ambiente:** Pytest contra um **PostgreSQL real** (banco `casaforte_test`, criado pelo `entrypoint.sh` se não existir, com a migração aplicada no início da suíte).

```
docker compose exec backend pytest
```

| Grupo | O que cobre |
|---|---|
| Regras | RN01–RN10. RN01, RN02 e RN06 com casos de borda. |
| Critérios de aceite | `test_ca01` a `test_ca12`, reproduzindo a tabela do §5.3. |
| Unidades e arredondamento | Inteiro vs. decimal por unidade, vírgula vs. ponto, `ROUND_HALF_UP`. |
| Concorrência | Duas threads, cada uma com sua sessão, vendendo o último item ao mesmo tempo: exatamente uma conclui, o estoque termina em 0 e só há uma `SAIDA_VENDA`. |
| Idempotência | A mesma chave enviada duas vezes gera uma única venda. |
| Invariante | Sequências de vendas, pagamentos e cancelamentos mantêm a igualdade do §7.3. |
| Entrada inválida | Vendedor ausente ou inativo recusado. `%` na busca não retorna tudo. Valores zero ou negativos recusados. |

**CI (`.github/workflows/ci.yml`):** a cada push, sobe um PostgreSQL 17 como serviço, instala as dependências, aplica a migração e roda o `pytest`. Em paralelo, roda `npm ci` e `npm run build` no front. O badge do resultado fica no topo do README.

---

## 10. Usabilidade no Balcão

* Seletor de vendedor sempre visível no topo.
* Botões críticos (*Finalizar Venda*, *Registrar Pagamento*, *Dar Entrada*) mostram carregando e ficam desabilitados até a resposta.
* Busca com debounce de 250 ms. Navegação por teclado no PDV (Enter adiciona o item).
* Quantidade aceita vírgula e mostra a unidade ao lado.
* Mensagens de erro dizem o produto, o valor pedido e o disponível.
* Fontes grandes, alto contraste e poucas ações por tela.

---

## 11. Execução Local (CA13)

**Pré-requisito:** Docker Desktop (ou Docker Engine 27+ com Compose v2). Não é preciso ter Python nem Node.

```
git clone <repositório>
cd casa-forte-pdv
cp .env.example .env          # no Windows (cmd): copy .env.example .env
docker compose up -d --build
```

Depois, abrir `http://localhost:3000`. Não há login: escolha o vendedor no topo e comece.

Na subida:

1. `db` sobe com healthcheck.
2. `backend` espera o `db` ficar saudável e executa o `entrypoint.sh`: `alembic upgrade head` → seed idempotente (cria só o que não existe) → Uvicorn.
3. `frontend` sobe depois do `backend`.

Comandos úteis:

```
docker compose exec backend pytest    # suíte de testes
docker compose down -v                # apaga tudo, inclusive os dados, para recomeçar do zero
```

---

## 12. Decisões Arquiteturais (resumo de [`decisoes.md`](decisoes.md))

| # | Decisão | Por quê |
|---|---|---|
| 1 | Núcleo enxuto + profundidade (ADR-012) | O enunciado pede simplicidade. Qualidade e entendimento do negócio pesam mais que quantidade de ferramentas. |
| 2 | `NUMERIC` + `Decimal` + `ROUND_HALF_UP` no subtotal | Dinheiro e metragem exatos, e o total bate com a soma das linhas. |
| 3 | `FOR UPDATE` com ordem fixa de bloqueio | Impede vender o mesmo último item duas vezes, sem deadlock. |
| 4 | `Idempotency-Key` em `POST /vendas` | Impede venda duplicada quando a rede falha. |
| 5 | Seletor de vendedor em vez de login | Terminal compartilhado: resolve "quem vendeu" sem atrito. O enunciado dispensa login. |
| 6 | Schema único, sem log de auditoria separado | As tabelas de venda, pagamento e movimentação já são o histórico. |
| 7 | Back-end síncrono (`def` + psycopg 3) | Simples e correto para o volume de uma loja. |
| 8 | Alembic com uma migração inicial | Schema versionado desde o primeiro dia. |
| 9 | RN10: a prazo só cancela se `saldo >= total` | Pagamentos não são vinculados a vendas. A regra é verificável e nunca deixa o saldo negativo. |
| 10 | Saldo desnormalizado + teste de invariante | Leitura rápida, com garantia testada de que não diverge do histórico. |
| 11 | Next.js no front (em vez de templates no FastAPI) | O PDV precisa de interface reativa, e é a stack que eu domino. |

---

## 13. O que mudou em relação à versão 2

* **Saiu:** login, JWT, cookies, RBAC, bcrypt, rate limit, `proxy.js` e revogação de token. Entrou o **seletor de vendedor**.
* **Saiu:** n8n e relatórios `.docx`/`.xlsx`.
* **Saiu:** deploy em nuvem (vira texto no §14).
* **Saiu:** schemas `app`/`audit`/`reports`, roles de banco separadas, `audit.eventos`, views de relatório e índice `pg_trgm`.
* **Entrou:** comprovante de retirada, CI no GitHub Actions e tabela de endpoints com formato de erro único.
* **Cancelamento:** passou a exigir motivo e vendedor, no lugar da restrição por perfil.
* **Documentação:** de 5 arquivos para um índice em `docs/`: enunciado em `docs/desafio/` e, em `docs/arquitetura/`, resumo, documento mestre, diário de bordo, decisões, ADRs, diagramas e histórico. O `README.md` da raiz fica só com o "como rodar".
* **Mantido:** precisão decimal, bloqueio com ordem fixa, idempotência, constraints, extrato do cliente, testes de concorrência e invariante, versões atualizadas.

---

## 14. O que ficou de fora / o que eu faria em produção

**Ficou de fora de propósito (o enunciado dispensa ou nenhuma dor pede):**

* **Login.** Em produção: um **PIN do dono** só para ações sensíveis (cancelar venda, alterar preço, inativar produto). Login completo só se a loja tiver acesso remoto.
* **Deploy.** Em produção: HTTPS, banco gerenciado com backup automático, usuário de banco sem privilégio de superusuário e a API acessível só pelo front.
* **Relatórios gerenciais** (mais vendidos, desempenho por vendedor, produtos parados): consultas simples sobre as tabelas existentes, se o dono pedir.
* Nota fiscal e multiempresa.

**Faria com mais tempo:**

* **Funcionamento sem internet:** rodar num mini-PC na rede da loja (o projeto já é local-first) ou uma fila offline no navegador.
* **Backup diário** com `pg_dump` agendado.
* **Testes E2E** da interface com Playwright.
* **Conversão de unidades** (ex.: vender cimento por kg a partir do saco).
* **Pagamento vinculado a vendas** (FIFO), que permitiria cancelamento parcial.

---

## Dados de Envio da Entrega

* **E-mail:** `contato.syncforge@gmail.com`
* **WhatsApp:** `(92) 98628-0305`
