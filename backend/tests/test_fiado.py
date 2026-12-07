from decimal import Decimal

from tests.apoio import cancelar, pagar, saldo, vender

TIJOLO = "Tijolo 8 furos"


def _divida_de_300(client, seed) -> dict:
    return vender(client, seed, [(TIJOLO, 250)], forma="A_PRAZO", cliente="João Pedreiro").json()


def test_ca07_devedor_aparece_em_contas_a_receber(client, seed) -> None:
    venda = _divida_de_300(client, seed)
    devedores = client.get("/fiado").json()
    assert len(devedores) == 1
    d = devedores[0]
    assert (d["nome"], d["telefone"], Decimal(d["saldo_devedor"])) == ("João Pedreiro", "92999990000", Decimal("300.00"))
    assert d["cliente_id"] == seed["João Pedreiro"].id
    assert d["ultima_compra"] == venda["criado_em"] and d["ultimo_pagamento"] is None


def test_ca08_pagamento_parcial(client, seed) -> None:
    _divida_de_300(client, seed)
    r = pagar(client, seed, "100.00")
    assert r.status_code == 201
    p = r.json()
    assert Decimal(p["valor"]) == Decimal("100.00") and Decimal(p["saldo_devedor"]) == Decimal("200.00")
    assert p["vendedor"] == {"id": seed["Ana"].id, "nome": "Ana"}  # quem recebeu
    assert saldo(client) == Decimal("200.00")
    assert client.get("/fiado").json()[0]["ultimo_pagamento"] == p["criado_em"]


def test_ca09_pagamento_maior_que_saldo_recusado(client, seed) -> None:
    _divida_de_300(client, seed)
    pagar(client, seed, "100.00")
    r = pagar(client, seed, "250.00")
    assert r.status_code == 409
    assert r.json() == {
        "erro": "PAGAMENTO_MAIOR_QUE_SALDO",
        "mensagem": "Pagamento de R$ 250,00 maior que o saldo devedor de R$ 200,00",
    }
    assert saldo(client) == Decimal("200.00")


def test_pagamento_do_saldo_inteiro_quita_e_sai_da_lista(client, seed) -> None:
    _divida_de_300(client, seed)
    assert pagar(client, seed, "300").status_code == 201
    assert saldo(client) == 0
    assert client.get("/fiado").json() == []


def test_pagamento_zero_recusado(client, seed) -> None:
    _divida_de_300(client, seed)
    for valor in ("0", "-10", "10.001"):
        r = pagar(client, seed, valor)
        assert r.status_code == 422 and r.json()["erro"] == "ENTRADA_INVALIDA"
    assert saldo(client) == Decimal("300.00")


def test_pagamento_sem_vendedor_ativo_recusado(client, seed) -> None:
    _divida_de_300(client, seed)
    client.put(f"/vendedores/{seed['Ana'].id}", json={"ativo": False})
    r = pagar(client, seed, "10")
    assert r.status_code == 422 and r.json()["erro"] == "VENDEDOR_INVALIDO"


def test_pagamento_de_cliente_inexistente_da_404(client, seed) -> None:
    r = client.post("/fiado/pagamentos", json={"cliente_id": 999, "valor": "10", "vendedor_id": seed["Ana"].id})
    assert r.status_code == 404 and r.json()["mensagem"] == "Cliente não encontrado."


def test_devedores_ordenados_por_valor_ou_data(client, seed) -> None:
    maria = client.post("/clientes", json={"nome": "Maria", "telefone": "92988887777"}).json()
    seed_com_maria = {**seed, "Maria": type("C", (), {"id": maria["id"]})}
    vender(client, seed_com_maria, [(TIJOLO, 10)], forma="A_PRAZO", cliente="Maria")  # 12,00, compra mais antiga
    _divida_de_300(client, seed)  # João 300,00, compra mais recente
    assert [d["nome"] for d in client.get("/fiado").json()] == ["João Pedreiro", "Maria"]
    assert [d["nome"] for d in client.get("/fiado?ordem=valor").json()] == ["João Pedreiro", "Maria"]
    assert [d["nome"] for d in client.get("/fiado?ordem=data").json()] == ["Maria", "João Pedreiro"]
    assert client.get("/fiado?ordem=nome").status_code == 422


def test_extrato_mostra_materiais_e_saldo_apos(client, seed) -> None:
    v1 = vender(client, seed, [(TIJOLO, 100), ("Cimento CP-II 50kg", 2)], forma="A_PRAZO", cliente="João Pedreiro").json()
    pagar(client, seed, "50")
    v2 = vender(client, seed, [("Fio 2,5mm", 10)], forma="A_PRAZO", cliente="João Pedreiro").json()
    vender(client, seed, [(TIJOLO, 1)], cliente="João Pedreiro")  # à vista: não entra no fiado
    cancelar(client, seed, v2["id"], motivo="material errado")

    extrato = client.get(f"/clientes/{seed['João Pedreiro'].id}/extrato").json()
    assert [(l["tipo"], l["venda_id"], Decimal(l["valor"]), Decimal(l["saldo_apos"])) for l in extrato] == [
        ("VENDA", v1["id"], Decimal("196.00"), Decimal("196.00")),  # 100 × 1,20 + 2 × 38
        ("PAGAMENTO", None, Decimal("-50.00"), Decimal("146.00")),
        ("VENDA", v2["id"], Decimal("19.90"), Decimal("165.90")),
        ("CANCELAMENTO", v2["id"], Decimal("-19.90"), Decimal("146.00")),
    ]
    assert Decimal(extrato[-1]["saldo_apos"]) == saldo(client)

    materiais = [(i["produto_nome"], Decimal(i["quantidade"]), i["unidade"], Decimal(i["subtotal"])) for i in extrato[0]["itens"]]
    assert materiais == [(TIJOLO, Decimal("100"), "UN", Decimal("120.00")), ("Cimento CP-II 50kg", Decimal("2"), "SACO", Decimal("76.00"))]
    assert extrato[1]["itens"] == []
    assert extrato[1]["descricao"] == "Pagamento recebido por Ana"
    assert extrato[3]["descricao"] == f"Cancelamento da venda #{v2['id']} por Dono: material errado"
    assert extrato[0]["descricao"] == f"Venda #{v1['id']} a prazo, vendedor Ana"


def test_extrato_de_cliente_sem_lancamentos_e_vazio(client, seed) -> None:
    assert client.get(f"/clientes/{seed['João Pedreiro'].id}/extrato").json() == []


def test_extrato_de_cliente_inexistente_da_404(client) -> None:
    assert client.get("/clientes/999/extrato").status_code == 404
