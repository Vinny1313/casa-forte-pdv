"""Achados da revisão do Dia 4, cada um reproduzido de forma determinística (sem depender de sorte no tempo)."""

import threading
import time
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import text

from app.models import Produto, Venda
from app.schemas.venda import ItemCriar, VendaCriar
from app.services import vendas
from tests.apoio import cancelar, pagar, vender
from tests.conftest import SessionTest

# --- I1: mesma chave, produtos diferentes, ao mesmo tempo -------------------------------------


def _esperar_alguem_bloqueado(timeout: float = 10) -> None:
    """Espera até alguma sessão estar parada esperando um bloqueio no banco de testes."""
    limite = time.monotonic() + timeout
    with SessionTest() as s:
        while time.monotonic() < limite:
            parado = s.scalar(
                text("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND wait_event_type = 'Lock'")
            )
            if parado:
                return
            time.sleep(0.05)
    raise AssertionError("ninguém ficou esperando o bloqueio")


def test_mesma_chave_com_outros_produtos_devolve_a_venda_ja_criada(seed) -> None:
    # Uma sessão grava a venda com a chave K e ainda não confirmou. Outra chega com a mesma K e outro produto:
    # o INSERT dela espera o índice único. Quando a primeira confirma, a segunda deve devolver a venda existente.
    chave = uuid4()
    primeira = SessionTest()
    primeira.add(
        Venda(idempotency_key=str(chave), vendedor_id=seed["Ana"].id, forma_pagamento="A_VISTA", total=Decimal("38.00"))
    )
    primeira.flush()

    resultado: list[object] = []

    def segunda() -> None:
        dados = VendaCriar(
            vendedor_id=seed["Ana"].id,
            forma_pagamento="A_VISTA",
            itens=[ItemCriar(produto_id=seed["Tijolo 8 furos"].id, quantidade=Decimal("1"))],
        )
        with SessionTest() as s:
            try:
                resultado.append(vendas.criar_venda(s, dados, chave))
            except Exception as erro:  # noqa: BLE001 — o teste quer ver qualquer falha
                resultado.append(erro)

    t = threading.Thread(target=segunda)
    t.start()
    _esperar_alguem_bloqueado()
    primeira.commit()
    primeira.close()
    t.join(timeout=30)

    assert len(resultado) == 1
    assert isinstance(resultado[0], vendas.ResultadoVenda), resultado[0]
    assert resultado[0].nova is False and resultado[0].venda.idempotency_key == str(chave)
    with SessionTest() as s:
        assert s.get(Produto, seed["Tijolo 8 furos"].id).estoque_atual == 500  # a segunda não baixou estoque


# --- I2: saldo devedor após a compra, congelado na venda --------------------------------------


def test_comprovante_mostra_o_saldo_logo_apos_a_compra(client, seed) -> None:
    v1 = vender(client, seed, [("Tijolo 8 furos", 250)], forma="A_PRAZO", cliente="João Pedreiro").json()
    assert Decimal(v1["saldo_devedor_apos"]) == Decimal("300.00")
    pagar(client, seed, "100")
    vender(client, seed, [("Tijolo 8 furos", 10)], forma="A_PRAZO", cliente="João Pedreiro")
    detalhe = client.get(f"/vendas/{v1['id']}").json()
    assert Decimal(detalhe["saldo_devedor_apos"]) == Decimal("300.00")  # não o saldo de hoje (212,00)


def test_venda_a_vista_com_cliente_guarda_o_saldo_do_momento(client, seed) -> None:
    vender(client, seed, [("Tijolo 8 furos", 10)], forma="A_PRAZO", cliente="João Pedreiro")  # 12,00
    v = vender(client, seed, [("Tijolo 8 furos", 1)], cliente="João Pedreiro").json()
    assert Decimal(v["saldo_devedor_apos"]) == Decimal("12.00")


def test_venda_sem_cliente_nao_tem_saldo(client, seed) -> None:
    assert vender(client, seed, [("Tijolo 8 furos", 1)]).json()["saldo_devedor_apos"] is None


# --- M1: extrato na ordem em que o saldo realmente mudou ---------------------------------------


def test_extrato_segue_a_ordem_real_mesmo_com_transacao_aberta_antes(client, seed, db) -> None:
    v1 = vender(client, seed, [("Tijolo 8 furos", 100)], forma="A_PRAZO", cliente="João Pedreiro").json()  # 120
    pagar(client, seed, "60")  # saldo 60

    cancelamento = SessionTest()
    cancelamento.execute(text("SELECT 1"))  # a transação do cancelamento começa aqui (now() fica parado)
    time.sleep(0.01)
    vender(client, seed, [("Cimento CP-II 50kg", 2)], forma="A_PRAZO", cliente="João Pedreiro")  # +76 = 136
    vendas.cancelar_venda(cancelamento, v1["id"], seed["Dono"].id, "cliente desistiu")  # −120 = 16
    cancelamento.close()
    db.expire_all()  # o client de teste reusa uma sessão; na API real cada requisição abre uma nova

    extrato = client.get(f"/clientes/{seed['João Pedreiro'].id}/extrato").json()
    assert [l["tipo"] for l in extrato] == ["VENDA", "PAGAMENTO", "VENDA", "CANCELAMENTO"]
    assert all(Decimal(l["saldo_apos"]) >= 0 for l in extrato)
    assert Decimal(extrato[-1]["saldo_apos"]) == Decimal("16.00")


# --- M2: unidade congelada no item e cancelamento depois de mudar a unidade -------------------


def _fio_vendido_e_mudado_para_saco(client, seed) -> dict:
    venda = vender(client, seed, [("Fio 2,5mm", "7.5")]).json()
    vender(client, seed, [("Fio 2,5mm", "0.5")])  # estoque 92: inteiro, a troca de unidade passa
    assert client.put(f"/produtos/{seed['Fio 2,5mm'].id}", json={"unidade": "SACO"}).status_code == 200
    return venda


def test_comprovante_antigo_mantem_a_unidade_da_venda(client, seed) -> None:
    venda = _fio_vendido_e_mudado_para_saco(client, seed)
    assert client.get(f"/vendas/{venda['id']}").json()["itens"][0]["unidade"] == "M"


def test_cancelar_depois_de_mudar_a_unidade_explica_o_motivo(client, seed) -> None:
    venda = _fio_vendido_e_mudado_para_saco(client, seed)
    r = cancelar(client, seed, venda["id"])
    assert r.status_code == 409
    assert r.json() == {
        "erro": "CANCELAMENTO_BLOQUEADO",
        "mensagem": "Fio 2,5mm era vendido em M e agora é em SACO: devolver 7,5 deixaria o estoque fracionado. "
        "Volte a unidade para M para cancelar.",
    }


# --- M4: filtro de datas do histórico no dia de Manaus ----------------------------------------


def test_filtro_de_datas_usa_o_dia_de_manaus(client, seed, db) -> None:
    venda = Venda(
        idempotency_key=str(uuid4()),
        vendedor_id=seed["Ana"].id,
        forma_pagamento="A_VISTA",
        total=Decimal("10.00"),
        criado_em=datetime(2026, 12, 11, 1, 0, tzinfo=UTC),  # 21h de 10/12 em Manaus
    )
    db.add(venda)
    db.commit()
    assert [v["id"] for v in client.get("/vendas", params={"de": "2026-12-10", "ate": "2026-12-10"}).json()] == [venda.id]
    assert client.get("/vendas", params={"de": "2026-12-11", "ate": "2026-12-11"}).json() == []

