from decimal import Decimal

from sqlalchemy import select

from app.models import Cliente, MovimentacaoEstoque, PagamentoFiado
from tests.apoio import cancelar, estoque, saldo, vender

CIMENTO = "Cimento CP-II 50kg"


def _pagamento_direto(db, seed, valor: str) -> None:
    """Pagamento gravado direto no banco (a rota de fiado é da Tarefa 10)."""
    joao = db.get(Cliente, seed["João Pedreiro"].id)
    db.add(PagamentoFiado(cliente_id=joao.id, vendedor_id=seed["Ana"].id, valor=Decimal(valor)))
    joao.saldo_devedor -= Decimal(valor)
    db.commit()


def test_cancela_a_vista_devolve_estoque(client, seed, db) -> None:
    venda = vender(client, seed, [(CIMENTO, 5), ("Fio 2,5mm", "7.5")]).json()
    r = cancelar(client, seed, venda["id"], motivo="  cliente desistiu  ")
    assert r.status_code == 200
    c = r.json()
    assert c["status"] == "CANCELADA" and c["cancelada_em"]
    assert c["cancelada_por"] == {"id": seed["Dono"].id, "nome": "Dono"}
    assert c["motivo_cancelamento"] == "cliente desistiu"
    assert estoque(client, CIMENTO) == 20 and estoque(client, "Fio 2,5mm") == 100

    estornos = db.scalars(
        select(MovimentacaoEstoque).where(
            MovimentacaoEstoque.venda_id == venda["id"], MovimentacaoEstoque.tipo == "ESTORNO_CANCELAMENTO"
        )
    ).all()
    assert sorted((m.produto_id, m.quantidade, m.saldo_anterior, m.saldo_posterior) for m in estornos) == sorted(
        [
            (seed[CIMENTO].id, Decimal("5"), Decimal("15"), Decimal("20")),
            (seed["Fio 2,5mm"].id, Decimal("7.5"), Decimal("92.5"), Decimal("100")),
        ]
    )
    assert all(m.vendedor_id == seed["Dono"].id for m in estornos)


def test_cancela_a_prazo_abate_saldo(client, seed) -> None:
    venda = vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro").json()
    assert saldo(client) == Decimal("300.00")
    assert cancelar(client, seed, venda["id"]).status_code == 200
    assert saldo(client) == 0
    assert estoque(client, "Tijolo 8 furos") == 500


def test_a_prazo_com_pagamento_parcial_bloqueia(client, seed, db) -> None:
    venda = vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro").json()
    _pagamento_direto(db, seed, "100.00")
    r = cancelar(client, seed, venda["id"])
    assert r.status_code == 409
    assert r.json() == {
        "erro": "CANCELAMENTO_BLOQUEADO",
        "mensagem": "Cliente já pagou parte deste valor. Registre a devolução manualmente.",
    }
    assert saldo(client) == Decimal("200.00")
    assert estoque(client, "Tijolo 8 furos") == 250
    assert client.get(f"/vendas/{venda['id']}").json()["status"] == "CONCLUIDA"


def test_a_prazo_com_saldo_de_outra_compra_permite_cancelar(client, seed, db) -> None:
    # O saldo cobre a venda (há outra dívida maior): pode cancelar, o saldo não fica negativo.
    vender(client, seed, [(CIMENTO, 10)], forma="A_PRAZO", cliente="João Pedreiro")  # 380
    venda = vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro").json()  # 300
    _pagamento_direto(db, seed, "100.00")  # saldo 580 ≥ 300
    assert cancelar(client, seed, venda["id"]).status_code == 200
    assert saldo(client) == Decimal("280.00")


def test_cancelar_duas_vezes_da_409_sem_estorno_duplo(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 5)]).json()
    assert cancelar(client, seed, venda["id"]).status_code == 200
    r = cancelar(client, seed, venda["id"])
    assert r.status_code == 409
    assert r.json() == {"erro": "VENDA_JA_CANCELADA", "mensagem": "Esta venda já foi cancelada."}
    assert estoque(client, CIMENTO) == 20


def test_motivo_curto_recusado(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 1)]).json()
    r = cancelar(client, seed, venda["id"], motivo=" ab  ")
    assert r.status_code == 422
    assert r.json() == {"erro": "ENTRADA_INVALIDA", "mensagem": "motivo: deve ter pelo menos 5 caracteres."}
    r = cancelar(client, seed, venda["id"], motivo="x" * 201)
    assert r.status_code == 422
    assert estoque(client, CIMENTO) == 19


def test_cancelamento_sem_vendedor_ativo_recusado(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 1)]).json()
    client.put(f"/vendedores/{seed['Dono'].id}", json={"ativo": False})
    r = cancelar(client, seed, venda["id"])
    assert r.status_code == 422 and r.json()["erro"] == "VENDEDOR_INVALIDO"
    assert estoque(client, CIMENTO) == 19


def test_cancelar_venda_inexistente_da_404(client, seed) -> None:
    r = cancelar(client, seed, 999)
    assert r.status_code == 404 and r.json()["mensagem"] == "Venda não encontrada."


def test_venda_cancelada_aparece_no_filtro_status(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 1)]).json()
    vender(client, seed, [(CIMENTO, 1)])
    cancelar(client, seed, venda["id"])
    canceladas = client.get("/vendas?status=CANCELADA").json()
    assert [v["id"] for v in canceladas] == [venda["id"]]
    assert len(client.get("/vendas?status=CONCLUIDA").json()) == 1


def test_cancela_produto_que_foi_inativado_depois(client, seed) -> None:
    venda = vender(client, seed, [(CIMENTO, 3)]).json()
    client.put(f"/produtos/{seed[CIMENTO].id}", json={"ativo": False})
    assert cancelar(client, seed, venda["id"]).status_code == 200
    assert estoque(client, CIMENTO) == 20
