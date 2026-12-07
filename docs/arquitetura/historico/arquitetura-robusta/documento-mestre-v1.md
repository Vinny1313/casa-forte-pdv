# Desafio Técnico — SyncForge (Documento Mestre do Projeto)

> **Arquivada em 06/12/2026.** Primeira versão, descontinuada. Contém versões de dependências vulneráveis. Ver `README.md` desta pasta.

## 1. Contexto e Estrutura da Empresa

A **Casa Forte Materiais de Construção** é uma loja de bairro localizada em Manaus, operando com **3 funcionários + o dono da empresa**.

Atualmente, o controle operacional é manual (caderno e planilhas), cobrindo estoque, vendas realizadas, **identificação de quem vendeu** e o controle de contas a receber ("fiado").

### Dores da Operação

* **Venda sem estoque:** Vende um produto esgotado porque a planilha não foi atualizada.

* **Perda de controle do "fiado":** Alto volume de vendas a prazo para pedreiros e empreiteiros sem controle preciso dos materiais retirados e do saldo devedor.

* **Confusão nas unidades de medida:** Produtos com unidades distintas (`SACO`, `M`, `KG`, `UN`) geram erros frequentes na baixa de estoque.

### Diretriz Principal do Dono

Um **sistema web simples e de alta usabilidade**, que os funcionários consigam operar diretamente no balcão sem treinamento.

## 2. Arquitetura e Stack Tecnológica Definida (Versões Travadas)

A arquitetura foi projetada com mentalidade de produto **SaaS**, garantindo **precisão numérica absoluta**, **integridade transacional (ACID)**, **controle de concorrência multi-terminal**, **segurança ponta a ponta**, **engenharia de dados (Medalhão)** e **orquestração automatizada**. Todas as versões abaixo são **LTS ou estáveis comprovadas**, fixadas para evitar conflitos de dependência (*version drift*) tanto no Docker local quanto no deploy em nuvem.

### 2.1. Matriz de Tecnologias e Versões

| Camada | Tecnologia | Versão Fixada | Papel e Justificativa Técnica | 
| ----- | ----- | ----- | ----- | 
| **Banco de Dados** | **PostgreSQL** | `16.4-alpine` (Docker) / `16` (Neon DB) | Uso estrito de colunas `NUMERIC(10,3)` para quantidades e `NUMERIC(10,2)` para valores monetários, eliminando falhas de ponto flutuante (RN03, RN08). Estruturado nos schemas `bronze`, `silver` e `gold`, com bloqueio a nível de linha (`FOR UPDATE`), índices estratégicos, volumes persistentes e privilégios restritos. | 
| **Runtime Back-end** | **Python** | `3.12.7-slim` | Versão madura com excelente desempenho, suporte nativo a `decimal.Decimal` e total compatibilidade com bibliotecas de segurança, ORM e geração de documentos. | 
| **Framework API** | **FastAPI** | `0.115.6` | Alta performance assíncrona, documentação OpenAPI automática (desativada em produção) e integração nativa com validação estrita. | 
| **Validação & ORM** | **Pydantic + SQLAlchemy** | `Pydantic 2.10.3` / `SQLAlchemy 2.0.36` | Validação rigorosa de regras (RN01–RN10), sanitização de buscas, tipagem decimal exata, Connection Pooling configurado e transações ACID seguras com driver `psycopg2-binary 2.9.10`. | 
| **Segurança, Docs & Testes** | **PyJWT + bcrypt + python-docx + Pytest** | `PyJWT 2.10.1` / `bcrypt 4.2.1` / `python-docx 1.1.2` / `pytest 8.3.4` | Autenticação JWT com RBAC (`ADMIN` vs. `OPERADOR`), hash seguro de senhas, rate limit (`slowapi 0.1.9`), renderização de relatórios `.docx` e suíte automatizada de testes. | 
| **Runtime Front-end** | **Node.js** | `20.18.1 LTS` | Versão LTS oficial com suporte de longo prazo e estabilidade total para build e runtime do Next.js. | 
| **Framework UI** | **Next.js (App Router / JSX)** | `15.1.3` (React `19.0.0`) | Roteamento nativo baseado em pastas (`/vendas/nova`, `/produtos`, `/clientes`, `/fiado`), Middleware de sessão/RBAC e interface limpa e reativa para o balcão. | 
| **Estilização** | **Tailwind CSS** | `3.4.17` | Estilização utilitária rápida, leve e sem conflitos de versão v4, ideal para interfaces de alta legibilidade. | 
| **Automação (Workflows)** | **n8n** | `1.70.3` | Orquestração desacoplada (via proxy autenticado no FastAPI) dos relatórios periódicos e sob demanda (diário, semanal, mensal e trimestral) em `.xlsx` e `.docx` consumindo diretamente a camada `gold`. | 
| **Orquestração Local** | **Docker Compose** | Spec `3.9` (Engine `27+`) | Containers com nomes/tags fixadas e volumes nomeados (`casaforte_pgdata`, `casaforte_n8n_data`) garantindo persistência de dados e paridade total no `CA13`. | 

