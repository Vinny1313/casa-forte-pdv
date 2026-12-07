"use client";

import FotoProduto from "@/components/FotoProduto";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { excedeEstoque, subtotal } from "@/lib/carrinho";
import { ROTULO_UNIDADE, qtd, reais } from "@/lib/formato";

// Itens da venda. A quantidade é editável na linha, com a unidade ao lado (§10).
// Passar do disponível só avisa (amarelo): quem decide é a API (RN01).
export default function Carrinho({ itens, bloqueado = false, onQuantidade, onRemover, refQuantidade, onConfirmarQuantidade }) {
  return (
    <section aria-label="Itens da venda">
      <Tabela
        vazio="Nenhum item ainda. Busque um produto e aperte Enter, ou clique em + Adicionar."
        colunas={[
          { titulo: "Foto" },
          { titulo: "Produto" },
          { titulo: "Quantidade" },
          { titulo: "Preço", direita: true },
          { titulo: "Subtotal", direita: true },
          { titulo: "Remover", direita: true },
        ]}
      >
        {itens.map((item) => {
          const { produto } = item;
          const passou = !item.erro && excedeEstoque(item);
          return (
            <tr key={produto.id} className={passou ? "bg-alerta-suave" : ""}>
              <Celula className={passou ? "border-l-8 border-l-alerta" : ""}>
                <FotoProduto imagem={produto.imagem} nome={produto.nome} tamanho="size-12" />
              </Celula>
              <Celula>
                <span className="font-bold">{produto.nome}</span>
                {passou && (
                  <span className="mt-1 block text-[0.85rem] font-bold">
                    Passa do disponível: {qtd(produto.estoque_atual, produto.unidade)}
                  </span>
                )}
              </Celula>
              <Celula>
                <div className="flex w-48">
                  <input
                    ref={(el) => refQuantidade(produto.id, el)}
                    inputMode="decimal"
                    value={item.texto}
                    onChange={(e) => onQuantidade(produto.id, e.target.value)}
                    disabled={bloqueado}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        onConfirmarQuantidade();
                      }
                    }}
                    aria-label={`Quantidade de ${produto.nome}`}
                    aria-invalid={item.erro ? true : undefined}
                    className={`w-full border-2 bg-superficie px-2 py-1 font-mono text-texto disabled:opacity-60 ${item.erro ? "border-erro" : "border-borda-forte"}`}
                  />
                  <span className="flex items-center border-2 border-l-0 border-borda-forte bg-superficie-2 px-2 text-[0.85rem] font-bold">
                    {ROTULO_UNIDADE[produto.unidade]}
                  </span>
                </div>
                {item.erro && <span className="mt-1 block text-[0.85rem] font-bold text-erro">{item.erro}</span>}
              </Celula>
              <Celula direita mono className="whitespace-nowrap">
                {reais(produto.preco_venda)}
              </Celula>
              <Celula direita mono className="font-bold whitespace-nowrap">
                {item.erro ? "—" : reais(subtotal(produto.preco_venda, item.quantidade))}
              </Celula>
              <Celula direita>
                <button
                  type="button"
                  onClick={() => onRemover(produto.id)}
                  disabled={bloqueado}
                  aria-label={`Remover ${produto.nome}`}
                  className="border-2 border-transparent px-2 text-[1.4rem] leading-none font-bold text-erro hover:border-erro disabled:opacity-40"
                >
                  ×
                </button>
              </Celula>
            </tr>
          );
        })}
      </Tabela>
    </section>
  );
}
