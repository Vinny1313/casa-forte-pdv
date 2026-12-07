// node --test (sem dependências). Cobre a leitura do número digitado no balcão.
import assert from "node:assert/strict";
import { test } from "node:test";
import { parseDecimal, qtd, reais } from "./formato.js";

test("vírgula é o separador decimal", () => {
  assert.equal(parseDecimal("7,5"), "7.5");
  assert.equal(parseDecimal("  30 "), "30");
  assert.equal(parseDecimal(",5"), "0.5");
  assert.equal(parseDecimal("0,001"), "0.001");
});

test("ponto no lugar do milhar é milhar, como se escreve no Brasil", () => {
  assert.equal(parseDecimal("1.250"), "1250");
  assert.equal(parseDecimal("1.250,50"), "1250.50");
  assert.equal(parseDecimal("12.345.678"), "12345678");
});

test("ponto fora do lugar do milhar é recusado, não adivinhado", () => {
  assert.equal(parseDecimal("12.5,5"), null);
  assert.equal(parseDecimal("1.25"), null);
  assert.equal(parseDecimal("1.2500"), null);
});

test("o que não é número positivo é recusado", () => {
  assert.equal(parseDecimal("-1"), null);
  assert.equal(parseDecimal("1e3"), null);
  assert.equal(parseDecimal(""), null);
  assert.equal(parseDecimal("abc"), null);
});

test("formatação de dinheiro e quantidade", () => {
  assert.equal(reais("1250.00"), "R$ 1.250,00");
  assert.equal(reais("-0.004"), "R$ 0,00");
  assert.equal(qtd("7.500", "M"), "7,5 m");
  assert.equal(qtd("1", "SACO"), "1 saco");
  assert.equal(qtd("0.150", "KG"), "0,15 kg");
});
