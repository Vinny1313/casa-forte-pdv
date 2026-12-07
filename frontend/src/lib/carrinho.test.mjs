import { test } from "node:test";
import assert from "node:assert/strict";
import { adicionarItem, excedeEstoque, lerQuantidade, subtotal, totalCarrinho } from "./carrinho.js";

const cimento = { id: 1, nome: "Cimento CP-II 50kg", unidade: "SACO", preco_venda: "38.00", estoque_atual: "10.000" };
const fio = { id: 2, nome: "Fio 2,5mm", unidade: "M", preco_venda: "1.99", estoque_atual: "100.000" };

test("quantidade com vírgula vira texto com ponto", () => {
  assert.deepEqual(lerQuantidade("7,5", "M"), { valor: "7.5" });
});

test("UN e SACO recusam decimais antes de enviar (RN03)", () => {
  assert.equal(lerQuantidade("2,5", "SACO").erro, "Vendido em sacos: use um número inteiro.");
  assert.ok(lerQuantidade("2,5", "UN").erro);
  assert.deepEqual(lerQuantidade("2", "SACO"), { valor: "2" });
  assert.deepEqual(lerQuantidade("2,0", "SACO"), { valor: "2" });
});

test("quantidade zero, vazia, negativa ou com mais de 3 casas é recusada", () => {
  for (const texto of ["0", "", "-1", "abc", "1,2345"]) assert.ok(lerQuantidade(texto, "M").erro, texto);
});

test("mesmo produto duas vezes soma as quantidades", () => {
  let itens = adicionarItem([], cimento, "5");
  itens = adicionarItem(itens, fio, "7.5");
  itens = adicionarItem(itens, cimento, "7");
  assert.equal(itens.length, 2);
  assert.equal(itens[0].quantidade, "12");
  assert.equal(itens[1].quantidade, "7.5");
});

test("soma de decimais sem erro de ponto flutuante", () => {
  const itens = adicionarItem(adicionarItem([], fio, "0.1"), fio, "0.2");
  assert.equal(itens[0].quantidade, "0.3");
});

test("subtotal arredonda meio para cima em 2 casas (§3.3)", () => {
  assert.equal(subtotal("1.99", "7.333"), "14.59");
  assert.equal(subtotal("38.00", "12"), "456.00");
  assert.equal(subtotal("0.05", "0.1"), "0.01"); // 0,005 → 0,01
});

test("total é a soma dos subtotais já arredondados", () => {
  const itens = [
    { produto: fio, quantidade: "7.333" },
    { produto: cimento, quantidade: "2" },
  ];
  assert.equal(totalCarrinho(itens), "90.59");
});

test("avisa quando a quantidade passa do disponível", () => {
  assert.equal(excedeEstoque({ produto: cimento, quantidade: "12" }), true);
  assert.equal(excedeEstoque({ produto: cimento, quantidade: "10" }), false);
});

test("valor em reais: vírgula, milhar e no máximo 2 casas", async () => {
  const { lerDinheiro } = await import("./carrinho.js");
  assert.deepEqual(lerDinheiro("100"), { valor: "100.00" });
  assert.deepEqual(lerDinheiro("1.250,5"), { valor: "1250.50" });
  for (const texto of ["", "0", "0,00", "1,999", "abc", "-5"]) assert.ok(lerDinheiro(texto).erro, texto);
});
