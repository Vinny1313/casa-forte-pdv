"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { dataHora, qtd, reais } from "@/lib/formato";

// Fim da venda (§4.1, passo 5): resumo, alerta de estoque baixo e "Imprimir comprovante".
export default function Confirmacao({ venda, repetida = false, onNovaVenda }) {
  const refNova = useRef(null);
  useEffect(() => {
    refNova.current?.focus(); // Enter já começa a próxima venda
  }, []);

  const aPrazo = venda.forma_pagamento === "A_PRAZO";

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-5">
      {repetida && (
        <Alerta tipo="aviso" titulo="Esta venda já estava gravada">
          A tentativa anterior chegou ao sistema, só a resposta se perdeu. Nada foi gravado duas vezes, e o que vale são os
          itens abaixo: se o carrinho foi mudado depois da falha, essa mudança não entrou. Confira com o cliente.
        </Alerta>
      )}

      <div className="border-2 border-l-8 border-sucesso bg-superficie p-5" role="status">
        <p className="titulo-marca text-[1.6rem] font-black uppercase">Venda #{venda.id} registrada</p>
        <p className="text-texto-secundario">
          {dataHora(venda.criado_em)} · vendedor {venda.vendedor.nome} · {aPrazo ? "a prazo" : "à vista"}
          {venda.cliente ? ` · ${venda.cliente.nome}` : ""}
        </p>
        <p className="mt-2 font-mono text-[2rem] font-black">{reais(venda.total)}</p>
        {aPrazo && venda.saldo_devedor_apos != null && (
          <p>
            Saldo devedor de {venda.cliente.nome} agora: <b className="font-mono">{reais(venda.saldo_devedor_apos)}</b>
          </p>
        )}
      </div>

      {venda.abaixo_do_minimo?.length > 0 && (
        <Alerta tipo="aviso" titulo="Estoque baixo depois desta venda">
          <ul className="list-disc pl-5">
            {venda.abaixo_do_minimo.map((p) => (
              <li key={p.id}>
                {p.nome} ficou com {qtd(p.estoque_atual, p.unidade)}, mínimo {qtd(p.estoque_minimo, p.unidade)}.
              </li>
            ))}
          </ul>
        </Alerta>
      )}

      <Tabela
        colunas={[
          { titulo: "Produto" },
          { titulo: "Quantidade", direita: true },
          { titulo: "Preço", direita: true },
          { titulo: "Subtotal", direita: true },
        ]}
      >
        {venda.itens.map((item) => (
          <tr key={item.id}>
            <Celula>{item.produto_nome}</Celula>
            <Celula direita mono>
              {qtd(item.quantidade, item.unidade)}
            </Celula>
            <Celula direita mono>
              {reais(item.preco_unitario)}
            </Celula>
            <Celula direita mono className="font-bold">
              {reais(item.subtotal)}
            </Celula>
          </tr>
        ))}
      </Tabela>

      <div className="flex flex-wrap justify-end gap-3">
        <Link
          href={`/vendas/${venda.id}/comprovante`}
          target="_blank"
          className="inline-flex items-center border-2 border-borda-forte bg-superficie px-6 py-3 text-[1.1rem] font-bold hover:bg-superficie-2"
        >
          Imprimir comprovante
        </Link>
        <Botao ref={refNova} variante="primario" tamanho="grande" onClick={onNovaVenda}>
          Nova venda
        </Botao>
      </div>
    </div>
  );
}