### 2.2. Estrutura de Pastas e Governança do Repositório

```
casa-forte-pdv/
├── docker-compose.yml           # Containers com tags/nomes fixos e volumes persistentes (pgdata, n8n_data)
├── .env.example                 # Template seguro de variáveis de ambiente (sem chaves reais)
├── .gitignore                   # Bloqueia .env, caches Python/Node, artefatos temporários e arquivos gerados
├── cli.py                       # Utilitário CLI de diagnóstico (check), carga inicial (seed) e testes (test)
├── DIARIO_DE_BORDO.md           # Registro cronológico das decisões arquiteturais e evolução do projeto
├── README.md                    # Guia completo de execução (CA13), arquitetura, segurança e estratégia cloud
├── docs/                        # Documentação técnica dedicada e evolutiva do projeto
│   ├── 01-arquitetura-e-requisitos.md   # Documento mestre consolidado do desafio SyncForge
│   ├── 02-diagramas/                    # Ativos visuais (Arquitetura Sênior, Mito Fundador, Estoque)
│   ├── 03-decisoes-arquiteturais.md     # ADRs (Decimal, Medalhão no Postgres, n8n, RBAC, Concorrência)
│   ├── 04-api-e-seguranca.md            # Contratos de API, payloads, RBAC e blindagem AppSec
│   └── 05-guia-deploy-cloud.md          # Roteiro de promoção para nuvem (Neon DB + Railway + Vercel)
├── database/
│   └── init.sql                 # Criação dos schemas Medalhão (bronze, silver, gold), roles, constraints, índices e views
├── n8n/
│   └── workflows/               # Fluxos JSON exportados (Relatórios Diário, Semanal, Mensal, Trimestral e Sob Demanda)
├── backend/
│   ├── Dockerfile               # Baseado em python:3.12.7-slim
│   ├── requirements.txt         # Versões pinadas (==) de todas as dependências Python (incluindo python-docx 1.1.2)
│   ├── seed.py                  # Popula usuários (Admin/Operadores) e dados dos Critérios de Aceite (CA01-CA12)
│   ├── app/
│   │   ├── main.py              # Entrypoint FastAPI 0.115.6, middlewares de segurança, Rate Limit e CORS restrito
│   │   ├── security.py          # Autenticação JWT (Cookie HttpOnly), RBAC (Admin/Operador), bcrypt e API Key (n8n)
│   │   ├── database.py          # Engine SQLAlchemy 2.0 com Connection Pool configurado e sessões ACID
│   │   ├── models/              # Entidades SQLAlchemy (Camadas Bronze e Silver)
│   │   ├── schemas/             # Validações Pydantic v2 (travas de inteiros/decimais, escape de busca e sanitização)
│   │   ├── services/            # Regras de negócio (RN01-RN10), SELECT FOR UPDATE, extrato, Gold e renderização .docx
│   │   └── routers/             # Endpoints REST (/auth, /dashboard, /produtos, /clientes, /vendas, /fiado, /relatorios)
│   └── tests/                   # Suíte de testes automatizados unitários, segurança/RBAC e E2E (Pytest 8.3.4)
└── frontend/
    ├── Dockerfile               # Baseado em node:20.18.1-alpine
    ├── next.config.mjs          # Configuração de Security Headers (CSP, X-Frame-Options, nosniff)
    ├── package.json             # Next.js 15.1.3 (JSX) + Tailwind CSS 3.4.17 (versões exatas)
    └── src/
        ├── middleware.js        # Proteção de rotas autenticadas e bloqueio por perfil (RBAC)
        ├── app/
        │   ├── login/page.jsx           # Tela de login SaaS (com atalho de credenciais demo para avaliação)
        │   ├── page.jsx                 # Dashboard inicial (Resumo do dia, a receber e alertas de estoque)
        │   ├── vendas/nova/page.jsx     # Tela de Balcão / PDV (Mito Fundador)
        │   ├── vendas/page.jsx          # Histórico de vendas, busca, filtros, cancelamento (Admin) e relatórios (.docx/.xlsx)
        │   ├── produtos/page.jsx        # Gestão de estoque, filtros, alertas, entrada (+) e extrato
        │   ├── clientes/page.jsx        # Cadastro, busca e edição de clientes
        │   └── fiado/page.jsx           # Contas a receber, filtros de devedores e baixas de pagamento
        └── services/api.js              # Camada de comunicação autenticada via cookies HttpOnly com o Back-end
```

