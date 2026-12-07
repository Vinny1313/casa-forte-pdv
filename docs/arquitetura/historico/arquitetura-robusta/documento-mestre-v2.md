# Desafio Técnico — SyncForge (Documento Mestre do Projeto)

> **Versão 2 — 06/12/2026.** Revisada a partir da avaliação de arquitetura (`avaliacao-arquitetura-v1.md`). A versão anterior está em `documento-mestre-v1.md`. **Arquivada em 06/12/2026:** ver `README.md` desta pasta. As mudanças estão resumidas no §13.

## 1. Contexto e Estrutura da Empresa

A **Casa Forte Materiais de Construção** é uma loja de bairro em Manaus, com **3 funcionários + o dono**.

Hoje o controle é manual (caderno e planilhas): estoque, vendas realizadas, **quem vendeu** e contas a receber ("fiado").

### Dores da Operação

* **Venda sem estoque:** vende um produto esgotado porque a planilha não foi atualizada.
* **Perda de controle do "fiado":** muitas vendas a prazo para pedreiros e empreiteiros, sem registro preciso **dos materiais retirados** nem do saldo devedor.
* **Confusão nas unidades de medida:** produtos em `SACO`, `M`, `KG` e `UN` geram erros na baixa de estoque.

### Diretriz Principal do Dono

Um **sistema web simples e de alta usabilidade**, que os funcionários consigam operar no balcão sem treinamento.

### Como o escopo foi organizado

O enunciado separa o que é **obrigatório** do que é **diferencial**, e pede os diferenciais *só depois que o obrigatório estiver funcionando*. Este projeto segue essa ordem em três níveis:

| Nível | Conteúdo | Regra |
|---|---|---|
| **1. Núcleo obrigatório** | 4 módulos, RN01–RN09, CA01–CA13 | Tem que funcionar com `docker compose up`, sem passos manuais. |
| **2. Diferenciais oficiais** | Os 6 itens listados no enunciado | Entram depois do núcleo testado. |
| **3. Extensões** | Login/RBAC, relatórios, automação n8n, deploy em nuvem | Só entram se **não** atrapalharem o CA13 nem o teste manual do avaliador. |

Cada peça da arquitetura precisa responder a uma dor do dono ou a um critério de aceite. Peças que não respondem a nada ficaram de fora ou são opcionais.

---

## 2. Arquitetura e Stack Tecnológica

### 2.1. Princípios

1. **Correção antes de amplitude.** Precisão decimal, transações ACID e bloqueio de concorrência são inegociáveis. Ferramentas a mais, não.
2. **Uma fonte da verdade.** O PostgreSQL guarda o estado e garante as regras críticas com constraints. A API aplica as regras de negócio. A interface só orienta o usuário.
3. **Local-first.** Tudo roda com um comando via Docker Compose. O deploy em nuvem é opcional (§11).
4. **Mesma origem.** O navegador fala só com o Next.js, que repassa `/api/*` para o FastAPI. Isso simplifica cookies, CORS e CSRF, tanto local quanto na nuvem.

### 2.2. Visão Geral

```mermaid
flowchart LR
  U[Navegador no balcão] -->|HTTPS, mesma origem| F[Next.js 16<br/>UI + proxy.js + rewrite /api]
  F -->|/api/* pela rede interna| B[FastAPI<br/>routers → services]
  B -->|psycopg 3 + pool| D[(PostgreSQL 17<br/>schemas app, audit, reports)]
  N[n8n — opcional<br/>profile automacao] -.->|X-API-Key<br/>GET /relatorios| B
  N -.->|SMTP| E[E-mail do dono]
```

### 2.3. Matriz de Tecnologias e Versões

Versões conferidas no npm/PyPI em 06/12/2026. A política de atualização está no §2.4.

