# Fluxo da venda no balcão

> Fonte: [documento mestre v3, §4.1](../documento-mestre-v3.md). Se mudar aqui, mude lá também.

Uma transação: idempotência → lock dos produtos em ordem de id → validação RN07/RN03/RN01 → lock do cliente → grava venda, estoque e saldo → commit.

```mermaid
sequenceDiagram
  actor A as Atendente
  participant F as Next.js
  participant B as FastAPI (VendaService)
  participant D as PostgreSQL
  A->>F: Finalizar Venda (botão desabilitado)
  F->>B: POST /api/vendas com Idempotency-Key
  B->>D: BEGIN
  B->>D: Venda com essa chave já existe? Se sim, devolve a mesma
  B->>D: SELECT produtos ... ORDER BY id FOR UPDATE
  B->>B: Valida RN07 (ativo), RN03 (inteiro), RN01 (estoque, itens somados)
  alt Alguma regra falhou
    B->>D: ROLLBACK
    B-->>F: 409 ou 422 com mensagem clara
  else Tudo certo
    B->>D: SELECT cliente FOR UPDATE (se a prazo)
    B->>D: INSERT vendas e itens_venda (preço congelado, RN08)
    B->>D: UPDATE estoque e INSERT movimentacoes SAIDA_VENDA (RN02)
    B->>D: UPDATE saldo_devedor do cliente (RN05, se a prazo)
    B->>D: COMMIT
    B-->>F: 201 com a venda e os itens que ficaram abaixo do mínimo
  end
```
