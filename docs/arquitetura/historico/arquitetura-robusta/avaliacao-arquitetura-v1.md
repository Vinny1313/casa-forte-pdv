# Avaliação de Arquitetura — Casa Forte PDV (Desafio SyncForge)

**Arquivada em 06/12/2026** — avalia a v1, hoje em `documento-mestre-v1.md` (ver `README.md` desta pasta).
**Data:** 06/12/2026
**Objeto avaliado:** `desafio_t_cnico_syncforge.md` + diagramas (`arquitetura_software.jpg`, `balcão_vendas.jpg`, `movimentações_alertas.jpg`), comparados ao enunciado original (`Desafio Técnico — SyncForge.pdf`).
**Observação:** ainda não existe código na pasta. Esta é uma avaliação do **design proposto**.

---

## 1. Veredito

O **núcleo transacional é sólido**: `NUMERIC` em vez de float, `SELECT … FOR UPDATE` com ordenação por ID, preço congelado no item, histórico de movimentação de estoque, constraints `CHECK` como última barreira e backend como autoridade de RBAC. Um avaliador vai reconhecer isso.

O problema é o **escopo e a coerência**. O enunciado diz explicitamente que **não precisa de login nem de deploy**, pede "uma interface simples e funcional" e coloca os diferenciais como *"só depois que o obrigatório estiver funcionando"*. A proposta entrega de 3 a 4 vezes isso (JWT/RBAC, n8n, "Medalhão", deploy em 3 nuvens, SLAs, rate limit), e esse excesso traz **contradições técnicas** que um avaliador sênior provavelmente vai questionar. O critério que mais pesa é *"saber explicar por que escolheu"*. Cada peça a mais é uma pergunta a mais para defender.

| Dimensão | Nota | Comentário |
|---|---|---|
| Correção das regras de negócio (RN01–RN09) | 🟢 Boa | Bem mapeadas. Faltam alguns casos de borda (§3). |
| Integridade e concorrência | 🟢 Boa | Abordagem correta. Falta idempotência. |
| Aderência ao enunciado | 🔴 Fraca | Escopo muito acima do pedido. Login e n8n atrapalham o CA13. |
| Coerência interna | 🟠 Média | Há contradições entre texto, diagramas e stack (§2). |
| Segurança das versões fixadas | 🔴 Fraca | Next 15.1.3, React 19.0.0, n8n 1.70.3 e Node 20 têm CVEs críticos ou já estão em EOL. |
| Documentação visual | 🔴 Fraca | Diagramas gerados por IA com texto corrompido. |

---

## 2. Problemas técnicos (por severidade)

### 🔴 Crítico

**2.1 Versões "travadas" com vulnerabilidades críticas conhecidas e runtime em EOL**
O documento apresenta as versões como "LTS ou estáveis comprovadas", mas:
- **Next.js 15.1.3 + React 19.0.0** são afetados pelo **CVE-2025-55182 / CVE-2025-66478 ("React2Shell")**, um RCE com CVSS 10.0 em Server Components. A correção na linha 15.1 é a **15.1.9**, e não há workaround.
- **Next.js 15.1.3** também é afetado pelo **CVE-2025-29927**: bypass do `middleware.js` via header `x-middleware-subrequest`, corrigido na 15.2.3. O ataque afeta justamente o self-hosted com `next start` (o seu Docker), e o `middleware.js` é onde o projeto faz o RBAC do front.
- **n8n 1.70.3** é afetado pelo **CVE-2025-68613** (RCE, 9.9), que está no catálogo KEV da CISA (exploração ativa). Corrigido a partir da 1.120.4.
- **Node.js 20** chegou ao **fim de vida em 30/04/2026** e não recebe mais patches de segurança. A frase "suporte de longo prazo" deixou de ser verdade.

➜ Fixar versões é correto. Fixar versões **vulneráveis** e chamá-las de "comprovadas" é o tipo de detalhe que derruba a credibilidade da seção de segurança inteira. Use Node 22/24 LTS, a Next 15.x mais recente corrigida, uma versão corrigida do n8n (ou nenhum n8n) e Postgres 16 na última minor.

