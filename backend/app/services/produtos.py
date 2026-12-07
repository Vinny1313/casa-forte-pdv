from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.errors import nao_encontrado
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
    if "estoque_minimo" in campos:
        validar_quantidade(campos.get("nome", produto.nome), campos.get("unidade", produto.unidade), campos["estoque_minimo"])
    for campo, valor in campos.items():
        setattr(produto, campo, valor)
    db.commit()
    return produto


def registrar_entrada(db: Session, produto_id: int, quantidade: Decimal, vendedor_id: int) -> MovimentacaoEstoque:
    """§4.2: bloqueia a linha do produto, soma a quantidade e grava a ENTRADA com saldo anterior/posterior."""
    vendedor = obter_vendedor_ativo(db, vendedor_id)
    produto = obter(db, produto_id, bloquear=True)
    mov = _gravar_entrada(db, produto, quantidade, vendedor.id)
    db.commit()
    return mov


def movimentacoes(db: Session, produto_id: int) -> list[MovimentacaoEstoque]:
    obter(db, produto_id)
    consulta = (
        select(MovimentacaoEstoque)
        .options(joinedload(MovimentacaoEstoque.vendedor))
        .where(MovimentacaoEstoque.produto_id == produto_id)
        .order_by(MovimentacaoEstoque.criado_em.desc(), MovimentacaoEstoque.id.desc())
    )
    return list(db.scalars(consulta))
