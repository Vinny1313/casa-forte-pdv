// Idempotency-Key da venda (§7.2). randomUUID só existe em HTTPS ou localhost;
// um terminal que abre o sistema pelo IP da rede local cai no getRandomValues, que existe sempre.
export function novaChave(cripto = globalThis.crypto) {
  if (typeof cripto.randomUUID === "function") return cripto.randomUUID();
  const b = cripto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 0x0f) | 0x40; // versão 4
  b[8] = (b[8] & 0x3f) | 0x80; // variante RFC 4122
  const h = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}
