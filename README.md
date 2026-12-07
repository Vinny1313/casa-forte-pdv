# Casa Forte PDV

[![CI](https://github.com/Vinny1313/casa-forte-pdv/actions/workflows/ci.yml/badge.svg)](https://github.com/Vinny1313/casa-forte-pdv/actions/workflows/ci.yml)

Sistema de balcão para uma loja de materiais de construção: venda com baixa de estoque, entrada de mercadoria e fiado com extrato por cliente.
Feito para o desafio técnico da SyncForge, com FastAPI, PostgreSQL e Next.js, tudo subindo com um comando.

## Como rodar

**Pré-requisito:** Docker Desktop (ou Docker Engine 27+ com Compose v2). Não é preciso ter Python nem Node instalados.

```bash
git clone https://github.com/Vinny1313/casa-forte-pdv.git
cd casa-forte-pdv
cp .env.example .env
docker compose up -d --build
```

> **No Windows** (Prompt de Comando), troque o `cp` por `copy .env.example .env`. No PowerShell, o `cp` funciona.

A primeira subida leva alguns minutos (baixa as imagens e compila o front). Depois, abra **http://localhost:3000**.

Não há login: escolha o vendedor no topo da tela ("Vendedor: escolha…") e comece. O banco já vem com os dados de partida dos critérios de aceite (produtos, o cliente "João Pedreiro" e os vendedores Dono, Ana, Bruno e Carlos).

Na subida, o `db` fica saudável, o `backend` aplica a migração e o seed (só em banco vazio) e o `frontend` sobe por último. A documentação interativa da API fica em http://localhost:8000/docs.

Para recomeçar do zero, apagando **todos os dados** locais:

```bash
docker compose down -v
docker compose up -d --build
```

## Como testar

```bash
docker compose exec backend pytest          # 205 testes do back-end, inclusive test_ca01 a test_ca12
docker compose exec backend pytest -k "test_ca0 or test_ca1"    # só os critérios de aceite (CA01–CA12)
```

Os testes rodam num banco próprio e não mexem nos dados da loja. O front tem testes das contas do carrinho e da leitura de números (`cd frontend && npm test`, precisa de Node 24). O GitHub Actions roda as duas suítes e o build do front a cada push.

## ⚠️ Rodar só na rede da loja

O sistema **não tem login**, por decisão: o enunciado dispensa, e o terminal do balcão é compartilhado. Quem vendeu fica registrado pelo seletor de vendedor. Por isso ele deve rodar **só na rede interna da loja e nunca ficar exposto na internet** (sem redirecionar as portas 3000 e 8000 no roteador). O que muda para ir à produção está [mais abaixo](#o-que-ficou-de-fora-e-como-iria-para-produção).

## Stack

| Camada | Escolha | Por quê |
|---|---|---|
| API | FastAPI + SQLAlchemy 2 (síncrono) + Pydantic | Validação de entrada declarada no tipo, e simples o bastante para o volume de uma loja |
| Banco | PostgreSQL 17 + Alembic | `NUMERIC` para dinheiro e metragem, `FOR UPDATE` para não vender o mesmo último saco duas vezes, `CHECK` como última barreira |
| Front | Next.js 16 + React 19 + Tailwind 4 | Interface reativa no balcão (busca, carrinho, painéis) |
| Execução | Docker Compose | Um comando sobe banco, API e front, com o banco pronto |
| CI | GitHub Actions | Suíte do back contra PostgreSQL real, testes e build do front |

Decisões e o motivo de cada uma: [`docs/arquitetura/decisoes.md`](docs/arquitetura/decisoes.md) e os ADRs em [`docs/arquitetura/adr/`](docs/arquitetura/adr/).

## Critérios de aceite na tela

Com o banco recém-criado (seed), nesta ordem. Cada um também tem o teste automatizado `test_caNN`.

| CA | Onde | Como conferir com o seed |
|---|---|---|
| CA01 | Produtos → Cimento CP-II 50kg → **Dar entrada** | Entrada de `30`: o estoque passa de 20 para **50 sacos** |
| CA02 | Nova Venda | Cimento com `51` sacos (há 50): "Estoque insuficiente: Cimento CP-II 50kg — pedido 51, disponível 50." O carrinho continua lá |
| CA03 | Nova Venda → Vendas | Cimento com `5` sacos, à vista: o estoque vai a **45** e a venda aparece em Vendas com **R$ 190,00** |
| CA04 | Nova Venda (ou Dar entrada) | Cimento com `2,5`: recusado, só aceita número inteiro |
| CA05 | Nova Venda | Fio 2,5mm com `7,5` metros: venda aceita, e o Fio vai de 100 m para **92,5 m** |
| CA06 | Nova Venda | Escolher **A prazo** sem cliente: "Finalizar Venda" fica desabilitado, com o motivo escrito embaixo |
| CA07 | Nova Venda → Fiado | Tijolo 8 furos com `250` unidades, a prazo, cliente João Pedreiro: João aparece no Fiado devendo **R$ 300,00** |
| CA08 | Fiado → João → **Registrar pagamento** | Pagamento de `100`: o saldo passa a **R$ 200,00** |
| CA09 | Fiado → João → **Registrar pagamento** | Pagamento de `250`: "Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00", e o saldo continua R$ 200,00 |
| CA10 | Produtos (e Resumo) | Areia Média (8 kg, mínimo 10) aparece destacada como estoque baixo |
| CA11 | Produtos → Cimento → **Editar** → Vendas → **Comprovante** | Mudar o preço para `42`: o comprovante da venda do CA03 continua com **R$ 38,00** |
| CA12 | Nova Venda | Buscar "Argamassa": o produto inativo não aparece |
| CA13 | Este README | Clonar e seguir só estas instruções |

Também dá para ver o extrato do João (Fiado → nome do cliente), cancelar uma venda em Vendas (motivo e vendedor obrigatórios) e imprimir o comprovante de retirada.

## O que ficou de fora e como iria para produção

**De fora de propósito** (o enunciado dispensa ou nenhuma dor da loja pede):

- **Login.** Em produção: um PIN do dono só para ações sensíveis (cancelar venda, alterar preço, inativar produto). Login completo só se a loja tiver acesso remoto.
- **Deploy.** Em produção: HTTPS, banco gerenciado com backup automático, usuário de banco sem superusuário e a API acessível só pelo front.
- **Relatórios gerenciais** (mais vendidos, desempenho por vendedor, produtos parados): consultas simples sobre as tabelas que já existem, se o dono pedir.
- Nota fiscal e multiempresa.

**Com mais tempo:**

- Funcionamento sem internet: rodar num mini-PC na rede da loja (o projeto já é local) ou uma fila offline no navegador.
- Backup diário com `pg_dump` agendado.
- Testes de ponta a ponta da interface com Playwright.
- Conversão de unidades (vender cimento por kg a partir do saco).
- Pagamento de fiado vinculado às vendas, o que permitiria cancelamento parcial, e chave de idempotência também no pagamento.

## Documentação

Tudo em [`docs/`](docs/README.md): o enunciado, o [documento mestre](docs/arquitetura/documento-mestre-v3.md) (fluxos, regras, modelo de dados), decisões e ADRs, diagramas, identidade visual, o planejamento dia a dia e o [diário de bordo](docs/arquitetura/diario-bordo/README.md).
