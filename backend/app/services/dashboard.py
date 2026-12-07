"""Resumo do dia (§6.1): o que o dono olha no fim do expediente."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Cliente, Produto, Venda
from app.services.tempo import dia_local, fim_do_dia, inicio_do_dia


@dataclass
class ResumoDia:
    data: date
    total_vendido: Decimal
    qtd_vendas: int
    total_a_receber: Decimal
    estoque_baixo: list[Produto]


def resumo_do_dia(db: Session, agora: datetime) -> ResumoDia:
    """"Hoje" é o dia de agora em TZ_LOJA (Manaus). Só vendas CONCLUIDA entram no total."""
    hoje = dia_local(agora)
    total, quantidade = db.execute(
        select(func.coalesce(func.sum(Venda.total), 0), func.count(Venda.id)).where(
            Venda.status == "CONCLUIDA",
            Venda.criado_em >= inicio_do_dia(hoje),
            Venda.criado_em < fim_do_dia(hoje),
        )
    ).one()
    a_receber = db.scalar(select(func.coalesce(func.sum(Cliente.saldo_devedor), 0)))
    baixos = db.scalars(
        select(Produto)
        .where(Produto.ativo.is_(True), Produto.estoque_atual <= Produto.estoque_minimo)
        .order_by(Produto.nome, Produto.id)
    ).all()
    return ResumoDia(
        data=hoje,
        total_vendido=Decimal(total).quantize(Decimal("0.01")),
        qtd_vendas=quantidade,
        total_a_receber=Decimal(a_receber).quantize(Decimal("0.01")),
        estoque_baixo=list(baixos),
    )
