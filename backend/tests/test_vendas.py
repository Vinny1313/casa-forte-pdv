from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.models import MovimentacaoEstoque
from tests.apoio import entrada, estoque, saldo, vender

CIMENTO = "Cimento CP-II 50kg"


def _deixar_cimento_com(client, seed, quantidade) -> None:
    atual = estoque(client, CIMENTO)
    if quantidade > atual:
        entrada(client, seed, CIMENTO, quantidade - atual)
    elif quantidade < atual:
        assert vender(client, seed, [(CIMENTO, atual - quantidade)]).status_code == 201


# --- Critérios de aceite ---------------------------------------------------------------------


def test_ca02_venda_acima_do_estoque_bloqueada(client, seed) -> None:
    _deixar_cimento_com(client, seed, 10)
    r = vender(client, seed, [(CIMENTO, 12)])
    assert r.status_code == 409
    assert r.json() == {
        "erro": "ESTOQUE_INSUFICIENTE",
        "mensagem": "Estoque insuficiente: Cimento CP-II 50kg — pedido 12, disponível 10.",
    }
    assert estoque(client, CIMENTO) == 10


def test_ca03_venda_baixa_estoque_e_aparece_na_listagem(client, seed) -> None:
    _deixar_cimento_com(client, seed, 50)
    r = vender(client, seed, [(CIMENTO, 5)])
    assert r.status_code == 201
    venda = r.json()
    assert Decimal(venda["total"]) == Decimal("190.00")
    assert estoque(client, CIMENTO) == 45

    listagem = client.get("/vendas").json()
    assert listagem[0]["id"] == venda["id"]
    assert (Decimal(listagem[0]["total"]), listagem[0]["forma_pagamento"], listagem[0]["status"]) == (
        Decimal("190.00"),
        "A_VISTA",
        "CONCLUIDA",
    )
    assert listagem[0]["vendedor_nome"] == "Ana" and listagem[0]["cliente_nome"] is None


def test_ca04_venda_fracionada_em_saco_recusada(client, seed) -> None:
    r = vender(client, seed, [(CIMENTO, "2.5")])
    assert r.status_code == 422
    assert r.json()["erro"] == "QUANTIDADE_FRACIONADA"
    assert estoque(client, CIMENTO) == 20


def test_ca05_venda_em_metros_aceita(client, seed) -> None:
    r = vender(client, seed, [("Fio 2,5mm", "7.5")])
    assert r.status_code == 201
    assert estoque(client, "Fio 2,5mm") == Decimal("92.5")
    assert Decimal(r.json()["total"]) == Decimal("14.93")  # 7,5 × 1,99 = 14,925 → 14,93


def test_ca06_a_prazo_sem_cliente_exige_cliente(client, seed) -> None:
    r = vender(client, seed, [(CIMENTO, 1)], forma="A_PRAZO")
    assert r.status_code == 422
    assert r.json() == {"erro": "CLIENTE_OBRIGATORIO", "mensagem": "Venda a prazo exige um cliente."}
    assert estoque(client, CIMENTO) == 20


def test_ca07_a_prazo_gera_debito(client, seed) -> None:
    # R$ 300,00 = 250 tijolos × R$ 1,20
    r = vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro")
    assert r.status_code == 201
    assert Decimal(r.json()["total"]) == Decimal("300.00")
    assert saldo(client) == Decimal("300.00")
    devedores = client.get("/fiado").json()
    assert [(d["nome"], Decimal(d["saldo_devedor"])) for d in devedores] == [("João Pedreiro", Decimal("300.00"))]


def test_ca11_preco_congelado(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 1)]).json()
    client.put(f"/produtos/{seed[CIMENTO].id}", json={"preco_venda": "42.00"})
    detalhe = client.get(f"/vendas/{venda['id']}").json()
    assert Decimal(detalhe["itens"][0]["preco_unitario"]) == Decimal("38.00")
    assert Decimal(detalhe["total"]) == Decimal("38.00")
    nova = vender(client, seed, [(CIMENTO, 1)]).json()
    assert Decimal(nova["itens"][0]["preco_unitario"]) == Decimal("42.00")


def test_ca12_produto_inativo_recusado_na_venda(client, seed) -> None:
    r = vender(client, seed, [("Argamassa AC-I", 1)])
    assert r.status_code == 409
    assert r.json() == {"erro": "PRODUTO_INATIVO", "mensagem": "Argamassa AC-I está inativo e não pode ser vendido."}