## 3. Fluxos Operacionais (Mitos Fundadores do Sistema)

### 3.1. Fluxo Principal: A Jornada da Venda no Balcão (Mito Fundador)

*Inicia-se no balcão com o atendimento e termina com o cliente retirando o material solicitado.*

1. **Identificação e Abertura:** O atendente autenticado (identificando automaticamente *quem vendeu* e seu perfil) clica em **"Nova Venda"**. O sistema carrega apenas produtos **ativos** (RN07).

2. **Seleção de Itens e Inteligência de Unidades:**

   * **Trava de Unidade (RN03):** Bloqueia decimais para `UN` e `SACO` (exige inteiros) e libera decimais para `KG` e `M` (ex.: `7,5 m`).

   * **Trava de Estoque (RN01):** Consulta o saldo real e bloqueia quantidades superiores ao disponível.

   * **Congelamento de Preço (RN08):** Grava o preço unitário vigente no momento da venda.

3. **Pagamento e Identificação (RN04):**

   * *À Vista:* Cliente opcional para máxima agilidade.

   * *A Prazo (Fiado):* Exige seleção de cliente cadastrado (com atalho rápido de cadastro na mesma tela).

4. **Fechamento Transacional e Concorrência Segura (RN02, RN05):** Ao clicar em **"Finalizar Venda"**, o sistema executa em transação única (ACID) com **bloqueio de linha (`SELECT ... FOR UPDATE`)** nos produtos do carrinho:

   * Garante que dois terminais simultâneos nunca vendam o mesmo último item do estoque (*Zero Race Condition*).

   * Baixa automática no estoque de cada item e registro de `'SAIDA_VENDA'` no histórico de movimentação.

   * Disparo de alerta visual caso algum item atinja ou fique abaixo do estoque mínimo.

   * Gravação da venda (Silver + log bruto na Bronze) e incremento do saldo devedor do cliente (se a prazo).

5. **Liberação e Retirada:** Confirmação visual imediata na tela e retirada segura do material pelo cliente.

### 3.2. Fluxo do Estoque: Do Recebimento à Baixa e Estorno

1. **Recebimento de Mercadoria:** Cadastro de novo item ou lançamento de **Entrada (+)** em item existente.

2. **Validação e Abastecimento (RN03, RN09):** Bloqueio de valores zero/negativos, validação de inteiro/decimal por unidade, soma automática ao estoque atual (com lock de linha) e gravação de `'ENTRADA'` no histórico de movimentação.

