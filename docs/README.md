# Documentação — Casa Forte PDV

Aqui está tudo o que foi pensado, decidido e registrado para construir o Casa Forte PDV: o enunciado, a arquitetura, a identidade visual, o planejamento dia a dia e o diário de bordo. Cada seção abaixo resume um documento em poucas linhas. Para ler o documento completo, use o link da seção.

Para rodar o sistema e ver as telas, volte ao [README principal](../README.md). Para testar tudo com um comando ou apresentar o sistema com a simulação de um dia na loja, veja os scripts em [`scripts/`](../scripts/) (explicados em [Como testar](../README.md#como-testar)).

## Por onde começar

Com 10 minutos, leia nesta ordem:

1. **[O desafio](#o-desafio)**: o que foi pedido.
2. **[Resumo da arquitetura](#resumo-da-arquitetura)**: o que foi entregue e por quê, em uma página.
3. **[ADR-012](#adr-012-o-enxugamento)**: a decisão que definiu o tamanho do projeto.

Para os detalhes, o [documento mestre v3](#documento-mestre-v3). Para a história, o [diário de bordo](#diário-de-bordo).

---

## O desafio

> **[Ler o enunciado completo (PDF)](<desafio/Desafio Técnico — SyncForge.pdf>)**

A Casa Forte Materiais de Construção é uma loja de bairro em Manaus com 3 funcionários e o dono. Hoje o controle é feito em caderno e planilha. As três dores da loja:

- vender o que já acabou;
- perder o controle do fiado (quem levou o quê e quanto deve);
- errar a baixa de estoque com unidades diferentes (saco, metro, quilo, unidade).

O enunciado pede quatro módulos (produtos e estoque, clientes, vendas e fiado), nove regras de negócio (RN01–RN09) e treze critérios de aceite (CA01–CA13), além de seis diferenciais opcionais. Diz também o que **não** precisa: login, deploy, nota fiscal, multiempresa e layout elaborado.

## Arquitetura

### Resumo da arquitetura

> **[Ler o resumo completo](arquitetura/README.md)**

Uma página com o essencial. É um sistema simples de usar no balcão, com as regras de dinheiro e estoque garantidas no banco, que sobe com um comando e não depende de serviço externo. Traz a stack, o desenho dos três containers (PostgreSQL, FastAPI, Next.js) e as cinco decisões que mais importam:

- seletor de vendedor no lugar do login;
- dinheiro e metragem exatos;
- nada de vender o mesmo item duas vezes;
- o banco como última barreira;
- o saldo do fiado que sempre bate.

### Documento mestre v3

> **[Ler o documento mestre completo](arquitetura/documento-mestre-v3.md)**

A especificação do sistema, e a referência em caso de dúvida. O que tem em cada parte:

| Seção | Conteúdo |
|---|---|
| §1 Contexto | A loja, as dores e a filosofia da entrega: funcionar de primeira, provar a qualidade, entender o negócio |
| §2 Arquitetura e stack | Containers, versões fixadas e o porquê de cada escolha |
| §3 Modelo de dados | As 7 tabelas, os tipos (`NUMERIC` para dinheiro e metragem) e a regra de arredondamento |
| §4 Fluxos | Venda, entrada de mercadoria, pagamento de fiado e cancelamento, passo a passo |
| §5 Escopo | Os módulos, as regras RN01–RN10 (com onde cada uma é garantida) e os critérios CA01–CA13 |
| §6 Diferenciais e API | Os 6 diferenciais, os extras ligados às dores do dono e todas as rotas |
| §7 Integridade | Bloqueio de linhas em ordem fixa, idempotência da venda e a conta do saldo |
| §8–§10 | Segurança proporcional ao escopo, testes e CI, usabilidade no balcão |
| §11 Execução | Como subir tudo com um comando (CA13) |
| §12–§14 | Resumo das decisões, o que mudou da v2 e o que ficou de fora (com o plano para produção) |

### Decisões

> **[Ler as decisões completas](arquitetura/decisoes.md)**

Onze decisões curtas (D01–D11), cada uma com contexto, escolha e consequência. As principais:

- **D03:** `FOR UPDATE` com ordem fixa de bloqueio, para não vender o último saco duas vezes.
- **D04:** chave de idempotência na venda, para a queda de rede não duplicar a venda.
- **D05:** seletor de vendedor em vez de login.
- **D09:** a venda a prazo só é cancelada se o saldo do cliente ainda cobre o total.
- **D10:** o saldo do cliente é guardado, e um teste confere que ele bate com vendas menos pagamentos.

### ADR-012: o enxugamento

> **[Ler o ADR-012 completo](arquitetura/adr/ADR-012-enxugamento.md)**

A decisão que definiu o tamanho do projeto. A versão anterior (v2) tinha login com JWT, auditoria, relatórios, automação com n8n e deploy em três nuvens. Tudo isso estava correto, mas quase nada respondia a uma dor do dono ou a um critério de aceite.

O ADR compara três opções e escolhe **núcleo enxuto + profundidade**: cortar a infraestrutura que o enunciado dispensa e investir o tempo em testes, usabilidade no balcão e recursos pequenos ligados ao fiado. Os itens de ação estão todos marcados.

### Diagramas

> **[Ver os diagramas](arquitetura/diagramas/README.md)**

Três diagramas em Mermaid, que o GitHub mostra como imagem:

- a [visão geral](arquitetura/diagramas/01-visao-geral.md) dos containers;
- o [modelo de dados](arquitetura/diagramas/02-modelo-de-dados.md) com as 7 tabelas;
- o [fluxo da venda](arquitetura/diagramas/03-fluxo-venda.md), a transação passo a passo.

### Histórico: a arquitetura robusta

> **[Ler o histórico completo](arquitetura/historico/arquitetura-robusta/README.md)**

As versões v1 e v2 do documento mestre, guardadas como projeção para o futuro, e a avaliação da v1 que levou à v2. A página traz uma tabela de **gatilhos**: a situação real que justificaria trazer cada peça de volta, como o PIN do dono, o login com perfis e o deploy. A v3 foi desenhada para crescer até a v2 sem reescrita. A v1 nasceu de uma [conversa no Google Gemini](https://share.gemini.google/prp9oZByukf9), onde as primeiras ideias e opções de stack foram exploradas; as escolhas finais foram feitas depois e estão justificadas no diário de 06/12 e no ADR-012.

## Identidade visual

> **[Ler a identidade visual completa](identidade-visual/README.md)**

O logotipo (telhado sobre o bloco com a porta recortada) e a paleta tirada da obra: Grafite, Cimento, Tijolo e Laranja Obra, com amarelo para estoque baixo e verde para fiado quitado. Também os temas claro e escuro e a tipografia (Archivo nos títulos, Atkinson Hyperlegible na interface, com base de 18 px, e JetBrains Mono nos valores). Inclui os wireframes das telas principais, feitos antes do código.

## Planejamento

> **[Ler o cronograma completo](planejamento/2026-12-07-cronograma-implementacao.md)**

A implementação em 7 dias, de dentro para fora: primeiro a infraestrutura e o banco, depois as regras pela API, por último as telas. O cronograma traz as restrições que valem para todas as tarefas, como as versões fixadas, `Decimal` no lugar de `float`, a ordem de bloqueio e o formato único de erro.

Cada dia tem um plano próprio, com as tarefas em passos e o teste escrito antes do código:

| Dia | Objetivo |
|---|---|
| [1. Fundação](planejamento/dias/dia-1-fundacao.md) | Repositório, containers e esteira de testes funcionando antes de qualquer regra |
| [2. Banco](planejamento/dias/dia-2-banco.md) | As 7 tabelas com as constraints que seguram as regras mesmo com bug no código, e os dados de partida |
| [3. Funcionalidades I](planejamento/dias/dia-3-funcionalidades-1.md) | Cadastros, entrada de mercadoria e extrato do produto pela API |
| [4. Funcionalidades II](planejamento/dias/dia-4-funcionalidades-2.md) | A venda transacional, o cancelamento, o fiado com extrato e o resumo do dia |
| [5. Front-end](planejamento/dias/dia-5-front-end.md) | Layout, cliente da API, seletor de vendedor e telas de cadastro |
| [6. Integração](planejamento/dias/dia-6-integracao.md) | Balcão, histórico com cancelamento, comprovante, fiado, extrato e resumo do dia |
| [7. Entrega](planejamento/dias/dia-7-entrega.md) | Refatoração, auditoria de dependências, README e ensaio do CA13 numa pasta limpa |

**Fora do cronograma**, depois da entrega: uma revisão de qualidade independente (correções de robustez e desempenho), o teste da operação completa e a simulação de demonstração em script. Está no [diário de 07/12](arquitetura/diario-bordo/07-12-2026.md#manhã--revisão-de-qualidade-testes-da-operação-e-demonstração), itens 52–56.

## Diário de bordo

> **[Ler o diário de bordo completo](arquitetura/diario-bordo/README.md)**

O que foi feito, quando e por quê, com um arquivo por dia de trabalho. Cada dia tem as atividades numeradas, as decisões, os pontos de atenção e as pendências. O plano previa uma semana, e o trabalho andou mais rápido: os dias 3 a 7 foram antecipados e feitos em 07/12, seguidos de uma rodada de qualidade que não estava no plano.

- **[06/12/2026](arquitetura/diario-bordo/06-12-2026.md):** a avaliação da arquitetura e o enxugamento (v1 → v3), o cronograma, e os dias 1 e 2 (fundação e banco).
- **[07/12/2026](arquitetura/diario-bordo/07-12-2026.md):** os dias 3 a 7 (API completa, identidade visual, telas, integração e entrega), cada um com uma revisão independente. Também traz o README com as telas, a correção das fotos dos produtos, o índice da documentação, a identidade visual enriquecida e a revisão de qualidade (pagamento e entrada que não duplicam, limites nas listas, tempo máximo de espera no banco, teste da operação completa e simulação de demonstração).

---

## Estrutura da pasta

```
docs/
├── README.md                     # Esta página
├── desafio/                      # Enunciado original da SyncForge (PDF)
├── arquitetura/
│   ├── README.md                 # Resumo da arquitetura: comece por aqui
│   ├── documento-mestre-v3.md    # Especificação completa (versão atual)
│   ├── decisoes.md               # Decisões curtas (D01–D11)
│   ├── adr/                      # ADRs completos (ADR-012: enxugamento)
│   ├── diagramas/                # Mermaid: visão geral, modelo de dados, fluxo da venda
│   ├── diario-bordo/             # Diário de bordo: um arquivo por dia
│   └── historico/                # Arquitetura robusta descontinuada (v1, v2, avaliação)
├── identidade-visual/            # Logotipo, paleta, temas, tipografia e wireframes
├── planejamento/                 # Cronograma de implementação (1 semana)
│   └── dias/                     # Tarefas de cada dia (dia-1 a dia-7)
└── readme/                       # Capa e telas usadas no README principal
```
