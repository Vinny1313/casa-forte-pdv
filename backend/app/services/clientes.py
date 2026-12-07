from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.errors import nao_encontrado
from app.models import Cliente
from app.schemas.cliente import ClienteAtualizar, ClienteCriar, so_digitos
from app.schemas.comum import id_existe_no_banco
from app.services.busca import escapar_like


def obter(db: Session, cliente_id: int) -> Cliente:
    cliente = db.get(Cliente, cliente_id) if id_existe_no_banco(cliente_id) else None
    if cliente is None:
        raise nao_encontrado("Cliente")
    return cliente


def listar(db: Session, q: str | None, com_debito: bool | None) -> list[Cliente]:
    consulta = select(Cliente).order_by(Cliente.nome, Cliente.id)
    if q:
        termo = f"%{escapar_like(q)}%"
        condicoes = [Cliente.nome.ilike(termo, escape="\\"), Cliente.telefone.ilike(termo, escape="\\")]
        digitos = so_digitos(q)
        if digitos:  # "(92) 98888" acha o telefone gravado como "92988887777"
            condicoes.append(Cliente.telefone.contains(digitos))
        consulta = consulta.where(or_(*condicoes))
    if com_debito is not None:
        consulta = consulta.where(Cliente.saldo_devedor > 0 if com_debito else Cliente.saldo_devedor == 0)
    return list(db.scalars(consulta))


def criar(db: Session, dados: ClienteCriar) -> Cliente:
    cliente = Cliente(**dados.model_dump())
    db.add(cliente)
    db.commit()
    return cliente


def atualizar(db: Session, cliente_id: int, dados: ClienteAtualizar) -> Cliente:
    cliente = obter(db, cliente_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        if valor is None and campo != "cpf_cnpj":  # só o CPF/CNPJ pode ser apagado
            continue
        setattr(cliente, campo, valor)
    db.commit()
    return cliente
