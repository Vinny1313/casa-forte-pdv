"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import ModalPagamento from "@/components/fiado/ModalPagamento";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { api, mensagemDeErro } from "@/services/api";
import { data, reais, telefone } from "@/lib/formato";

const ORDENS = [
  { valor: "valor", rotulo: "Maior saldo" },
  { valor: "data", rotulo: "Última compra mais antiga" },
];

// Contas a receber (§4.3): quem deve, quanto, e quando comprou e pagou por último.
export default function Fiado() {
  const [ordem, setOrdem] = useState("valor");
  const [devedores, setDevedores] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [pagando, setPagando] = useState(null);
  const pedido = useRef(0);

  const carregar = useCallback(async () => {
    const meu = ++pedido.current;
    setCarregando(true);
    try {
      const dados = await api.get("/fiado", { ordem });
      if (meu === pedido.current) {
        setDevedores(dados);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [ordem]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const total = devedores.reduce((soma, d) => soma + Math.round(Number(d.saldo_devedor) * 100), 0) / 100;

  return (
    <>
      <Cabecalho titulo="Fiado" subtitulo="Contas a receber: quem está devendo e quanto." />

      <div className="mb-4 flex flex-wrap items-center justify-between gap-4 border-2 border-borda-forte bg-superficie p-4">
        <div>
          <span className="block text-[0.8rem] font-bold tracking-wide uppercase">Total a receber</span>
          <span className="font-mono text-[1.8rem] font-black">{reais(total)}</span>
          <span className="ml-3 text-texto-secundario">
            {devedores.length === 1 ? "1 cliente" : `${devedores.length} clientes`}
          </span>
        </div>
        <div className="flex items-center gap-2" role="group" aria-label="Ordenar por">
          <span className="font-bold">Ordenar por:</span>
          {ORDENS.map((o) => (
            <button
              key={o.valor}
              type="button"
              aria-pressed={ordem === o.valor}
              onClick={() => setOrdem(o.valor)}
              className={`border-2 px-3 py-1 font-bold ${ordem === o.valor ? "border-barra bg-barra text-texto-barra" : "border-borda-forte bg-superficie-2"}`}
            >
              {o.rotulo}
            </button>
          ))}
        </div>
      </div>

      <div className="mb-4 flex flex-col gap-2">
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <Tabela
        carregando={carregando}
        vazio="Ninguém está devendo. Tudo quitado."
        colunas={[
          { titulo: "Cliente" },
          { titulo: "Telefone" },
          { titulo: "Saldo devedor", direita: true },
          { titulo: "Última compra" },
          { titulo: "Último pagamento" },
          { titulo: "Ações", direita: true },
        ]}
      >
        {devedores.map((d) => (
          <tr key={d.cliente_id}>
            <Celula>
              <Link href={`/clientes/${d.cliente_id}`} className="font-bold underline decoration-2 underline-offset-2">
                {d.nome}
              </Link>
            </Celula>
            <Celula className="whitespace-nowrap">{telefone(d.telefone)}</Celula>
            <Celula direita mono className="font-bold whitespace-nowrap">
              {reais(d.saldo_devedor)}
            </Celula>
            <Celula>{data(d.ultima_compra) || "—"}</Celula>
            <Celula>{data(d.ultimo_pagamento) || <span className="text-texto-secundario">Nunca pagou</span>}</Celula>
            <Celula direita>
              <div className="flex justify-end gap-2">
                <Link
                  href={`/clientes/${d.cliente_id}`}
                  className="border-2 border-borda-forte bg-superficie px-3 py-1 text-[0.85rem] font-bold hover:bg-superficie-2"
                >
                  Extrato
                </Link>
                <Botao
                  tamanho="pequeno"
                  variante="sucesso"
                  onClick={() =>
                    setPagando({ id: d.cliente_id, nome: d.nome, telefone: d.telefone, saldo_devedor: d.saldo_devedor })
                  }
                >
                  Registrar pagamento
                </Botao>
              </div>
            </Celula>
          </tr>
        ))}
      </Tabela>

      <ModalPagamento
        cliente={pagando}
        onFechar={() => setPagando(null)}
        onRegistrado={async (pagamento) => {
          const nome = pagando.nome;
          setPagando(null);
          setErro(null);
          setAviso(
            Number(pagamento.saldo_devedor) === 0
              ? `Pagamento de ${reais(pagamento.valor)} registrado. ${nome} quitou tudo.`
              : `Pagamento de ${reais(pagamento.valor)} registrado. ${nome} ainda deve ${reais(pagamento.saldo_devedor)}.`,
          );
          await carregar();
        }}
      />
    </>
  );
}