**2.2 Cookie `SameSite=Strict` não funciona no deploy em nuvem proposto**
Front na Vercel (`*.vercel.app`) e API no Railway (`*.railway.app`) são **sites diferentes**. O navegador **não envia** cookie `SameSite=Strict` (nem `Lax`) em `fetch` cross-site, então o login "funciona" e a requisição seguinte volta 401. Além disso, o `middleware.js` do Next roda no domínio da Vercel e **não enxerga** um cookie emitido pelo domínio da API, o que quebra o RBAC do front.
➜ Opções: (a) fazer o proxy da API pelo próprio Next (`rewrites`), para ficar tudo na mesma origem; ou (b) usar um domínio próprio com subdomínios do mesmo site (`app.` / `api.`). Mudar para `SameSite=None` exige token CSRF e sofre com o bloqueio de cookies de terceiros.

**2.3 Login e n8n trabalham contra o CA13 e contra o avaliador**
- O CA13 é "clonar numa máquina limpa, seguir só o README e funcionar". O n8n 1.x exige criar a conta de *owner* na primeira execução, importar os workflows, configurar credenciais e ativar os workflows. Nada disso acontece sozinho com `docker compose up`. Sem script de bootstrap, o CA13 falha.
- O avaliador vai testar CA01–CA12 à mão. O login (que o enunciado dispensa) acrescenta atrito, e o cancelamento exige ADMIN. O atalho de credenciais demo ajuda, mas precisa ser **desligado em produção** (hoje o documento não diz isso).

### 🟠 Alto

**2.4 "Arquitetura Medalhão" está mal aplicada**
Medalhão é um padrão de **pipeline de dados**: bronze (bruto) → silver (limpo) → gold (agregado), com cada camada **derivada** da anterior. Aqui o fluxo é outro: a aplicação grava **direto na silver** (fonte da verdade), grava na bronze **em paralelo** como log de auditoria, e a gold são **views**. Não existe pipeline bronze→silver. Na prática são "tabelas operacionais + log de auditoria + views de relatório", e a pergunta "onde está a transformação bronze→silver?" não tem resposta.
➜ Renomeie (`app`, `audit`, `reports`) ou explique com honestidade: "inspirado no Medalhão, mas a silver é OLTP, não derivada". O desenho em si (auditoria append-only + views) é bom. O rótulo é que está errado.

**2.5 Contradições entre texto e diagramas**
- Diagrama de estoque: *"Dar Entrada (+) — Requires ADMIN"*. Texto (§5.4): o OPERADOR pode *"lançar entrada de mercadoria"*. Escolha um.
- Diagrama: *"Materialize gold.vw_alerta_reposicao"*. Texto: views comuns. A tabela de SLA fala em *"views pré-agregadas"*. View comum **não é pré-agregada**: é calculada a cada consulta (o que é perfeito para este volume). View materializada ficaria **desatualizada** para alerta de estoque em tempo real.
- §4.1 usa `quantidade_estoque`, o resto do documento usa `estoque_atual`.
- §5.1 diz *"rodando migrações"*, mas só existe `database/init.sql`. Não há ferramenta de migração (Alembic).

**2.6 FastAPI "assíncrono" com driver síncrono**
A stack usa `psycopg2-binary` (síncrono) com SQLAlchemy síncrono e vende "alta performance assíncrona". Se os endpoints forem `async def` usando a sessão síncrona, **o event loop trava** a cada query. ➜ Declare os endpoints como `def` (o FastAPI os roda em threadpool) ou use `psycopg` 3 / `asyncpg` com `AsyncSession`. Não misture os dois. (Os próprios mantenedores não recomendam o `psycopg2-binary` em produção.)

**2.7 Sem idempotência no `POST /vendas`**
O bloqueio de duplo clique existe **só na UI**. Com cold start do Neon (fallback de até 8 s), o atendente vê "Salvando…" travado, recarrega a página e manda de novo, e a venda é **duplicada** (com baixa de estoque dupla e fiado dobrado). ➜ Gere um `Idempotency-Key` (UUID) no front ao abrir a venda e guarde-o com `UNIQUE` em `vendas`.

