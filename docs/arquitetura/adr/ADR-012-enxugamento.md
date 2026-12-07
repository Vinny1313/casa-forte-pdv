# ADR-012: Enxugar a arquitetura e ganhar em profundidade, não em amplitude

**Status:** Aceito (06/12/2026), aplicado no documento mestre v3. **Revisão (06/12/2026):** a cobrança pelo WhatsApp foi retirada na revisão do autor; os extras ficam extrato e comprovante.
**Data:** 06/12/2026
**Decisores:** autor do desafio
**Substitui:** ADR-006 (autenticação), ADR-008 (relatórios/n8n) e partes do ADR-005 (schemas) do documento mestre v2

---

## Contexto

O enunciado pede um sistema **simples** para uma loja com 4 pessoas e diz explicitamente que **não precisa** de login, deploy, nota fiscal, multiempresa nem layout elaborado. O avaliador vai:

1. clonar o repositório e seguir o README (CA13);
2. testar à mão os critérios CA01–CA12;
3. ler o README para entender **por que** cada coisa foi escolhida.

A versão 2 do documento mestre ainda tem: login com JWT e RBAC, rewrite de `/api` montado para resolver cookies, rate limit, revogação de token, 3 schemas, roles de banco, log de auditoria em JSONB, relatórios `.docx`/`.xlsx`, n8n e deploy em 3 provedores de nuvem. Tudo isso está correto, mas a maior parte **não responde a nenhuma dor do dono nem a nenhum critério de aceite**. Cada peça a mais é código para escrever, testar e defender.

**O que significa "entregar melhor do que foi pedido":** um avaliador sênior não se impressiona com o número de ferramentas. Ele se impressiona com três coisas:

1. **Funcionar de primeira:** `docker compose up` e todos os CAs passando.
2. **Prova de qualidade:** testes que mostram as regras e a concorrência funcionando, com CI verde.
3. **Entender o negócio:** pequenos recursos que resolvem as dores reais do dono melhor do que o enunciado pediu.

---

## Decisão

Adotar a **Opção B: núcleo enxuto + profundidade**. Cortar toda a infraestrutura que o enunciado dispensa e reinvestir esse tempo em **testes, UX do balcão e 3 recursos pequenos ligados às dores do dono**.

### O que sai, o que fica, o que entra

| | Item | Motivo |
|---|---|---|
| ❌ **Sai** | Login, JWT, cookies, RBAC, bcrypt, rate limit, `proxy.js`, `token_version` | O enunciado dispensa login. O balcão tem **um computador compartilhado**, e pedir login a cada atendente seria atrito, não segurança. |
| ❌ **Sai** | n8n e relatórios `.docx`/`.xlsx` | Não estão no enunciado nem resolvem uma dor. O resumo do dia já mostra o que importa. |
| ❌ **Sai** | Deploy em nuvem (Neon, Railway, Vercel) | O enunciado dispensa deploy. Vira um parágrafo "como eu levaria para produção" no README. |
| ❌ **Sai** | Schemas `app`/`audit`/`reports`, roles `app_migrator`/`app_user`, `audit.eventos` | Um schema só (`public`). `vendas`, `itens_venda`, `pagamentos_fiado` e `movimentacoes_estoque` **já são** a trilha de auditoria. |
| ❌ **Sai** | Views de relatório, índice `pg_trgm` | Consultas diretas no service. Com centenas de produtos, `ILIKE` simples responde em milissegundos. |
| 🔄 **Simplifica** | "Quem vendeu" | Um **seletor de vendedor** na tela (Dono, Ana, Bruno, Carlos), lembrado por terminal. Registra o responsável na venda, na entrada e no pagamento, sem login. |
| 🔄 **Simplifica** | Cancelamento (RN10) | Confirmação com **motivo obrigatório** e o vendedor responsável registrado. A regra do saldo (`saldo >= total`) continua. |
| 🔄 **Simplifica** | Documentação | `README.md` na raiz (como rodar) e `docs/` com o enunciado, resumo, documento mestre, diário de bordo, decisões curtas, diagramas Mermaid e histórico. Em vez de 5 documentos soltos. |
| ✅ **Fica** | `NUMERIC` + `Decimal` + `ROUND_HALF_UP` no subtotal | É o centro da dor das unidades. Custa quase nada. |
| ✅ **Fica** | `SELECT … FOR UPDATE` em ordem fixa + constraints `CHECK` | Uma linha de código cada. É o melhor argumento técnico na entrevista. |
| ✅ **Fica** | `Idempotency-Key` na venda | Uma coluna `UNIQUE` e um UUID no front. Impede venda duplicada. |
| ✅ **Fica** | Alembic (uma migração inicial) | Barato e mostra prática profissional. |
| ✅ **Fica** | Os 6 diferenciais oficiais | O enunciado pede, e todos são baratos com a base certa. |
| ✅ **Fica** | UX do balcão: vírgula decimal, unidade ao lado do campo, erros claros, teclado, cadastro rápido de cliente, alerta de estoque baixo após a venda | É o "sem treinamento" do dono. |
| ➕ **Entra** | **Extrato do cliente** (materiais retirados + pagamentos + saldo corrente) | Resolve diretamente a dor nº 2 ("perde o controle dos materiais retirados"). |
| ➕ **Entra** | **Comprovante de retirada imprimível** (fiado), com linha de assinatura | Acaba com o "eu não levei isso". Só CSS de impressão (`window.print()`). |
| ➕ **Entra** | **Cobrança pelo WhatsApp**: botão que abre `wa.me` com o saldo e o resumo já escritos | Pedreiro em Manaus vive no WhatsApp. É só um link, sem integração. |
| ➕ **Entra** | **CI no GitHub Actions** (Postgres + pytest a cada push) com badge no README | O avaliador vê os testes passando antes mesmo de clonar. |
| ➕ **Entra** | **Teste de concorrência** (2 threads, último item) | Prova a principal promessa técnica em vez de só afirmá-la. |