# --- Regras ----------------------------------------------------------------------------------


def test_rn02_registra_saida_venda(client, seed, db) -> None:
    venda = vender(client, seed, [(CIMENTO, 2), ("Fio 2,5mm", "3.5")]).json()
    movs = db.scalars(select(MovimentacaoEstoque).where(MovimentacaoEstoque.venda_id == venda["id"])).all()
    resumo = sorted((m.produto_id, m.tipo, m.quantidade, m.saldo_anterior, m.saldo_posterior) for m in movs)
    assert resumo == sorted(
        [
            (seed[CIMENTO].id, "SAIDA_VENDA", Decimal("2"), Decimal("20"), Decimal("18")),
            (seed["Fio 2,5mm"].id, "SAIDA_VENDA", Decimal("3.5"), Decimal("100"), Decimal("96.5")),
        ]
    )
    assert all(m.vendedor_id == seed["Ana"].id for m in movs)


def test_mesmo_produto_duas_vezes_soma_antes_de_validar(client, seed) -> None:
    _deixar_cimento_com(client, seed, 10)
    r = vender(client, seed, [(CIMENTO, 6), (CIMENTO, 6)])
    assert r.status_code == 409
    assert r.json()["mensagem"] == "Estoque insuficiente: Cimento CP-II 50kg — pedido 12, disponível 10."


def test_mesmo_produto_duas_vezes_vira_um_item(client, seed) -> None:
    r = vender(client, seed, [(CIMENTO, 2), ("Fio 2,5mm", 1), (CIMENTO, 3)])
    itens = r.json()["itens"]
    assert [(i["produto_nome"], Decimal(i["quantidade"])) for i in itens] == [(CIMENTO, 5), ("Fio 2,5mm", 1)]
    assert estoque(client, CIMENTO) == 15


def test_subtotal_e_total_arredondados(client, seed) -> None:
    r = vender(client, seed, [("Fio 2,5mm", "7.333"), (CIMENTO, 1)])
    venda = r.json()
    subtotais = [Decimal(i["subtotal"]) for i in venda["itens"]]
    assert subtotais == [Decimal("14.59"), Decimal("38.00")]  # 7,333 × 1,99 = 14,59267 → 14,59
    assert Decimal(venda["total"]) == sum(subtotais) == Decimal("52.59")


def test_item_que_daria_subtotal_zero_recusado(client, seed) -> None:
    # 0,01 kg × R$ 0,15 = R$ 0,0015 → R$ 0,00 no comprovante
    r = vender(client, seed, [("Areia Média", "0.01")])
    assert r.status_code == 422
    assert r.json() == {
        "erro": "ENTRADA_INVALIDA",
        "mensagem": "Areia Média: a quantidade dá menos de R$ 0,01. Aumente a quantidade.",
    }


def test_retorna_itens_abaixo_do_minimo(client, seed) -> None:
    r = vender(client, seed, [(CIMENTO, 16), ("Tijolo 8 furos", 10)])
    abaixo = r.json()["abaixo_do_minimo"]
    assert [(p["nome"], Decimal(p["estoque_atual"]), Decimal(p["estoque_minimo"])) for p in abaixo] == [
        (CIMENTO, Decimal("4"), Decimal("10"))
    ]


def test_venda_detalhe_tem_dados_do_comprovante(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 2)], forma="A_PRAZO", cliente="João Pedreiro").json()
    d = client.get(f"/vendas/{venda['id']}").json()
    assert d["vendedor"]["nome"] == "Ana"
    assert d["cliente"]["nome"] == "João Pedreiro" and d["cliente"]["telefone"] == "92999990000"
    assert d["itens"][0]["unidade"] == "SACO"
    assert d["criado_em"] and d["forma_pagamento"] == "A_PRAZO"


def test_venda_inexistente_da_404(client) -> None:
    r = client.get("/vendas/999")
    assert r.status_code == 404 and r.json()["mensagem"] == "Venda não encontrada."


# --- Idempotência e entrada inválida ---------------------------------------------------------


