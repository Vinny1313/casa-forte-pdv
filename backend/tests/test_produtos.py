from decimal import Decimal

from sqlalchemy import func, select

from app.models import MovimentacaoEstoque


def _produto(client, nome: str) -> dict:
    return next(p for p in client.get("/produtos").json() if p["nome"] == nome)


def _entrada(client, produto_id: int, quantidade, vendedor_id: int):
    return client.post(f"/produtos/{produto_id}/entradas", json={"quantidade": quantidade, "vendedor_id": vendedor_id})


# --- Entrada de mercadoria -------------------------------------------------------------------


def test_ca01_entrada_soma_estoque(client, seed) -> None:
    cimento, ana = seed["Cimento CP-II 50kg"], seed["Ana"]
    r = _entrada(client, cimento.id, 30, ana.id)
    assert r.status_code == 201
    assert Decimal(_produto(client, "Cimento CP-II 50kg")["estoque_atual"]) == Decimal("50")

    extrato = client.get(f"/produtos/{cimento.id}/movimentacoes").json()
    assert len(extrato) == 1
    mov = extrato[0]
    assert mov["tipo"] == "ENTRADA"
    assert (Decimal(mov["quantidade"]), Decimal(mov["saldo_anterior"]), Decimal(mov["saldo_posterior"])) == (
        Decimal("30"),
        Decimal("20"),
        Decimal("50"),
    )
    assert mov["vendedor"] == {"id": ana.id, "nome": "Ana", "ativo": True}
    assert mov["venda_id"] is None


def test_ca04_entrada_fracionada_em_saco_recusada(client, seed) -> None:
    r = _entrada(client, seed["Cimento CP-II 50kg"].id, "2.5", seed["Ana"].id)
    assert r.status_code == 422
    assert r.json() == {
        "erro": "QUANTIDADE_FRACIONADA",
        "mensagem": "Cimento CP-II 50kg é vendido em saco: informe uma quantidade inteira.",
    }
    assert Decimal(_produto(client, "Cimento CP-II 50kg")["estoque_atual"]) == Decimal("20")


def test_entrada_fracionada_em_metro_aceita(client, seed) -> None:
    r = _entrada(client, seed["Fio 2,5mm"].id, "7.5", seed["Ana"].id)
    assert r.status_code == 201
    assert Decimal(r.json()["saldo_posterior"]) == Decimal("107.5")


def test_entrada_sem_vendedor_ativo_recusada(client, seed) -> None:
    r = _entrada(client, seed["Cimento CP-II 50kg"].id, 5, 999)
    assert r.status_code == 422 and r.json()["erro"] == "VENDEDOR_INVALIDO"


def test_entrada_zero_ou_negativa_recusada(client, seed) -> None:
    for qtd in (0, -3):
        r = _entrada(client, seed["Cimento CP-II 50kg"].id, qtd, seed["Ana"].id)
        assert r.status_code == 422
        assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "quantidade: deve ser maior que 0."}


def test_quantidade_com_4_casas_recusada(client, seed) -> None:
    # Ponto de atenção 1: o Postgres arredondaria 7,3335 para 7,334 em silêncio.
    r = _entrada(client, seed["Fio 2,5mm"].id, "7.3335", seed["Ana"].id)
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "quantidade: deve ter no máximo 3 casas decimais."}


def test_entrada_em_produto_inexistente_da_404(client, seed) -> None:
    r = _entrada(client, 999, 1, seed["Ana"].id)
    assert r.status_code == 404
    assert r.json() == {"erro": "NAO_ENCONTRADO", "mensagem": "Produto não encontrado."}


def test_extrato_mais_recente_primeiro(client, seed) -> None:
    cimento, ana = seed["Cimento CP-II 50kg"], seed["Ana"]
    _entrada(client, cimento.id, 1, ana.id)
    _entrada(client, cimento.id, 2, ana.id)
    extrato = client.get(f"/produtos/{cimento.id}/movimentacoes").json()
    assert [Decimal(m["quantidade"]) for m in extrato] == [Decimal("2"), Decimal("1")]


