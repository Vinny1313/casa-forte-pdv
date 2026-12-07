"""Contas a receber (§4.3): devedores, pagamento e extrato do cliente."""

from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.errors import ErroNegocio, regra_violada
from app.models import Cliente, ItemVenda, PagamentoFiado, Venda
from app.schemas.fiado import Devedor, ItemResumo, Lancamento
from app.services import clientes
from app.services.numeros import formatar_reais
from app.services.vendedores import obter_vendedor_ativo


def _pagamento_por_chave(db: Session, chave: UUID | None) -> PagamentoFiado | None:
    if chave is None:
        return None
    consulta = (
        select(PagamentoFiado)
        .options(joinedload(PagamentoFiado.vendedor), joinedload(PagamentoFiado.cliente))
        .where(PagamentoFiado.idempotency_key == str(chave))
        .execution_options(populate_existing=True)
    )
    return db.scalar(consulta)


def registrar_pagamento(
    db: Session, cliente_id: int, valor: Decimal, vendedor_id: int, chave: UUID | None = None
) -> tuple[PagamentoFiado, bool]:
    """RN06: bloqueia o cliente e recusa pagamento acima do saldo devedor.

    Com chave: a mesma chave devolve o pagamento já gravado (nova=False) em vez de abater de novo.
    """
    existente = _pagamento_por_chave(db, chave)
    if existente is not None:
        return existente, False
    vendedor = obter_vendedor_ativo(db, vendedor_id)
    cliente = clientes.obter(db, cliente_id, bloquear=True)
    existente = _pagamento_por_chave(db, chave)  # outro pedido com a mesma chave pode ter confirmado na espera
    if existente is not None:
        return existente, False
    if valor > cliente.saldo_devedor:
        raise ErroNegocio(
            "PAGAMENTO_MAIOR_QUE_SALDO",
            f"Pagamento de {formatar_reais(valor)} maior que o saldo devedor de {formatar_reais(cliente.saldo_devedor)}",
        )
    # clock_timestamp: horário depois do bloqueio do cliente, para o extrato seguir a ordem real.
    pagamento = PagamentoFiado(
        cliente=cliente,
        vendedor=vendedor,
        valor=valor,
        criado_em=func.clock_timestamp(),
        idempotency_key=str(chave) if chave else None,
    )
    cliente.saldo_devedor -= valor
    db.add(pagamento)
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        if regra_violada(erro) != "uq_pagamentos_fiado_idempotency_key":
            raise
        return _pagamento_por_chave(db, chave), False
    return pagamento, True


def listar_devedores(db: Session, ordem: Literal["valor", "data"] = "valor", limite: int | None = None) -> list[Devedor]:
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
    if limite is not None:
        consulta = consulta.limit(limite)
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
