import { test } from "node:test";
import assert from "node:assert/strict";
import { api } from "./api.js";

test("postComStatus devolve o status: 200 é venda repetida, 201 é nova", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ id: 7 }), { status: 200 });
  assert.deepEqual(await api.postComStatus("/vendas", {}, {}), { status: 200, dados: { id: 7 } });
});
