// Decisões do PDV que não dependem da tela (testadas em pdv.test.mjs).

// Enter na busca: só adiciona da lista se ela for a resposta do que está digitado.
// Com a resposta ainda em voo, a lista é da busca anterior e adicionaria o produto errado.
export function escolherNoEnter({ digitado, termoCarregado, produtos }) {
  if (!digitado) return { acao: "ignorar" }; // Enter de novo na busca vazia não põe o 1º do catálogo
  if (termoCarregado !== digitado) return { acao: "buscar" };
  return produtos.length > 0 ? { acao: "adicionar", produto: produtos[0] } : { acao: "nada" };
}

// Sem resposta ou com erro do servidor, não dá para saber se a venda foi gravada.
// Com 4xx a API recusou e nada foi gravado: o carrinho pode mudar à vontade.
export function tentativaIncerta(erro) {
  const status = erro?.status;
  return status === 0 || (typeof status === "number" && status >= 500);
}

// Rascunho da venda aberta (chave, carrinho, forma, cliente) na aba do navegador:
// se a rede travar e o atendente recarregar a página, a mesma chave é reenviada (§7.2).
const CHAVE_RASCUNHO = "casaforte.venda";

export function lerRascunho(armazenamento) {
  try {
    const texto = armazenamento?.getItem(CHAVE_RASCUNHO);
    return texto ? JSON.parse(texto) : null;
  } catch {
    return null;
  }
}

export function salvarRascunho(armazenamento, estado) {
  try {
    armazenamento?.setItem(CHAVE_RASCUNHO, JSON.stringify(estado));
  } catch {
    // sem armazenamento: a venda vale só até recarregar
  }
}

export function apagarRascunho(armazenamento) {
  try {
    armazenamento?.removeItem(CHAVE_RASCUNHO);
  } catch {
    // idem
  }
}
