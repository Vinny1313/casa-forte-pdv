from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.venda import (
    CancelamentoCriar,
    FormaPagamento,
    ProdutoAbaixoDoMinimo,
    StatusVenda,
    VendaCriada,
    VendaCriar,
    VendaResumo,
    VendaSaida,
)
from app.services import vendas

router = APIRouter(prefix="/vendas", tags=["vendas"])


@router.post("", response_model=VendaCriada, status_code=201)
def criar(
    dados: VendaCriar,
    response: Response,
    chave: Annotated[UUID, Header(alias="Idempotency-Key")],
    db: Session = Depends(get_db),
):
    """201 na venda nova; 200 com a mesma venda quando a chave já foi usada (§7.2)."""
    resultado = vendas.criar_venda(db, dados, chave)
    if not resultado.nova:
        response.status_code = 200
    saida = VendaSaida.model_validate(resultado.venda).model_dump()
    abaixo = [ProdutoAbaixoDoMinimo.model_validate(p) for p in resultado.abaixo_do_minimo]
    return VendaCriada(**saida, abaixo_do_minimo=abaixo)


@router.get("", response_model=list[VendaResumo])
def listar(
    de: date | None = None,
    ate: date | None = None,
    forma: FormaPagamento | None = None,
    status: StatusVenda | None = None,
    limite: Annotated[int, Query(ge=1, le=1000)] = 500,
    db: Session = Depends(get_db),
):
    """Histórico, mais recente primeiro. de/ate são dias da loja (fuso TZ_LOJA).

    Sem filtro, traz as 500 mais recentes: o histórico de anos não vai inteiro a cada visita.
    """
    return vendas.listar(db, de, ate, forma, status, limite)


@router.get("/{venda_id}", response_model=VendaSaida)
def detalhe(venda_id: int, db: Session = Depends(get_db)):
    return vendas.obter(db, venda_id)


@router.post("/{venda_id}/cancelar", response_model=VendaSaida)
def cancelar(venda_id: int, dados: CancelamentoCriar, db: Session = Depends(get_db)):
    return vendas.cancelar_venda(db, venda_id, dados.vendedor_id, dados.motivo)