### Arquitetura resultante

```mermaid
flowchart LR
  U[Navegador no balcão] -->|HTTP| F[Next.js<br/>telas + rewrite /api]
  F -->|/api/*| B[FastAPI<br/>routers → services]
  B -->|SQLAlchemy + psycopg 3| D[(PostgreSQL<br/>schema public)]
```

**3 containers** (`db`, `backend`, `frontend`), **0 serviços externos** e **1 comando** para subir.

```
casa-forte-pdv/
├── .github/workflows/ci.yml     # Postgres + pytest a cada push
├── docker-compose.yml           # db, backend, frontend
├── .env.example
├── README.md                    # Como rodar, stack e porquê, diagramas, o que ficou de fora
├── docs/arquitetura/            # Resumo, DIARIO_DE_BORDO.md, decisoes.md, adr/, diagramas/, historico/
├── backend/
│   ├── Dockerfile, entrypoint.sh (alembic upgrade → seed → uvicorn)
│   ├── alembic/                 # 1 migração inicial
│   ├── app/{main, database, seed, models/, schemas/, services/, routers/}
│   └── tests/                   # RN01–RN10, CA01–CA12, concorrência, idempotência, invariante do saldo
└── frontend/
    ├── Dockerfile, next.config.mjs (rewrite /api)
    └── src/app/{page, vendas/nova, vendas, produtos, clientes, clientes/[id], fiado}
```

### Comparação de tamanho

| Medida | v2 (robusta) | v3 (enxuta) |
|---|---|---|
| Containers | 4 (com n8n) | 3 |
| Provedores de nuvem | 3 | 0 |
| Schemas / roles de banco | 3 / 2 | 1 / 1 |
| Dependências Python | ~14 | ~8 (fastapi, uvicorn, sqlalchemy, psycopg, alembic, pydantic, pytest, httpx) |
| Mecanismos de segurança a explicar | JWT, cookie, CSRF, RBAC, rate limit, revogação, API key, roles | Validação de entrada + constraints + queries parametrizadas |
| Recursos que respondem a uma dor do dono | 6 diferenciais | 6 diferenciais + extrato + comprovante + WhatsApp |

---

## Opções consideradas

### Opção A: manter a v2 (robusta)

