from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.errors import nao_encontrado, regra_violada
from app.models import MovimentacaoEstoque, Produto
from app.schemas.comum import id_existe_no_banco
from app.schemas.produto import ProdutoAtualizar, ProdutoCriar
from app.services.busca import escapar_like
from app.services.numeros import validar_quantidade
from app.services.vendedores import obter_vendedor_ativo


def obter(db: Session, produto_id: int, *, bloquear: bool = False) -> Produto:
    if not id_existe_no_banco(produto_id):
        raise nao_encontrado("Produto")
    consulta = select(Produto).where(Produto.id == produto_id)
    if bloquear:
        # populate_existing: se o produto já estava na sessão, recarrega o saldo lido sob o bloqueio.
        consulta = consulta.with_for_update().execution_options(populate_existing=True)
    produto = db.scalar(consulta)
    if produto is None:
        raise nao_encontrado("Produto")
    return produto


def listar(db: Session, q: str | None, estoque_baixo: bool | None, ativo: bool | None) -> list[Produto]:
    consulta = select(Produto).order_by(Produto.nome, Produto.id)
    if q:
        consulta = consulta.where(Produto.nome.ilike(f"%{escapar_like(q)}%", escape="\\"))
    if estoque_baixo is not None:
        baixo = Produto.estoque_atual <= Produto.estoque_minimo
        consulta = consulta.where(baixo if estoque_baixo else ~baixo)
    if ativo is not None:
        consulta = consulta.where(Produto.ativo == ativo)
    return list(db.scalars(consulta))


def _gravar_entrada(db: Session, produto: Produto, quantidade: Decimal, vendedor_id: int) -> MovimentacaoEstoque:
    validar_quantidade(produto.nome, produto.unidade, quantidade)
    anterior = produto.estoque_atual
    produto.estoque_atual = anterior + quantidade
    mov = MovimentacaoEstoque(
        produto=produto,
        tipo="ENTRADA",
        quantidade=quantidade,
        saldo_anterior=anterior,
        saldo_posterior=produto.estoque_atual,
        vendedor_id=vendedor_id,
    )
    db.add(mov)
    return mov


def criar(db: Session, dados: ProdutoCriar) -> Produto:
    validar_quantidade(dados.nome, dados.unidade, dados.estoque_minimo)
    produto = Produto(
        nome=dados.nome,
        unidade=dados.unidade,
        preco_venda=dados.preco_venda,
        estoque_minimo=dados.estoque_minimo,
        estoque_atual=Decimal("0.000"),
        imagem=dados.imagem,
    )
    db.add(produto)
    if dados.estoque_inicial > 0:
        # Estoque inicial também entra no extrato, para o histórico fechar com o saldo.
        vendedor = obter_vendedor_ativo(db, dados.vendedor_id or 0)
        _gravar_entrada(db, produto, dados.estoque_inicial, vendedor.id)
    db.commit()
    return produto


def atualizar(db: Session, produto_id: int, dados: ProdutoAtualizar) -> Produto:
    produto = obter(db, produto_id, bloquear=True)
    campos = dados.model_dump(exclude_unset=True, exclude_none=True)
    if "imagem" in dados.model_fields_set and dados.imagem is None:
        campos["imagem"] = None  # "imagem": null tira a foto; não mandar o campo mantém
    if "estoque_minimo" in campos:
        validar_quantidade(campos.get("nome", produto.nome), campos.get("unidade", produto.unidade), campos["estoque_minimo"])
    for campo, valor in campos.items():
        setattr(produto, campo, valor)
    db.commit()
    return produto


def _entrada_por_chave(db: Session, chave: UUID | None) -> MovimentacaoEstoque | None:
    if chave is None:
        return None
    consulta = (
        select(MovimentacaoEstoque)
        .options(joinedload(MovimentacaoEstoque.vendedor))
        .where(MovimentacaoEstoque.idempotency_key == str(chave))
        .execution_options(populate_existing=True)
    )
    return db.scalar(consulta)


def registrar_entrada(
    db: Session, produto_id: int, quantidade: Decimal, vendedor_id: int, chave: UUID | None = None
) -> tuple[MovimentacaoEstoque, bool]:
    """§4.2: bloqueia a linha do produto, soma a quantidade e grava a ENTRADA com saldo anterior/posterior.

    Com chave: a mesma chave devolve a entrada já gravada (nova=False) em vez de somar de novo.
    """
    existente = _entrada_por_chave(db, chave)
    if existente is not None:
        return existente, False
    vendedor = obter_vendedor_ativo(db, vendedor_id)
    produto = obter(db, produto_id, bloquear=True)
    existente = _entrada_por_chave(db, chave)  # outro pedido com a mesma chave pode ter confirmado na espera
    if existente is not None:
        return existente, False
    mov = _gravar_entrada(db, produto, quantidade, vendedor.id)
    mov.idempotency_key = str(chave) if chave else None
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        if regra_violada(erro) != "uq_movimentacoes_estoque_idempotency_key":
            raise
        return _entrada_por_chave(db, chave), False
    return mov, True


def movimentacoes(db: Session, produto_id: int) -> list[MovimentacaoEstoque]:
    obter(db, produto_id)
    consulta = (
        select(MovimentacaoEstoque)
        .options(joinedload(MovimentacaoEstoque.vendedor))
        .where(MovimentacaoEstoque.produto_id == produto_id)
        .order_by(MovimentacaoEstoque.criado_em.desc(), MovimentacaoEstoque.id.desc())
    )
    return list(db.scalars(consulta))
