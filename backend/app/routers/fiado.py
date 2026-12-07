from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.fiado import Devedor, PagamentoCriar, PagamentoSaida
from app.schemas.venda import VendedorResumo
from app.services import fiado

router = APIRouter(prefix="/fiado", tags=["fiado"])


@router.get("", response_model=list[Devedor])
def devedores(
    ordem: Literal["valor", "data"] = "valor",
    limite: Annotated[int | None, Query(ge=1, le=1000)] = None,
    db: Session = Depends(get_db),
):
    return fiado.listar_devedores(db, ordem, limite)


@router.post("/pagamentos", response_model=PagamentoSaida, status_code=201)
def registrar_pagamento(
    dados: PagamentoCriar,
    response: Response,
    chave: Annotated[UUID | None, Header(alias="Idempotency-Key")] = None,
    db: Session = Depends(get_db),
):
    """201 no pagamento novo; 200 com o mesmo pagamento quando a chave já foi usada (clique repetido)."""
    pagamento, novo = fiado.registrar_pagamento(db, dados.cliente_id, dados.valor, dados.vendedor_id, chave)
    if not novo:
        response.status_code = 200
    return PagamentoSaida(
        id=pagamento.id,
        cliente_id=pagamento.cliente_id,
        valor=pagamento.valor,
        vendedor=VendedorResumo.model_validate(pagamento.vendedor),
        criado_em=pagamento.criado_em,
        saldo_devedor=pagamento.cliente.saldo_devedor,
    )