| Dimensão | Avaliação |
|---|---|
| Complexidade | Alta |
| Custo (tempo) | Alto: o tempo vai para infraestrutura, não para o produto |
| Escalabilidade | Muito acima da necessidade |
| Familiaridade / defensabilidade | Média: tudo tem justificativa, mas muitas justificativas são "para o futuro" |

**Prós:** mostra amplitude e já está documentada.
**Contras:** contraria o "não precisa" do enunciado, aumenta a chance de bug no obrigatório e leva a entrevista para infraestrutura em vez do negócio.

### Opção B: núcleo enxuto + profundidade ✅

| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa a média |
| Custo (tempo) | Médio: o tempo vai para testes, UX e recursos de negócio |
| Escalabilidade | Suficiente, com caminho claro de evolução descrito no README |
| Familiaridade / defensabilidade | Alta: cada peça responde a uma dor ou a um CA |

**Prós:** alinhada ao enunciado, fácil de rodar e avaliar, com qualidade comprovada por testes e CI e diferencial de produto visível.
**Contras:** menos "vitrine" técnica, e o candidato precisa saber explicar o que deixou de fora (o README cobre isso).

### Opção C: monólito FastAPI + templates (Jinja + HTMX), 1 linguagem

| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa: 2 containers, sem Node |
| Custo (tempo) | Baixo |
| Escalabilidade | Suficiente |
| Familiaridade / defensabilidade | Depende: menor se você domina Next.js e não HTMX |

**Prós:** o mais simples possível, com uma linguagem só e sem rewrite.
**Contras:** a tela do PDV (carrinho dinâmico, validação ao digitar) fica mais trabalhosa sem um framework de front, e você abre mão da stack que já domina.

---

## Análise de trade-offs

* **Login vs. seletor de vendedor:** o login protege contra quem não deveria usar o sistema. Mas no balcão o computador é compartilhado, então todos que usam são funcionários. O risco real é **registrar a venda no nome errado**, e o seletor resolve isso com zero atrito. A restrição do cancelamento vira uma confirmação com motivo. Em produção, o README propõe um PIN do dono só para ações sensíveis.
* **Auditoria em JSONB vs. tabelas de histórico:** `movimentacoes_estoque` e as tabelas de venda e pagamento já contam a história completa, em formato consultável. O log JSONB duplicava isso.
* **Relatórios vs. extrato do cliente:** o dono não pediu relatório trimestral em Word. Ele reclamou de **perder o controle do fiado**. O extrato, o comprovante e o botão de WhatsApp resolvem essa dor, e são mais baratos que a pipeline de relatórios.
* **Next.js vs. HTMX (B vs. C):** a Opção C é mais simples, mas a B mantém a stack que você conhece, e a tela de PDV se beneficia de um front reativo. A diferença de complexidade entre as duas é pequena depois que a autenticação sai.

---

## Consequências

* **Fica mais fácil:** passar no CA13, testar CA01–CA12 sem tela de login, escrever testes, explicar cada escolha em 1 minuto e terminar com folga.
* **Fica mais difícil:** mostrar conhecimento de segurança e nuvem. Isso passa a ser **texto** no README ("o que eu faria em produção: PIN do dono para cancelar, HTTPS, backup diário, deploy em X"), não código.
* **Revisitar:** autenticação (PIN ou login) se a loja tiver mais de um computador ou acesso remoto, funcionamento offline e relatórios, se o dono pedir.

---

## Itens de ação

1. [x] Aceitar ou ajustar este ADR (principalmente a troca do login pelo seletor de vendedor).
2. [x] Gerar a v3 do documento mestre a partir desta decisão.
3. [ ] Criar a tabela `vendedores` (nome, ativo) e registrar `vendedor_id` em vendas, entradas, pagamentos e cancelamentos.
4. [ ] Implementar o núcleo (4 módulos + RN01–RN10) com testes a cada regra.
5. [ ] Implementar os 6 diferenciais.
6. [ ] Implementar o extrato do cliente e o comprovante imprimível.
7. [ ] Configurar o CI e colocar o badge no README.
8. [ ] Escrever o README: rodar em 3 comandos, stack e porquê, decisões, o que ficou de fora e como iria para produção.
9. [ ] Ensaio do CA13: clonar numa pasta limpa, seguir só o README e passar por CA01–CA12 à mão.