3. **Monitoramento Preventivo:** Destaque visual automático para produtos com `estoque_atual <= estoque_minimo`. Possibilidade de **inativar** produtos (restrito a `ADMIN`) sem apagar históricos antigos.

4. **Reserva e Bloqueio no Balcão:** Impedimento de venda acima do estoque físico registrado.

5. **Baixa Automática ou Estorno por Cancelamento:** Dedução instantânea na venda ou devolução integral ao estoque (`'ESTORNO_CANCELAMENTO'`) em caso de cancelamento de venda (RN10).

## 4. Escopo Obrigatório, Regras de Negócio e Critérios de Aceite

### 4.1. Módulos Obrigatórios

1. **Produtos e Estoque:** Cadastrar, editar, listar, inativar, registrar entrada de mercadoria e destacar estoque baixo (`nome`, `unidade_medida` \[`UN`, `KG`, `M`, `SACO`\], `preco_venda`, `quantidade_estoque`, `estoque_minimo`).

2. **Clientes:** Cadastrar, editar e listar (`nome`, `telefone`, `cpf_cnpj` opcional).

3. **Vendas:** Registrar venda (1+ itens, cliente opcional, forma de pagamento `à vista` ou `a prazo`), registrando o vendedor autenticado, e listar histórico (data, cliente, total, forma de pagamento, status).

4. **Contas a Receber (Fiado):** Listar devedores e saldos atualizados; registrar pagamentos totais ou parciais.

### 4.2. Regras de Negócio (Cumprimento Estrito)

* **RN01** — Venda bloqueada se algum item tiver quantidade maior que o estoque disponível.

* **RN02** — Baixa automática do estoque de cada item ao finalizar a venda.

* **RN03** — `UN` e `SACO` aceitam apenas inteiros; `KG` e `M` aceitam decimais (ex.: `2,5 m`).

* **RN04** — Venda a prazo exige cliente informado; venda à vista permite cliente vazio.

* **RN05** — Venda a prazo gera débito no valor total para o cliente.

* **RN06** — Pagamento não pode exceder o saldo devedor do cliente.

* **RN07** — Produto inativo não aparece para nova venda, mas permanece no histórico de vendas antigas.

* **RN08** — Preço unitário fica congelado na venda; alterações futuras no produto não afetam vendas passadas.

* **RN09** — Preços e quantidades não podem ser negativos nem zero.

* **RN10 (Extensão)** — Venda cancelada (ação exclusiva de perfil `ADMIN`) devolve os itens ao estoque, registra estorno e abate o débito do cliente (bloqueando o cancelamento se a dívida já tiver sido amortizada/paga).

### 4.3. Critérios de Aceite (Matriz de Validação Manual)

| ID | Dado (Situação) | Quando (Ação) | Então (Resultado Esperado) | 
| ----- | ----- | ----- | ----- | 
| **CA01** | Produto "Cimento CP-II 50kg" (`SACO`), estoque `20` | Registro entrada de `30` sacos | Estoque passa a mostrar `50` | 
| **CA02** | Cimento com `10` em estoque | Tento vender `12` sacos | Venda bloqueada com mensagem clara; estoque continua `10` | 
| **CA03** | Cimento com `50` em estoque | Finalizo venda de `5` sacos | Estoque passa a `45` e venda aparece na listagem com total correto | 
| **CA04** | Produto em `SACO` | Informo quantidade `2,5` | Sistema recusa: só aceita inteiro | 
| **CA05** | Produto "Fio 2,5mm" em `M` | Vendo `7,5` metros | Venda aceita e estoque baixa `7,5` | 
| **CA06** | Venda sem cliente informado | Escolho pagamento a prazo | Sistema exige cliente antes de finalizar | 
| **CA07** | Cliente "João Pedreiro" sem débitos | Finalizo venda a prazo de R\$ 300,00 | Aparece em contas a receber devendo R\$ 300,00 | 
| **CA08** | João devendo R\$ 300,00 | Registro pagamento de R\$ 100,00 | Saldo passa a R\$ 200,00 | 
| **CA09** | João devendo R\$ 200,00 | Tento registrar pagamento de R\$ 250,00 | Sistema recusa e saldo continua R\$ 200,00 | 
| **CA10** | Produto com estoque mínimo `10` e atual `8` | Abro listagem de produtos | Produto aparece destacado como estoque baixo | 
| **CA11** | Venda antiga do cimento a R\$ 38,00 | Altero preço do cimento para R\$ 42,00 | Venda antiga continua com R\$ 38,00 | 
| **CA12** | Produto inativado | Abro tela de nova venda | Produto não aparece para seleção | 
| **CA13** | Repositório clonado em máquina limpa | Sigo apenas o README | Projeto sobe e funciona sem precisar perguntar nada | 

