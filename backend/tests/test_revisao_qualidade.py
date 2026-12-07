"""Achados da revisão de qualidade (07/12): repetição de pagamento e entrada, limites de lista e datas,
saúde com banco, foto removível, timeout de bloqueio e log dos erros do banco."""

import logging
from decimal import Decimal
from uuid import uuid4

import psycopg.errors
from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.database import engine
from app.main import app
from tests.apoio import estoque, saldo, vender

TIJOLO = "Tijolo 8 furos"

_rotas = APIRouter(prefix="/_teste_qualidade")


@_rotas.get("/bloqueio-demorado")
def _bloqueio_demorado():
    raise OperationalError("SELECT ... FOR UPDATE", {}, psycopg.errors.LockNotAvailable("lock timeout"))


app.include_router(_rotas)


def _pagar(client, seed, valor, chave):
    corpo = {"cliente_id": seed["João Pedreiro"].id, "valor": valor, "vendedor_id": seed["Ana"].id}
    return client.post("/fiado/pagamentos", json=corpo, headers={"Idempotency-Key": chave})


def test_pagamento_repetido_com_a_mesma_chave_abate_uma_vez(client, seed) -> None:
    vender(client, seed, [(TIJOLO, 250)], forma="A_PRAZO", cliente="João Pedreiro")  # dívida de R$ 300
    chave = str(uuid4())
    primeiro = _pagar(client, seed, "100.00", chave)
    repetido = _pagar(client, seed, "100.00", chave)  # resposta perdida, atendente clicou de novo
    assert primeiro.status_code == 201
    assert repetido.status_code == 200 and repetido.json()["id"] == primeiro.json()["id"]
    assert saldo(client) == Decimal("200.00")


def test_pagamento_sem_chave_continua_aceito(client, seed) -> None:
    vender(client, seed, [(TIJOLO, 250)], forma="A_PRAZO", cliente="João Pedreiro")
    corpo = {"cliente_id": seed["João Pedreiro"].id, "valor": "10.00", "vendedor_id": seed["Ana"].id}
    assert client.post("/fiado/pagamentos", json=corpo).status_code == 201


def test_entrada_repetida_com_a_mesma_chave_soma_uma_vez(client, seed) -> None:
    antes = estoque(client, TIJOLO)
    chave = str(uuid4())
    corpo = {"quantidade": "100", "vendedor_id": seed["Dono"].id}
    url = f"/produtos/{seed[TIJOLO].id}/entradas"
    primeira = client.post(url, json=corpo, headers={"Idempotency-Key": chave})
    repetida = client.post(url, json=corpo, headers={"Idempotency-Key": chave})
    assert primeira.status_code == 201
    assert repetida.status_code == 200 and repetida.json()["id"] == primeira.json()["id"]
    assert estoque(client, TIJOLO) == antes + 100


def test_historico_respeita_o_limite_e_traz_as_mais_recentes(client, seed) -> None:
    ids = [vender(client, seed, [(TIJOLO, 1)]).json()["id"] for _ in range(3)]
    r = client.get("/vendas", params={"limite": 2})
    assert r.status_code == 200
    assert [v["id"] for v in r.json()] == ids[::-1][:2]


def test_limite_fora_da_faixa_e_recusado(client, seed) -> None:
    assert client.get("/vendas", params={"limite": 0}).status_code == 422
    assert client.get("/vendas", params={"limite": 100_000}).status_code == 422
    assert client.get("/fiado", params={"limite": 0}).status_code == 422


def test_devedores_respeita_o_limite(client, seed) -> None:
    vender(client, seed, [(TIJOLO, 10)], forma="A_PRAZO", cliente="João Pedreiro")
    novo = client.post("/clientes", json={"nome": "Maria", "telefone": "92988887777"}).json()
    corpo = {"vendedor_id": seed["Ana"].id, "cliente_id": novo["id"], "forma_pagamento": "A_PRAZO",
             "itens": [{"produto_id": seed[TIJOLO].id, "quantidade": "1"}]}
    client.post("/vendas", json=corpo, headers={"Idempotency-Key": str(uuid4())})
    assert len(client.get("/fiado").json()) == 2
    assert [d["nome"] for d in client.get("/fiado", params={"limite": 1}).json()] == ["João Pedreiro"]


def test_data_no_fim_do_calendario_vira_422_e_nao_500(client, seed) -> None:
    r = client.get("/vendas", params={"ate": "9999-12-31"})
    assert r.status_code == 422 and r.json()["erro"] == "ENTRADA_INVALIDA"


def test_periodo_invertido_e_recusado(client, seed) -> None:
    r = client.get("/vendas", params={"de": "2026-12-10", "ate": "2026-12-01"})
    assert r.status_code == 422
    assert "data inicial" in r.json()["mensagem"]


def test_saude_confere_o_banco(client) -> None:
    assert client.get("/saude").json() == {"status": "ok", "banco": "ok"}


def test_foto_do_produto_pode_ser_removida(client, seed) -> None:
    produto = seed[TIJOLO]
    assert client.get("/produtos").json()  # garante seed carregado
    r = client.put(f"/produtos/{produto.id}", json={"imagem": None})
    assert r.status_code == 200 and r.json()["imagem"] is None


def test_atualizar_sem_mandar_imagem_mantem_a_foto(client, seed) -> None:
    produto = seed[TIJOLO]
    foto = next(p["imagem"] for p in client.get("/produtos").json() if p["id"] == produto.id)
    r = client.put(f"/produtos/{produto.id}", json={"preco_venda": "1.30"})
    assert r.json()["imagem"] == foto


def test_conexao_tem_tempo_maximo_de_espera_por_bloqueio() -> None:
    with engine.connect() as conexao:
        assert conexao.execute(text("SHOW lock_timeout")).scalar() == "5s"
        assert conexao.execute(text("SHOW statement_timeout")).scalar() == "15s"


def test_bloqueio_demorado_vira_503_com_mensagem_para_o_atendente(client) -> None:
    r = client.get("/_teste_qualidade/bloqueio-demorado")
    assert r.status_code == 503
    assert r.json()["erro"] == "SISTEMA_OCUPADO"


def test_erro_de_integridade_fica_registrado_no_log(client, caplog) -> None:
    with caplog.at_level(logging.WARNING, logger="app.errors"):
        client.get("/_teste/conflito")
    assert any("CONFLITO_DADOS" in m for m in caplog.messages)
