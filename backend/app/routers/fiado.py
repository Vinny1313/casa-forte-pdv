from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.fiado import Devedor, PagamentoCriar, PagamentoSaida
from app.schemas.venda import VendedorResumo
from app.services import fiado

router = APIRouter(prefix="/fiado", tags=["fiado"])


@router.get("", response_model=list[Devedor])
def devedores(ordem: Literal["valor", "data"] = "valor", db: Session = Depends(get_db)):
    return fiado.listar_devedores(db, ordem)


@router.post("/pagamentos", response_model=PagamentoSaida, status_code=201)
def registrar_pagamento(dados: PagamentoCriar, db: Session = Depends(get_db)):
    pagamento = fiado.registrar_pagamento(db, dados.cliente_id, dados.valor, dados.vendedor_id)
    return PagamentoSaida(
        id=pagamento.id,
        cliente_id=pagamento.cliente_id,
        valor=pagamento.valor,
        vendedor=VendedorResumo.model_validate(pagamento.vendedor),
        criado_em=pagamento.criado_em,
        saldo_devedor=pagamento.cliente.saldo_devedor,
    )
