from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.vendedor import VendedorAtualizar, VendedorCriar, VendedorSaida
from app.services import vendedores

router = APIRouter(prefix="/vendedores", tags=["vendedores"])


@router.get("", response_model=list[VendedorSaida])
def listar(ativo: bool | None = None, db: Session = Depends(get_db)):
    return vendedores.listar(db, ativo)


@router.post("", response_model=VendedorSaida, status_code=201)
def criar(dados: VendedorCriar, db: Session = Depends(get_db)):
    return vendedores.criar(db, dados)


@router.put("/{vendedor_id}", response_model=VendedorSaida)
def atualizar(vendedor_id: int, dados: VendedorAtualizar, db: Session = Depends(get_db)):
    return vendedores.atualizar(db, vendedor_id, dados)