## 5. Todos os 6 Diferenciais Implementados e Engenharia Avançada

### 5.1. Cobertura Completa dos 6 Diferenciais Opcionais

1. **Docker Compose Completo e Persistente (1 Comando):** O arquivo `docker-compose.yml` orquestra `PostgreSQL 16.4`, `FastAPI 0.115.6`, `Next.js 15.1.3` e `n8n 1.70.3` com nomes/tags fixados e volumes nomeados (`casaforte_pgdata` e `casaforte_n8n_data`) para evitar perda de dados entre reinicializações, rodando migrações e `seed.py` automaticamente.

2. **Testes Automatizados (`Pytest 8.3.4`):** Cobertura unitária, de segurança (RBAC/injeção) e End-to-End (E2E) validando rigorosamente `RN01` a `RN10` e todos os cenários dos Critérios de Aceite, acionável via `python cli.py test`.

3. **Histórico de Movimentação de Estoque:** Tabela `silver.movimentacoes_estoque` e modal de extrato por produto registrando toda `'ENTRADA'`, `'SAIDA_VENDA'` e `'ESTORNO_CANCELAMENTO'` com saldo anterior, saldo posterior, data e funcionário responsável.

4. **Tela Inicial com Resumo do Dia:** Dashboard alimentado por `gold.vw_resumo_diario` exibindo em tempo real: **Total Vendido Hoje**, **Total Geral a Receber (Fiado)** e **Produtos com Estoque Baixo** (com atalho direto de reposição).

5. **Busca e Filtros nas Listagens:** Pesquisa instantânea sanitizada (`?q=`) e filtros rápidos em **Produtos** (*Estoque Baixo*, *Ativos/Inativos*), **Clientes** (*Com Débito*), **Vendas** (*Período*, *À Vista/Fiado*, *Concluída/Cancelada*) e no **PDV**.

6. **Cancelamento de Venda com Devolução ao Estoque:** Endpoint transacional `POST /vendas/{id}/cancelar` (restrito a `ADMIN`) que marca a venda como `CANCELADA`, devolve os itens ao estoque, grava o estorno no histórico e abate o saldo devedor no fiado (respeitando `RN10`).

### 5.2. Concorrência, Performance e Escalabilidade Multi-Terminal

Para suportar múltiplos atendentes no balcão, entradas simultâneas de estoque e consultas analíticas sem gargalos ou condições de corrida (*Race Conditions*), o sistema implementa três camadas de proteção:

1. **Bloqueio Pessimista a Nível de Linha (`SELECT ... FOR UPDATE`):**

   * Nas operações críticas de escrita (`VendaService`, `EstoqueService`, `PagamentoFiadoService` e `CancelamentoService`), o SQLAlchemy utiliza `.with_for_update()` ordenado por ID (evitando *deadlocks*).

   * Se dois funcionários tentarem vender o último saco de cimento no mesmo milissegundo, o PostgreSQL serializa o acesso àquela linha: o primeiro conclui a venda e o segundo recebe imediatamente o bloqueio da `RN01`, impedindo estoque ou saldo devedor negativo sem necessidade de cache distribuído externo.

2. **Connection Pooling Configurado (`backend/app/database.py`):**

   * Engine SQLAlchemy 2.0 configurado com pool persistente (`pool_size=10`, `max_overflow=20`, `pool_timeout=30`, `pool_recycle=1800` e `pool_pre_ping=True`).

   * Garante reutilização eficiente de conexões sob rajadas de requisições simultâneas e evita quedas de conexão ociosas (essencial tanto no Docker local quanto no **Neon DB** serverless em nuvem).

