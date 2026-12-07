from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.comum import SEM_BYTE_NULO
from app.schemas.cliente import ClienteAtualizar, ClienteCriar, ClienteSaida
from app.services import clientes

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


@router.put("/{cliente_id}", response_model=ClienteSaida)
def atualizar(cliente_id: int, dados: ClienteAtualizar, db: Session = Depends(get_db)):
    return clientes.atualizar(db, cliente_id, dados)
