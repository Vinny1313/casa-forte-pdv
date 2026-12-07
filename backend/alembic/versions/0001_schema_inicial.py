"""Schema inicial: 7 tabelas com as constraints das regras críticas (§3.2) e os índices da §3.4.

Revision ID: 0001
Revises:
Create Date: 2026-12-07 03:39:10.315897
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('clientes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('telefone', sa.String(length=20), nullable=False),
    sa.Column('cpf_cnpj', sa.String(length=14), nullable=True),
    sa.Column('saldo_devedor', sa.Numeric(precision=10, scale=2), server_default='0', nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("telefone ~ '^[0-9]+$'", name=op.f('ck_clientes_telefone_so_digitos')),
    sa.CheckConstraint("cpf_cnpj ~ '^([0-9]{11}|[0-9]{14})$'", name=op.f('ck_clientes_cpf_cnpj_formato')),
    sa.CheckConstraint('saldo_devedor >= 0', name=op.f('ck_clientes_saldo_nao_negativo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_clientes'))
    )
    op.create_index('uq_clientes_cpf_cnpj', 'clientes', ['cpf_cnpj'], unique=True, postgresql_where=sa.text('cpf_cnpj IS NOT NULL'))
    op.create_table('produtos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('unidade', sa.String(length=4), nullable=False),
    sa.Column('preco_venda', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('estoque_atual', sa.Numeric(precision=10, scale=3), server_default='0', nullable=False),
    sa.Column('estoque_minimo', sa.Numeric(precision=10, scale=3), server_default='0', nullable=False),
    sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("unidade IN ('UN','KG','M','SACO')", name=op.f('ck_produtos_unidade_valida')),
    sa.CheckConstraint("unidade NOT IN ('UN','SACO') OR (estoque_atual = trunc(estoque_atual) AND estoque_minimo = trunc(estoque_minimo))", name=op.f('ck_produtos_inteiro_por_unidade')),
    sa.CheckConstraint('estoque_atual >= 0', name=op.f('ck_produtos_estoque_nao_negativo')),
    sa.CheckConstraint('estoque_minimo >= 0', name=op.f('ck_produtos_minimo_nao_negativo')),
    sa.CheckConstraint('preco_venda > 0', name=op.f('ck_produtos_preco_positivo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_produtos'))
    )
    op.create_table('vendedores',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=False),
    sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vendedores'))
    )
    op.create_table('pagamentos_fiado',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('cliente_id', sa.Integer(), nullable=False),
    sa.Column('vendedor_id', sa.Integer(), nullable=False),
    sa.Column('valor', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('valor > 0', name=op.f('ck_pagamentos_fiado_valor_positivo')),
    sa.ForeignKeyConstraint(['cliente_id'], ['clientes.id'], name=op.f('fk_pagamentos_fiado_cliente_id_clientes')),
    sa.ForeignKeyConstraint(['vendedor_id'], ['vendedores.id'], name=op.f('fk_pagamentos_fiado_vendedor_id_vendedores')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pagamentos_fiado'))
    )
    op.create_index(op.f('ix_pagamentos_fiado_cliente_id'), 'pagamentos_fiado', ['cliente_id'], unique=False)
    op.create_table('vendas',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('idempotency_key', sa.String(length=64), nullable=False),
    sa.Column('vendedor_id', sa.Integer(), nullable=False),
    sa.Column('cliente_id', sa.Integer(), nullable=True),
    sa.Column('forma_pagamento', sa.String(length=10), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='CONCLUIDA', nullable=False),
    sa.Column('total', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('cancelada_em', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelada_por', sa.Integer(), nullable=True),
    sa.Column('motivo_cancelamento', sa.Text(), nullable=True),
    sa.CheckConstraint("forma_pagamento <> 'A_PRAZO' OR cliente_id IS NOT NULL", name=op.f('ck_vendas_a_prazo_exige_cliente')),
    sa.CheckConstraint("(status = 'CONCLUIDA' AND cancelada_em IS NULL AND cancelada_por IS NULL AND motivo_cancelamento IS NULL) OR (status = 'CANCELADA' AND cancelada_em IS NOT NULL AND cancelada_por IS NOT NULL AND char_length(trim(motivo_cancelamento)) > 0)", name=op.f('ck_vendas_cancelamento_auditado')),
    sa.CheckConstraint("forma_pagamento IN ('A_VISTA','A_PRAZO')", name=op.f('ck_vendas_forma_pagamento_valida')),
    sa.CheckConstraint("status IN ('CONCLUIDA','CANCELADA')", name=op.f('ck_vendas_status_valido')),
    sa.CheckConstraint('total > 0', name=op.f('ck_vendas_total_positivo')),
    sa.ForeignKeyConstraint(['cancelada_por'], ['vendedores.id'], name=op.f('fk_vendas_cancelada_por_vendedores')),
    sa.ForeignKeyConstraint(['cliente_id'], ['clientes.id'], name=op.f('fk_vendas_cliente_id_clientes')),
    sa.ForeignKeyConstraint(['vendedor_id'], ['vendedores.id'], name=op.f('fk_vendas_vendedor_id_vendedores')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vendas')),
    sa.UniqueConstraint('idempotency_key', name=op.f('uq_vendas_idempotency_key'))
    )
    op.create_index('ix_vendas_cliente_id_criado_em', 'vendas', ['cliente_id', sa.literal_column('criado_em DESC')], unique=False)
    op.create_index('ix_vendas_criado_em', 'vendas', [sa.literal_column('criado_em DESC')], unique=False)
    op.create_table('itens_venda',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('venda_id', sa.Integer(), nullable=False),
    sa.Column('produto_id', sa.Integer(), nullable=False),
    sa.Column('quantidade', sa.Numeric(precision=10, scale=3), nullable=False),
    sa.Column('preco_unitario', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('subtotal', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.CheckConstraint('preco_unitario > 0', name=op.f('ck_itens_venda_preco_positivo')),
    sa.CheckConstraint('quantidade > 0', name=op.f('ck_itens_venda_quantidade_positiva')),
    sa.CheckConstraint('subtotal > 0', name=op.f('ck_itens_venda_subtotal_positivo')),
    sa.ForeignKeyConstraint(['produto_id'], ['produtos.id'], name=op.f('fk_itens_venda_produto_id_produtos')),
    sa.ForeignKeyConstraint(['venda_id'], ['vendas.id'], name=op.f('fk_itens_venda_venda_id_vendas')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_itens_venda'))
    )
    op.create_index(op.f('ix_itens_venda_venda_id'), 'itens_venda', ['venda_id'], unique=False)
    op.create_table('movimentacoes_estoque',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('produto_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=24), nullable=False),
    sa.Column('quantidade', sa.Numeric(precision=10, scale=3), nullable=False),
    sa.Column('saldo_anterior', sa.Numeric(precision=10, scale=3), nullable=False),
    sa.Column('saldo_posterior', sa.Numeric(precision=10, scale=3), nullable=False),
    sa.Column('vendedor_id', sa.Integer(), nullable=False),
    sa.Column('venda_id', sa.Integer(), nullable=True),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("tipo IN ('ENTRADA','SAIDA_VENDA','ESTORNO_CANCELAMENTO')", name=op.f('ck_movimentacoes_estoque_tipo_valido')),
    sa.CheckConstraint('quantidade > 0', name=op.f('ck_movimentacoes_estoque_quantidade_positiva')),
    sa.CheckConstraint('saldo_anterior >= 0 AND saldo_posterior >= 0', name=op.f('ck_movimentacoes_estoque_saldos_nao_negativos')),
    sa.CheckConstraint("(tipo = 'SAIDA_VENDA' AND saldo_posterior = saldo_anterior - quantidade) OR (tipo <> 'SAIDA_VENDA' AND saldo_posterior = saldo_anterior + quantidade)", name=op.f('ck_movimentacoes_estoque_saldo_confere')),
    sa.CheckConstraint("(tipo = 'ENTRADA') = (venda_id IS NULL)", name=op.f('ck_movimentacoes_estoque_venda_conforme_tipo')),
    sa.ForeignKeyConstraint(['produto_id'], ['produtos.id'], name=op.f('fk_movimentacoes_estoque_produto_id_produtos')),
    sa.ForeignKeyConstraint(['venda_id'], ['vendas.id'], name=op.f('fk_movimentacoes_estoque_venda_id_vendas')),
    sa.ForeignKeyConstraint(['vendedor_id'], ['vendedores.id'], name=op.f('fk_movimentacoes_estoque_vendedor_id_vendedores')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_movimentacoes_estoque'))
    )
    op.create_index('ix_movimentacoes_estoque_produto_id_criado_em', 'movimentacoes_estoque', ['produto_id', sa.literal_column('criado_em DESC')], unique=False)


def downgrade() -> None:
    op.drop_index('ix_movimentacoes_estoque_produto_id_criado_em', table_name='movimentacoes_estoque')
    op.drop_table('movimentacoes_estoque')
    op.drop_index(op.f('ix_itens_venda_venda_id'), table_name='itens_venda')
    op.drop_table('itens_venda')
    op.drop_index('ix_vendas_criado_em', table_name='vendas')
    op.drop_index('ix_vendas_cliente_id_criado_em', table_name='vendas')
    op.drop_table('vendas')
    op.drop_index(op.f('ix_pagamentos_fiado_cliente_id'), table_name='pagamentos_fiado')
    op.drop_table('pagamentos_fiado')
    op.drop_table('vendedores')
    op.drop_table('produtos')
    op.drop_index('uq_clientes_cpf_cnpj', table_name='clientes', postgresql_where=sa.text('cpf_cnpj IS NOT NULL'))
    op.drop_table('clientes')
