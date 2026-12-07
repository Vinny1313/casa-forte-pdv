"""Entradas estranhas que chegam pela API: o atendente sempre recebe 422/404 em português, nunca 409/500 ou inglês."""

from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.models import Produto
from app.services import produtos
from app.services.numeros import formatar_reais
from tests.conftest import SessionTest


def _entrada(client, corpo: dict, produto_id: int = 1):
    return client.post(f"/produtos/{produto_id}/entradas", json=corpo)


@pytest.mark.parametrize("valor", ["NaN", "-Infinity", "Infinity", "sNaN"])
def test_quantidade_nao_finita_recusada_em_portugues(client, seed, valor) -> None:
    r = _entrada(client, {"quantidade": valor, "vendedor_id": seed["Ana"].id}, seed["Fio 2,5mm"].id)
    assert r.status_code == 422
    assert r.json()["mensagem"] == "quantidade: deve ser um número."


@pytest.mark.parametrize("valor", [2.5, True, "2"])
def test_vendedor_id_que_nao_e_inteiro_recusado(client, seed, valor) -> None:
    # true viraria 1 (o Dono): a operação ficaria no nome errado (§4.0).
    r = _entrada(client, {"quantidade": 1, "vendedor_id": valor}, seed["Cimento CP-II 50kg"].id)
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "vendedor_id: deve ser um número inteiro."}


def test_corpo_que_nao_e_objeto_recusado(client) -> None:
    r = _entrada(client, [1, 2])
    assert r.status_code == 422
    assert r.json()["mensagem"] == "requisição: deve ser um objeto."


def test_vendedor_id_acima_do_limite_recusado_no_campo(client, seed) -> None:
    r = _entrada(client, {"quantidade": 1, "vendedor_id": 9999999999}, seed["Cimento CP-II 50kg"].id)
    assert r.status_code == 422
    assert r.json()["mensagem"].startswith("vendedor_id:")


@pytest.mark.parametrize(
    ("metodo", "url"),
    [
        ("get", "/produtos/9999999999/movimentacoes"),
        ("put", "/produtos/9999999999"),
        ("put", "/vendedores/99999999999999999999999"),
        ("put", "/clientes/9999999999"),
        ("put", "/clientes/0"),
    ],
)
def test_id_fora_do_limite_no_endereco_da_404(client, metodo, url) -> None:
    r = client.request(metodo, url, json={"nome": "X"} if metodo == "put" else None)
    assert r.status_code == 404
    assert r.json()["erro"] == "NAO_ENCONTRADO"


def test_quantidade_em_notacao_cientifica_volta_padronizada(client, seed) -> None:
    r = _entrada(client, {"quantidade": "1E+2", "vendedor_id": seed["Ana"].id}, seed["Cimento CP-II 50kg"].id)
    assert r.status_code == 201
    assert (r.json()["quantidade"], r.json()["saldo_posterior"]) == ("100.000", "120.000")


def test_zeros_a_direita_alem_do_limite_sao_cortados(client, seed) -> None:
    r = _entrada(client, {"quantidade": "7.3330", "vendedor_id": seed["Ana"].id}, seed["Fio 2,5mm"].id)
    assert r.json()["quantidade"] == "7.333"


def test_produto_criado_volta_com_casas_padronizadas(client) -> None:
    p = client.post("/produtos", json={"nome": "Cal", "unidade": "KG", "preco_venda": "1E+1"}).json()
    assert (p["preco_venda"], p["estoque_atual"], p["estoque_minimo"]) == ("10.00", "0.000", "0.000")


def test_telefone_com_digitos_de_outro_alfabeto_recusado_com_422(client) -> None:
    r = client.post("/clientes", json={"nome": "X", "telefone": "９２９９９９９００００"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "telefone: informe DDD e número (10 ou 11 dígitos)."


def test_busca_de_cliente_por_telefone_formatado(client) -> None:
    client.post("/clientes", json={"nome": "Maria", "telefone": "(92) 98888-7777"})
    assert [c["nome"] for c in client.get("/clientes", params={"q": "(92) 98888"}).json()] == ["Maria"]


def test_byte_nulo_no_nome_recusado_como_formato(client) -> None:
    r = client.post("/vendedores", json={"nome": "A\x00na"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "nome: formato inválido."


def test_byte_nulo_na_busca_recusado_como_formato(client) -> None:
    r = client.get("/produtos", params={"q": "ci\x00m"})
    assert r.status_code == 422
    assert r.json()["mensagem"] == "q: formato inválido."


def test_formatar_reais_negativo() -> None:
    assert formatar_reais(Decimal("-1250.5")) == "-R$ 1.250,50"
    assert formatar_reais(Decimal("-0.004")) == "R$ 0,00"


def test_entrada_em_produto_inativo_permitida(client, seed) -> None:
    r = _entrada(client, {"quantidade": 3, "vendedor_id": seed["Ana"].id}, seed["Argamassa AC-I"].id)
    assert r.status_code == 201


def test_put_estoque_minimo_fracionado_em_saco_recusado(client, seed) -> None:
    r = client.put(f"/produtos/{seed['Cimento CP-II 50kg'].id}", json={"estoque_minimo": "2.5"})
    assert r.status_code == 422 and r.json()["erro"] == "QUANTIDADE_FRACIONADA"


def test_obter_com_bloqueio_le_o_estoque_mais_recente(db: Session, seed) -> None:
    # O produto já está na sessão (identity map) com 20; outra sessão grava 5 e confirma.
    # O FOR UPDATE precisa devolver 5, senão a venda/cancelamento do Dia 4 calcularia sobre saldo velho.
    cimento_id = seed["Cimento CP-II 50kg"].id
    assert db.get(Produto, cimento_id).estoque_atual == Decimal("20")
    with SessionTest() as outra:
        outra.get(Produto, cimento_id).estoque_atual = Decimal("5")
        outra.commit()
    assert produtos.obter(db, cimento_id, bloquear=True).estoque_atual == Decimal("5")
