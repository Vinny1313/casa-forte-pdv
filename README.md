<p align="center">
  <img src="docs/readme/capa.png" alt="Casa Forte PDV: sistema de balcão para loja de materiais de construção" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Vinny1313/casa-forte-pdv/actions/workflows/ci.yml"><img src="https://github.com/Vinny1313/casa-forte-pdv/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLAlchemy-2-D71F00?logo=sqlalchemy&logoColor=white" alt="SQLAlchemy 2">
  <img src="https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL 17">
  <img src="https://img.shields.io/badge/Alembic-migrações-6BA81E" alt="Alembic">
  <img src="https://img.shields.io/badge/pytest-223_testes-0A9EDC?logo=pytest&logoColor=white" alt="pytest">
  <br>
  <img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" alt="Next.js 16">
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black" alt="React 19">
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS 4">
  <img src="https://img.shields.io/badge/Docker_Compose-um_comando-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/GitHub_Actions-CI-2088FF?logo=githubactions&logoColor=white" alt="GitHub Actions">
</p>

Sistema de balcão para uma loja de materiais de construção: venda com baixa de estoque, entrada de mercadoria e fiado com extrato por cliente.
Feito para o desafio técnico da SyncForge, com FastAPI, PostgreSQL e Next.js, tudo subindo com um comando.

