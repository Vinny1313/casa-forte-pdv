import pytest
from sqlalchemy.orm import Session

from app.errors import ErroNegocio
from app.models import Vendedor
from app.services.vendedores import obter_vendedor_ativo


def test_vendedor_inativo_recusado(db: Session) -> None:
    inativo = Vendedor(nome="Zé", ativo=False)
    db.add(inativo)
    db.flush()
    with pytest.raises(ErroNegocio) as e:
        obter_vendedor_ativo(db, inativo.id)
    assert (e.value.codigo, e.value.status) == ("VENDEDOR_INVALIDO", 422)
    assert e.value.mensagem == "Escolha um vendedor ativo no topo da tela."


def test_vendedor_inexistente_recusado(db: Session) -> None:
    with pytest.raises(ErroNegocio) as e:
        obter_vendedor_ativo(db, 999)
    assert e.value.codigo == "VENDEDOR_INVALIDO"


def test_vendedor_ativo_devolvido(db: Session) -> None:
    ana = Vendedor(nome="Ana")
    db.add(ana)
    db.flush()
    assert obter_vendedor_ativo(db, ana.id) is ana


def test_crud_vendedores(client) -> None:
    r = client.post("/vendedores", json={"nome": "  Ana  "})
    assert r.status_code == 201
    ana = r.json()
    assert ana["nome"] == "Ana" and ana["ativo"] is True

    client.post("/vendedores", json={"nome": "Bruno"})
    assert [v["nome"] for v in client.get("/vendedores?ativo=true").json()] == ["Ana", "Bruno"]

    r = client.put(f"/vendedores/{ana['id']}", json={"ativo": False})
    assert r.status_code == 200 and r.json()["ativo"] is False
    assert [v["nome"] for v in client.get("/vendedores?ativo=true").json()] == ["Bruno"]
    assert len(client.get("/vendedores").json()) == 2

    r = client.put(f"/vendedores/{ana['id']}", json={"nome": "Ana Paula"})
    assert r.json() == {"id": ana["id"], "nome": "Ana Paula", "ativo": False}


def test_vendedor_nome_vazio_recusado(client) -> None:
    r = client.post("/vendedores", json={"nome": "   "})
    assert r.status_code == 422 and r.json()["erro"] == "ENTRADA_INVALIDA"


def test_editar_vendedor_inexistente_da_404(client) -> None:
    r = client.put("/vendedores/999", json={"nome": "X"})
    assert r.status_code == 404
    assert r.json() == {"erro": "NAO_ENCONTRADO", "mensagem": "Vendedor não encontrado."}
