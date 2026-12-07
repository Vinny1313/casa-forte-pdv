import { test } from "node:test";
import assert from "node:assert/strict";
import { apagarRascunho, escolherNoEnter, lerRascunho, salvarRascunho, tentativaIncerta } from "./pdv.js";

const cimento = { id: 1, nome: "Cimento" };
const areia = { id: 2, nome: "Areia" };

test("Enter na busca vazia não adiciona nada", () => {
  assert.deepEqual(escolherNoEnter({ digitado: "", termoCarregado: "", produtos: [cimento] }), { acao: "ignorar" });
});

test("Enter só usa a lista se ela for do termo digitado", () => {
  assert.deepEqual(escolherNoEnter({ digitado: "cim", termoCarregado: "cim", produtos: [cimento] }), { acao: "adicionar", produto: cimento });
  // lista ainda é da busca anterior (resposta em voo): busca de novo em vez de adicionar a areia
  assert.deepEqual(escolherNoEnter({ digitado: "cim", termoCarregado: "are", produtos: [areia] }), { acao: "buscar" });
});

test("Enter sem resultado avisa", () => {
  assert.deepEqual(escolherNoEnter({ digitado: "xyz", termoCarregado: "xyz", produtos: [] }), { acao: "nada" });
});

test("falha sem resposta ou erro 5xx deixa a venda incerta; 4xx não", () => {
  assert.equal(tentativaIncerta({ status: 0 }), true);
  assert.equal(tentativaIncerta({ status: 502 }), true);
  assert.equal(tentativaIncerta({ status: 409 }), false);
  assert.equal(tentativaIncerta({ status: 422 }), false);
  assert.equal(tentativaIncerta(new Error("x")), false);
});

function armazenamento() {
  const dados = new Map();
  return { getItem: (k) => dados.get(k) ?? null, setItem: (k, v) => dados.set(k, String(v)), removeItem: (k) => dados.delete(k) };
}

test("rascunho da venda sobrevive a recarregar a página (§7.2)", () => {
  const s = armazenamento();
  const estado = { chave: "abc", itens: [{ produto: cimento, quantidade: "5", texto: "5", erro: null }], forma: "A_PRAZO", cliente: { id: 9 }, incerta: true };
  salvarRascunho(s, estado);
  assert.deepEqual(lerRascunho(s), estado);
  apagarRascunho(s);
  assert.equal(lerRascunho(s), null);
});

test("rascunho corrompido ou sem armazenamento não quebra a tela", () => {
  const s = armazenamento();
  s.setItem("casaforte.venda", "{quebrado");
  assert.equal(lerRascunho(s), null);
  assert.equal(lerRascunho(null), null);
  assert.doesNotThrow(() => salvarRascunho({ setItem() { throw new Error("cheio"); } }, { chave: "a" }));
});
