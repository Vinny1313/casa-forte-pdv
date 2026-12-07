"""Contas a receber (§4.3): devedores, pagamento e extrato do cliente."""

from decimal import Decimal
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.errors import ErroNegocio
from app.models import Cliente, ItemVenda, PagamentoFiado, Venda
from app.schemas.fiado import Devedor, ItemResumo, Lancamento
from app.services import clientes
from app.services.numeros import formatar_reais
from app.services.vendedores import obter_vendedor_ativo


def registrar_pagamento(db: Session, cliente_id: int, valor: Decimal, vendedor_id: int) -> PagamentoFiado:
    """RN06: bloqueia o cliente e recusa pagamento acima do saldo devedor."""
    vendedor = obter_vendedor_ativo(db, vendedor_id)
    cliente = clientes.obter(db, cliente_id, bloquear=True)
    if valor > cliente.saldo_devedor:
        raise ErroNegocio(
            "PAGAMENTO_MAIOR_QUE_SALDO",
            f"Pagamento de {formatar_reais(valor)} maior que o saldo devedor de {formatar_reais(cliente.saldo_devedor)}",
        )
    # clock_timestamp: horário depois do bloqueio do cliente, para o extrato seguir a ordem real.
    pagamento = PagamentoFiado(cliente=cliente, vendedor=vendedor, valor=valor, criado_em=func.clock_timestamp())
    cliente.saldo_devedor -= valor
    db.add(pagamento)
    db.commit()
    return pagamento


def listar_devedores(db: Session, ordem: Literal["valor", "data"] = "valor") -> list[Devedor]:
    """Clientes com saldo > 0. "valor": maior dívida primeiro; "data": compra mais antiga primeiro."""
    ultima_compra = (
        select(func.max(Venda.criado_em))
        .where(Venda.cliente_id == Cliente.id, Venda.forma_pagamento == "A_PRAZO", Venda.status == "CONCLUIDA")
        .scalar_subquery()
    )
    ultimo_pagamento = select(func.max(PagamentoFiado.criado_em)).where(PagamentoFiado.cliente_id == Cliente.id).scalar_subquery()
    consulta = select(Cliente, ultima_compra.label("ultima_compra"), ultimo_pagamento.label("ultimo_pagamento")).where(
        Cliente.saldo_devedor > 0
    )
    if ordem == "data":
        consulta = consulta.order_by(ultima_compra.asc().nulls_last(), Cliente.nome, Cliente.id)
    else:
        consulta = consulta.order_by(Cliente.saldo_devedor.desc(), Cliente.nome, Cliente.id)
    return [
        Devedor(
            cliente_id=c.id,
            nome=c.nome,
            telefone=c.telefone,
            saldo_devedor=c.saldo_devedor,
            ultima_compra=compra,
            ultimo_pagamento=pago,
        )
        for c, compra, pago in db.execute(consulta)
    ]


def extrato_cliente(db: Session, cliente_id: int) -> list[Lancamento]:
    """Ordem cronológica: cada venda a prazo com os materiais, cada pagamento, cada cancelamento e o saldo após."""
    clientes.obter(db, cliente_id)
    vendas = db.scalars(
        select(Venda)
        .options(
            joinedload(Venda.vendedor),
            joinedload(Venda.cancelador),
            selectinload(Venda.itens).joinedload(ItemVenda.produto),
        )
        .where(Venda.cliente_id == cliente_id, Venda.forma_pagamento == "A_PRAZO")
    ).all()
    pagamentos = db.scalars(
        select(PagamentoFiado).options(joinedload(PagamentoFiado.vendedor)).where(PagamentoFiado.cliente_id == cliente_id)
    ).all()

    # (data, desempate, id, tipo, venda_id, descrição, itens, valor)
    eventos = []
    for v in vendas:
        itens = [ItemResumo.model_validate(i) for i in v.itens]
        eventos.append((v.criado_em, 0, v.id, "VENDA", v.id, f"Venda #{v.id} a prazo, vendedor {v.vendedor.nome}", itens, v.total))
        if v.status == "CANCELADA":
            descricao = f"Cancelamento da venda #{v.id} por {v.cancelador.nome}: {v.motivo_cancelamento}"
            eventos.append((v.cancelada_em, 2, v.id, "CANCELAMENTO", v.id, descricao, [], -v.total))
    for p in pagamentos:
        eventos.append((p.criado_em, 1, p.id, "PAGAMENTO", None, f"Pagamento recebido por {p.vendedor.nome}", [], -p.valor))
    eventos.sort(key=lambda e: e[:3])

    saldo = Decimal("0.00")
    extrato = []
    for data, _, _, tipo, venda_id, descricao, itens, valor in eventos:
        saldo += valor
        extrato.append(
            Lancamento(data=data, tipo=tipo, venda_id=venda_id, descricao=descricao, itens=itens, valor=valor, saldo_apos=saldo)
        )
    return extrato
