from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.comum import SEM_BYTE_NULO
from app.schemas.produto import EntradaEstoque, MovimentacaoSaida, ProdutoAtualizar, ProdutoCriar, ProdutoSaida
from app.services import produtos

router = APIRouter(prefix="/produtos", tags=["produtos"])


@router.get("", response_model=list[ProdutoSaida])
def listar(
    q: Annotated[str | None, Query(max_length=100, pattern=SEM_BYTE_NULO)] = None,
    estoque_baixo: bool | None = None,
    ativo: bool | None = None,
    db: Session = Depends(get_db),
):
    return produtos.listar(db, q, estoque_baixo, ativo)


@router.post("", response_model=ProdutoSaida, status_code=201)
def criar(dados: ProdutoCriar, db: Session = Depends(get_db)):
    return produtos.criar(db, dados)


@router.put("/{produto_id}", response_model=ProdutoSaida)
def atualizar(produto_id: int, dados: ProdutoAtualizar, db: Session = Depends(get_db)):
    return produtos.atualizar(db, produto_id, dados)


@router.post("/{produto_id}/entradas", response_model=MovimentacaoSaida, status_code=201)
def registrar_entrada(produto_id: int, dados: EntradaEstoque, db: Session = Depends(get_db)):
    return produtos.registrar_entrada(db, produto_id, dados.quantidade, dados.vendedor_id)


@router.get("/{produto_id}/movimentacoes", response_model=list[MovimentacaoSaida])
def movimentacoes(produto_id: int, db: Session = Depends(get_db)):
    return produtos.movimentacoes(db, produto_id)
