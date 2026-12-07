# Dia 5 — Modelagem do front-end (sex 11/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Montar a base do front (layout, cliente da API, seletor de vendedor, componentes) e as telas de cadastro.

**Tarefas:** 12 e 13, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dia 4 concluído (API completa) ou só a Tarefa 11 pendente.
- [ ] Ter lido os §2.3, §8 e §10 do documento mestre.

---

O front não tem testes automatizados nesta entrega (E2E com Playwright está no §14). Cada tarefa é verificada por `npm run build` sem erro e por um roteiro manual no navegador.

### Tarefa 12: Projeto Next.js, layout, cliente da API e seletor de vendedor

**Arquivos:**
- Criar: `frontend/Dockerfile`, `frontend/package.json`, `frontend/next.config.mjs`, `frontend/src/app/layout.jsx`, `frontend/src/app/globals.css`
- Criar: `frontend/src/services/api.js`, `frontend/src/lib/formato.js`, `frontend/src/components/SeletorVendedor.jsx`, `frontend/src/components/BotaoTema.jsx`, `frontend/src/components/ui/` (`Botao.jsx`, `Campo.jsx`, `Tabela.jsx`, `Alerta.jsx`, `Modal.jsx`)
- Criar: `frontend/src/app/vendedores/page.jsx`
- Modificar: `docker-compose.yml` (serviço `frontend` na porta `3000`, `depends_on: backend: condition: service_healthy`)

**Interfaces:**
- Produz:
  - `api.js`: `api.get(caminho, params?)`, `api.post(caminho, corpo, headers?)`, `api.put(caminho, corpo)`. Todos usam o prefixo relativo `/api`. Se a resposta não for ok, lançam `ErroApi { status, erro, mensagem }`, lido do corpo `{"erro","mensagem"}`.
  - `formato.js`: `parseDecimal("7,5") -> "7.5"` (string, para não passar por float), `reais(valor) -> "R$ 1.250,00"`, `qtd(valor, unidade) -> "7,5 m"`, `ROTULO_UNIDADE = { UN: "unidades", SACO: "sacos", M: "metros", KG: "kg" }`.
  - `SeletorVendedor`: lê `GET /vendedores?ativo=true`. Guarda `vendedorId` em `localStorage["casaforte.vendedor"]`. Se o id salvo não estiver entre os ativos, limpa. Expõe `useVendedor() -> { vendedor, setVendedor }` por contexto.
  - `next.config.mjs`: `rewrites` de `/api/:path*` para `http://backend:8000/:path*`. Headers `X-Frame-Options: DENY` e `X-Content-Type-Options: nosniff`.
  - Layout: barra superior com navegação (Resumo, Nova Venda, Vendas, Produtos, Clientes, Fiado, Vendedores) e o seletor à direita. Fonte base de 18 px e alto contraste (§10).
  - **Identidade visual:** cores, fontes e logotipo de [`docs/identidade-visual/`](../../identidade-visual/README.md). Foto do produto (`imagem`) nos cartões e tabelas, com um quadro vazio quando não houver foto.
  - **Tema claro e escuro:** tokens em variáveis CSS no `globals.css`, trocados por `data-tema="escuro"` no `<html>`, e `@custom-variant dark` do Tailwind 4 apontando para esse atributo. O Next não traz troca de tema pronta, e uma biblioteca para isso não se paga aqui: um script curto no `<head>` do `layout.jsx` aplica o tema antes da primeira pintura (sem piscar), lendo `localStorage["casaforte.tema"]` ou, na falta dele, `prefers-color-scheme`. `BotaoTema.jsx` na barra alterna e salva.

- [ ] **Passo 1:** criar o projeto (Next 16.5.0, React 19.3.1, Tailwind 4.3.5, JSX, App Router) e fixar as versões no `package.json`.
- [ ] **Passo 2:** implementar as interfaces acima e a tela `/vendedores` (listar, adicionar, inativar).
- [ ] **Passo 3:** `npm run build`. Esperado: sem erros.
- [ ] **Passo 4:** `docker compose up -d --build` e abrir `http://localhost:3000`. Roteiro: o seletor mostra os 4 vendedores do seed; o botão de tema alterna entre claro e escuro, a escolha sobrevive a um F5 e a página não pisca no tema errado ao carregar; a escolha sobrevive a um F5; inativar "Carlos" o remove do seletor; se Carlos estava escolhido, o seletor volta a pedir escolha.
- [ ] **Passo 5:** commit `feat(front): layout, cliente da API e seletor de vendedor`.

### Tarefa 13: Telas de produtos e clientes

**Arquivos:**
- Criar: `frontend/src/app/produtos/page.jsx`, `frontend/src/components/produtos/` (`FormProduto.jsx`, `ModalEntrada.jsx`, `ModalExtratoProduto.jsx`)
- Criar: `frontend/src/app/clientes/page.jsx`, `frontend/src/components/clientes/FormCliente.jsx`
- Criar: `frontend/src/hooks/useBuscaDebounce.js` (250 ms)

**Interfaces:**
- Consome: `api`, `formato`, `useVendedor`, `ui/*`.
- Produz: `FormCliente` reutilizável em modo "cadastro rápido" (props `onSalvo(cliente)`, `compacto`), usado pelo PDV na Tarefa 14.

- [ ] **Passo 1:** tela de produtos. Busca com debounce. Filtros *estoque baixo* e *ativos/inativos*. Linha destacada quando `estoque_baixo`. Cadastrar, editar e inativar. "Dar entrada" abre um modal que exige vendedor, aceita vírgula e mostra a unidade ao lado. "Extrato" abre um modal com as movimentações.
- [ ] **Passo 2:** tela de clientes. Busca, filtro *com débito*, cadastrar e editar. O nome leva a `/clientes/[id]` (Tarefa 15).
- [ ] **Passo 3:** `npm run build`. Esperado: sem erros.
- [ ] **Passo 4:** roteiro manual: CA01 pela tela (entrada de 30 sacos → 50); CA04 (2,5 sacos → mensagem da API); CA10 (Areia destacada); inativar um produto e ver que ele sai do filtro de ativos.
- [ ] **Passo 5:** commit `feat(front): telas de produtos e clientes`.

---

## Fim do dia

- [ ] `npm run build` sem erros.
- [ ] `http://localhost:3000` abre com o seletor de vendedor funcionando.
- [ ] CA01, CA04 e CA10 conferidos pela tela.
- [ ] Job `frontend` do CI ativo.
- [ ] 2 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/11-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** `api.js`, `formato.js`, `useVendedor`, os componentes `ui/*`, o `FormCliente` compacto e o `ModalEntrada`, reaproveitados no Dia 6.

**Próximo:** [Dia 6](dia-6-integracao.md)
