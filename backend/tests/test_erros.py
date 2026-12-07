"""Formato único de erro em todos os caminhos (revisão final do Dia 1, achados 2, 5 e 6)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


# --- achado 2: sessão de teste volta a funcionar depois de um erro do banco ---

def test_requisicao_depois_de_erro_do_banco_funciona(client):
    r1 = client.get("/_teste/integridade-real")
    assert r1.status_code == 409 and r1.json()["erro"] == "CONFLITO_DADOS"
    r2 = client.get("/_teste/consulta")
    assert r2.status_code == 200 and r2.json() == {"ok": 1}


# --- achado 5: 404, 405 e 500 no formato único ---

def test_rota_inexistente_no_formato_unico(client):
    r = client.get("/nao-existe")
    assert r.status_code == 404
    assert r.json() == {"erro": "NAO_ENCONTRADO", "mensagem": "Recurso não encontrado."}


def test_metodo_nao_permitido_no_formato_unico(client):
    r = client.delete("/saude")
    assert r.status_code == 405
    assert r.json() == {"erro": "METODO_NAO_PERMITIDO", "mensagem": "Operação não permitida neste endereço."}


def test_erro_inesperado_no_formato_unico(db):
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/_teste/explode")
    assert r.status_code == 500
    assert r.json() == {"erro": "ERRO_INTERNO", "mensagem": "Erro inesperado. Tente de novo."}


# --- achado 6: mensagens de validação comuns em português ---

@pytest.mark.parametrize(
    ("corpo", "mensagem"),
    [
        ({"valor": 1, "preco": "12345678.901"}, "preco: deve ter no máximo 10 dígitos."),
        ({"valor": 1, "telefone": "92a"}, "telefone: formato inválido."),
        ({"valor": 1, "nome": "x"}, "nome: nome curto demais."),
        ({"valor": 1, "itens": "nao-lista"}, "itens: deve ser uma lista."),
    ],
)
def test_mensagens_de_validacao_em_portugues(client, corpo, mensagem):
    r = client.post("/_teste/validacao", json=corpo)
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": mensagem}


def test_json_malformado(client):
    r = client.post("/_teste/validacao", content=b"{nao e json", headers={"content-type": "application/json"})
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "Requisição com JSON inválido."}
