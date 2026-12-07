import { test } from "node:test";
import assert from "node:assert/strict";
import { novaChave } from "./chave.js";

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

test("gera UUID v4 com randomUUID", () => {
  assert.match(novaChave(), UUID_V4);
});

test("gera UUID v4 sem randomUUID (página aberta por IP, sem HTTPS)", () => {
  const cripto = { getRandomValues: (b) => globalThis.crypto.getRandomValues(b) };
  const a = novaChave(cripto);
  assert.match(a, UUID_V4);
  assert.notEqual(a, novaChave(cripto));
});
