# Identidade visual — Casa Forte PDV

Uma loja de materiais de construção pede uma marca que pareça firme e de confiança, como uma parede bem levantada, e uma interface que se leia de longe, com pressa, no balcão. Tudo aqui sai disso: as cores vêm da obra (grafite, cimento, tijolo), as formas são simples e as letras são grandes.

<p align="center"><img src="imagens/prancha.png" alt="Prancha de apresentação da marca Casa Forte: logotipo, paleta, tipografia e aplicações" width="100%"></p>

A prancha acima junta tudo numa página: o logotipo e suas versões, a paleta, a tipografia e as aplicações (fachada, interface, comprovante e crachá). A versão interativa fica no [artifact da prancha](https://claude.ai/artifact/E47hDWnBYuyqi7kDgtowPb). A fonte está em [`brand-board/project/`](brand-board/project/).

**Nesta página:** [Logotipo](#logotipo) · [Paleta](#paleta) · [Tipografia](#tipografia) · [Temas claro e escuro](#temas-claro-e-escuro) · [Tom de voz](#tom-de-voz) · [Wireframes](#do-wireframe-à-tela)

---

## Logotipo

Um telhado em chevron sobre um bloco com a porta recortada. O telhado laranja é o abrigo, e o bloco grafite é a parede firme da loja. Ao lado, "CASA FORTE" em Archivo 900 expandida e, no sistema, "PDV" em Laranja Obra.

São duas formas simples. Elas continuam legíveis em 16 px (favicon), no letreiro da fachada e no comprovante impresso em preto. A área de respiro mínima em volta do logotipo é a altura da porta.

| Versão | Onde usar |
|---|---|
| **Positiva:** telhado Tijolo, bloco Grafite | Fundo claro, comprovante |
| **Negativa:** telhado Laranja Obra, bloco claro | Barra superior do sistema, fachada |
| **Sobre Tijolo:** tudo branco | Peças de destaque, crachá |
| **Símbolo isolado** | Favicon, ícone, espaços pequenos |
| **Monocromática** | Impressão em preto, carimbo |

O desenho é um SVG de duas formas, no componente [`Logo.jsx`](../../frontend/src/components/Logo.jsx), e o próprio sistema o usa na barra e no comprovante.

## Paleta

<p align="center"><img src="imagens/paleta.png" alt="Paleta de cores: Grafite, Cimento, Papel, Tijolo, Laranja Obra, Alerta e Quitado" width="100%"></p>

| Cor | Hex | Uso | Texto em cima | Contraste |
|---|---|---|---|---|
| **Grafite** | `#1E2A32` | Texto, barra superior, bordas fortes | branco | 14,7:1 |
| **Cimento** | `#EEEBE6` | Fundo das telas | grafite | 12,3:1 |
| **Papel** | `#FFFFFF` | Cartões, tabelas, comprovante | grafite | 14,7:1 |
| **Tijolo** | `#D9480F` | Ação primária ("Finalizar Venda", "Dar entrada") | só branco | 4,3:1 |
| **Laranja Obra** | `#F76707` | Destaque sobre o Grafite e ação no tema escuro | só grafite | 4,8:1 |
| **Alerta** | `#FAB005` | Estoque baixo e avisos | grafite | 7,9:1 |
| **Quitado** | `#2B8A3E` | Sucesso, pagamento, fiado quitado | branco | 4,4:1 |

**Regras de uso:**

- O Tijolo só leva texto branco, e o Laranja Obra só leva texto grafite. Trocar isso derruba o contraste.
- Cor nunca é o único sinal. O estoque baixo é amarelo **e** tem a etiqueta "Estoque baixo", e o erro é vermelho **e** tem a mensagem escrita.
- Uma ação primária por tela, em Tijolo. O resto são botões de contorno.

> **Ponto de atenção:** Tijolo com texto branco (4,3:1) e Quitado com texto branco (4,4:1) passam no nível AA para **texto grande**, mas ficam um pouco abaixo dos 4,5:1 que o AA pede para texto comum. Nos botões o texto é negrito de 18 px, perto do limite de "texto grande" (18,7 px em negrito). Se quiser folga, escureça os dois um pouco (por exemplo, Tijolo `#C2410C` dá 5,2:1).

## Tipografia

| Fonte | Uso | Por quê |
|---|---|---|
| **Archivo** (largura 112, peso 800/900) | Títulos e logotipo | Expandida e pesada como letreiro de loja |
| **Atkinson Hyperlegible** (400/700) | Toda a interface, com base de 18 px | Criada para leitura difícil: 1, l e I não se confundem no balcão, mesmo de longe |
| **JetBrains Mono** (400/700) | Valores, quantidades e comprovante | Números com a mesma largura alinham na coluna: `R$ 1.250,00`, `7,5 m` |

As três fontes são baixadas no build e servidas pelo próprio sistema, então o balcão não depende de internet para mostrar as letras certas.

## Temas claro e escuro

<p align="center"><img src="imagens/temas.png" alt="A mesma tela no tema claro e no tema escuro" width="100%"></p>

Mesma marca, dois fundos. Na primeira visita vale o tema do sistema operacional (`prefers-color-scheme`). O botão no topo alterna, e a escolha fica salva no navegador do balcão (`localStorage["casaforte.tema"]`).

As cores viram variáveis CSS no [`globals.css`](../../frontend/src/app/globals.css), e o tema escuro troca só os valores:

| Variável | Claro | Escuro |
|---|---|---|
| `--fundo` | `#EEEBE6` | `#12191E` |
| `--superficie` | `#FFFFFF` | `#1E2A32` |
| `--texto` | `#1E2A32` | `#EEEBE6` |
| `--texto-secundario` | `#5A646B` | `#A7B0B6` |
| `--borda` | `#C9C4BC` | `#33434E` |
| `--barra` | `#1E2A32` | `#0B1013` |
| `--acao` / texto | `#D9480F` / branco | `#F76707` / `#12191E` |
| `--sucesso` / texto | `#2B8A3E` / branco | `#40C057` / `#12191E` |
| `--alerta` / texto | `#FAB005` / `#1E2A32` | igual |

No escuro, a ação vira Laranja Obra com texto grafite e o verde clareia, para manter o contraste. O amarelo de alerta e o logotipo não mudam. Na impressão o fundo fica sempre branco, mesmo no tema escuro.

## Tom de voz

Direto, de balcão. A mensagem diz o que aconteceu e o que fazer, com o nome do produto e o número:

| Em vez de | O sistema diz |
|---|---|
| "Operação concluída com sucesso" | "Venda #7 registrada" |
| "Erro de validação no campo quantidade" | "Estoque insuficiente: Cimento CP-II 50kg — pedido 60, disponível 50." |
| "Ação não permitida" | "Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00" |
| Botão desabilitado sem explicação | "Venda a prazo: escolha ou cadastre o cliente." |

## Do wireframe à tela

Os wireframes foram feitos no Stitch antes de qualquer código, para acertar o que cada tela mostra e em que ordem. A tela pronta manteve a estrutura e cortou o que não respondia a uma dor do dono nem a um critério de aceite, a mesma regra do [ADR-012](../arquitetura/adr/ADR-012-enxugamento.md).

| Wireframe | Tela pronta |
|---|---|
| <img src="wireframes/01-nova-venda.png" alt="Wireframe da nova venda" width="420"> | <img src="../readme/01-balcao-carrinho.png" alt="Tela de nova venda pronta" width="420"> |
| **Nova venda:** busca com fotos, carrinho embaixo, pagamento ao lado e um campo de desconto | Mesma divisão. Saiu o desconto (fora do escopo); a quantidade é editada na linha com a unidade ao lado, e o motivo aparece embaixo quando "Finalizar Venda" está desabilitado |
| <img src="wireframes/02-produtos.png" alt="Wireframe de produtos" width="420"> | <img src="../readme/09-produtos.png" alt="Tela de produtos pronta" width="420"> |
| **Produtos:** lista e o painel de entrada, com nota fiscal e observações | A entrada ficou só com a quantidade (quem deu entrada vem do seletor de vendedor). A lista ganhou fotos, o aviso de estoque baixo e o botão "Extrato" |
| <img src="wireframes/03-cliente-extrato.png" alt="Wireframe do extrato do cliente" width="420"> | <img src="../readme/07-extrato-cliente.png" alt="Tela de extrato do cliente pronta" width="420"> |
| **Extrato do cliente:** lançamentos com saldo depois de cada um, cobrança no WhatsApp, filtro e paginação | Ficou o essencial: cada venda a prazo com os materiais (quantidade, produto e valor) e cada pagamento com quem recebeu. WhatsApp e filtro ficaram de fora |
| <img src="wireframes/04-resumo-do-dia.png" alt="Wireframe do resumo do dia" width="420"> | <img src="../readme/08-resumo-do-dia.png" alt="Tela de resumo do dia pronta" width="420"> |
| **Resumo do dia:** quatro números (vendido, à vista, a prazo, recebido) e as listas | Os três números que o enunciado pede (vendido hoje, total a receber, estoque baixo), e "Dar entrada" direto da lista de estoque baixo |

---

## Arquivos desta pasta

| Arquivo | O que é |
|---|---|
| [`imagens/prancha.png`](imagens/prancha.png) | Prancha de apresentação da marca |
| [`imagens/paleta.png`](imagens/paleta.png) | Paleta com hex, uso e contraste. Fonte: [`imagens/paleta.html`](imagens/paleta.html) |
| [`imagens/temas.png`](imagens/temas.png) | A mesma tela nos temas claro e escuro |
| [`brand-board/project/`](brand-board/project/) | Fonte da prancha (as pranchas de marca, temas e wireframes em HTML) |
| [`wireframes/`](wireframes/) | Os 4 wireframes do Stitch (projeto "Casa Forte PDV — Wireframes") |

As imagens da prancha e dos temas foram geradas a partir de `brand-board/project/` com o Chrome sem janela, no tamanho de cada prancha (1600×1360 e 1600×820).
