"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Simbolo } from "@/components/Logo";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { api, mensagemDeErro } from "@/services/api";
import { dataHora, qtd, reais, telefone } from "@/lib/formato";

// Comprovante de retirada (§4.3, item 4): feito para o papel. Resolve o "eu não levei isso".
export default function Comprovante() {
  const { id } = useParams();
  const [venda, setVenda] = useState(null);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    api
      .get(`/vendas/${id}`)
      .then(setVenda)
      .catch((e) => setErro(mensagemDeErro(e)));
  }, [id]);

  if (erro) {
    return (
      <div className="mx-auto flex max-w-2xl flex-col gap-4">
        <Alerta tipo="erro">{erro}</Alerta>
        <Link href="/vendas" className="font-bold underline">
          Voltar para Vendas
        </Link>
      </div>
    );
  }
  if (!venda) return <p className="text-texto-secundario">Carregando comprovante…</p>;

  const aPrazo = venda.forma_pagamento === "A_PRAZO";
  const cancelada = venda.status === "CANCELADA";

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <div className="nao-imprimir flex flex-wrap items-center justify-between gap-3">
        <Link href="/vendas" className="font-bold underline">
          ← Voltar para Vendas
        </Link>
        <Botao variante="primario" tamanho="grande" onClick={() => window.print()}>
          Imprimir comprovante
        </Botao>
      </div>

      <article className="relative border-2 border-borda-forte bg-superficie p-8 print:border-black print:bg-white print:p-0 print:text-black">
        {cancelada && (
          <p className="mb-4 border-4 border-erro p-3 text-center text-[1.4rem] font-black text-erro uppercase print:border-black print:text-black">
            Venda cancelada em {dataHora(venda.cancelada_em)}
            {venda.cancelada_por ? ` por ${venda.cancelada_por.nome}` : ""}
            <span className="block text-[1rem] font-normal normal-case">Motivo: {venda.motivo_cancelamento}</span>
          </p>
        )}

        <header className="flex items-start justify-between gap-4 border-b-2 border-current pb-4">
          <div className="flex items-center gap-3">
            <Simbolo tamanho={48} telhado="#D9480F" />
            <div>
              <p className="titulo-marca text-[1.5rem] leading-none font-black uppercase">Casa Forte</p>
              <p className="text-[0.85rem]">Materiais de construção</p>
            </div>
          </div>
          <div className="text-right">
            <p className="font-bold uppercase">Comprovante de retirada</p>
            <p className="font-mono text-[1.3rem] font-black">Venda #{venda.id}</p>
          </div>
        </header>

        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 border-b-2 border-current py-4">
          <dt className="font-bold">Data</dt>
          <dd>{dataHora(venda.criado_em)}</dd>
          <dt className="font-bold">Vendedor</dt>
          <dd>{venda.vendedor.nome}</dd>
          <dt className="font-bold">Cliente</dt>
          <dd>{venda.cliente ? `${venda.cliente.nome} · ${telefone(venda.cliente.telefone)}` : "Consumidor no balcão"}</dd>
          <dt className="font-bold">Pagamento</dt>
          <dd>{aPrazo ? "A prazo (fiado)" : "À vista"}</dd>
        </dl>

        <table className="my-4 w-full border-collapse text-left">
          <thead>
            <tr className="border-b-2 border-current text-[0.85rem] uppercase">
              <th className="py-1">Produto</th>
              <th className="py-1 text-right">Qtd</th>
              <th className="py-1 text-right">Preço</th>
              <th className="py-1 text-right">Subtotal</th>
            </tr>
          </thead>
          <tbody>
            {venda.itens.map((item) => (
              <tr key={item.id} className="border-b border-borda print:border-black">
                <td className="py-1.5">{item.produto_nome}</td>
                <td className="py-1.5 text-right font-mono whitespace-nowrap">{qtd(item.quantidade, item.unidade)}</td>
                <td className="py-1.5 text-right font-mono whitespace-nowrap">{reais(item.preco_unitario)}</td>
                <td className="py-1.5 text-right font-mono whitespace-nowrap">{reais(item.subtotal)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td colSpan={3} className="pt-3 text-right text-[1.2rem] font-black uppercase">
                Total
              </td>
              <td className="pt-3 text-right font-mono text-[1.4rem] font-black whitespace-nowrap">{reais(venda.total)}</td>
            </tr>
          </tfoot>
        </table>

        {aPrazo && venda.saldo_devedor_apos != null && (
          <p className="border-2 border-current p-3">
            Saldo devedor de {venda.cliente.nome} após esta compra:{" "}
            <b className="font-mono">{reais(venda.saldo_devedor_apos)}</b>
          </p>
        )}

        <p className="mt-14 flex items-end gap-2">
          <span className="whitespace-nowrap">Recebi os materiais acima:</span>
          <span className="flex-1 border-b-2 border-current" aria-hidden="true" />
        </p>
        <p className="mt-1 text-center text-[0.8rem]">{venda.cliente ? venda.cliente.nome : "Assinatura de quem retirou"}</p>
      </article>
    </div>
  );
}