**2.8 "Tentativas bloqueadas" na bronze somem com o rollback**
O §5.5 diz que a bronze guarda tentativas bloqueadas. Se o insert do log estiver **na mesma transação** da venda que falhou pela RN01, o `ROLLBACK` apaga o log. ➜ Grave as tentativas recusadas numa transação separada, depois do rollback.

**2.9 n8n: muita peça para pouco valor, e relatório agendado sem destino**
- O `.docx` já é gerado pelo FastAPI (`python-docx`). O n8n só converte para `.xlsx`, o que o `openpyxl` faz em poucas linhas, e o fluxo fica circular: FastAPI → n8n → FastAPI → n8n → FastAPI.
- O relatório **agendado** (diário/semanal/…) **não tem destino** definido: não diz se vai por e-mail, pasta ou WhatsApp. Um cron que gera arquivo sem entregar a ninguém é uma feature morta.
- O n8n "consome diretamente a camada gold", então ele tem credenciais de banco, e a role dele (somente leitura na gold) não está especificada.
➜ Gere os relatórios no FastAPI. Se quiser mostrar n8n, deixe-o num **profile opcional** do Compose (`--profile automacao`), fora do caminho do CA13.

### 🟡 Médio

**2.10 Regra de cancelamento (RN10) ambígua com pagamentos parciais**
Os pagamentos abatem o **saldo total** do cliente, sem vínculo com uma venda específica. Então "bloquear se a dívida *desta venda* já foi paga" não tem definição. Exemplo: João tem vendas de R$ 300 e R$ 200 e pagou R$ 250. Qual delas está paga? ➜ Defina a regra. A opção mais simples e defensável: **permitir cancelar só se `saldo_devedor >= total_da_venda`**, abatendo o total. A alternativa é alocar pagamentos por FIFO, o que é mais complexo.

**2.11 Saldo devedor desnormalizado sem conciliação**
`clientes.saldo_devedor` é um acumulador. As fontes da verdade são as vendas a prazo, os pagamentos e os cancelamentos, e se um caminho de código esquecer de atualizar, o saldo diverge sem ninguém perceber. ➜ Mantenha o campo (é rápido), mas crie um **teste de invariante**: `saldo = Σ vendas a prazo concluídas − Σ pagamentos`. Bloqueie também a linha do cliente (`FOR UPDATE`) na venda a prazo, não só no pagamento.

**2.12 A dor nº 2 do dono não está atendida por completo**
A dor é *"perde o controle **dos materiais retirados** e do saldo"*. A proposta mostra o saldo, mas não um **extrato do cliente** (cada venda a prazo com seus itens, cada pagamento, saldo corrente). Para o dono, essa é a tela mais valiosa do sistema, mais do que relatórios trimestrais. Registre também **quem recebeu** cada pagamento (`usuario_id` em `pagamentos_fiado`).

**2.13 Arredondamento monetário não especificado**
Quantidade `NUMERIC(10,3)` × preço `NUMERIC(10,2)` dá até 5 casas (ex.: 7,333 m × R$ 1,99 = 14,59267). ➜ Defina o arredondamento do subtotal por item (`ROUND_HALF_UP` para 2 casas) e grave o subtotal no item. O total é a soma dos subtotais já arredondados.

**2.14 RN03 não pode ficar só no Pydantic**
O schema Pydantic não sabe a unidade do produto: ela vem do banco. A validação "inteiro para UN/SACO" precisa ficar no **service**, depois de carregar o produto, e também no front. Na UI, aceite **vírgula** como separador decimal: o CA04 e o CA05 usam "2,5" e "7,5".

**2.15 Item repetido no carrinho**
Se o mesmo produto entrar duas vezes (5 + 7 sacos com 10 em estoque), cada linha passa sozinha na checagem da RN01. ➜ Some as quantidades por `produto_id` antes de validar.

**2.16 `init.sql` só roda com volume vazio**
O Postgres executa o `docker-entrypoint-initdb.d` **apenas na primeira inicialização**. Qualquer mudança de schema depois disso não é aplicada se o volume `casaforte_pgdata` já existir. Além disso, o `init.sql` não lê variáveis de ambiente, então a senha da role `app_user` precisa de um `.sh` no initdb. ➜ Use Alembic ou documente `docker compose down -v`. Garanta também que o `seed.py` seja **idempotente** (ele roda a cada `up`).

