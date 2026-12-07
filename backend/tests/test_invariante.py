"""§7.3: saldo_devedor = Σ total das vendas A_PRAZO CONCLUIDA − Σ pagamentos, depois de qualquer operação."""

from decimal import Decimal

from sqlalchemy import func, select

from app.models import Cliente, PagamentoFiado, Venda
from tests.apoio import cancelar, pagar, vender


def _confere_invariante(db, cliente_id: int) -> Decimal:
    db.expire_all()
    vendas = db.scalar(
        select(func.coalesce(func.sum(Venda.total), 0)).where(
            Venda.cliente_id == cliente_id, Venda.forma_pagamento == "A_PRAZO", Venda.status == "CONCLUIDA"
        )
    )
    pagos = db.scalar(select(func.coalesce(func.sum(PagamentoFiado.valor), 0)).where(PagamentoFiado.cliente_id == cliente_id))
    saldo = db.get(Cliente, cliente_id).saldo_devedor
    assert saldo == vendas - pagos, (saldo, vendas, pagos)
    return saldo


def test_sequencia_de_operacoes_mantem_o_saldo(client, seed, db) -> None:
    joao = seed["João Pedreiro"].id

    def a_prazo(itens):
        return vender(client, seed, itens, forma="A_PRAZO", cliente="João Pedreiro")

    operacoes = [
        ("venda a prazo 300,00", lambda: a_prazo([("Tijolo 8 furos", 250)]), 201, "300.00"),
        ("pagamento 100,00", lambda: pagar(client, seed, "100"), 201, "200.00"),
        ("venda a prazo 76,00", lambda: a_prazo([("Cimento CP-II 50kg", 2)]), 201, "276.00"),
        ("cancela a de 76,00", lambda: cancelar(client, seed, ids["v2"]), 200, "200.00"),
        ("pagamento 50,00", lambda: pagar(client, seed, "50"), 201, "150.00"),
        ("venda a prazo 19,90", lambda: a_prazo([("Fio 2,5mm", 10)]), 201, "169.90"),
        ("cancela a de 300,00: bloqueado", lambda: cancelar(client, seed, ids["v1"]), 409, "169.90"),
        ("pagamento do saldo inteiro", lambda: pagar(client, seed, "169.90"), 201, "0.00"),
        ("venda à vista com cliente", lambda: vender(client, seed, [("Tijolo 8 furos", 5)], cliente="João Pedreiro"), 201, "0.00"),
        ("pagamento sem dívida: recusado", lambda: pagar(client, seed, "1"), 409, "0.00"),
    ]
    ids: dict[str, int] = {}
    for numero, (descricao, operacao, status, saldo_esperado) in enumerate(operacoes, start=1):
        r = operacao()
        assert r.status_code == status, (descricao, r.json())
        if numero == 1:
            ids["v1"] = r.json()["id"]
        if numero == 3:
            ids["v2"] = r.json()["id"]
        assert _confere_invariante(db, joao) == Decimal(saldo_esperado), descricao
