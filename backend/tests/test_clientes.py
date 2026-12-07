from decimal import Decimal

from sqlalchemy.orm import Session


def _criar(client, **campos):
    corpo = {"nome": "Maria Silva", "telefone": "(92) 98888-7777"}
    corpo.update(campos)
    return client.post("/clientes", json=corpo)


def test_cadastra_e_normaliza_telefone(client) -> None:
    r = _criar(client, telefone="(92) 99999-0000")
    assert r.status_code == 201
    c = r.json()
    assert c["telefone"] == "92999990000"
    assert c["cpf_cnpj"] is None
    assert Decimal(c["saldo_devedor"]) == 0


def test_telefone_fixo_com_10_digitos_aceito(client) -> None:
    assert _criar(client, telefone="92 3232-1010").json()["telefone"] == "9232321010"


def test_telefone_com_quantidade_errada_de_digitos_recusado(client) -> None:
    for telefone in ("9999-0000", "(92) 99999-00001", "abc"):
        r = _criar(client, telefone=telefone)
        assert r.status_code == 422
        assert r.json() == {
            "erro": "ENTRADA_INVALIDA",
            "mensagem": "telefone: informe DDD e número (10 ou 11 dígitos).",
        }


def test_cpf_cnpj_normalizado(client) -> None:
    assert _criar(client, cpf_cnpj="123.456.789-00").json()["cpf_cnpj"] == "12345678900"
    assert _criar(client, cpf_cnpj="12.345.678/0001-90").json()["cpf_cnpj"] == "12345678000190"


def test_cpf_cnpj_vazio_vira_nulo(client) -> None:
    assert _criar(client, cpf_cnpj="").json()["cpf_cnpj"] is None
    assert _criar(client, cpf_cnpj="  ").status_code == 201  # segundo cliente sem documento convive


def test_cpf_cnpj_com_digitos_errados_recusado(client) -> None:
    r = _criar(client, cpf_cnpj="123")
    assert r.status_code == 422
    assert r.json()["mensagem"] == "cpf_cnpj: o CPF deve ter 11 números e o CNPJ, 14."


def test_cpf_cnpj_duplicado_da_409(client) -> None:
    _criar(client, cpf_cnpj="123.456.789-00")
    r = _criar(client, nome="Outra", cpf_cnpj="12345678900")
    assert r.status_code == 409
    assert r.json() == {
        "erro": "CONFLITO_DADOS",
        "mensagem": "Operação recusada: já existe um cliente com este CPF/CNPJ.",
    }


def test_filtro_com_debito(client, seed, db: Session) -> None:
    joao = seed["João Pedreiro"]
    _criar(client)
    joao.saldo_devedor = Decimal("300.00")  # a venda a prazo chega no Dia 4
    db.commit()
    com_debito = client.get("/clientes?com_debito=true").json()
    assert [c["nome"] for c in com_debito] == ["João Pedreiro"]
    sem_debito = client.get("/clientes?com_debito=false").json()
    assert [c["nome"] for c in sem_debito] == ["Maria Silva"]


def test_busca_por_nome_ou_telefone(client, seed) -> None:
    _criar(client)
    assert [c["nome"] for c in client.get("/clientes?q=pedr").json()] == ["João Pedreiro"]
    assert [c["nome"] for c in client.get("/clientes?q=98888").json()] == ["Maria Silva"]
    assert client.get("/clientes?q=%").json() == []


def test_busca_de_cliente_maior_que_100_caracteres_recusada(client) -> None:
    assert client.get("/clientes", params={"q": "x" * 101}).status_code == 422


def test_listagem_ordenada_por_nome(client) -> None:
    _criar(client, nome="Zeca")
    _criar(client, nome="Ana")
    assert [c["nome"] for c in client.get("/clientes").json()] == ["Ana", "Zeca"]


def test_saldo_nao_editavel_pelo_put(client, seed) -> None:
    joao = seed["João Pedreiro"]
    r = client.put(f"/clientes/{joao.id}", json={"saldo_devedor": "0"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "saldo_devedor: campo não permitido."
    r = client.post("/clientes", json={"nome": "X", "telefone": "92999990001", "saldo_devedor": "10"})
    assert r.status_code == 422


def test_editar_cliente(client, seed) -> None:
    joao = seed["João Pedreiro"]
    r = client.put(f"/clientes/{joao.id}", json={"nome": "João Pedreiro da Silva", "telefone": "(92) 91111-2222"})
    assert r.status_code == 200
    assert (r.json()["nome"], r.json()["telefone"]) == ("João Pedreiro da Silva", "92911112222")


def test_editar_removendo_cpf_cnpj(client) -> None:
    c = _criar(client, cpf_cnpj="12345678900").json()
    r = client.put(f"/clientes/{c['id']}", json={"cpf_cnpj": None})
    assert r.json()["cpf_cnpj"] is None


def test_editar_cliente_inexistente_da_404(client) -> None:
    r = client.put("/clientes/999", json={"nome": "X"})
    assert r.status_code == 404
    assert r.json() == {"erro": "NAO_ENCONTRADO", "mensagem": "Cliente não encontrado."}


def test_detalhe_do_cliente(client) -> None:
    c = _criar(client, nome="João Pedreiro").json()
    r = client.get(f"/clientes/{c['id']}")
    assert r.status_code == 200
    assert r.json()["nome"] == "João Pedreiro"
    assert r.json()["saldo_devedor"] == "0.00"


def test_detalhe_de_cliente_inexistente_da_404(client) -> None:
    r = client.get("/clientes/999")
    assert r.status_code == 404
    assert r.json() == {"erro": "NAO_ENCONTRADO", "mensagem": "Cliente não encontrado."}