def test_idempotencia_mesma_chave_uma_venda(client, seed) -> None:
    chave = uuid4()
    r1 = vender(client, seed, [(CIMENTO, 1)], chave=chave)
    r2 = vender(client, seed, [(CIMENTO, 1)], chave=chave)
    assert (r1.status_code, r2.status_code) == (201, 200)
    assert r1.json()["id"] == r2.json()["id"]
    assert estoque(client, CIMENTO) == 19
    assert len(client.get("/vendas").json()) == 1


def test_sem_idempotency_key_recusado(client, seed) -> None:
    corpo = {"vendedor_id": seed["Ana"].id, "forma_pagamento": "A_VISTA", "itens": [{"produto_id": seed[CIMENTO].id, "quantidade": "1"}]}
    r = client.post("/vendas", json=corpo)
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "Idempotency-Key: campo obrigatório."}
    r = client.post("/vendas", json=corpo, headers={"Idempotency-Key": "abc"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "Idempotency-Key: deve ser um UUID válido."
    assert estoque(client, CIMENTO) == 20


def test_quantidade_com_4_casas_recusada_na_venda(client, seed) -> None:
    r = vender(client, seed, [("Fio 2,5mm", "7.3335")])
    assert r.status_code == 422
    assert r.json()["mensagem"] == "itens.0.quantidade: deve ter no máximo 3 casas decimais."


def test_venda_sem_vendedor_ativo_recusada(client, seed) -> None:
    client.put(f"/vendedores/{seed['Ana'].id}", json={"ativo": False})
    r = vender(client, seed, [(CIMENTO, 1)])
    assert r.status_code == 422 and r.json()["erro"] == "VENDEDOR_INVALIDO"


def test_venda_sem_itens_recusada(client, seed) -> None:
    r = vender(client, seed, [])
    assert r.status_code == 422
    assert r.json()["mensagem"] == "itens: deve ter pelo menos 1 item(ns)."


def test_venda_com_produto_inexistente_da_404(client, seed) -> None:
    corpo = {"vendedor_id": seed["Ana"].id, "forma_pagamento": "A_VISTA", "itens": [{"produto_id": 999, "quantidade": "1"}]}
    r = client.post("/vendas", json=corpo, headers={"Idempotency-Key": str(uuid4())})
    assert r.status_code == 404 and r.json()["mensagem"] == "Produto não encontrado."


def test_venda_a_prazo_com_cliente_inexistente_da_404(client, seed) -> None:
    corpo = {
        "vendedor_id": seed["Ana"].id,
        "cliente_id": 999,
        "forma_pagamento": "A_PRAZO",
        "itens": [{"produto_id": seed[CIMENTO].id, "quantidade": "1"}],
    }
    r = client.post("/vendas", json=corpo, headers={"Idempotency-Key": str(uuid4())})
    assert r.status_code == 404 and r.json()["mensagem"] == "Cliente não encontrado."
    assert estoque(client, CIMENTO) == 20


def test_a_vista_com_cliente_nao_gera_debito(client, seed) -> None:
    r = vender(client, seed, [(CIMENTO, 1)], cliente="João Pedreiro")
    assert r.status_code == 201 and r.json()["cliente"]["nome"] == "João Pedreiro"
    assert saldo(client) == 0


# --- Histórico -------------------------------------------------------------------------------


def test_listagem_filtra_por_forma_e_status(client, seed) -> None:
    vender(client, seed, [(CIMENTO, 1)])
    vender(client, seed, [(CIMENTO, 1)], forma="A_PRAZO", cliente="João Pedreiro")
    assert [v["forma_pagamento"] for v in client.get("/vendas?forma=A_PRAZO").json()] == ["A_PRAZO"]
    assert len(client.get("/vendas?status=CONCLUIDA").json()) == 2
    assert client.get("/vendas?status=CANCELADA").json() == []
    assert client.get("/vendas?forma=PIX").status_code == 422


def test_listagem_filtra_por_dia_local(client, seed) -> None:
    vender(client, seed, [(CIMENTO, 1)])
    venda = client.get("/vendas").json()[0]
    dia = venda["criado_em"][:10]  # o dia em Manaus vem do servidor; aqui só confere que de/ate aceitam a data
    assert len(client.get("/vendas", params={"de": "2000-01-01", "ate": "2999-12-31"}).json()) == 1
    assert client.get("/vendas", params={"de": "2999-01-01"}).json() == []
    assert dia