| Camada | Tecnologia | Versão | Papel e justificativa |
| ----- | ----- | ----- | ----- |
| **Banco de dados** | PostgreSQL | `17` (imagem `postgres:17-alpine` fixada por digest) / Neon `17` | `NUMERIC(10,3)` para quantidades e `NUMERIC(10,2)` para dinheiro, sem erro de ponto flutuante. Bloqueio de linha (`FOR UPDATE`), constraints `CHECK` e roles com menor privilégio. |
| **Runtime back-end** | Python | `3.13` (imagem `python:3.13-slim` fixada por digest) | `decimal.Decimal` nativo e ecossistema maduro de ORM, validação e documentos. |
| **API** | FastAPI + Uvicorn | `0.165.2` / `0.55.0` | Validação integrada ao Pydantic e OpenAPI automático (desligado em produção). Endpoints **síncronos** (`def`), ver ADR-007. |
| **Validação e ORM** | Pydantic + SQLAlchemy + psycopg 3 | `2.14.4` / `2.1.10` / `psycopg[binary] 3.3.9` | Tipagem `Decimal` exata, sessões transacionais e pool de conexões. psycopg 3 é o driver recomendado pelos mantenedores (substitui o `psycopg2-binary`). |
| **Migrações** | Alembic | `1.20.1` | Versiona o schema. Roda automaticamente na subida do container (§10). |
| **Segurança** | PyJWT + bcrypt + slowapi | `2.15.1` / `5.1.0` / `0.1.10` | JWT em cookie `HttpOnly`, hash de senha e limite de tentativas no login. O bcrypt 5 recusa senhas acima de 72 bytes, então o schema limita o tamanho. |
| **Relatórios** | openpyxl + python-docx | `3.1.5` / `1.2.0` | Geração de `.xlsx` e `.docx` direto na API, sem serviço extra. |
| **Testes** | Pytest + httpx | `9.2.0` | Testes de regra, concorrência e segurança contra um PostgreSQL real. |
| **Runtime front-end** | Node.js | `24 LTS` (imagem `node:24-alpine` fixada por digest) | LTS ativo até abril de 2028. (O Node 20 saiu de suporte em 30/04/2026.) |
| **UI** | Next.js (App Router, JSX) + React | `16.5.0` / `19.3.1` | Rotas por pasta (`/vendas/nova`, `/produtos`, `/clientes`, `/fiado`), `proxy.js` para redirecionamento por perfil e rewrite de `/api`. Versões já corrigidas para CVE-2025-55182/66478 e CVE-2025-29927. |
| **Estilo** | Tailwind CSS | `4.3.5` | Utilitários para uma interface legível, com fontes grandes e alto contraste. |
| **Automação (opcional)** | n8n | `2.50.7` | Só no profile `automacao`: agenda e **envia por e-mail** os relatórios gerados pela API. Não acessa o banco. |
| **Orquestração local** | Docker Compose | Compose v2 (Engine 27+) | 3 serviços no núcleo (`db`, `backend`, `frontend`) e `n8n` opcional. Volumes nomeados `casaforte_pgdata` e `casaforte_n8n_data`. |

### 2.4. Política de Versões

* **Fixar sempre**: `==` no `requirements.txt`, `package-lock.json` versionado e imagens Docker fixadas por **tag + digest SHA256**.
* **Atualizar por PR**: Dependabot (ou Renovate) abre PRs de atualização, e a suíte de testes precisa passar antes do merge.
* **Nunca fixar versão com CVE crítico conhecido.** Antes da entrega, rodar `npm audit` e `pip-audit` e registrar o resultado no `DIARIO_DE_BORDO.md`.

### 2.5. Estrutura de Pastas

```
casa-forte-pdv/
├── docker-compose.yml           # db, backend, frontend (+ n8n no profile "automacao"); sem chave "version"
├── .env.example                 # Variáveis com valores de demonstração (nenhuma chave real)
├── .gitignore                   # Bloqueia .env, caches, artefatos gerados
├── DIARIO_DE_BORDO.md           # Registro cronológico das decisões e da evolução
├── README.md                    # Como rodar do zero (CA13), stack e porquê, o que ficou de fora
├── docs/
│   ├── 01-arquitetura-e-requisitos.md   # Este documento
│   ├── 02-diagramas.md                  # Diagramas Mermaid (arquitetura, sequência da venda, ER)
│   ├── 03-decisoes-arquiteturais.md     # ADR-001 a ADR-011 (§12)
│   ├── 04-api-e-seguranca.md            # Contratos, payloads, erros, matriz RBAC
│   └── 05-guia-deploy-cloud.md          # Deploy opcional (Neon + Railway + Vercel)
├── database/
│   └── initdb/01-roles.sh       # Cria roles app_migrator/app_user (senhas do .env) e o banco casaforte_test (roda só com volume vazio)
├── n8n/                         # Opcional (profile "automacao")
│   ├── bootstrap.sh             # Importa e ativa os workflows na subida
│   └── workflows/               # JSON exportados (envio agendado de relatórios)
├── backend/
│   ├── Dockerfile               # python:3.13-slim fixado por digest
│   ├── entrypoint.sh            # alembic upgrade head → seed idempotente → uvicorn
│   ├── requirements.txt         # Versões pinadas (==)
│   ├── alembic/                 # Migrações versionadas (schemas, tabelas, índices, views, grants)
│   ├── app/
│   │   ├── main.py              # FastAPI, headers de segurança, rate limit, docs off em produção
│   │   ├── config.py            # Leitura do .env (pydantic-settings)
│   │   ├── security.py          # JWT em cookie, RBAC, bcrypt, X-API-Key (somente relatórios)
│   │   ├── database.py          # Engine SQLAlchemy + psycopg 3, pool, sessão por request
│   │   ├── seed.py              # Dados dos CAs e usuários de demonstração (idempotente)
│   │   ├── cli.py               # check / seed / test (rodado via docker compose exec)
│   │   ├── models/              # Entidades SQLAlchemy (schema app)
│   │   ├── schemas/             # Pydantic v2 (decimais, limites, escape de busca)
│   │   ├── services/            # Regras RN01–RN10, locks, auditoria, extrato, relatórios
│   │   └── routers/             # /auth, /dashboard, /produtos, /clientes, /vendas, /fiado, /relatorios
│   └── tests/                   # Pytest: regras, CAs, concorrência, idempotência, invariantes, segurança
└── frontend/
    ├── Dockerfile               # node:24-alpine fixado por digest
    ├── next.config.mjs          # Rewrite /api/* → backend, security headers (CSP, X-Frame-Options, nosniff)
    ├── package.json             # Next 16.5.0, React 19.3.1, Tailwind 4.3.5 (versões exatas)
    └── src/
        ├── proxy.js             # Redireciona por sessão/perfil (só UX: a API é quem autoriza)
        ├── app/
        │   ├── login/page.jsx           # Login (botões de demo só em ENV=development)
        │   ├── page.jsx                 # Resumo do dia
        │   ├── vendas/nova/page.jsx     # Balcão / PDV
        │   ├── vendas/page.jsx          # Histórico, filtros, cancelamento (ADMIN), relatórios (ADMIN)
        │   ├── produtos/page.jsx        # Estoque, filtros, destaque de estoque baixo, entrada (+), extrato
        │   ├── clientes/page.jsx        # Cadastro, busca, edição
        │   ├── clientes/[id]/page.jsx   # Extrato do cliente: materiais retirados, pagamentos, saldo
        │   └── fiado/page.jsx           # Devedores, saldos, registro de pagamento
        └── services/api.js              # fetch relativo a /api (cookie enviado automaticamente)
```

