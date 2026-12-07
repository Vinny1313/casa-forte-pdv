// Contas do carrinho do PDV. Tudo em inteiros (milésimos de quantidade, centavos de dinheiro):
// 0,1 + 0,2 precisa dar 0,3, e o subtotal precisa bater com o que a API grava (§3.3).
import { ROTULO_UNIDADE, parseDecimal } from "./formato.js";

const INTEIRAS = new Set(["UN", "SACO"]);

// "7.5" -> 7500n (milésimos). Aceita só texto já normalizado (ponto decimal).
function emMilesimos(texto) {
  const [inteiro, decimal = ""] = String(texto).split(".");
  return BigInt(inteiro) * 1000n + BigInt(decimal.padEnd(3, "0").slice(0, 3) || "0");
}

function deMilesimos(m) {
  const inteiro = m / 1000n;
  const resto = (m % 1000n).toString().padStart(3, "0").replace(/0+$/, "");
  return resto ? `${inteiro}.${resto}` : `${inteiro}`;
}

function emCentavos(texto) {
  const [inteiro, decimal = ""] = String(texto).split(".");
  return BigInt(inteiro) * 100n + BigInt(decimal.padEnd(2, "0").slice(0, 2) || "0");
}

function deCentavos(c) {
  return `${c / 100n}.${(c % 100n).toString().padStart(2, "0")}`;
}

// Lê o que o atendente digitou. Devolve { valor } (texto com ponto, pronto para a API) ou { erro }.
export function lerQuantidade(texto, unidade) {
  const lido = parseDecimal(texto);
  if (lido === null) return { erro: "Informe a quantidade, por exemplo 5 ou 7,5." };
  const [inteiro, decimal = ""] = lido.split(".");
  if (decimal.replace(/0+$/, "").length > 3) return { erro: "Use no máximo 3 casas decimais." };
  if (inteiro.replace(/^0+/, "").length > 7) return { erro: "Quantidade grande demais." };
  const m = emMilesimos(lido);
  if (m <= 0n) return { erro: "A quantidade precisa ser maior que zero." };
  if (INTEIRAS.has(unidade) && m % 1000n !== 0n) {
    return { erro: `Vendido em ${ROTULO_UNIDADE[unidade]}: use um número inteiro.` };
  }
  return { valor: deMilesimos(m) };
}

// Mesmo produto duas vezes: soma as quantidades numa linha só (§4.1).
export function adicionarItem(itens, produto, quantidade) {
  const existente = itens.find((item) => item.produto.id === produto.id);
  if (!existente) return [...itens, { produto, quantidade: deMilesimos(emMilesimos(quantidade)) }];
  const soma = deMilesimos(emMilesimos(existente.quantidade) + emMilesimos(quantidade));
  return itens.map((item) => (item === existente ? { ...item, quantidade: soma } : item));
}

// quantidade × preço, arredondado meio para cima em 2 casas.
export function subtotal(preco, quantidade) {
  const exato = emCentavos(preco) * emMilesimos(quantidade); // centavos × milésimos
  return deCentavos((exato + 500n) / 1000n);
}

export function totalCarrinho(itens) {
  const soma = itens.reduce((total, item) => total + emCentavos(subtotal(item.produto.preco_venda, item.quantidade)), 0n);
  return deCentavos(soma);
}

// Só aviso: quem decide é a API, dentro da transação (RN01).
export function excedeEstoque(item) {
  return emMilesimos(item.quantidade) > emMilesimos(item.produto.estoque_atual);
}

// Valor em reais digitado (pagamento de fiado). Devolve { valor: "1250.50" } ou { erro }.
export function lerDinheiro(texto) {
  const lido = parseDecimal(texto);
  if (lido === null) return { erro: "Informe o valor, por exemplo 100 ou 150,50." };
  const [inteiro, decimal = ""] = lido.split(".");
  if (decimal.replace(/0+$/, "").length > 2) return { erro: "Use no máximo 2 casas para os centavos." };
  if (inteiro.replace(/^0+/, "").length > 8) return { erro: "Valor grande demais." };
  const centavos = emCentavos(lido);
  if (centavos <= 0n) return { erro: "O valor precisa ser maior que zero." };
  return { valor: deCentavos(centavos) };
}
