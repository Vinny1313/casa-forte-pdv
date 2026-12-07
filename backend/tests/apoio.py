"""Atalhos de teste para operações de balcão pela API."""

from decimal import Decimal
from uuid import uuid4


def vender(client, seed, itens, *, forma="A_VISTA", cliente=None, vendedor="Ana", chave=None):
    """itens: [(nome_do_produto, quantidade), ...]. Devolve a resposta HTTP."""
    corpo = {
        "vendedor_id": seed[vendedor].id,
        "cliente_id": seed[cliente].id if cliente else None,
        "forma_pagamento": forma,
        "itens": [{"produto_id": seed[nome].id, "quantidade": str(qtd)} for nome, qtd in itens],
    }
    return client.post("/vendas", json=corpo, headers={"Idempotency-Key": str(chave or uuid4())})


def entrada(client, seed, nome, quantidade, vendedor="Dono"):
    r = client.post(
        f"/produtos/{seed[nome].id}/entradas",
        json={"quantidade": str(quantidade), "vendedor_id": seed[vendedor].id},
    )
    assert r.status_code == 201, r.json()
    return r


def estoque(client, nome) -> Decimal:
    produto = next(p for p in client.get("/produtos").json() if p["nome"] == nome)
    return Decimal(produto["estoque_atual"])


def saldo(client, nome="João Pedreiro") -> Decimal:
    cliente = next(c for c in client.get("/clientes").json() if c["nome"] == nome)
    return Decimal(cliente["saldo_devedor"])


def pagar(client, seed, valor, *, cliente="João Pedreiro", vendedor="Ana"):
    return client.post(
        "/fiado/pagamentos",
        json={"cliente_id": seed[cliente].id, "valor": str(valor), "vendedor_id": seed[vendedor].id},
    )


def cancelar(client, seed, venda_id, *, motivo="cliente desistiu", vendedor="Dono"):
    return client.post(f"/vendas/{venda_id}/cancelar", json={"vendedor_id": seed[vendedor].id, "motivo": motivo})