> Os diagramas em imagem (`arquitetura_software.jpg`, `balcão_vendas.jpg`, `movimentações_alertas.jpg`) foram substituídos pelos diagramas Mermaid deste documento, que são versionáveis e renderizam no GitHub.

---

## 3. Modelo de Dados

### 3.1. Organização em Schemas

| Schema | Papel | Acesso da aplicação (`app_user`) |
|---|---|---|
| `app` | Tabelas operacionais: fonte da verdade, transações ACID do balcão. | `SELECT, INSERT, UPDATE` (sem `DELETE`: nada é apagado, produtos são inativados) |
| `audit` | `audit.eventos`: log append-only em JSONB de cada operação, aceita **e recusada**. | Somente `INSERT` |
| `reports` | Views de leitura para o resumo do dia e os relatórios. | Somente `SELECT` |

> **Por que não "Medalhão":** no padrão Medalhão, cada camada é **derivada** da anterior por um pipeline (bruto → limpo → agregado). Aqui a aplicação grava direto em `app`, e `audit` é um registro paralelo. Os nomes refletem o que cada schema faz de fato (ADR-005).

As migrações rodam com a role `app_migrator`, dona dos schemas. `ALTER DEFAULT PRIVILEGES` garante que tabelas novas já nasçam com os grants corretos para `app_user` (incluindo `USAGE` nas sequences).

### 3.2. Diagrama Entidade-Relacionamento

```mermaid
erDiagram
  USUARIOS ||--o{ VENDAS : registra
  CLIENTES |o--o{ VENDAS : compra
  VENDAS ||--|{ ITENS_VENDA : contem
  PRODUTOS ||--o{ ITENS_VENDA : vendido_em
  PRODUTOS ||--o{ MOVIMENTACOES_ESTOQUE : movimenta
  VENDAS |o--o{ MOVIMENTACOES_ESTOQUE : origina
  USUARIOS ||--o{ MOVIMENTACOES_ESTOQUE : responsavel
  CLIENTES ||--o{ PAGAMENTOS_FIADO : paga
  USUARIOS ||--o{ PAGAMENTOS_FIADO : recebe
```

### 3.3. Tabelas e Constraints

| Tabela | Campos principais | Constraints que garantem regras |
|---|---|---|
| `app.usuarios` | `nome`, `login` (único), `senha_hash`, `perfil`, `ativo`, `token_version` | `perfil IN ('ADMIN','OPERADOR')` |
| `app.produtos` | `nome`, `unidade`, `preco_venda`, `estoque_atual`, `estoque_minimo`, `ativo` | `unidade IN ('UN','KG','M','SACO')`, `preco_venda > 0` (RN09), `estoque_atual >= 0` (RN01), `estoque_minimo >= 0`. Para `UN`/`SACO`: `estoque_atual = trunc(estoque_atual)` (RN03) |
| `app.clientes` | `nome`, `telefone`, `cpf_cnpj` (opcional, único quando informado), `saldo_devedor` | `saldo_devedor >= 0` (RN06) |
| `app.vendas` | `idempotency_key` (único), `usuario_id`, `cliente_id`, `forma_pagamento`, `status`, `total`, `criado_em`, `cancelada_em`, `cancelada_por` | `forma_pagamento IN ('A_VISTA','A_PRAZO')`, `status IN ('CONCLUIDA','CANCELADA')`, `total > 0`, `forma_pagamento <> 'A_PRAZO' OR cliente_id IS NOT NULL` (RN04) |
| `app.itens_venda` | `venda_id`, `produto_id`, `quantidade`, `preco_unitario`, `subtotal` | `quantidade > 0`, `preco_unitario > 0` (RN09). O preço é copiado do produto na venda (RN08) |
| `app.pagamentos_fiado` | `cliente_id`, `usuario_id` (quem recebeu), `valor`, `criado_em` | `valor > 0` |
| `app.movimentacoes_estoque` | `produto_id`, `tipo`, `quantidade`, `saldo_anterior`, `saldo_posterior`, `usuario_id`, `venda_id`, `criado_em` | `tipo IN ('ENTRADA','SAIDA_VENDA','ESTORNO_CANCELAMENTO')` |
| `audit.eventos` | `tipo`, `resultado` (`OK`/`RECUSADO`), `payload` JSONB, `usuario_id`, `ip`, `criado_em` | Só `INSERT` para a aplicação |

> O campo "quantidade em estoque" do enunciado é `estoque_atual` em todo o projeto.

