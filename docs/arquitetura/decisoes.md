# Decisões Arquiteturais — Casa Forte PDV

Registro curto das decisões da versão atual (v3). Cada uma tem contexto, decisão e consequência. A decisão que deu origem às outras, enxugar a arquitetura, tem um ADR completo em [`adr/ADR-012-enxugamento.md`](adr/ADR-012-enxugamento.md).

As decisões da arquitetura robusta (ADR-001 a ADR-011 da v2) estão arquivadas em [`historico/arquitetura-robusta/documento-mestre-v2.md`](historico/arquitetura-robusta/documento-mestre-v2.md) e não valem para a v3.

| # | Decisão | Status | Detalhe no documento mestre |
|---|---|---|---|
| D01 | Núcleo enxuto + profundidade | Aceita | §1, §13 |
| D02 | `NUMERIC` + `Decimal` + `ROUND_HALF_UP` no subtotal | Aceita | §3.3 |
| D03 | `FOR UPDATE` com ordem fixa de bloqueio | Aceita | §7.1 |
| D04 | `Idempotency-Key` em `POST /vendas` | Aceita | §7.2 |
| D05 | Seletor de vendedor em vez de login | Aceita | §4.0, §8 |
| D06 | Schema único, sem log de auditoria separado | Aceita | §3.2 |
| D07 | Back-end síncrono (`def` + psycopg 3) | Aceita | §2.2 |
| D08 | Alembic com uma migração inicial | Aceita | §2.3 |
| D09 | RN10: venda a prazo só cancela se `saldo >= total` | Aceita | §4.4 |
| D10 | Saldo desnormalizado + teste de invariante | Aceita | §7.3, §9 |
| D11 | Next.js no front | Aceita | §2.2 |

---

## D01 — Núcleo enxuto + profundidade

* **Contexto:** a primeira arquitetura tinha login com RBAC, três schemas, n8n, relatórios em arquivo e deploy em três nuvens. O enunciado dispensa login e deploy e pede um sistema simples.
* **Decisão:** entregar os 4 módulos, as regras RN01–RN10 e os 6 diferenciais com qualidade alta, mais 2 extras ligados às dores do dono (extrato do cliente e comprovante de retirada).
* **Consequência:** menos peças para explicar e manter. O que ficou de fora vira texto ("como eu levaria para produção"), não código. Ver [ADR-012](adr/ADR-012-enxugamento.md).

## D02 — Precisão decimal

* **Contexto:** a loja vende por metro e por quilo. `float` erra centavos e metragem.
* **Decisão:** `NUMERIC(10,3)` para quantidade e `NUMERIC(10,2)` para dinheiro, `Decimal` no Python e `ROUND_HALF_UP` no subtotal de cada item. O total é a soma dos subtotais já arredondados.
* **Consequência:** o total sempre bate com a soma das linhas do comprovante.

## D03 — Bloqueio com ordem fixa

* **Contexto:** dois atendentes podem vender o último saco de cimento ao mesmo tempo.
* **Decisão:** `SELECT … FOR UPDATE` dentro da transação. A ordem é sempre a mesma: produtos por `id`, depois o cliente. No cancelamento: venda, produtos, cliente.
* **Consequência:** nenhuma venda deixa o estoque negativo, e a ordem fixa evita deadlock. Há teste de concorrência para isso.

## D04 — Idempotência na venda

* **Contexto:** se a rede cai depois do clique em "Finalizar", o atendente tenta de novo e a venda pode sair duas vezes.
* **Decisão:** o front gera um UUID por venda e manda no header `Idempotency-Key`. A coluna tem `UNIQUE`. Se a chave já existe, a API devolve a venda original.
* **Consequência:** repetir o pedido nunca duplica venda nem baixa estoque duas vezes.

## D05 — Seletor de vendedor em vez de login

* **Contexto:** o computador do balcão é compartilhado e o enunciado dispensa login. O risco real é registrar a venda no nome errado.
* **Decisão:** tabela `vendedores` e um seletor no topo de todas as telas, guardado no `localStorage` do terminal. Venda, entrada de estoque, pagamento e cancelamento exigem vendedor.
* **Consequência:** "quem vendeu" fica registrado sem atrito. Em troca, o sistema **deve rodar só na rede da loja**. Em produção, um PIN do dono protegeria as ações sensíveis.

## D06 — Schema único

* **Contexto:** a v2 separava `app`, `audit` e `reports`, com roles de banco próprias.
* **Decisão:** um schema só (`public`). Vendas, pagamentos e movimentações de estoque já registram o quê, quanto, quando e quem, e nada é apagado.
* **Consequência:** menos infraestrutura. A trilha de auditoria são as próprias tabelas.

## D07 — Back-end síncrono

* **Contexto:** a v1 misturava FastAPI assíncrono com driver síncrono, o que bloqueia o event loop.
* **Decisão:** endpoints `def` com psycopg 3 síncrono.
* **Consequência:** código simples e correto para o volume de uma loja.

## D08 — Alembic desde o início

* **Contexto:** a v1 falava em "migrações", mas só tinha um `init.sql`.
* **Decisão:** Alembic com uma migração inicial (tabelas, constraints, índices), aplicada pelo `entrypoint.sh` ao subir o container.
* **Consequência:** o schema é versionado desde o primeiro dia.

## D09 — Regra do cancelamento a prazo (RN10)

* **Contexto:** pagamentos abatem o saldo do cliente, sem vínculo com uma venda específica. Não dá para saber se "esta" venda já foi paga.
* **Decisão:** uma venda a prazo só pode ser cancelada se `saldo_devedor >= total`. O cancelamento exige vendedor e motivo e devolve o estoque.
* **Consequência:** o saldo nunca fica negativo e a regra é fácil de verificar. Cancelamento parcial fica para quando houver pagamento vinculado a vendas.

## D10 — Saldo desnormalizado com invariante testada

* **Contexto:** a tela de fiado precisa mostrar o saldo rápido, sem somar todo o histórico.
* **Decisão:** guardar `saldo_devedor` no cliente e testar a invariante `saldo = Σ vendas a prazo concluídas − Σ pagamentos`.
* **Consequência:** leitura rápida, com teste que garante que o saldo não diverge do histórico.

## D11 — Next.js no front

* **Contexto:** a tela do PDV tem carrinho, validação ao digitar e alertas de estoque.
* **Decisão:** Next.js com rewrite de `/api/*` para o FastAPI, numa origem só.
* **Consequência:** interface reativa sem CORS para configurar, numa stack que o autor domina.