3. **Índices Estratégicos no PostgreSQL (`database/init.sql`):**

   * Criação de índices B-Tree e compostos nas colunas de maior leitura e filtragem:

     * `idx_produtos_ativo_nome` em `silver.produtos (ativo, nome)` (acelera o PDV e buscas no balcão).

     * `idx_produtos_estoque_baixo` índice parcial `WHERE ativo = TRUE AND estoque_atual <= estoque_minimo` (dashboard instantâneo).

     * `idx_clientes_nome_debito` em `silver.clientes (nome, saldo_devedor)` (acelera Contas a Receber).

     * `idx_vendas_criado_status` em `silver.vendas (criado_em DESC, status, forma_pagamento)` (filtros de histórico e views `gold`).

     * `idx_movimentacoes_produto_data` em `silver.movimentacoes_estoque (produto_id, criado_em DESC)` (extrato de estoque).

### 5.3. SLAs de Performance, Orçamento de Latência e Sessão

Para garantir uma operação fluida no balcão sem telas travadas, o sistema segue metas rigorosas de tempo de resposta:

| Operação / Fluxo | Meta Local (Docker) | Meta Nuvem (Vercel + Neon) | Timeout Máximo | Mecanismo de Garantia | 
| ----- | ----- | ----- | ----- | ----- | 
| **Carregamento Inicial da Tela (FCP)** | **< 400 ms** | **< 1,2 s** | 5 s | Renderização leve no Next.js 15 + bundle JS otimizado. | 
| **Autenticação (`POST /auth/login`)** | **< 250 ms** | **< 600 ms** | 3 s | Hash `bcrypt` calibrado (`rounds=10`) + consulta indexada em `silver.usuarios`. | 
| **Busca no Balcão (`GET /produtos?q=`)** | **< 50 ms** | **< 150 ms** | 2 s | Debounce de `250 ms` no input + índices B-Tree + `LIMIT 20`. | 
| **Carregamento de Listagens e Dashboard** | **< 100 ms** | **< 300 ms** | 4 s | Views pré-agregadas no schema `gold` + paginação. | 
| **Fechamento de Venda (`POST /vendas`)** | **< 150 ms** | **< 400 ms** | 5 s | Connection Pool ativo + transação única ACID com `SELECT FOR UPDATE`. | 
| **Entrada de Estoque / Pagamento Fiado** | **< 100 ms** | **< 300 ms** | 4 s | Transação atômica direta nas tabelas `silver` + log na `bronze`. | 

#### Regras de UX e Proteção de Tempo

* **Feedback Visual Imediato (< 100 ms):** Botões críticos (*"Finalizar Venda"*, *"Entrar"*, *"Registrar Pagamento"*) entram instantaneamente em estado `loading` e são desabilitados até a resposta da API, bloqueando cliques duplos acidentais.

* **Debounce de Busca (250 ms):** Evita rajadas de requisições enquanto o atendente digita no balcão.

* **Tolerância a Cold Start (Neon DB):** `pool_pre_ping=True` no SQLAlchemy aliado a fallback de até **8 s** na primeira conexão após inatividade do banco serverless em nuvem.

* **Duração da Sessão JWT:** Expiração configurada para **12 horas**, cobrindo um turno completo de trabalho da loja sem interromper o atendimento no balcão.

### 5.4. Segurança da Informação (AppSec, RBAC, Buscador & DB Hardening)

A aplicação implementa defesa em profundidade cobrindo desde o campo de busca no navegador até as permissões internas do PostgreSQL:

