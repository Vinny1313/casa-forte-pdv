# Dia 7 — Refatoração, testes e entrega (dom 13/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Limpar o código sem mudar comportamento, fechar a suíte, auditar dependências, escrever o README e ensaiar o CA13.

**Tarefas:** 17, 18 e 19, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dias 1 a 6 concluídos.
- [ ] Ter lido os §9, §11 e §14 do documento mestre.

---

### Tarefa 17: Refatoração

**Arquivos:** os que o passo 1 apontar, sem mudar comportamento.

- [ ] **Passo 1:** revisar, nesta ordem:
  - Duplicação entre services: o bloqueio de produtos em ordem é igual na venda e no cancelamento, então extrair `_bloquear_produtos(db, ids) -> dict[int, Produto]`.
  - Mensagens de erro fora do padrão da tabela de códigos.
  - Componentes do front com mais de ~200 linhas.
  - Qualquer `float` no back-end (`grep -rn "float" backend/app` deve vir vazio).
  - Rotas sem `response_model`.
- [ ] **Passo 2:** a cada mudança, `docker compose exec backend pytest -q` e `npm run build`. Esperado: tudo verde, sem alterar nenhum teste.
- [ ] **Passo 3:** commit `refactor: <o que mudou>` (um commit por refatoração).

### Tarefa 18: Fechamento da suíte, auditoria e CI

**Arquivos:**
- Criar: `backend/tests/test_criterios_aceite.py`, se algum `test_caNN` ainda estiver espalhado (opcional; o nome `test_ca01`…`test_ca12` é o que importa)
- Modificar: `.github/workflows/ci.yml`, se preciso

- [ ] **Passo 1:** conferir a cobertura dos CAs: `docker compose exec backend pytest -q -k "ca0 or ca1" --collect-only` lista de `test_ca01` a `test_ca12` (pelo menos um de cada).
- [ ] **Passo 2:** rodar a suíte inteira 3 vezes seguidas. Esperado: verde nas 3 (sem teste instável).
- [ ] **Passo 3:** rodar `pip-audit -r backend/requirements.txt` e `npm audit --omit=dev` em `frontend/`. Esperado: nenhuma vulnerabilidade alta ou crítica. Se houver, subir a versão do patch e registrar no diário.
- [ ] **Passo 4:** push e CI verde nos dois jobs.
- [ ] **Passo 5:** commit `test: fechamento da suíte e auditoria de dependências`.

### Tarefa 19: README, ensaio do CA13 e entrega

**Arquivos:**
- Criar: `README.md` (raiz)
- Modificar: `docs/arquitetura/diario-bordo/13-12-2026.md`, `docs/arquitetura/adr/ADR-012-enxugamento.md` (marcar os itens de ação 3 a 9)

**Interfaces:**
- O README tem, nesta ordem:
  - Badge do CI.
  - O que é, em 2 linhas.
  - Como rodar, com os comandos da §11 e o aviso de Windows (`copy`).
  - Como testar.
  - Aviso "rodar só na rede da loja" (§8).
  - Stack e porquê (tabela curta).
  - Mapa dos CAs para a tela e o dado do seed onde cada um é verificado.
  - O que ficou de fora e como iria para produção (§14).
  - Link para `docs/`.

- [ ] **Passo 1:** escrever o README.
- [ ] **Passo 2:** ensaio do CA13: clonar o repositório numa pasta nova, `docker compose down -v` em qualquer instância anterior e seguir **só o README**, sem atalhos. Passar à mão por CA01–CA12 na interface.
- [ ] **Passo 3:** corrigir no README tudo que precisou de conhecimento fora dele, e repetir o passo 2 até nada faltar.
- [ ] **Passo 4:** atualizar o diário de bordo e os itens de ação do ADR-012.
- [ ] **Passo 5:** commit `docs: README e ensaio do CA13`, push e CI verde.
- [ ] **Passo 6:** preparar o envio para os contatos de "Dados de Envio da Entrega" do documento mestre (link do repositório). **O envio é feito pelo autor.**

---

## Fim do dia

- [ ] Suíte verde 3 vezes seguidas e CI verde nos dois jobs.
- [ ] `pip-audit` e `npm audit` sem vulnerabilidade alta ou crítica.
- [ ] CA13 ensaiado numa pasta limpa seguindo só o README.
- [ ] Itens 3 a 9 do ADR-012 marcados.
- [ ] Diário de bordo atualizado.
- [ ] Envio feito pelo autor.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/13-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** A entrega do desafio.
