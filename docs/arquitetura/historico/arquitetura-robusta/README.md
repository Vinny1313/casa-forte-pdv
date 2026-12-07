# Histórico — Arquitetura Robusta (descontinuada)

**Status:** Descontinuada em 06/12/2026, substituída pela versão enxuta ([documento mestre v3](../../documento-mestre-v3.md)).
**Motivo:** [`ADR-012-enxugamento.md`](../../adr/ADR-012-enxugamento.md). O desafio pede um sistema simples e dispensa login e deploy. A versão robusta gastava esforço em infraestrutura que não respondia a nenhuma dor do dono nem a nenhum critério de aceite.

Esta pasta guarda essa arquitetura como **projeção para o futuro**, caso o projeto deixe de ser um desafio e vire um produto de verdade.

---

## Conteúdo

| Arquivo | O que é |
|---|---|
| [`documento-mestre-v1.md`](documento-mestre-v1.md) | Primeira versão: login JWT/RBAC, "Medalhão" no Postgres, n8n, relatórios, deploy em 3 nuvens, SLAs. |
| [`avaliacao-arquitetura-v1.md`](avaliacao-arquitetura-v1.md) | Avaliação da v1: problemas técnicos, contradições e versões vulneráveis, com o ADR-001 original. |
| [`documento-mestre-v2.md`](documento-mestre-v2.md) | Versão robusta **corrigida**: mesma amplitude da v1, com os problemas da avaliação resolvidos. **É a referência para retomar.** |
| [`diagramas/`](diagramas/) | Imagens originais da v1. O texto delas está corrompido e não deve ser reutilizado. A v2 tem os diagramas em Mermaid. |

> ⚠️ **Não reaproveite a v1 como base.** Ela fixa versões com falhas críticas conhecidas (Next 15.1.3, React 19.0.0, n8n 1.70.3, Node 20). Se for retomar, parta da **v2** e confira as versões de novo: as da v2 foram verificadas em 06/12/2026 e envelhecem.

---

## Projeção: quando retomar cada peça

A v3 foi desenhada para crescer até a v2 sem reescrita: o modelo de dados, os services e as regras são os mesmos. Cada peça da v2 tem um **gatilho**, uma situação real que justifica trazê-la de volta:

| Peça da v2 | Gatilho para retomar | Seção da v2 |
|---|---|---|
| **PIN do dono** (passo intermediário, mais leve que login) | Funcionário cancelando venda ou alterando preço sem autorização | — (proposto no §14 da v3) |
| **Login + RBAC (ADMIN / OPERADOR)** com JWT em cookie, mesma origem via rewrite e revogação por `token_version` | Acesso de fora da loja, mais de um computador com usuários fixos, ou necessidade de restringir telas por perfil | §8 |
| **Deploy em nuvem** (Neon + Railway + Vercel) | O dono quer consultar de casa ou do celular | §11 |
| **Relatórios `.xlsx` / `.docx`** gerados na API | O dono pede relatórios periódicos (mais vendidos, desempenho por vendedor, produtos parados) | §3.6, §12 |
| **n8n** (agendar e enviar relatórios por e-mail) | Os relatórios precisam chegar sozinhos, sem alguém abrir o sistema | §10, §12 |
| **Log de auditoria JSONB** (`audit.eventos`, inclusive tentativas recusadas) | Investigar fraude ou erro operacional, ou exigência contábil | §7.3 |
| **Schemas separados + roles de menor privilégio** | Banco exposto na nuvem ou outras pessoas com acesso ao banco | §3.1, §8.5 |
| **Índice `pg_trgm` na busca** | Catálogo com milhares de produtos e busca ficando lenta | §3.5 |
| **Rate limit no login** | Sistema acessível pela internet | §8.1 |

**Itens que nenhuma das versões cobre**, mas que viram prioridade se o projeto for para uma loja real:

* Backup automático diário.
* Funcionamento sem internet (mini-PC local ou fila offline).
* Vínculo de pagamentos a vendas (FIFO), para cancelamento parcial.
* Conversão de unidades (ex.: vender cimento por kg a partir do saco).
* Emissão de nota fiscal.

---

## Ordem sugerida de retomada

1. Backup diário + PIN do dono. São baratos e protegem a operação.
2. Relatórios na API. Dão valor direto ao dono.
3. Login/RBAC + deploy em nuvem, juntos, porque um depende do outro.
4. Auditoria, n8n e o resto, conforme a necessidade.