1. **Blindagem do Buscador e Filtros (Contra SQL Injection, Wildcard DoS e XSS):**

   * **Queries Parametrizadas:** Todas as buscas (`?q=`) utilizam parâmetros vinculados do SQLAlchemy 2.0 (`Produto.nome.ilike(...)`), eliminando qualquer possibilidade de SQL Injection.

   * **Sanitização de Wildcards e Tamanho:** O Pydantic v2 limita o termo de busca a `max_length=100` e escapa os caracteres curinga `%` e `_` antes da consulta `ILIKE`, impedindo sobrecarga no banco por buscas maliciosas (`Wildcard DoS`).

   * **Proteção Anti-XSS no Front-end:** Escape automático de strings no JSX do Next.js 15, proibição de `dangerouslySetInnerHTML` e cabeçalho `Content-Security-Policy (CSP)` bloqueando scripts inline não autorizados.

2. **Controle de Acesso Baseado em Perfis (RBAC — `ADMIN` vs. `OPERADOR`):**

   * **`ADMIN` (Dono):** Acesso irrestrito (cadastrar/editar/inativar produtos, alterar preços, cancelar vendas, gerenciar usuários e gerar relatórios gerenciais `.docx`/`.xlsx`).

   * **`OPERADOR` (Os 3 Funcionários de Balcão):** Acesso focado na operação diária (registrar vendas, cadastrar clientes, lançar entrada de mercadoria e registrar pagamentos de fiado). Tentativas de executar ações exclusivas de `ADMIN` (via UI ou requisição direta) são bloqueadas com **`403 Forbidden`** pelo FastAPI (`Depends(require_admin)`) e redirecionadas pelo `middleware.js` do Next.js.

3. **Autenticação SaaS e Proteção Contra Vazamento de Chaves (Secrets):**

   * **Cookies `HttpOnly` + `SameSite=Strict`:** O token JWT (`PyJWT 2.10.1`) trafega em cookie `HttpOnly` (inacessível via JavaScript no navegador), neutralizando roubo de sessão via XSS. Senhas armazenadas exclusivamente com hash `bcrypt 4.2.1`. Credenciais de demonstração pré-populadas no `seed.py` garantem agilidade no `CA13`.

   * **Isolamento Total de Chaves:** `.env` blindado no `.gitignore`. Nenhuma chave secreta (`JWT_SECRET`, `DATABASE_URL`, `N8N_API_KEY`) utiliza o prefixo `NEXT_PUBLIC_`. Apenas a URL base da API (`NEXT_PUBLIC_API_URL`) é exposta ao cliente.

   * **Proxy Seguro para o n8n:** O navegador nunca acessa o webhook do n8n diretamente nem enxerga a `N8N_API_KEY`. O front-end solicita o relatório ao FastAPI (autenticado via sessão) e o FastAPI aciona o n8n internamente na rede privada Docker injetando a `X-API-Key`.

