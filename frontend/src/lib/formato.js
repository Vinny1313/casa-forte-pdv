// Formatação para a tela. A API manda números como texto ("38.00", "7.500"): nada de float na ida.

export const ROTULO_UNIDADE = { UN: "unidades", SACO: "sacos", M: "metros", KG: "kg" };

const SUFIXO = {
  UN: ["un", "un"],
  SACO: ["saco", "sacos"],
  M: ["m", "m"],
  KG: ["kg", "kg"],
};

// "7,5" -> "7.5"; "1.250,5" -> "1250.5". Devolve null quando não é um número positivo ou zero.
// Fica como texto para o valor chegar à API exatamente como foi digitado.
export function parseDecimal(texto) {
  if (texto === null || texto === undefined) return null;
  let valor = String(texto).trim().replace(/\s/g, "");
  if (valor === "") return null;
  if (valor.includes(",")) valor = valor.replace(/\./g, "").replace(",", ".");
  return /^\d+(\.\d+)?$/.test(valor) ? valor : null;
}

const numero = (casas) =>
  new Intl.NumberFormat("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas === 2 ? 2 : 3 });

// "1250.00" -> "R$ 1.250,00". Nunca "R$ -0,00".
export function reais(valor) {
  const n = Number(valor ?? 0);
  const texto = numero(2).format(Math.abs(n));
  return n < 0 && texto !== "0,00" ? `-R$ ${texto}` : `R$ ${texto}`;
}

// ("7.500", "M") -> "7,5 m"; ("1", "SACO") -> "1 saco".
export function qtd(valor, unidade) {
  const n = Number(valor ?? 0);
  const texto = numero(0).format(n);
  const [um, varios] = SUFIXO[unidade] ?? ["", ""];
  const sufixo = n === 1 ? um : varios;
  return sufixo ? `${texto} ${sufixo}` : texto;
}

// Horários chegam em UTC; a loja fica em Manaus.
const FUSO = "America/Manaus";

export function dataHora(iso) {
  if (!iso) return "";
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: FUSO }).format(new Date(iso));
}

export function data(iso) {
  if (!iso) return "";
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeZone: FUSO }).format(new Date(iso));
}

// "92999990000" -> "(92) 99999-0000"
export function telefone(digitos) {
  const d = String(digitos ?? "");
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return d;
}

export function cpfCnpj(digitos) {
  const d = String(digitos ?? "");
  if (d.length === 11) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`;
  if (d.length === 14) return `${d.slice(0, 2)}.${d.slice(2, 5)}.${d.slice(5, 8)}/${d.slice(8, 12)}-${d.slice(12)}`;
  return d;
}