### 3.4. Precisão e Arredondamento

* Quantidade: `NUMERIC(10,3)`, até 3 casas decimais (ex.: `7,5 m`, `2,350 kg`).
* Dinheiro: `NUMERIC(10,2)`.
* **Subtotal do item** = `quantidade × preco_unitario`, arredondado para 2 casas com `ROUND_HALF_UP` e **gravado** no item. Exemplo: 7,333 m × R$ 1,99 = 14,59267 → **R$ 14,59**.
* **Total da venda** = soma dos subtotais já arredondados. Assim o total impresso sempre bate com a soma das linhas.

### 3.5. Índices

| Índice | Uso |
|---|---|
| `GIN (nome gin_trgm_ops)` em `app.produtos` (extensão `pg_trgm`) | Busca `ILIKE '%termo%'` no balcão. Um B-Tree comum **não** atende busca com curinga no início. |
| Parcial `(id) WHERE ativo AND estoque_atual <= estoque_minimo` | Lista de estoque baixo no resumo do dia e no filtro. |
| `app.clientes (saldo_devedor) WHERE saldo_devedor > 0` | Lista de devedores. |
| `app.vendas (criado_em DESC)` + `(cliente_id, criado_em DESC)` | Histórico com filtros e extrato do cliente. |
| `app.movimentacoes_estoque (produto_id, criado_em DESC)` | Extrato do produto. |
| `app.vendas (idempotency_key)` único | Proteção contra venda duplicada. |

Com o volume de uma loja de bairro (centenas de produtos, dezenas de vendas por dia), o PostgreSQL responderia bem até sem índices. Eles existem para que as consultas continuem rápidas com anos de histórico.

### 3.6. Views de Relatório (`reports`)

Views comuns, calculadas a cada consulta (sempre atualizadas, sem processo de refresh):

* `reports.vw_resumo_diario`: total vendido hoje (vendas concluídas), total a receber, quantidade de produtos com estoque baixo.
* `reports.vw_ranking_produtos`: mais vendidos por quantidade e por faturamento, por período.
* `reports.vw_produtos_sem_giro`: produtos ativos sem venda no período.
* `reports.vw_desempenho_vendedores`: pedidos e valor vendido por funcionário.
* `reports.vw_situacao_estoque`: saldo, itens abaixo do mínimo e valor em estoque (`estoque_atual × preco_venda`).
* `reports.vw_inadimplencia_clientes`: carteira de fiado em aberto, com data da última compra e do último pagamento.

---

## 4. Fluxos Operacionais

### 4.1. Fluxo Principal: a Venda no Balcão (Mito Fundador)

*Começa com o atendimento no balcão e termina com o cliente retirando o material.*

1. **Abertura:** o atendente logado clica em **"Nova Venda"**. O sistema registra **quem vendeu** pela sessão e gera um `Idempotency-Key` (UUID) para essa venda. A busca mostra apenas produtos **ativos** (RN07).
2. **Itens:**
   * **Unidade (RN03):** o campo de quantidade aceita **vírgula** como separador decimal (`7,5`). Para `UN` e `SACO`, a tela já recusa decimais. A API valida de novo, porque a unidade vem do banco.
   * **Estoque (RN01):** a tela mostra o saldo disponível e avisa se a quantidade passar dele. A decisão final é da API, dentro da transação.
   * **Mesmo produto duas vezes:** as quantidades são **somadas** antes da validação de estoque.
3. **Pagamento (RN04):**
   * *À vista:* cliente opcional.
   * *A prazo (fiado):* cliente obrigatório, com atalho para cadastro rápido na mesma tela.
4. **Fechamento:** o botão **"Finalizar Venda"** fica desabilitado com "Salvando…" até a resposta. A API executa tudo numa única transação:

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
    B->>D: Nova transação: INSERT audit.eventos (RECUSADO)
    B-->>F: 409 ou 422 com mensagem clara
  else Tudo certo
    B->>D: SELECT cliente FOR UPDATE (se a prazo)
    B->>D: INSERT vendas e itens_venda (preço congelado, RN08)
    B->>D: UPDATE estoque e INSERT movimentacoes SAIDA_VENDA (RN02)
    B->>D: UPDATE saldo_devedor do cliente (RN05, se a prazo)
    B->>D: INSERT audit.eventos (OK)
    B->>D: COMMIT
    B-->>F: 201 com a venda e os itens que ficaram abaixo do mínimo
  end