def test_extrato_de_produto_inexistente_da_404(client) -> None:
    assert client.get("/produtos/999/movimentacoes").status_code == 404


# --- Listagem e busca ------------------------------------------------------------------------


def test_ca10_estoque_baixo_destacado(client, seed) -> None:
    produtos = {p["nome"]: p for p in client.get("/produtos").json()}
    assert produtos["Areia Média"]["estoque_baixo"] is True
    assert produtos["Cimento CP-II 50kg"]["estoque_baixo"] is False
    baixos = client.get("/produtos?estoque_baixo=true").json()
    assert [p["nome"] for p in baixos] == ["Areia Média"]


def test_estoque_igual_ao_minimo_conta_como_baixo(client, seed) -> None:
    # §4.2: estoque_atual <= estoque_minimo
    r = client.put(f"/produtos/{seed['Cimento CP-II 50kg'].id}", json={"estoque_minimo": 20})
    assert r.json()["estoque_baixo"] is True


def test_ca12_inativo_fora_da_busca_de_venda(client, seed) -> None:
    ativos = [p["nome"] for p in client.get("/produtos?ativo=true").json()]
    assert "Argamassa AC-I" not in ativos
    assert len(ativos) == 11  # 12 do seed menos a Argamassa
    assert "Argamassa AC-I" in [p["nome"] for p in client.get("/produtos").json()]


def test_listagem_ordenada_por_nome(client, seed) -> None:
    nomes = [p["nome"] for p in client.get("/produtos").json()]
    assert nomes == sorted(nomes)


def test_busca_por_parte_do_nome_sem_diferenciar_maiusculas(client, seed) -> None:
    assert [p["nome"] for p in client.get("/produtos?q=CIM").json()] == ["Cimento CP-II 50kg"]


def test_busca_com_porcento_nao_retorna_tudo(client, seed) -> None:
    assert client.get("/produtos?q=%").json() == []
    assert client.get("/produtos?q=_").json() == []


def test_busca_maior_que_100_caracteres_recusada(client) -> None:
    r = client.get("/produtos", params={"q": "x" * 101})
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "q: deve ter no máximo 100 caracteres."}


# --- Cadastro e edição -----------------------------------------------------------------------


def test_cadastra_produto_com_estoque_inicial_registra_entrada(client, seed) -> None:
    corpo = {
        "nome": "Brita 1",
        "unidade": "KG",
        "preco_venda": "0.25",
        "estoque_minimo": "50",
        "estoque_inicial": "300.5",
        "vendedor_id": seed["Dono"].id,
    }
    r = client.post("/produtos", json=corpo)
    assert r.status_code == 201
    brita = r.json()
    assert brita["nome"] == "Brita 1" and brita["ativo"] is True and brita["estoque_baixo"] is False
    assert Decimal(brita["estoque_atual"]) == Decimal("300.5")
    extrato = client.get(f"/produtos/{brita['id']}/movimentacoes").json()
    assert [(m["tipo"], Decimal(m["saldo_anterior"]), Decimal(m["saldo_posterior"])) for m in extrato] == [
        ("ENTRADA", Decimal("0"), Decimal("300.5"))
    ]


def test_cadastra_produto_sem_estoque_nao_exige_vendedor(client) -> None:
    r = client.post("/produtos", json={"nome": "Cal", "unidade": "SACO", "preco_venda": "12.00"})
    assert r.status_code == 201
    assert Decimal(r.json()["estoque_atual"]) == 0
    assert client.get(f"/produtos/{r.json()['id']}/movimentacoes").json() == []


def test_cadastra_com_estoque_inicial_sem_vendedor_recusado(client) -> None:
    r = client.post("/produtos", json={"nome": "Cal", "unidade": "SACO", "preco_venda": "12", "estoque_inicial": "5"})
    assert r.status_code == 422 and r.json()["erro"] == "VENDEDOR_INVALIDO"


