from datetime import UTC, date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.venda import ProdutoAbaixoDoMinimo
from app.services.dashboard import resumo_do_dia

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


class ResumoDiaSaida(BaseModel):
    data: date
    total_vendido: Decimal
    qtd_vendas: int
    total_a_receber: Decimal
    estoque_baixo: list[ProdutoAbaixoDoMinimo]


@router.get("", response_model=ResumoDiaSaida)
def resumo(db: Session = Depends(get_db)):
    r = resumo_do_dia(db, datetime.now(UTC))
    return ResumoDiaSaida(
        data=r.data,
        total_vendido=r.total_vendido,
        qtd_vendas=r.qtd_vendas,
        total_a_receber=r.total_a_receber,
        estoque_baixo=[ProdutoAbaixoDoMinimo.model_validate(p) for p in r.estoque_baixo],
    )