**2.17 `python cli.py` na raiz exige Python no host**
Uma "máquina limpa" pode não ter Python. ➜ No README, use `docker compose exec backend python cli.py test`.

### 🔵 Baixo / polimento

- **Diagramas:** o texto está corrompido ("Hight-end Seguranity & Lógic", "Utualize", "cupyrador eligivels", "St. de filns", "doubleaction efeck"), e o título "Arquitetura de Software **Sênior**" é autoelogio. Num processo seletivo isso pesa contra. ➜ Troque por **Mermaid/C4** no próprio markdown: versionável, preciso, renderiza no GitHub.
- **SLAs muito precisos** (<50 ms, <150 ms, FCP <400 ms) sem plano de medição. O avaliador pode perguntar como foram medidos. ➜ Mantenha só os que um teste ou benchmark comprova, ou retire a tabela.
- **Pool `10 + 20`** para 4 usuários está superdimensionado. No Neon, use o endpoint *pooled*. Desative o *autosuspend*, senão a primeira venda da manhã espera o cold start.
- **JWT de 12 h sem revogação:** se um funcionário for demitido, o token continua válido até expirar. É aceitável no escopo, mas vale citar no "o que faria diferente".
- **`version: "3.9"`** no Compose está obsoleto no Compose v2 e gera warning.
- **Testes:** use **Postgres real** (não SQLite), porque `FOR UPDATE` e `NUMERIC` se comportam diferente. Inclua um **teste de concorrência** com 2 threads vendendo o último item: é a principal promessa da arquitetura e precisa estar provada.
- **Risco de produto:** um PDV 100% em nuvem numa loja de bairro em Manaus para quando a internet cai. Vale uma linha no README ("com mais tempo: modo local em mini-PC na LAN ou fila offline").

---

## 3. O que está bom (mantenha e destaque)

- `NUMERIC` + `decimal.Decimal` de ponta a ponta.
- `SELECT … FOR UPDATE` **ordenado por ID** (evita deadlock). Isso mostra maturidade.
- `CHECK (estoque_atual >= 0)`, `CHECK (saldo_devedor >= 0)` como defesa em profundidade.
- `movimentacoes_estoque` com saldo anterior/posterior e usuário: auditoria real e útil.
- Preço congelado em `itens_venda` (RN08) e produto inativo preservado no histórico (RN07).
- Backend como autoridade de permissão (403), com o front apenas refletindo.
- Busca parametrizada, escape de `%`/`_` e `max_length`.
- Role de banco com menor privilégio e auditoria `INSERT-only`.
- Estratégia *local-first → nuvem*.

---

## 4. ADR-001: Escopo e topologia da entrega

**Status:** Proposto
**Data:** 06/12/2026
**Decisores:** autor do desafio

### Contexto
O enunciado pede 4 módulos, 9 regras e 13 critérios de aceite, testados manualmente. Ele dispensa login e deploy e valoriza a capacidade de justificar escolhas. A proposta atual soma 4 serviços, autenticação, automação e 3 provedores de nuvem. O prazo e o tempo disponível não estão declarados. Este ADR assume que são limitados, como em qualquer desafio técnico.

### Decisão
Adotar a **Opção B, núcleo enxuto com extensões isoladas**: entregar Postgres + FastAPI + Next.js com todos os obrigatórios e os 6 diferenciais oficiais, blindados por testes. Login/RBAC, n8n e deploy ficam como **extensões opcionais**, que não podem quebrar o CA13.

### Opções consideradas

#### Opção A: stack completa como está no documento
| Dimensão | Avaliação |
|---|---|
| Complexidade | Alta: 4 containers, auth, automação, 3 nuvens |
| Custo (tempo) | Alto: grande risco de entregar o obrigatório com bugs |
| Escalabilidade | Muito acima da necessidade (4 usuários) |
| Familiaridade / defensabilidade | Baixa: muitas peças para justificar, algumas com rótulo incorreto |

**Prós:** impressiona à primeira vista e demonstra amplitude.
**Contras:** contradiz o enunciado ("não precisa"), põe o CA13 em risco (n8n), tem contradições internas e versões vulneráveis, e cada peça extra é uma pergunta a mais na entrevista.

