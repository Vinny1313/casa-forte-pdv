def test_saude(client):
    r = client.get("/saude")
    assert r.status_code == 200 and r.json() == {"status": "ok", "banco": "ok"}


def test_erro_negocio_formato(client):
    # rota de teste registrada só no conftest, que levanta ErroNegocio("X", "msg", 409)
    r = client.get("/_teste/erro")
    assert r.status_code == 409 and r.json() == {"erro": "X", "mensagem": "msg"}


def test_entrada_invalida_campo_obrigatorio(client):
    # corpo sem o campo obrigatório "valor" → 422 no formato único
    r = client.post("/_teste/validacao", json={})
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "valor: campo obrigatório."}


def test_entrada_invalida_traduz_maior_que(client):
    r = client.post("/_teste/validacao", json={"valor": 0})
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "valor: deve ser maior que 0."}


def test_conflito_dados_formato(client):
    # rota de teste que levanta IntegrityError sem constraint conhecida
    r = client.get("/_teste/conflito")
    assert r.status_code == 409
    assert r.json() == {
        "erro": "CONFLITO_DADOS",
        "mensagem": "Operação recusada: os dados violam uma regra do banco.",
    }
