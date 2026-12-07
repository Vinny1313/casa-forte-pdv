"""Venda e cancelamento: as duas operações que mexem em estoque e saldo ao mesmo tempo.

Ordem de bloqueio fixa (§7.1), para nunca dar deadlock: venda → produtos por id crescente → cliente.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.errors import ErroNegocio, nao_encontrado
from app.models import ItemVenda, MovimentacaoEstoque, Produto, Venda
from app.schemas.comum import id_existe_no_banco
from app.schemas.venda import VendaCriar
from app.services import clientes
from app.services.numeros import arredondar_dinheiro, formatar_qtd, validar_quantidade
from app.services.tempo import fim_do_dia, inicio_do_dia
from app.services.vendedores import obter_vendedor_ativo

_DETALHE = (
    joinedload(Venda.vendedor),
    joinedload(Venda.cliente),
    joinedload(Venda.cancelador),
    selectinload(Venda.itens).joinedload(ItemVenda.produto),
)


@dataclass
class ResultadoVenda:
    venda: Venda
    abaixo_do_minimo: list[Produto]
    nova: bool


def _por_chave(db: Session, chave: UUID) -> Venda | None:
    consulta = select(Venda).options(*_DETALHE).where(Venda.idempotency_key == str(chave))
    return db.scalar(consulta.execution_options(populate_existing=True))


def obter(db: Session, venda_id: int, *, bloquear: bool = False) -> Venda:
    if not id_existe_no_banco(venda_id):
        raise ErroNegocio("NAO_ENCONTRADO", "Venda não encontrada.", 404)
    consulta = select(Venda).where(Venda.id == venda_id).execution_options(populate_existing=True)
    if bloquear:
        consulta = consulta.with_for_update(of=Venda)
    else:
        consulta = consulta.options(*_DETALHE)
    venda = db.scalar(consulta)
    if venda is None:
        raise ErroNegocio("NAO_ENCONTRADO", "Venda não encontrada.", 404)
    return venda


def _bloquear_produtos(db: Session, ids: list[int]) -> dict[int, Produto]:
    """SELECT ... ORDER BY id FOR UPDATE, relendo o saldo mesmo que o produto já esteja na sessão."""
    consulta = (
        select(Produto)
        .where(Produto.id.in_(ids))
        .order_by(Produto.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    produtos = {p.id: p for p in db.scalars(consulta)}
    if len(produtos) != len(set(ids)):
        raise nao_encontrado("Produto")
    return produtos


def _mover_estoque(db, produto: Produto, tipo: str, quantidade: Decimal, vendedor_id: int, venda_id: int) -> None:
    anterior = produto.estoque_atual
    produto.estoque_atual = anterior - quantidade if tipo == "SAIDA_VENDA" else anterior + quantidade
    db.add(
        MovimentacaoEstoque(
            produto=produto,
            tipo=tipo,
            quantidade=quantidade,
            saldo_anterior=anterior,
            saldo_posterior=produto.estoque_atual,
            vendedor_id=vendedor_id,
            venda_id=venda_id,
        )
    )


def criar_venda(db: Session, dados: VendaCriar, chave: UUID) -> ResultadoVenda:
    """§4.1, numa transação só. Mesma chave → devolve a venda já criada (nova=False)."""
    existente = _por_chave(db, chave)
    if existente is not None:
        return ResultadoVenda(existente, [], nova=False)

    vendedor = obter_vendedor_ativo(db, dados.vendedor_id)
    a_prazo = dados.forma_pagamento == "A_PRAZO"
    if a_prazo and dados.cliente_id is None:
        raise ErroNegocio("CLIENTE_OBRIGATORIO", "Venda a prazo exige um cliente.", 422)

    # Mesmo produto em duas linhas: soma antes de validar o estoque (e vira um item só).
    quantidades: dict[int, Decimal] = {}
    for item in dados.itens:
        quantidades[item.produto_id] = quantidades.get(item.produto_id, Decimal("0")) + item.quantidade

    produtos = _bloquear_produtos(db, list(quantidades))

    # Enquanto este pedido esperava os produtos, outro com a mesma chave pode ter confirmado.
    existente = _por_chave(db, chave)
    if existente is not None:
        return ResultadoVenda(existente, [], nova=False)

    subtotais: dict[int, Decimal] = {}
    for produto_id, quantidade in quantidades.items():
        produto = produtos[produto_id]
        if not produto.ativo:
            raise ErroNegocio("PRODUTO_INATIVO", f"{produto.nome} está inativo e não pode ser vendido.")
        validar_quantidade(produto.nome, produto.unidade, quantidade)
        if quantidade > produto.estoque_atual:
            raise ErroNegocio(
                "ESTOQUE_INSUFICIENTE",
                f"Estoque insuficiente: {produto.nome} — pedido {formatar_qtd(quantidade)}, "
                f"disponível {formatar_qtd(produto.estoque_atual)}.",
            )
        subtotal = arredondar_dinheiro(quantidade * produto.preco_venda)
        if subtotal <= 0:
            raise ErroNegocio(
                "ENTRADA_INVALIDA",
                f"{produto.nome}: a quantidade dá menos de R$ 0,01. Aumente a quantidade.",
                422,
            )
        subtotais[produto_id] = subtotal

    cliente = None
    if dados.cliente_id is not None:
        # Bloqueia mesmo à vista: o saldo_devedor_apos do comprovante não pode ser lido no meio de um pagamento.
        cliente = clientes.obter(db, dados.cliente_id, bloquear=True)

    total = sum(subtotais.values(), Decimal("0"))
    venda = Venda(
        idempotency_key=str(chave),
        vendedor=vendedor,
        cliente=cliente,
        forma_pagamento=dados.forma_pagamento,
        total=total,
        # clock_timestamp, não now(): o horário de quando o saldo mudou (depois dos bloqueios), para o extrato
        # seguir a ordem real mesmo com transações abertas antes.
        criado_em=func.clock_timestamp(),
    )
    for produto_id, quantidade in quantidades.items():
        produto = produtos[produto_id]
        venda.itens.append(
            ItemVenda(
                produto=produto,
                unidade=produto.unidade,
                quantidade=quantidade,
                preco_unitario=produto.preco_venda,  # RN08: preço congelado
                subtotal=subtotais[produto_id],
            )
        )
    if a_prazo:
        cliente.saldo_devedor += total  # RN05
    if cliente is not None:
        venda.saldo_devedor_apos = cliente.saldo_devedor

    try:
        # O INSERT da venda acontece no flush: é ali que a chave repetida aparece (o banco espera a outra
        # transação confirmar e então recusa). Por isso flush e commit ficam dentro do mesmo try.
        db.add(venda)
        db.flush()
        for produto_id, quantidade in quantidades.items():
            _mover_estoque(db, produtos[produto_id], "SAIDA_VENDA", quantidade, vendedor.id, venda.id)  # RN02
        db.commit()
    except IntegrityError as erro:
        regra = getattr(getattr(erro.orig, "diag", None), "constraint_name", None)
        db.rollback()
        existente = _por_chave(db, chave) if regra == "uq_vendas_idempotency_key" else None
        if existente is None:
            raise
        return ResultadoVenda(existente, [], nova=False)

    abaixo = [p for p in produtos.values() if p.estoque_atual <= p.estoque_minimo]
    return ResultadoVenda(venda, sorted(abaixo, key=lambda p: p.nome), nova=True)


def _validar_periodo(de: date | None, ate: date | None) -> None:
    # 31/12/9999 não tem "dia seguinte" (fim_do_dia estouraria): vira 422 em vez de erro interno.
    if date.max in (de, ate):
        raise ErroNegocio("ENTRADA_INVALIDA", "Data fora do calendário aceito.", 422)
    if de is not None and ate is not None and de > ate:
        raise ErroNegocio("ENTRADA_INVALIDA", "A data inicial não pode ser depois da data final.", 422)


def listar(
    db: Session,
    de: date | None,
    ate: date | None,
    forma: str | None,
    status: str | None,
    limite: int | None = None,
) -> list[Venda]:
    _validar_periodo(de, ate)
    consulta = (
        select(Venda)
        .options(joinedload(Venda.vendedor), joinedload(Venda.cliente))
        .order_by(Venda.criado_em.desc(), Venda.id.desc())
    )
    if de is not None:
        consulta = consulta.where(Venda.criado_em >= inicio_do_dia(de))
    if ate is not None:
        consulta = consulta.where(Venda.criado_em < fim_do_dia(ate))
    if forma is not None:
        consulta = consulta.where(Venda.forma_pagamento == forma)
    if status is not None:
        consulta = consulta.where(Venda.status == status)
    if limite is not None:
        consulta = consulta.limit(limite)
    return list(db.scalars(consulta))



def cancelar_venda(db: Session, venda_id: int, vendedor_id: int, motivo: str) -> Venda:
    """§4.4 (RN10): devolve o estoque e, se a prazo, abate o débito. Bloqueio: venda → produtos → cliente."""
    vendedor = obter_vendedor_ativo(db, vendedor_id)
    venda = obter(db, venda_id, bloquear=True)
    if venda.status == "CANCELADA":  # duplo clique ou duas abas: o segundo pedido espera o bloqueio e cai aqui
        raise ErroNegocio("VENDA_JA_CANCELADA", "Esta venda já foi cancelada.")

    itens = list(db.scalars(select(ItemVenda).where(ItemVenda.venda_id == venda.id).order_by(ItemVenda.id)))
    produtos = _bloquear_produtos(db, [item.produto_id for item in itens])

    cliente = None
    if venda.forma_pagamento == "A_PRAZO":
        cliente = clientes.obter(db, venda.cliente_id, bloquear=True)
        if cliente.saldo_devedor < venda.total:
            # Pagamentos abatem o saldo total, sem vínculo com a venda: saldo menor = já pagou parte dela.
            raise ErroNegocio(
                "CANCELAMENTO_BLOQUEADO",
                "Cliente já pagou parte deste valor. Registre a devolução manualmente.",
            )

    for item in itens:
        produto = produtos[item.produto_id]
        devolvido = produto.estoque_atual + item.quantidade
        if produto.unidade in ("UN", "SACO") and devolvido != devolvido.to_integral_value():
            raise ErroNegocio(
                "CANCELAMENTO_BLOQUEADO",
                f"{produto.nome} era vendido em {item.unidade} e agora é em {produto.unidade}: "
                f"devolver {formatar_qtd(item.quantidade)} deixaria o estoque fracionado. "
                f"Volte a unidade para {item.unidade} para cancelar.",
            )
    for item in itens:
        _mover_estoque(db, produtos[item.produto_id], "ESTORNO_CANCELAMENTO", item.quantidade, vendedor.id, venda.id)
    if cliente is not None:
        cliente.saldo_devedor -= venda.total

    venda.status = "CANCELADA"
    venda.cancelada_em = func.clock_timestamp()  # horário depois dos bloqueios (ver criar_venda)
    venda.cancelada_por = vendedor.id
    venda.motivo_cancelamento = motivo
    db.commit()
    return obter(db, venda.id)