4. **Proteção Contra Acesso Direto à API e Abuso:**

   * **Bloqueio de Acesso Anônimo:** Qualquer acesso direto às rotas de dados pelo navegador, `curl` ou Postman sem sessão autenticada retorna **`401 Unauthorized`**.

   * **CORS Estrito & Swagger Oculto em Produção:** `CORS_ORIGINS` restrito exclusivamente ao domínio do front-end. Em produção (`ENV=production`), `/docs` e `/redoc` são desativados para não expor a superfície da API.

   * **Security Headers & Rate Limiting:** Headers HTTP (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`) + limitador de requisições (`slowapi`) contra força bruta no login.

5. **Hardening do PostgreSQL (Princípio do Menor Privilégio):**

   * A API conecta ao banco usando uma role restrita (`app_user`) com permissões apenas de `SELECT, INSERT, UPDATE` em `silver`, `SELECT` em `gold` e **somente `INSERT`** em `bronze` (tornando os logs de auditoria imutáveis até mesmo para a aplicação, sem permissão de `DROP`, `TRUNCATE` ou alteração de estrutura).

   * Constraints rígidas no banco (`CHECK (estoque_atual >= 0)`, `CHECK (preco_venda > 0)`, `CHECK (saldo_devedor >= 0)`) atuam como última linha de defesa.

### 5.5. Engenharia de Dados: Arquitetura Medalhão no PostgreSQL

Estruturada em três schemas nativos dentro do PostgreSQL 16 (Docker local e Neon DB):

* **Schema `bronze` (Raw / Auditoria Imutável):** Tabela `bronze.eventos_brutos` armazenando payloads JSONB originais de cada operação (vendas, tentativas bloqueadas, entradas, cancelamentos, pagamentos) com timestamp, IP e usuário (`INSERT-only`).

* **Schema `silver` (Operacional / Trusted):** Tabelas normalizadas e tipadas (`usuarios`, `produtos`, `clientes`, `vendas`, `itens_venda`, `pagamentos_fiado`, `movimentacoes_estoque`) onde ocorrem as transações ACID do balcão.

* **Schema `gold` (Analítico / Business):** Views SQL otimizadas para o Dashboard e para os relatórios do n8n:

  * `gold.vw_resumo_diario` (KPIs do dia para o painel inicial).

  * `gold.vw_ranking_produtos` (Produtos mais vendidos por quantidade e faturamento).

  * `gold.vw_produtos_sem_giro` (Produtos ativos que não tiveram vendas no período).

  * `gold.vw_desempenho_vendedores` (Ranking de vendas por funcionário/dono).

  * `gold.vw_situacao_estoque` e `gold.vw_alerta_reposicao` (Posição atual de estoque, itens críticos e capital imobilizado).

  * `gold.vw_inadimplencia_clientes` (Carteira de fiado em aberto).

### 5.6. Automação End-to-End com n8n (Relatórios em `.docx` e `.xlsx`)

Workflows desacoplados no **n8n 1.70.3** orquestram a geração de relatórios gerenciais em dois formatos oficiais (**Word `.docx`** via endpoint interno `python-docx 1.1.2` no FastAPI e **Excel `.xlsx`** via nó nativo `Convert to File` do n8n):

* **Modos de Disparo:**

  * **Agendado (Cron):** Execução automática **Diária**, **Semanal**, **Mensal** e **Trimestral**.

  * **Sob Demanda (Painel de Vendas):** Na tela `/vendas` (acesso restrito a `ADMIN`), o usuário seleciona o período (*Diário, Semanal, Mensal, Trimestral*) e o formato (`.docx` ou `.xlsx`), acionando o proxy seguro no FastAPI que dispara o webhook do n8n para download imediato do relatório.

* **Conteúdo Consolidado dos Relatórios (Camada `gold`):**

  1. **Produtos Mais Vendidos:** Ranking por volume de saída e receita gerada.

  2. **Produtos Não Vendidos:** Itens ativos sem saída no período (estoque parado).

  3. **Desempenho por Vendedor:** Qual funcionário/dono vendeu mais (quantidade de pedidos e valor total).

  4. **Situação Atual do Estoque:** Saldo atualizado, itens abaixo do estoque mínimo e valor total em estoque.

## 6. Estratégia de Execução e Entrega (Local-First → Nuvem)

1. **Fase 1 — Desenvolvimento e Estabilização Local (Prioridade 1):**

   * Implementação completa e validação 100% local via `docker-compose.yml` (`PostgreSQL 16.4` + `FastAPI 0.115.6` + `Next.js 15.1.3` + `n8n 1.70.3`) com volumes persistentes e monitoramento via `python cli.py check`.

   * Execução da suíte automatizada (`Pytest 8.3.4`) e validação manual de todos os 13 Critérios de Aceite (`CA01`–`CA13`).

   * Publicação no repositório público do GitHub com `README.md`, `DIARIO_DE_BORDO.md` e documentação organizada em `docs/`.

2. **Fase 2 — Deploy em Produção na Nuvem (Diferencial de Escalabilidade):**

   * Após estabilidade local comprovada, subida do ambiente em nuvem: **PostgreSQL 16 no Neon DB** (com SSL obrigatório e schemas Medalhão), **Back-end FastAPI** (Render/Railway) e **Front-end Next.js na Vercel**.

### Dados de Envio da Entrega

* **E-mail:** `contato.syncforge@gmail.com`

* **WhatsApp:** `(92) 98628-0305`