#### Opção B: núcleo enxuto com extensões isoladas ✅
| Dimensão | Avaliação |
|---|---|
| Complexidade | Média: 3 containers |
| Custo (tempo) | Médio: o tempo vai para correção e testes |
| Escalabilidade | Suficiente e com caminho claro de evolução |
| Familiaridade / defensabilidade | Alta: cada peça tem um porquê ligado a uma dor do dono |

**Prós:** CA01–CA13 robustos, testes de RN01/RN02/RN06 + concorrência, README limpo, e espaço para extensões sem risco.
**Contras:** menos "vitrine" de ferramentas.

#### Opção C: mínimo absoluto (só os obrigatórios)
| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa |
| Custo (tempo) | Baixo |
| Escalabilidade | Suficiente |
| Familiaridade / defensabilidade | Alta, mas pouco diferencial |

**Prós:** risco mínimo.
**Contras:** deixa de lado os diferenciais que o próprio enunciado lista, e outros candidatos vão entregá-los.

### Análise de trade-offs
O avaliador mede **correção percebida** (CA01–CA13 manuais) e **clareza de raciocínio**. A Opção A troca as duas coisas por amplitude. A Opção B mantém o que já é forte na proposta (concorrência, decimal, auditoria) e corta o que não resolve uma dor do dono: relatório trimestral em `.docx` não resolve "vendi sem estoque" nem "perdi o controle do fiado". Já o **extrato do cliente**, que hoje falta, resolve.

### Consequências
- **Fica mais fácil:** passar no CA13, testar, explicar cada escolha e manter as versões atualizadas.
- **Fica mais difícil:** demonstrar n8n e deploy (passam a ser bônus documentados).
- **Revisitar:** auth/RBAC (ligar por flag `AUTH_ENABLED`), deploy (resolver cookie/origem antes, ver §2.2) e operação offline.

### Itens de ação
1. [ ] Atualizar as versões: Node 22/24 LTS, Next 15.x corrigida (≥15.2.6 ou a mais recente), React corrigido, n8n ≥1.120.4 (se mantido), Postgres 16.x mais recente.
2. [ ] Decidir sync vs. async no backend e alinhar driver e endpoints.
3. [ ] Adicionar `idempotency_key UNIQUE` em `vendas`.
4. [ ] Definir a regra exata da RN10 com pagamento parcial.
5. [ ] Criar a tela **Extrato do Cliente** (itens retirados + pagamentos + saldo corrente).
6. [ ] Validar a RN03 no service, aceitar vírgula na UI e somar itens repetidos no carrinho.
7. [ ] Definir o arredondamento por item (`ROUND_HALF_UP`, 2 casas).
8. [ ] Teste de concorrência (2 threads, último item) + teste de invariante do saldo devedor, com Postgres real.
9. [ ] Alembic (ou documentar `down -v`) + seed idempotente.
10. [ ] Mover o n8n para um profile opcional do Compose e gerar os relatórios no FastAPI.
11. [ ] Renomear ou justificar o "Medalhão" e corrigir as contradições (entrada ADMIN vs. OPERADOR, views materializadas, `quantidade_estoque`).
12. [ ] Refazer os diagramas em Mermaid/C4 e tirar o "Sênior" do título.
13. [ ] README: comandos via `docker compose exec`, seção "o que ficou de fora / faria diferente" (offline, revogação de JWT, deploy).

---

## Fontes (verificação de versões)
- [CVE-2025-55182 / React2Shell — react.dev](https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components)
- [CVE-2025-66478 — Next.js advisory](https://nextjs.org/blog/CVE-2025-66478)
- [CVE-2025-29927 — Snyk](https://snyk.io/blog/cve-2025-29927-authorization-bypass-in-next-js-middleware)
- [CVE-2025-68613 (n8n) — NVD](https://nvd.nist.gov/vuln/detail/CVE-2025-68613)
- [Node.js 20 EOL — HeroDevs](https://www.herodevs.com/blog-posts/node-js-v20-goes-eol-april-30----and-your-cloud-provider-is-pulling-the-plug-the-next-day)
