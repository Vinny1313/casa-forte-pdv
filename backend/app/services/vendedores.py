from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import ErroNegocio, nao_encontrado
from app.models import Vendedor
from app.schemas.comum import id_existe_no_banco
from app.schemas.vendedor import VendedorAtualizar, VendedorCriar


def obter_vendedor_ativo(db: Session, vendedor_id: int) -> Vendedor:
    """§4.0: venda, entrada, pagamento e cancelamento exigem um vendedor ativo."""
    vendedor = db.get(Vendedor, vendedor_id) if id_existe_no_banco(vendedor_id) else None
    if vendedor is None or not vendedor.ativo:
        raise ErroNegocio("VENDEDOR_INVALIDO", "Escolha um vendedor ativo no topo da tela.", 422)
    return vendedor


def listar(db: Session, ativo: bool | None) -> list[Vendedor]:
    consulta = select(Vendedor).order_by(Vendedor.nome, Vendedor.id)
    if ativo is not None:
        consulta = consulta.where(Vendedor.ativo == ativo)
    return list(db.scalars(consulta))


def criar(db: Session, dados: VendedorCriar) -> Vendedor:
    vendedor = Vendedor(nome=dados.nome)
    db.add(vendedor)
    db.commit()
    return vendedor


def atualizar(db: Session, vendedor_id: int, dados: VendedorAtualizar) -> Vendedor:
    vendedor = db.get(Vendedor, vendedor_id) if id_existe_no_banco(vendedor_id) else None
    if vendedor is None:
        raise nao_encontrado("Vendedor")
    for campo, valor in dados.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(vendedor, campo, valor)
    db.commit()
    return vendedor