```

5. **Confirmação:** a tela mostra o resumo da venda e, se for o caso, o alerta "Cimento CP-II ficou com 4 sacos (mínimo 10)".

**Mensagens de erro** dizem o que aconteceu e o que fazer. Exemplo de RN01: *"Estoque insuficiente: Cimento CP-II 50kg — pedido 12, disponível 10."*

### 4.2. Fluxo do Estoque

1. **Cadastro de produto** (ADMIN): nome, unidade, preço, estoque inicial e estoque mínimo.
2. **Entrada de mercadoria** (ADMIN ou OPERADOR): quantidade maior que zero (RN09), inteira para `UN`/`SACO` (RN03). A linha do produto é bloqueada, a quantidade é somada e o sistema grava a `ENTRADA` com saldo anterior/posterior e responsável.
3. **Monitoramento:** produtos com `estoque_atual <= estoque_minimo` aparecem destacados na listagem e no resumo do dia (CA10).
4. **Inativação** (ADMIN): o produto some da venda (RN07), mas continua no histórico e nos relatórios.
5. **Extrato do produto:** modal com todas as movimentações (`ENTRADA`, `SAIDA_VENDA`, `ESTORNO_CANCELAMENTO`).

### 4.3. Fluxo do Fiado

1. **Contas a receber:** lista de clientes com saldo maior que zero, ordenável por valor ou por data da última compra.
2. **Pagamento (RN06):** a linha do cliente é bloqueada (`FOR UPDATE`). Se o valor passar do saldo, a API recusa com *"Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00"* (CA09). O pagamento registra **quem recebeu**.
3. **Extrato do cliente** (`/clientes/[id]`): resolve diretamente a dor do dono. Mostra em ordem cronológica cada venda a prazo **com os materiais retirados**, cada pagamento, cada cancelamento e o saldo corrente.

### 4.4. Cancelamento de Venda (RN10)

Só ADMIN. Bloqueia a venda, os produtos (por ID) e o cliente, nessa ordem.

* **Venda à vista:** devolve os itens ao estoque (`ESTORNO_CANCELAMENTO`) e marca a venda como `CANCELADA`. O dinheiro é devolvido fora do sistema.
* **Venda a prazo:** só é permitida se `saldo_devedor >= total da venda`. Nesse caso, devolve o estoque, abate o total do saldo e marca como `CANCELADA`. Se o saldo for menor, o cliente já pagou parte desse valor e a API recusa: *"Cliente já pagou parte deste valor. Registre a devolução manualmente."*

> **Por que essa regra:** os pagamentos abatem o saldo total do cliente, sem vínculo com uma venda específica. Então "a dívida *desta* venda já foi paga" só pode ser medida pelo saldo. A regra é simples, verificável e nunca deixa o saldo negativo (ADR-010).

---

## 5. Escopo Obrigatório, Regras de Negócio e Critérios de Aceite

### 5.1. Módulos Obrigatórios

1. **Produtos e Estoque:** cadastrar, editar, listar, inativar, registrar entrada e destacar estoque baixo (`nome`, `unidade` [`UN`, `KG`, `M`, `SACO`], `preco_venda`, `estoque_atual`, `estoque_minimo`).
2. **Clientes:** cadastrar, editar e listar (`nome`, `telefone`, `cpf_cnpj` opcional).
3. **Vendas:** registrar venda (1+ itens, cliente opcional, pagamento à vista ou a prazo) com o vendedor logado, e listar o histórico (data, cliente, total, forma de pagamento, status).
4. **Contas a Receber (Fiado):** listar devedores e saldos e registrar pagamentos totais ou parciais.

### 5.2. Regras de Negócio

| Regra | Descrição | Onde é garantida |
|---|---|---|
| **RN01** | Venda bloqueada se algum item passar do estoque disponível. | Service (após `FOR UPDATE`, com itens somados) + `CHECK (estoque_atual >= 0)` |
| **RN02** | Baixa automática do estoque de cada item ao finalizar. | Service, na mesma transação, com `SAIDA_VENDA` registrada |
| **RN03** | `UN` e `SACO` só inteiros; `KG` e `M` aceitam decimais. | UI + service (unidade lida do banco) + `CHECK` no produto |
| **RN04** | A prazo exige cliente; à vista pode ser sem cliente. | Pydantic + `CHECK` em `vendas` |
| **RN05** | Venda a prazo gera débito no valor total. | Service, na mesma transação |
| **RN06** | Pagamento não pode passar do saldo devedor. | Service (após `FOR UPDATE` no cliente) + `CHECK (saldo_devedor >= 0)` |
| **RN07** | Produto inativo não aparece para venda, mas fica no histórico. | Busca filtra `ativo`; service recusa produto inativo |
| **RN08** | Preço congelado na venda. | `itens_venda.preco_unitario` copiado na venda |
| **RN09** | Preços e quantidades nunca negativos nem zero. | Pydantic + `CHECK (> 0)` |
| **RN10** *(extensão)* | Cancelamento só por ADMIN: devolve estoque, registra estorno e abate o débito. A prazo, só se `saldo_devedor >= total`. | Service + RBAC (§4.4) |

### 5.3. Critérios de Aceite

Cada CA tem um teste automatizado correspondente (`test_ca01_...` a `test_ca12_...`).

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
| **CA13** | Repositório clonado em máquina limpa | Sigo só o README | Projeto sobe e funciona sem perguntas (§10) |

O `seed.py` cria exatamente os dados de partida desses cenários ("Cimento CP-II 50kg", "Fio 2,5mm", "João Pedreiro" etc.), para o avaliador testar sem cadastrar nada.

---

## 6. Diferenciais Oficiais (os 6 do enunciado)

1. **Testes automatizados:** RN01, RN02 e RN06 em destaque, mais todos os CAs, concorrência, idempotência e invariantes (§9).
2. **Docker Compose com um comando:** `docker compose up -d --build` sobe banco, API e front, aplica as migrações e o seed.
3. **Histórico de movimentação de estoque:** `app.movimentacoes_estoque` + modal de extrato por produto, com saldo anterior/posterior, data e responsável.
4. **Resumo do dia:** total vendido hoje, total a receber e produtos com estoque baixo (com atalho para dar entrada), vindos de `reports.vw_resumo_diario`.
5. **Busca e filtros:** busca `?q=` em produtos, clientes e no PDV. Filtros: produtos (*estoque baixo*, *ativos/inativos*), clientes (*com débito*), vendas (*período*, *à vista/a prazo*, *concluída/cancelada*).
6. **Cancelamento com devolução ao estoque:** `POST /api/vendas/{id}/cancelar` (ADMIN), conforme §4.4.

---

## 7. Concorrência e Integridade

### 7.1. Bloqueio Pessimista com Ordem Global

Toda operação que altera estoque ou saldo bloqueia as linhas com `SELECT ... FOR UPDATE` e **sempre na mesma ordem**. Ordem fixa evita deadlock.

| Operação | Ordem de bloqueio |
|---|---|
| Venda | produtos (por `id` crescente) → cliente (se a prazo) |
| Entrada de estoque | produto |
| Pagamento de fiado | cliente |
| Cancelamento | venda → produtos (por `id` crescente) → cliente (se a prazo) |

Se dois terminais tentarem vender o último saco no mesmo instante, o PostgreSQL faz o segundo esperar. Quando o primeiro confirma, o segundo lê o saldo já atualizado e recebe o erro da RN01. Isso é coberto por teste (§9).

### 7.2. Idempotência

A UI desabilita o botão, mas isso não basta: se a rede travar e o atendente recarregar a página, a mesma venda pode ser enviada de novo. Por isso:

* O front gera um `Idempotency-Key` (UUID) ao abrir a venda e o reenvia em toda tentativa.
* `app.vendas.idempotency_key` é `UNIQUE`. Se a chave já existir, a API devolve **a venda já criada** (200) em vez de criar outra.

### 7.3. Auditoria

* Operações aceitas: o evento `OK` é gravado em `audit.eventos` **na mesma transação**, então só existe se a operação existir.
* Operações recusadas (RN01, RN06, RN10…): o evento `RECUSADO` é gravado **numa transação separada, depois do rollback**. Se fosse gravado na mesma, o rollback o apagaria.

### 7.4. Invariante do Saldo Devedor

`clientes.saldo_devedor` é um acumulador, mantido para leitura rápida. A regra que ele precisa cumprir sempre:

```
saldo_devedor = Σ total das vendas A_PRAZO com status CONCLUIDA − Σ pagamentos
```

Um teste executa sequências de vendas, pagamentos e cancelamentos e confere essa igualdade. O `cli.py check` também a verifica no banco real.

### 7.5. Pool de Conexões

SQLAlchemy + psycopg 3 com `pool_size=5`, `max_overflow=5`, `pool_pre_ping=True` e `pool_recycle=1800`. É dimensionado para 4 usuários com folga. No Neon, usar o endpoint *pooled* (§11).

---

## 8. Segurança

### 8.1. Autenticação

O enunciado não exige login. Ele foi mantido porque o dono precisa saber **quem vendeu** e porque o cancelamento precisa ser restrito. Para não atrapalhar o avaliador:

* Em `ENV=development`, a tela de login mostra **"Entrar como Dono (ADMIN)"** e **"Entrar como Atendente (OPERADOR)"**, com usuários criados pelo seed e senhas de demonstração definidas no `.env.example`.
* Em `ENV=production`, esses botões não aparecem e o seed não cria usuários de demonstração.

Detalhes:

* **Mesma origem:** o navegador só acessa o Next.js. O `next.config.mjs` repassa `/api/*` para o FastAPI (`BACKEND_INTERNAL_URL`, variável só do servidor). Por isso o cookie funciona igual no Docker e na nuvem.
* **Cookie da sessão:** JWT em cookie `HttpOnly`, `Secure` (em produção), `SameSite=Lax`, `Path=/`. O JavaScript da página não consegue lê-lo.
* **CSRF:** `SameSite=Lax` impede o envio do cookie em `POST` vindo de outro site, e nenhum `GET` altera estado.
* **Duração:** 12 horas, um turno completo.
* **Revogação:** o token carrega `token_version`. Desativar um usuário ou trocar a senha incrementa esse número, e os tokens antigos deixam de valer na hora.
* **Senhas:** bcrypt, com limite de 72 bytes validado no schema (o bcrypt 5 recusa senhas maiores).
* **Rate limit:** `slowapi` no `POST /auth/login`, por IP e por login. Atrás de proxy, o Uvicorn roda com `--proxy-headers` e `--forwarded-allow-ips` para enxergar o IP real.

### 8.2. Autorização (RBAC)

A **API é a autoridade**: rotas restritas usam `Depends(require_admin)` e respondem `403`. O `proxy.js` do Next só redireciona o usuário para a tela certa (melhora a UX, mas não é barreira de segurança).

| Ação | ADMIN (dono) | OPERADOR (balcão) |
|---|:---:|:---:|
| Registrar venda | ✅ | ✅ |
| Cadastrar/editar cliente | ✅ | ✅ |
| Registrar pagamento de fiado | ✅ | ✅ |
| Dar entrada de mercadoria | ✅ | ✅ |
| Ver extratos de produto e cliente | ✅ | ✅ |
| Cadastrar/editar produto, alterar preço | ✅ | ❌ |
| Inativar produto | ✅ | ❌ |
| Cancelar venda | ✅ | ❌ |
| Gerar relatórios | ✅ | ❌ |
| Gerenciar usuários | ✅ | ❌ |

> A entrada de mercadoria fica liberada ao OPERADOR porque o caminhão chega quando o dono não está. Cada entrada registra o responsável no extrato.

### 8.3. Entrada de Dados e Busca

* Todas as consultas usam parâmetros do SQLAlchemy, então não há SQL injection.
* A busca `?q=` tem no máximo 100 caracteres, e os curingas `%` e `_` são escapados antes do `ILIKE`.
* Listagens paginadas e busca com `LIMIT 20`.
* No front, o JSX escapa o conteúdo, `dangerouslySetInnerHTML` é proibido e a CSP bloqueia scripts inline.

### 8.4. Superfície da API

* Sem sessão válida, toda rota de dados responde `401`.
* `/docs` e `/redoc` ficam desligados em produção.
* CORS fechado: com a mesma origem, a API não precisa aceitar outros domínios.
* Headers: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` e CSP.
* `X-API-Key` (usada pelo n8n opcional) só dá acesso **de leitura** às rotas de relatório.

### 8.5. Banco de Dados

* `app_migrator`: dono dos schemas, usado só pelo Alembic.
* `app_user`: usado pela API em tempo de execução, com os privilégios do §3.1 (sem `DELETE`, sem DDL, `audit` só com `INSERT`).
* Senhas das roles vêm do `.env`, via `database/initdb/01-roles.sh`.
* As constraints do §3.3 são a última barreira, mesmo que haja um bug no código.

### 8.6. Segredos

* `.env` fica no `.gitignore`. O `.env.example` só tem valores de demonstração.
* Nenhuma variável sensível usa prefixo `NEXT_PUBLIC_`. O front não precisa de nenhuma variável pública, porque chama `/api` com caminho relativo.

---

## 9. Testes

**Ambiente:** Pytest contra um **PostgreSQL real** (banco `casaforte_test` no mesmo container), porque `FOR UPDATE`, `NUMERIC` e `CHECK` não se comportam igual no SQLite.

```
docker compose exec backend pytest
```

| Grupo | O que cobre |
|---|---|
| Regras | RN01–RN10, uma ou mais por regra (RN01, RN02 e RN06 com casos de borda). |
| Critérios de aceite | `test_ca01` a `test_ca12`, reproduzindo exatamente a tabela do §5.3. |
| Unidades e arredondamento | Inteiro vs. decimal por unidade, vírgula vs. ponto, `ROUND_HALF_UP` no subtotal. |
| Concorrência | Duas threads, cada uma com sua sessão, vendendo o último item ao mesmo tempo: exatamente uma conclui, o estoque termina em 0 e só há uma `SAIDA_VENDA`. |
| Idempotência | Mesmo `Idempotency-Key` enviado duas vezes gera uma única venda. |
| Invariante | Sequências de vendas, pagamentos e cancelamentos mantêm a igualdade do §7.4. |
| Segurança | `401` sem sessão, `403` do OPERADOR em rotas de ADMIN, token revogado recusado, `%` na busca não retorna tudo. |

Fora do escopo desta entrega: testes E2E de interface (Playwright), ver §14.

### 9.1. Regras de UX que Evitam Erro no Balcão

* Botões críticos (*Finalizar Venda*, *Entrar*, *Registrar Pagamento*) mostram carregando e ficam desabilitados até a resposta.
* Busca com debounce de 250 ms.
* Quantidade aceita vírgula e mostra a unidade ao lado do campo ("sacos", "metros").
* Mensagens de erro dizem o produto, o valor pedido e o disponível.
* Fontes grandes, alto contraste e navegação por teclado no PDV (Enter adiciona o item).
* Cada resposta da API tem o header `X-Response-Time`, registrado em log. As metas (ex.: fechar venda em menos de 500 ms localmente) são acompanhadas por esse log, não prometidas como SLA.

---

## 10. Execução Local (CA13)

**Pré-requisito:** Docker Desktop (ou Docker Engine 27+ com Compose v2). Não é preciso ter Python ou Node instalados.

```
git clone <repositório>
cd casa-forte-pdv
cp .env.example .env          # no Windows (cmd): copy .env.example .env
docker compose up -d --build
```

Depois, abrir `http://localhost:3000` e clicar em **"Entrar como Dono"** ou **"Entrar como Atendente"**.

O que acontece na subida:

1. `db` sobe e, **só na primeira vez** (volume vazio), roda `initdb/01-roles.sh` para criar as roles e o banco de testes `casaforte_test`. As migrações do banco de testes são aplicadas pelo próprio Pytest no início da suíte.
2. `backend` espera o `db` ficar saudável (`depends_on: condition: service_healthy`) e executa o `entrypoint.sh`: `alembic upgrade head` → seed idempotente (cria só o que não existe) → Uvicorn.
3. `frontend` sobe depois do `backend`.

Comandos úteis:

```
docker compose exec backend python -m app.cli check   # saúde do banco + invariante do saldo
docker compose exec backend pytest                     # suíte de testes
docker compose down -v                                 # apaga tudo, inclusive dados, para recomeçar do zero
```

**Automação opcional (n8n):**

```
docker compose --profile automacao up -d
```

O `n8n/bootstrap.sh` importa os workflows (`n8n import:workflow`) e os ativa (`n8n update:workflow --all --active=true`) na subida. Na primeira vez, o n8n pede para criar a conta de administrador (passo documentado no README com captura de tela). O núcleo não depende de nada disso.

---

## 11. Deploy em Nuvem (opcional, Fase 2)

Só depois que o núcleo estiver estável localmente.

| Peça | Serviço | Cuidados |
|---|---|---|
| Banco | **Neon** (PostgreSQL 17) | Endpoint *pooled* + `sslmode=require`. Com o pooler (PgBouncer), configurar `prepare_threshold=None` no psycopg 3. Desativar o *autosuspend* no horário da loja, senão a primeira venda do dia espera o banco "acordar". |
| API | **Railway** (ou Render) | `alembic upgrade head` como release command. Uvicorn com `--proxy-headers`. `ENV=production`. |
| Front | **Vercel** | Rewrite de `/api/*` para a URL da API, mantendo a **mesma origem** para o navegador (o cookie continua funcionando). |

Checklist de produção: botões de demo desligados, `/docs` desligado, `JWT_SECRET` forte e exclusivo, backup automático do banco (o Neon oferece restauração por ponto no tempo).

---

## 12. Decisões Arquiteturais (resumo dos ADRs)

| ADR | Decisão | Por quê |
|---|---|---|
| 001 | Núcleo enxuto + extensões isoladas | O enunciado pede o obrigatório primeiro e avalia a justificativa das escolhas. |
| 002 | `NUMERIC` + `Decimal` + `ROUND_HALF_UP` no subtotal | Dinheiro e metragem exatos, e o total bate com a soma das linhas. |
| 003 | `FOR UPDATE` com ordem global de bloqueio | Impede vender o mesmo último item duas vezes, sem deadlock. |
| 004 | `Idempotency-Key` em `POST /vendas` | Impede venda duplicada quando a rede falha e o usuário tenta de novo. |
| 005 | Schemas `app` / `audit` / `reports` (não "Medalhão") | Os nomes descrevem o que cada schema faz. Não existe pipeline entre camadas. |
| 006 | Cookie `HttpOnly` + mesma origem via rewrite do Next | Funciona igual local e na nuvem, sem CORS e sem cookie de terceiros. |
| 007 | Back-end síncrono (`def` + psycopg 3) | Simples e correto para 4 usuários. Não mistura driver síncrono com `async def`. |
| 008 | Relatórios na API; n8n só para agendar e enviar | Elimina o fluxo circular e tira o n8n do caminho do CA13. |
| 009 | Alembic para o schema | `init.sql` só roda com volume vazio. Migrações versionadas evoluem com segurança. |
| 010 | RN10: a prazo só cancela se `saldo >= total` | Pagamentos não são vinculados a vendas. A regra é verificável e nunca deixa o saldo negativo. |
| 011 | Saldo desnormalizado + teste de invariante | Leitura rápida, com garantia testada de que não diverge do histórico. |

---

## 13. O que mudou em relação à versão 1

* Versões atualizadas: saíram Next 15.1.3/React 19.0.0 (CVE-2025-55182/66478 e CVE-2025-29927), n8n 1.70.3 (CVE-2025-68613) e Node 20 (fora de suporte). Entrou uma política de versões.
* "Medalhão" renomeado para `app` / `audit` / `reports`. As views passaram a ser descritas como views comuns, sem "pré-agregação" nem materialização.
* Cookie `SameSite=Strict` entre domínios diferentes trocado por **mesma origem** via rewrite.
* Adicionados: idempotência, auditoria de recusas fora da transação, ordem global de bloqueio, arredondamento definido, soma de itens repetidos, validação da RN03 no service, vírgula decimal.
* RN10 com regra definida para pagamentos parciais.
* Novo: **extrato do cliente** e registro de quem recebeu cada pagamento.
* n8n movido para profile opcional. Relatórios gerados na API.
* `init.sql` trocado por Alembic + roles via script. Seed idempotente.
* `cli.py` executado dentro do container.
* Conflito de permissão resolvido: OPERADOR pode dar entrada de mercadoria.
* Índice de busca corrigido para `pg_trgm` (B-Tree não atende `ILIKE '%…%'`).
* Tabela de SLAs trocada por metas acompanhadas via log.
* Diagramas em imagem substituídos por Mermaid.
* Revogação de sessão via `token_version`.

---

## 14. O que ficou de fora / faria diferente com mais tempo

* **Funcionamento sem internet:** um PDV só na nuvem para quando a conexão cai. Com mais tempo: rodar num mini-PC na rede da loja, ou uma fila offline no navegador.
* **Testes E2E de interface** com Playwright.
* **Conversão de unidades** (ex.: vender cimento por kg a partir do saco).
* **Pagamento vinculado a vendas** (alocação FIFO), que permitiria cancelamento parcial.
* **Comprovante impresso / recibo** para o cliente do fiado.
* **Backup automático local** (`pg_dump` agendado), essencial numa operação real.
* Fora do escopo do enunciado: nota fiscal, multiempresa.

---

## Dados de Envio da Entrega

* **E-mail:** `contato.syncforge@gmail.com`
* **WhatsApp:** `(92) 98628-0305`
