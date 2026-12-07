"""As regras críticas ficam gravadas no banco: mesmo com bug no código, o PostgreSQL recusa o dado errado."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Cliente, ItemVenda, MovimentacaoEstoque, PagamentoFiado, Produto, Vendedor, Venda


def _produto(**campos) -> Produto:
    dados = {
        "nome": "Cimento CP-II 50kg",
        "unidade": "SACO",
        "preco_venda": Decimal("38.00"),
        "estoque_atual": Decimal("20"),
        "estoque_minimo": Decimal("10"),
    }
    dados.update(campos)
    return Produto(**dados)


def _gravar(db: Session, *objetos) -> None:
    db.add_all(objetos)
    db.flush()


def _recusa(db: Session, *objetos, regra: str) -> None:
    with pytest.raises(IntegrityError) as erro:
        _gravar(db, *objetos)
    assert regra in str(erro.value)
    db.rollback()


def _venda(vendedor: Vendedor, **campos) -> Venda:
    dados = {
        "idempotency_key": "chave-1",
        "vendedor": vendedor,
        "forma_pagamento": "A_VISTA",
        "total": Decimal("38.00"),
    }
    dados.update(campos)
    return Venda(**dados)


def test_estoque_negativo_recusado(db: Session) -> None:
    _recusa(db, _produto(estoque_atual=Decimal("-1")), regra="ck_produtos_estoque_nao_negativo")


def test_preco_zero_recusado(db: Session) -> None:
    _recusa(db, _produto(preco_venda=Decimal("0")), regra="ck_produtos_preco_positivo")


def test_saco_fracionado_recusado(db: Session) -> None:
    _recusa(db, _produto(estoque_atual=Decimal("2.5")), regra="ck_produtos_inteiro_por_unidade")


def test_unidade_fracionada_recusada(db: Session) -> None:
    _recusa(db, _produto(unidade="UN", estoque_atual=Decimal("0.5")), regra="ck_produtos_inteiro_por_unidade")


def test_metro_fracionado_aceito(db: Session) -> None:
    _gravar(db, _produto(nome="Fio 2,5mm", unidade="M", estoque_atual=Decimal("7.5")))


def test_unidade_desconhecida_recusada(db: Session) -> None:
    _recusa(db, _produto(unidade="CX"), regra="ck_produtos_unidade_valida")


def test_a_prazo_sem_cliente_recusado(db: Session) -> None:
    _recusa(db, _venda(Vendedor(nome="Ana"), forma_pagamento="A_PRAZO"), regra="ck_vendas_a_prazo_exige_cliente")


def test_a_prazo_com_cliente_aceito(db: Session) -> None:
    cliente = Cliente(nome="João Pedreiro", telefone="92999990000")
    _gravar(db, _venda(Vendedor(nome="Ana"), forma_pagamento="A_PRAZO", cliente=cliente))


def test_venda_total_zero_recusada(db: Session) -> None:
    _recusa(db, _venda(Vendedor(nome="Ana"), total=Decimal("0")), regra="ck_vendas_total_positivo")


def test_saldo_negativo_recusado(db: Session) -> None:
    cliente = Cliente(nome="João", telefone="92999990000", saldo_devedor=Decimal("-0.01"))
    _recusa(db, cliente, regra="ck_clientes_saldo_nao_negativo")


def test_telefone_com_letras_recusado(db: Session) -> None:
    _recusa(db, Cliente(nome="João", telefone="(92) 9999-0000"), regra="ck_clientes_telefone_so_digitos")


def test_idempotency_key_duplicada_recusada(db: Session) -> None:
    ana = Vendedor(nome="Ana")
    _gravar(db, _venda(ana))
    _recusa(db, _venda(ana), regra="uq_vendas_idempotency_key")


def test_cpf_cnpj_duplicado_recusado_mas_nulos_permitidos(db: Session) -> None:
    _gravar(db, Cliente(nome="A", telefone="1"), Cliente(nome="B", telefone="2"))
    _gravar(db, Cliente(nome="C", telefone="3", cpf_cnpj="12345678900"))
    _recusa(db, Cliente(nome="D", telefone="4", cpf_cnpj="12345678900"), regra="uq_clientes_cpf_cnpj")


def test_item_quantidade_zero_recusada(db: Session) -> None:
    venda = _venda(Vendedor(nome="Ana"))
    item = ItemVenda(
        venda=venda,
        produto=_produto(),
        quantidade=Decimal("0"),
        preco_unitario=Decimal("38.00"),
        subtotal=Decimal("0"),
    )
    _recusa(db, item, regra="ck_itens_venda_quantidade_positiva")


def test_pagamento_zero_recusado(db: Session) -> None:
    pagamento = PagamentoFiado(
        cliente=Cliente(nome="João", telefone="1"), vendedor=Vendedor(nome="Ana"), valor=Decimal("0")
    )
    _recusa(db, pagamento, regra="ck_pagamentos_fiado_valor_positivo")


def test_movimentacao_tipo_invalido_recusado(db: Session) -> None:
    mov = MovimentacaoEstoque(
        produto=_produto(),
        vendedor=Vendedor(nome="Ana"),
        tipo="AJUSTE",
        quantidade=Decimal("1"),
        saldo_anterior=Decimal("20"),
        saldo_posterior=Decimal("21"),
    )
    _recusa(db, mov, regra="ck_movimentacoes_estoque_tipo_valido")


def test_venda_itens_em_ordem_de_id(db: Session) -> None:
    venda = _venda(Vendedor(nome="Ana"), total=Decimal("39.20"))
    tijolo = _produto(nome="Tijolo", unidade="UN", preco_venda=Decimal("1.20"))
    cimento = _produto()
    for produto, preco in ((cimento, "38.00"), (tijolo, "1.20")):
        venda.itens.append(
            ItemVenda(produto=produto, quantidade=Decimal("1"), preco_unitario=Decimal(preco), subtotal=Decimal(preco))
        )
    _gravar(db, venda)
    db.expire_all()
    recarregada = db.get(Venda, venda.id)
    assert [i.id for i in recarregada.itens] == sorted(i.id for i in recarregada.itens)
    assert recarregada.status == "CONCLUIDA"
    assert recarregada.criado_em is not None
