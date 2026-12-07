# Identidade visual — Casa Forte PDV

Prancha (brand board + wireframes): https://claude.ai/artifact/E47hDWnBYuyqi7kDgtowPb
Fonte da prancha: `brand-board/project/`. Wireframes do Stitch (projeto "Casa Forte PDV — Wireframes"): `wireframes/`.

## Logotipo

Telhado em chevron (Tijolo) sobre um bloco Grafite com a porta recortada, ao lado de "CASA FORTE" em Archivo 900 expandida. Versões: positiva, negativa (telhado em Laranja Obra), sobre Tijolo (tudo branco), símbolo isolado, favicon e monocromática.

## Paleta

| Nome | Hex | Uso |
|---|---|---|
| Grafite | `#1E2A32` | texto, barra superior |
| Cimento | `#EEEBE6` | fundo |
| Papel | `#FFFFFF` | cartões, tabelas |
| Tijolo | `#D9480F` | ação primária (texto branco) |
| Laranja Obra | `#F76707` | destaque sobre Grafite (texto grafite) |
| Alerta | `#FAB005` | estoque baixo (texto grafite) |
| Quitado | `#2B8A3E` | sucesso, fiado quitado (texto branco) |

## Temas claro e escuro

Os tokens viram variáveis CSS no `globals.css`; o tema escuro troca só os valores.

| Token | Claro | Escuro |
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

Na primeira visita vale o tema do sistema operacional (`prefers-color-scheme`). O botão do topo alterna, e a escolha fica em `localStorage["casaforte.tema"]`.

## Tipografia

- **Archivo** (largura 112, peso 800/900): títulos e logotipo.
- **Atkinson Hyperlegible** (400/700): interface, base de 18 px (§10 do documento mestre).
- **JetBrains Mono**: valores e comprovante (`R$ 1.250,00`, `7,5 m`).
