"""Dois terminais vendendo o último item ao mesmo tempo (§7.1, §9): exatamente um conclui."""

import threading
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.errors import ErroNegocio
from app.models import MovimentacaoEstoque, Produto, Vendedor
from app.schemas.venda import ItemCriar, VendaCriar
from app.services import vendas
from tests.conftest import SessionTest, _truncar_tudo


@pytest.fixture
def produto_com_1_unidade():
    """Grava com commit real (fora da sessão do teste): cada thread abre a sua própria sessão."""
    with SessionTest() as s:
        produto = Produto(nome="Último saco", unidade="SACO", preco_venda=Decimal("38"), estoque_atual=Decimal("1"))
        vendedores = [Vendedor(nome="Terminal 1"), Vendedor(nome="Terminal 2")]
        s.add_all([produto, *vendedores])
        s.commit()
        ids = produto.id, [v.id for v in vendedores]
    yield ids
    _truncar_tudo()


def test_dois_terminais_vendem_o_ultimo_item(produto_com_1_unidade) -> None:
    produto_id, vendedor_ids = produto_com_1_unidade
    barreira = threading.Barrier(2)
    resultados: list[object] = []

    def terminal(vendedor_id: int) -> None:
        dados = VendaCriar(
            vendedor_id=vendedor_id,
            forma_pagamento="A_VISTA",
            itens=[ItemCriar(produto_id=produto_id, quantidade=Decimal("1"))],
        )
        with SessionTest() as s:
            barreira.wait()
            try:
                resultados.append(vendas.criar_venda(s, dados, uuid4()))
            except ErroNegocio as erro:
                resultados.append(erro)

    threads = [threading.Thread(target=terminal, args=(v,)) for v in vendedor_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    erros = [r for r in resultados if isinstance(r, ErroNegocio)]
    assert len(resultados) == 2
    assert len(erros) == 1 and erros[0].codigo == "ESTOQUE_INSUFICIENTE"
    assert erros[0].mensagem == "Estoque insuficiente: Último saco — pedido 1, disponível 0."
    with SessionTest() as s:
        assert s.get(Produto, produto_id).estoque_atual == 0
        saidas = select(func.count()).select_from(MovimentacaoEstoque).where(MovimentacaoEstoque.produto_id == produto_id)
        assert s.scalar(saidas) == 1


def test_mesma_chave_em_dois_terminais_ao_mesmo_tempo_gera_uma_venda(produto_com_1_unidade) -> None:
    # Duplo envio da mesma venda (rede travou e o atendente reenviou): o segundo recebe a venda já criada.
    produto_id, vendedor_ids = produto_com_1_unidade
    chave = uuid4()
    barreira = threading.Barrier(2)
    resultados: list[object] = []

    def terminal() -> None:
        dados = VendaCriar(
            vendedor_id=vendedor_ids[0],
            forma_pagamento="A_VISTA",
            itens=[ItemCriar(produto_id=produto_id, quantidade=Decimal("1"))],
        )
        with SessionTest() as s:
            barreira.wait()
            try:
                resultados.append(vendas.criar_venda(s, dados, chave))
            except ErroNegocio as erro:
                resultados.append(erro)

    threads = [threading.Thread(target=terminal) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert not [r for r in resultados if isinstance(r, ErroNegocio)], resultados
    assert sorted(r.nova for r in resultados) == [False, True]
    assert len({r.venda.id for r in resultados}) == 1


def test_duas_abas_cancelam_a_mesma_venda_ao_mesmo_tempo(produto_com_1_unidade) -> None:
    # Ponto de atenção 2: só um cancelamento passa; o estoque volta uma vez só.
    produto_id, vendedor_ids = produto_com_1_unidade
    with SessionTest() as s:
        dados = VendaCriar(
            vendedor_id=vendedor_ids[0],
            forma_pagamento="A_VISTA",
            itens=[ItemCriar(produto_id=produto_id, quantidade=Decimal("1"))],
        )
        venda_id = vendas.criar_venda(s, dados, uuid4()).venda.id

    barreira = threading.Barrier(2)
    resultados: list[object] = []

    def aba(vendedor_id: int) -> None:
        with SessionTest() as s:
            barreira.wait()
            try:
                resultados.append(vendas.cancelar_venda(s, venda_id, vendedor_id, "cliente desistiu"))
            except ErroNegocio as erro:
                resultados.append(erro)

    threads = [threading.Thread(target=aba, args=(v,)) for v in vendedor_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    erros = [r for r in resultados if isinstance(r, ErroNegocio)]
    assert len(resultados) == 2
    assert len(erros) == 1 and erros[0].codigo == "VENDA_JA_CANCELADA"
    with SessionTest() as s:
        assert s.get(Produto, produto_id).estoque_atual == 1
        estornos = (
            select(func.count())
            .select_from(MovimentacaoEstoque)
            .where(MovimentacaoEstoque.tipo == "ESTORNO_CANCELAMENTO")
        )
        assert s.scalar(estornos) == 1


def test_dois_pagamentos_ao_mesmo_tempo_nao_passam_do_saldo(produto_com_1_unidade) -> None:
    # RN06: saldo 100; dois caixas recebem 80 juntos. Só um passa; o saldo nunca fica negativo.
    from app.models import Cliente
    from app.services import fiado

    _, vendedor_ids = produto_com_1_unidade
    with SessionTest() as s:
        cliente = Cliente(nome="João", telefone="92999990000", saldo_devedor=Decimal("100.00"))
        s.add(cliente)
        s.commit()
        cliente_id = cliente.id

    barreira = threading.Barrier(2)
    resultados: list[object] = []

    def caixa(vendedor_id: int) -> None:
        with SessionTest() as s:
            barreira.wait()
            try:
                resultados.append(fiado.registrar_pagamento(s, cliente_id, Decimal("80.00"), vendedor_id))
            except ErroNegocio as erro:
                resultados.append(erro)

    threads = [threading.Thread(target=caixa, args=(v,)) for v in vendedor_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    erros = [r for r in resultados if isinstance(r, ErroNegocio)]
    assert len(resultados) == 2
    assert len(erros) == 1 and erros[0].codigo == "PAGAMENTO_MAIOR_QUE_SALDO"
    with SessionTest() as s:
        assert s.get(Cliente, cliente_id).saldo_devedor == Decimal("20.00")
