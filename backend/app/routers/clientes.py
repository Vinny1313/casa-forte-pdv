from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.comum import SEM_BYTE_NULO
from app.schemas.cliente import ClienteAtualizar, ClienteCriar, ClienteSaida
from app.schemas.fiado import Lancamento
from app.services import clientes, fiado

router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.get("", response_model=list[ClienteSaida])
def listar(
    q: Annotated[str | None, Query(max_length=100, pattern=SEM_BYTE_NULO)] = None,
    com_debito: bool | None = None,
    db: Session = Depends(get_db),
):
    return clientes.listar(db, q, com_debito)


@router.post("", response_model=ClienteSaida, status_code=201)
def criar(dados: ClienteCriar, db: Session = Depends(get_db)):
    return clientes.criar(db, dados)


@router.get("/{cliente_id}", response_model=ClienteSaida)
def detalhe(cliente_id: int, db: Session = Depends(get_db)):
    """Cabeçalho do extrato do cliente (nome, telefone e saldo)."""
    return clientes.obter(db, cliente_id)


@router.put("/{cliente_id}", response_model=ClienteSaida)
def atualizar(cliente_id: int, dados: ClienteAtualizar, db: Session = Depends(get_db)):
    return clientes.atualizar(db, cliente_id, dados)


@router.get("/{cliente_id}/extrato", response_model=list[Lancamento])
def extrato(cliente_id: int, db: Session = Depends(get_db)):
    return fiado.extrato_cliente(db, cliente_id)
