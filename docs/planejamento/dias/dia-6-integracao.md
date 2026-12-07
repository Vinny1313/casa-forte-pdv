# Dia 6 — Integração (sáb 12/12/2026)

> **Para agentes:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este dia tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Objetivo do dia:** Ligar as telas de operação à API: PDV, histórico com cancelamento, comprovante, fiado, extrato do cliente e resumo do dia.

**Tarefas:** 14, 15 e 16, de 19.

**Especificação:** [`documento-mestre-v3.md`](../../arquitetura/documento-mestre-v3.md). **Cronograma:** [visão da semana, restrições globais, códigos de erro e pontos de atenção](../2026-12-07-cronograma-implementacao.md). Essas seções valem para todas as tarefas abaixo.

## Antes de começar

- [ ] Dia 5 concluído.
- [ ] Ter lido os §4.1, §4.3 e §4.4 do documento mestre.

---

### Tarefa 14: Tela do PDV (nova venda)

**Arquivos:**
- Criar: `frontend/src/app/vendas/nova/page.jsx`, `frontend/src/components/pdv/` (`BuscaProduto.jsx`, `Carrinho.jsx`, `Pagamento.jsx`, `Confirmacao.jsx`)

**Interfaces:**
- Consome: `GET /produtos?ativo=true&q=`, `POST /vendas`, `FormCliente` (compacto), `useVendedor`.
- Decisões:
  - `crypto.randomUUID()` gera a chave quando a venda é aberta. A mesma chave é reenviada em qualquer nova tentativa e só é trocada depois de uma venda concluída.
  - O carrinho soma as quantidades do mesmo produto.
  - A tela avisa em amarelo quando a quantidade passa do disponível, mas não bloqueia: quem decide é a API.
  - Para `UN`/`SACO`, recusa decimais antes de enviar.
  - Enter na busca adiciona o primeiro resultado.
  - "Finalizar Venda" fica desabilitado sem vendedor, sem itens, ou a prazo sem cliente. Durante o envio, mostra "Salvando…".

- [ ] **Passo 1:** implementar a tela e os componentes.
- [ ] **Passo 2:** `npm run build`. Esperado: sem erros.
- [ ] **Passo 3:** roteiro manual: CA02 (12 sacos com 10 → mensagem exata, carrinho mantido); CA03; CA05 (`7,5` metros); CA06 (a prazo sem cliente → botão desabilitado, com o motivo); cadastro rápido de cliente no meio da venda; a confirmação mostra o alerta de estoque baixo e o botão "Imprimir comprovante"; derrubar a rede no DevTools durante o envio, reenviar e conferir que existe só uma venda.
- [ ] **Passo 4:** commit `feat(front): tela de venda no balcão`.

### Tarefa 15: Histórico, cancelamento, comprovante, fiado e extrato do cliente

**Arquivos:**
- Criar: `frontend/src/app/vendas/page.jsx`, `frontend/src/components/vendas/ModalCancelar.jsx`
- Criar: `frontend/src/app/vendas/[id]/comprovante/page.jsx`
- Criar: `frontend/src/app/fiado/page.jsx`, `frontend/src/components/fiado/ModalPagamento.jsx`
- Criar: `frontend/src/app/clientes/[id]/page.jsx`

**Interfaces:**
- Consome: `GET /vendas`, `POST /vendas/{id}/cancelar`, `GET /vendas/{id}`, `GET /fiado`, `POST /fiado/pagamentos`, `GET /clientes/{id}/extrato`.
- Comprovante: o conteúdo da §4.3, item 4, com CSS `@media print` que esconde a navegação e um botão que chama `window.print()`.

- [ ] **Passo 1:** histórico com filtros (período, forma, status). "Cancelar" abre um modal com motivo (mínimo de 5 caracteres) e vendedor obrigatório, e mostra a mensagem `CANCELAMENTO_BLOQUEADO` quando vier.
- [ ] **Passo 2:** comprovante imprimível.
- [ ] **Passo 3:** contas a receber, ordenáveis por valor ou data, com "Registrar pagamento" (modal com o saldo visível) e link para o extrato.
- [ ] **Passo 4:** extrato do cliente, com os lançamentos, os materiais de cada venda e o saldo após cada um.
- [ ] **Passo 5:** `npm run build`, depois o roteiro manual: CA07, CA08, CA09 pela tela; cancelar uma venda à vista e ver o estoque voltar; tentar cancelar uma venda a prazo já paga em parte; imprimir o comprovante (visualização de impressão sem a navegação).
- [ ] **Passo 6:** commit `feat(front): histórico, cancelamento, comprovante, fiado e extrato`.

### Tarefa 16: Resumo do dia

**Arquivos:**
- Criar: `frontend/src/app/page.jsx`

- [ ] **Passo 1:** três cartões (total vendido hoje, total a receber, quantidade de produtos com estoque baixo) e a lista de estoque baixo, com o atalho "Dar entrada" abrindo o `ModalEntrada` da Tarefa 13.
- [ ] **Passo 2:** `npm run build`, depois o roteiro manual: fazer uma venda e ver o total mudar; dar entrada pelo atalho.
- [ ] **Passo 3:** commit `feat(front): resumo do dia`.

---

## Fim do dia

- [ ] CA02, CA03, CA05, CA06, CA07, CA08, CA09, CA11 e CA12 conferidos pela tela.
- [ ] Reenvio da venda com a rede derrubada não duplica.
- [ ] Comprovante imprime sem a navegação.
- [ ] `npm run build` sem erros.
- [ ] 3 commits.
- [ ] Diário de bordo do dia em `docs/arquitetura/diario-bordo/12-12-2026.md`, a partir do [modelo](../../arquitetura/diario-bordo/_modelo.md): atividades, decisões, pontos de atenção e pendências.

**O que este dia entrega para os seguintes:** O sistema completo, de ponta a ponta. O Dia 7 não acrescenta funcionalidade.

**Próximo:** [Dia 7](dia-7-entrega.md)
