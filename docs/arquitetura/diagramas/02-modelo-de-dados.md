# Modelo de dados (ER)

> Fonte: [documento mestre v3, §3.1](../documento-mestre-v3.md). Se mudar aqui, mude lá também.

Sete tabelas num schema só (`public`). Venda, pagamento e movimentação são a trilha de auditoria: nada é apagado.

```mermaid
erDiagram
  VENDEDORES ||--o{ VENDAS : registra
  CLIENTES |o--o{ VENDAS : compra
  VENDAS ||--|{ ITENS_VENDA : contem
  PRODUTOS ||--o{ ITENS_VENDA : vendido_em
  PRODUTOS ||--o{ MOVIMENTACOES_ESTOQUE : movimenta
  VENDAS |o--o{ MOVIMENTACOES_ESTOQUE : origina
  VENDEDORES ||--o{ MOVIMENTACOES_ESTOQUE : responsavel
  CLIENTES ||--o{ PAGAMENTOS_FIADO : paga
  VENDEDORES ||--o{ PAGAMENTOS_FIADO : recebe
```