def test_cadastra_saco_com_estoque_inicial_fracionado_recusado(client, seed) -> None:
    corpo = {"nome": "Cal", "unidade": "SACO", "preco_venda": "12", "estoque_inicial": "2.5", "vendedor_id": seed["Ana"].id}
    r = client.post("/produtos", json=corpo)
    assert r.status_code == 422 and r.json()["erro"] == "QUANTIDADE_FRACIONADA"


def test_cadastra_unidade_invalida_recusado(client) -> None:
    r = client.post("/produtos", json={"nome": "Cal", "unidade": "CX", "preco_venda": "12"})
    assert r.status_code == 422 and r.json()["erro"] == "ENTRADA_INVALIDA"


def test_cadastra_preco_com_3_casas_recusado(client) -> None:
    r = client.post("/produtos", json={"nome": "Cal", "unidade": "KG", "preco_venda": "1.999"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "preco_venda: deve ter no máximo 2 casas decimais."


def test_editar_preco_nome_e_inativar(client, seed) -> None:
    cimento = seed["Cimento CP-II 50kg"]
    r = client.put(f"/produtos/{cimento.id}", json={"preco_venda": "42.00", "nome": "Cimento CP-II 50kg Votoran", "ativo": False})
    assert r.status_code == 200
    p = r.json()
    assert (Decimal(p["preco_venda"]), p["nome"], p["ativo"]) == (Decimal("42.00"), "Cimento CP-II 50kg Votoran", False)


def test_put_nao_altera_estoque(client, seed) -> None:
    r = client.put(f"/produtos/{seed['Cimento CP-II 50kg'].id}", json={"estoque_atual": 999})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "estoque_atual: campo não permitido."


def test_mudar_unidade_com_estoque_fracionado_da_409(client, seed, db) -> None:
    # Ponto de atenção 5: o CHECK do banco recusa; a API responde 409, não 500.
    fio = seed["Fio 2,5mm"]
    _entrada(client, fio.id, "0.5", seed["Ana"].id)  # 100 → 100,5 m
    r = client.put(f"/produtos/{fio.id}", json={"unidade": "SACO"})
    assert r.status_code == 409
    assert r.json() == {
        "erro": "CONFLITO_DADOS",
        "mensagem": "Operação recusada: produtos em UN ou SACO precisam de estoque e estoque mínimo inteiros.",
    }
    assert _produto(client, "Fio 2,5mm")["unidade"] == "M"


def test_editar_produto_inexistente_da_404(client) -> None:
    assert client.put("/produtos/999", json={"nome": "X"}).status_code == 404


def test_entrada_falha_nao_deixa_movimentacao(client, seed, db) -> None:
    _entrada(client, seed["Cimento CP-II 50kg"].id, "2.5", seed["Ana"].id)
    assert db.scalar(select(func.count()).select_from(MovimentacaoEstoque)) == 0


# --- Foto e base de demonstração ------------------------------------------------------------


def test_seed_tem_ao_menos_dois_produtos_ativos_por_unidade(client, seed) -> None:
    ativos = client.get("/produtos?ativo=true").json()
    for unidade in ("UN", "KG", "M", "SACO"):
        assert len([p for p in ativos if p["unidade"] == unidade]) >= 2, unidade
    assert all(p["imagem"].startswith("/produtos/") for p in ativos)


def test_produto_aceita_foto_guardada_no_front(client, seed) -> None:
    corpo = {"nome": "Lixa 120", "unidade": "UN", "preco_venda": "1.50", "imagem": "/produtos/lixa-120.jpg"}
    r = client.post("/produtos", json=corpo)
    assert r.status_code == 201, r.text
    assert r.json()["imagem"] == "/produtos/lixa-120.jpg"
    assert client.post("/produtos", json={**corpo, "nome": "Lixa 80", "imagem": None}).json()["imagem"] is None


def test_produto_recusa_foto_de_endereco_externo(client, seed) -> None:
    for imagem in ("https://exemplo.com/a.jpg", "/produtos/../segredo.jpg", "javascript:alert(1)", "/produtos/a.svg"):
        r = client.put(f"/produtos/{seed['Cimento CP-II 50kg'].id}", json={"imagem": imagem})
        assert r.status_code == 422, imagem
