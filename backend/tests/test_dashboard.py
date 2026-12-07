from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from app.models import Cliente, Venda
from app.services.dashboard import resumo_do_dia
from app.services.tempo import dia_local
from tests.apoio import cancelar, vender


def _venda_em(db, seed, quando: datetime, total: str, *, status="CONCLUIDA") -> Venda:
    extra = {}
    if status == "CANCELADA":
        extra = {"cancelada_em": quando, "cancelada_por": seed["Dono"].id, "motivo_cancelamento": "teste"}
    venda = Venda(
        idempotency_key=str(uuid4()),
        vendedor_id=seed["Ana"].id,
        forma_pagamento="A_VISTA",
        total=Decimal(total),
        criado_em=quando,
        status=status,
        **extra,
    )
    db.add(venda)
    db.commit()
    return venda


def test_soma_so_vendas_concluidas_de_hoje(db, seed) -> None:
    agora = datetime(2026, 12, 10, 15, 0, tzinfo=UTC)  # 11h em Manaus
    _venda_em(db, seed, datetime(2026, 12, 10, 12, 0, tzinfo=UTC), "100.00")
    _venda_em(db, seed, datetime(2026, 12, 10, 14, 0, tzinfo=UTC), "50.50")
    _venda_em(db, seed, datetime(2026, 12, 10, 13, 0, tzinfo=UTC), "999.00", status="CANCELADA")
    _venda_em(db, seed, datetime(2026, 12, 9, 15, 0, tzinfo=UTC), "777.00")  # ontem

    resumo = resumo_do_dia(db, agora)
    assert resumo.data == date(2026, 12, 10)
    assert (resumo.total_vendido, resumo.qtd_vendas) == (Decimal("150.50"), 2)


def test_venda_as_21h_de_manaus_conta_no_dia_local(db, seed) -> None:
    # Ponto de atenção 4: 01h UTC de 11/12 ainda é 21h de 10/12 em Manaus (UTC−4).
    _venda_em(db, seed, datetime(2026, 12, 11, 1, 0, tzinfo=UTC), "80.00")
    _venda_em(db, seed, datetime(2026, 12, 11, 4, 0, tzinfo=UTC), "5.00")  # 00h de 11/12 em Manaus: outro dia
    _venda_em(db, seed, datetime(2026, 12, 10, 3, 59, tzinfo=UTC), "7.00")  # 23h59 de 09/12 em Manaus: outro dia
    resumo = resumo_do_dia(db, datetime(2026, 12, 11, 2, 0, tzinfo=UTC))
    assert resumo.data == date(2026, 12, 10)
    assert (resumo.total_vendido, resumo.qtd_vendas) == (Decimal("80.00"), 1)


def test_dia_sem_vendas_zera(db, seed) -> None:
    resumo = resumo_do_dia(db, datetime(2026, 12, 10, 15, 0, tzinfo=UTC))
    assert (resumo.total_vendido, resumo.qtd_vendas) == (Decimal("0.00"), 0)


def test_total_a_receber_e_soma_dos_saldos(db, seed) -> None:
    db.add(Cliente(nome="Maria", telefone="92988887777", saldo_devedor=Decimal("12.50")))
    db.get(Cliente, seed["João Pedreiro"].id).saldo_devedor = Decimal("300.00")
    db.commit()
    assert resumo_do_dia(db, datetime.now(UTC)).total_a_receber == Decimal("312.50")


def test_estoque_baixo_lista_so_produtos_ativos(db, seed) -> None:
    baixos = resumo_do_dia(db, datetime.now(UTC)).estoque_baixo
    assert [(p.nome, p.estoque_atual, p.estoque_minimo) for p in baixos] == [("Areia Média", Decimal("8"), Decimal("10"))]


def test_rota_dashboard_usa_o_dia_de_agora(client, seed) -> None:
    venda = vender(client, seed, [("Cimento CP-II 50kg", 2)]).json()
    vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro")
    outra = vender(client, seed, [("Cimento CP-II 50kg", 1)]).json()
    cancelar(client, seed, outra["id"])

    r = client.get("/dashboard")
    assert r.status_code == 200
    d = r.json()
    assert Decimal(d["total_vendido"]) == Decimal(venda["total"]) + Decimal("300.00")
    assert d["qtd_vendas"] == 2
    assert Decimal(d["total_a_receber"]) == Decimal("300.00")
    assert [p["nome"] for p in d["estoque_baixo"]] == ["Areia Média"]
    assert d["data"] == str(dia_local(datetime.now(UTC)))  # o dia de Manaus, não o de UTC