**Sumário:** [Como o sistema funciona](#como-o-sistema-funciona) · [Diferenciais](#diferenciais) ([loja](#para-a-loja), [prejuízo](#contra-prejuízo), [processo](#engenharia-e-processo)) · [Como rodar](#como-rodar) · [Como testar](#como-testar) · [Stack](#stack) · [Critérios de aceite](#critérios-de-aceite-na-tela) · [Produção](#o-que-ficou-de-fora-e-como-iria-para-produção)

## Como o sistema funciona

O dia da loja gira em torno do balcão. O atendente escolhe quem está vendendo no topo da tela, monta a venda e fecha à vista ou a prazo. A venda a prazo vira fiado na conta do cliente, que paga aos poucos. O estoque e o resumo do dia se atualizam sozinhos a cada venda, entrada ou cancelamento.

```mermaid
flowchart LR
  V["Vendedor escolhido<br/>no topo da tela"] --> B["1. Balcão<br/>busca, carrinho, finalizar"]
  B -->|à vista| C["Comprovante<br/>de retirada"]
  B -->|a prazo| F["2. Fiado<br/>saldo do cliente"]
  F --> P["Pagamento<br/>total ou parcial"]
  F --> X["Extrato do cliente"]
  B --> E["3. Estoque<br/>baixa e alerta de mínimo"]
  E --> R["Resumo do dia"]
  F --> R
```

### 1. Venda no balcão

A tela principal. O atendente busca o produto pelo nome (Enter adiciona o primeiro da lista), ajusta a quantidade na unidade certa (saco, metro, quilo ou unidade, com decimal só onde faz sentido) e escolhe à vista ou a prazo. O total é calculado como a API grava, centavo por centavo. "Finalizar Venda" fica desabilitado enquanto falta algo, com o motivo escrito embaixo.

<table>
  <tr>
    <td width="50%"><img src="docs/readme/01-balcao-carrinho.png" alt="Tela de venda com três itens no carrinho e venda a prazo para João Pedreiro"></td>
    <td width="50%"><img src="docs/readme/02-balcao-confirmacao.png" alt="Confirmação da venda com o saldo do cliente e o alerta de estoque baixo"></td>
  </tr>
  <tr>
    <td>Carrinho com saco, metro e unidade; a prazo exige cliente, buscado ou cadastrado ali mesmo.</td>
    <td>Confirmação com o novo saldo do cliente e o aviso de produto que ficou abaixo do mínimo.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/03-balcao-estoque-insuficiente.png" alt="Erro de estoque insuficiente na tela de venda"></td>
    <td><img src="docs/readme/04-comprovante.png" alt="Comprovante de retirada da venda"></td>
  </tr>
  <tr>
    <td>Sem estoque para tudo, a venda inteira é recusada com o produto e o disponível, e o carrinho fica como estava.</td>
    <td>Comprovante de retirada para imprimir, com a linha de assinatura "Recebi os materiais acima".</td>
  </tr>
</table>

Se a rede cair no meio da venda, o reenvio usa a mesma chave (`Idempotency-Key`) e a API devolve a venda já gravada, sem duplicar. A venda aberta fica salva na aba do navegador, então nem recarregar a página cria uma venda nova.

### 2. Fiado

A dor do dono: perder o controle de quem levou o quê e quanto deve. Toda venda a prazo entra na conta do cliente. A tela de fiado mostra o total a receber e quem deve, e o pagamento pode ser parcial. Pagar mais do que o saldo é recusado.

<table>
  <tr>
    <td width="50%"><img src="docs/readme/05-fiado.png" alt="Lista de clientes devendo, com total a receber"></td>
    <td width="50%"><img src="docs/readme/06-fiado-pagamento.png" alt="Painel de registrar pagamento do fiado"></td>
  </tr>
  <tr>
    <td>Contas a receber, por maior saldo ou pela última compra mais antiga.</td>
    <td>Pagamento total ou parcial, registrado com o nome de quem recebeu.</td>
  </tr>
</table>

O extrato do cliente conta a história inteira: cada venda a prazo com os materiais levados, cada pagamento e o saldo depois de cada lançamento.

<p align="center"><img src="docs/readme/07-extrato-cliente.png" alt="Extrato do cliente João Pedreiro" width="80%"></p>

### 3. Estoque e o resumo do dia

O estoque só muda por entrada de mercadoria, venda ou cancelamento, e cada movimento fica registrado com quem fez. Produto no mínimo ou abaixo aparece destacado, com o atalho "Dar entrada". O resumo do dia junta o que o dono quer ver ao abrir a loja.

<table>
  <tr>
    <td width="50%"><img src="docs/readme/09-produtos.png" alt="Lista de produtos com estoque baixo destacado"></td>
    <td width="50%"><img src="docs/readme/12-movimentacao-estoque.png" alt="Extrato de movimentação de estoque do cimento"></td>
  </tr>
  <tr>
    <td>Produtos com foto, preço, estoque e mínimo; entrada, edição e inativação na linha.</td>
    <td>Extrato do produto: cada entrada e saída, o saldo antes e depois, e o vendedor.</td>
  </tr>
</table>

<p align="center"><img src="docs/readme/08-resumo-do-dia.png" alt="Resumo do dia com vendido hoje, total a receber e estoque baixo" width="80%"></p>

### 4. Histórico e cancelamento

Todas as vendas com filtro por período, forma de pagamento e situação. Cancelar pede o motivo e fica gravado com o nome de quem cancelou. Os produtos voltam ao estoque, e numa venda a prazo o valor sai do saldo do cliente. Se o cliente já pagou parte dessa dívida, o sistema recusa e pede a devolução manual, para o saldo nunca ficar errado.

<table>
  <tr>
    <td width="50%"><img src="docs/readme/10-vendas.png" alt="Histórico de vendas com filtros"></td>
    <td width="50%"><img src="docs/readme/11-cancelar-venda.png" alt="Painel de cancelamento de venda"></td>
  </tr>
</table>

## Diferenciais

Além dos seis diferenciais pedidos, o projeto traz o que veio de olhar para a loja, e não só para o enunciado. Estão agrupados em três partes: [para a loja](#para-a-loja), [contra prejuízo](#contra-prejuízo) e [engenharia e processo](#engenharia-e-processo).

### Os seis pedidos no enunciado

Todos feitos:

| Diferencial | Como ficou |
|---|---|
| **Testes automatizados** | 223 testes no back-end contra PostgreSQL real, um `test_caNN` para cada critério de aceite, mais concorrência, idempotência e a conta do saldo. O front testa as contas do carrinho |
| **Docker Compose** | `docker compose up -d --build` sobe banco, API e front, aplica a migração e carrega a base de demonstração |
| **Histórico de estoque** | Cada entrada, venda e cancelamento vira uma movimentação, com saldo antes e depois e o vendedor |
| **Resumo do dia** | Vendido hoje, total a receber, estoque baixo com atalho de entrada, maiores devedores e vendas do dia |
| **Busca e filtros** | Busca em produtos, clientes e no balcão; filtros de estoque baixo, ativos e inativos, clientes com débito, período, pagamento e situação |
| **Cancelamento com devolução** | Motivo e vendedor obrigatórios, produtos de volta ao estoque e o valor tirado do saldo do fiado |

### Para a loja

- **Identidade visual própria.** Logotipo, paleta com contraste medido, tipografia, tema claro e escuro e wireframes feitos antes das telas. Veja a [prancha e o guia](docs/identidade-visual/README.md).
- **Comprovante de retirada.** O preço fica congelado no momento da venda, e o comprovante mostra o saldo do fiado depois da compra. Pronto para imprimir ([tela](docs/readme/04-comprovante.png)).
- **Extrato do cliente.** Cada venda, pagamento e cancelamento aparece com o saldo depois do lançamento. Acaba com a discussão sobre o que foi levado no fiado ([tela](docs/readme/07-extrato-cliente.png)).
- **Seletor de vendedor no lugar do login.** O terminal do balcão é compartilhado, e cada venda, entrada, pagamento e cancelamento registra quem fez.
- **Pensado para o balcão.** Fonte legível de 18 px, contraste alto, a venda inteira pelo teclado, fotos dos produtos e as fontes servidas pelo próprio sistema (não depende de internet).

<p align="center"><img src="docs/identidade-visual/imagens/prancha.png" alt="Prancha da identidade visual do Casa Forte" width="80%"></p>

### Contra prejuízo

- **Nada é gravado duas vezes.** Venda, pagamento do fiado e entrada de estoque têm chave de idempotência, e a venda aberta fica salva na aba. Queda de rede, clique repetido ou página recarregada não gravam a mesma operação duas vezes.
- **O último saco é vendido uma vez só.** A venda trava as linhas dos produtos (`SELECT … FOR UPDATE`) sempre na mesma ordem. No teste da operação completa, **8 caixas disputam os 5 últimos sacos ao mesmo tempo e passam exatamente 5 vendas**; o estoque termina em zero, nunca negativo.
- **O próprio banco protege.** Regras `CHECK` impedem estoque ou saldo negativos e conferem cada movimentação (saldo anterior ± quantidade = saldo posterior), mesmo se algum código falhar.
- **Conta exata no dinheiro e na metragem.** `NUMERIC` no banco e contas em inteiros no front (milésimos e centavos): 7,5 m de fio a R$ 1,99 dá R$ 14,93, sem erro de ponto flutuante.
- **Um caixa travado não trava a loja.** O banco desiste de esperar um bloqueio em 5 s e a tela mostra "sistema ocupado". O healthcheck só fica verde com o banco respondendo, e os erros ficam no log.

### Engenharia e processo

- **Testes e CI.** São 223 testes no back-end e testes no front. O GitHub Actions roda as duas suítes e o build a cada push (badge no topo).
- **Teste e demonstração em script.** `scripts/testar.sh` confere tudo com um comando numa pilha separada, e `scripts/demonstracao.py` narra um dia na loja para apresentar o sistema ([Como testar](#como-testar)).
- **Arquitetura documentada.** O [documento mestre](docs/arquitetura/documento-mestre-v3.md) traz fluxos, regras e modelo de dados, acompanhado das [decisões](docs/arquitetura/decisoes.md), do [ADR do enxugamento](docs/arquitetura/adr/ADR-012-enxugamento.md) (o que foi cortado e por quê) e dos diagramas.
- **Diário de bordo.** Registra o trabalho dia a dia: atividades, decisões, pontos de atenção e pendências ([diário](docs/arquitetura/diario-bordo/README.md)).
- **Revisão independente a cada etapa.** Cada dia do cronograma passou por uma revisão em contexto separado antes de entrar na `main`. No fim houve uma revisão de qualidade do código inteiro: nenhum bug crítico, e os achados importantes foram corrigidos com teste escrito antes do código ([diário, itens 52–56](docs/arquitetura/diario-bordo/07-12-2026.md#manhã--revisão-de-qualidade-testes-da-operação-e-demonstração)).
- **Planejamento e TDD.** Um cronograma de uma semana, com as [tarefas de cada dia](docs/planejamento/) em passos e o teste escrito antes do código.

<p align="center"><img src="docs/readme/13-tema-escuro.png" alt="Resumo do dia no tema escuro" width="80%"></p>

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
docker compose exec backend pytest          # 223 testes do back-end, inclusive test_ca01 a test_ca12
docker compose exec backend pytest -k "test_ca0 or test_ca1"    # só os critérios de aceite (CA01–CA12)
```

Os testes rodam num banco próprio e não mexem nos dados da loja. O front tem testes das contas do carrinho e da leitura de números (`cd frontend && npm test`, precisa de Node 24). O GitHub Actions roda as duas suítes e o build do front a cada push.

### Tudo de uma vez: `scripts/testar.sh`

```bash
bash scripts/testar.sh            # pytest + npm test + operação completa, numa pilha Docker separada
bash scripts/testar.sh --rapido   # só pytest e npm test
```

O script sobe um banco e uma API **só para o teste** (projeto `casaforte-teste`, porta 18000), roda as três etapas e apaga tudo no fim: o banco da loja não é tocado. A terceira etapa, [`scripts/operacao_completa.py`](scripts/operacao_completa.py), percorre a operação inteira pela API de verdade e confere cada número: cadastro, venda à vista, clique duplo, estoque insuficiente, fiado, pagamento (inclusive repetido), extrato, cancelamento, entrada de estoque, resumo do dia, **8 caixas disputando os 5 últimos sacos** (passam exatamente 5) e o tempo de resposta de cada tela (mediana e p95).

### Demonstração: um dia na loja

```bash
python scripts/demonstracao.py           # pausa curta entre os passos
python scripts/demonstracao.py --passo   # espera Enter a cada passo, para apresentar ao vivo
```

Com o sistema ligado e o navegador aberto em `localhost:3000`, o script narra um dia de trabalho em 10 passos (abertura, chegada do caminhão, vendas no balcão, clique duplo, pedido acima do estoque, fiado, cliente nova, cancelamento, pagamento e fechamento) e diz em que tela olhar a cada passo. Ele grava de verdade no banco: é para ver as telas mudarem. Os dois scripts usam só a biblioteca padrão do Python 3.10+.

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
- Pagamento de fiado vinculado às vendas, o que permitiria cancelamento parcial.
- Paginação no histórico de vendas (hoje traz as 500 mais recentes, e o filtro de datas alcança as antigas) e busca com índice trigram se o catálogo crescer.
- Os achados menores que ficaram da revisão de qualidade: a chave da venda conferir se o carrinho é o mesmo, o fuso da loja vir da API para o front, e a API e o `/docs` fechados para a rede (só o front acessa).

## Documentação

Tudo em [`docs/`](docs/README.md): o enunciado, o [documento mestre](docs/arquitetura/documento-mestre-v3.md) (fluxos, regras, modelo de dados), decisões e ADRs, diagramas, identidade visual, o planejamento dia a dia e o [diário de bordo](docs/arquitetura/diario-bordo/README.md).

Os scripts de teste e de demonstração estão em [`scripts/`](scripts/): `testar.sh`, `operacao_completa.py` e `demonstracao.py` (explicados em [Como testar](#como-testar)).
