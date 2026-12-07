"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import ModalCancelar from "@/components/vendas/ModalCancelar";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { classeEntrada } from "@/components/ui/Campo";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { api, mensagemDeErro } from "@/services/api";
import { dataHora, reais } from "@/lib/formato";

const FILTROS_VAZIOS = { de: "", ate: "", forma: "", status: "" };

// Histórico de vendas (§5.1, item 3): data, cliente, total, forma de pagamento e status.
export default function Vendas() {
  const [filtros, setFiltros] = useState(FILTROS_VAZIOS);
  const [vendas, setVendas] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [cancelando, setCancelando] = useState(null);
  const pedido = useRef(0);

  const carregar = useCallback(async () => {
    const meu = ++pedido.current;
    setCarregando(true);
    try {
      const dados = await api.get("/vendas", filtros);
      if (meu === pedido.current) {
        setVendas(dados);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [filtros]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const mudar = (campo) => (evento) => {
    setAviso(null);
    setFiltros((atuais) => ({ ...atuais, [campo]: evento.target.value }));
  };

  const concluidas = vendas.filter((v) => v.status === "CONCLUIDA");
  const somaConcluidas = concluidas.reduce((soma, v) => soma + Math.round(Number(v.total) * 100), 0) / 100;
  const filtrando = Object.values(filtros).some(Boolean);

  return (
    <>
      <Cabecalho titulo="Vendas" subtitulo="Histórico, comprovante e cancelamento.">
        <Link href="/vendas/nova" className="inline-flex items-center border-2 border-acao bg-acao px-4 py-2 font-bold text-texto-acao hover:brightness-95">
          + Nova venda
        </Link>
      </Cabecalho>

      <div className="mb-4 flex flex-wrap items-end gap-4 border-2 border-borda-forte bg-superficie p-4">
        <label className="flex flex-col gap-1 font-bold">
          De
          <input type="date" value={filtros.de} onChange={mudar("de")} className={classeEntrada} />
        </label>
        <label className="flex flex-col gap-1 font-bold">
          Até
          <input type="date" value={filtros.ate} onChange={mudar("ate")} className={classeEntrada} />
        </label>
        <label className="flex flex-col gap-1 font-bold">
          Pagamento
          <select value={filtros.forma} onChange={mudar("forma")} className={classeEntrada}>
            <option value="">Todos</option>
            <option value="A_VISTA">À vista</option>
            <option value="A_PRAZO">A prazo</option>
          </select>
        </label>
        <label className="flex flex-col gap-1 font-bold">
          Situação
          <select value={filtros.status} onChange={mudar("status")} className={classeEntrada}>
            <option value="">Todas</option>
            <option value="CONCLUIDA">Concluídas</option>
            <option value="CANCELADA">Canceladas</option>
          </select>
        </label>
        {filtrando && <Botao onClick={() => setFiltros(FILTROS_VAZIOS)}>Limpar filtros</Botao>}
      </div>

      <div className="mb-4 flex flex-col gap-2">
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <Tabela
        carregando={carregando}
        vazio={filtrando ? "Nenhuma venda com estes filtros." : "Nenhuma venda registrada ainda."}
        colunas={[
          { titulo: "Nº" },
          { titulo: "Data" },
          { titulo: "Cliente" },
          { titulo: "Vendedor" },
          { titulo: "Pagamento" },
          { titulo: "Total", direita: true },
          { titulo: "Situação" },
          { titulo: "Ações", direita: true },
        ]}
      >
        {vendas.map((v) => {
          const cancelada = v.status === "CANCELADA";
          return (
            <tr key={v.id} className={cancelada ? "text-texto-secundario" : ""}>
              <Celula mono>#{v.id}</Celula>
              <Celula className="whitespace-nowrap">{dataHora(v.criado_em)}</Celula>
              <Celula>{v.cliente_nome ?? <span className="text-texto-secundario">Balcão</span>}</Celula>
              <Celula>{v.vendedor_nome}</Celula>
              <Celula>{v.forma_pagamento === "A_PRAZO" ? "A prazo" : "À vista"}</Celula>
              <Celula direita mono className={`font-bold whitespace-nowrap ${cancelada ? "line-through" : ""}`}>
                {reais(v.total)}
              </Celula>
              <Celula>
                {cancelada ? (
                  <span className="border-2 border-erro px-1.5 text-[0.8rem] font-bold text-erro">Cancelada</span>
                ) : (
                  <span className="border-2 border-sucesso px-1.5 text-[0.8rem] font-bold text-sucesso">Concluída</span>
                )}
              </Celula>
              <Celula direita>
                <div className="flex justify-end gap-2">
                  <Link
                    href={`/vendas/${v.id}/comprovante`}
                    className="border-2 border-borda-forte bg-superficie px-3 py-1 text-[0.85rem] font-bold hover:bg-superficie-2"
                  >
                    Comprovante
                  </Link>
                  {!cancelada && (
                    <Botao tamanho="pequeno" variante="perigo" onClick={() => setCancelando(v)}>
                      Cancelar
                    </Botao>
                  )}
                </div>
              </Celula>
            </tr>
          );
        })}
      </Tabela>
      {!carregando && vendas.length > 0 && (
        <p className="mt-2 text-[0.85rem] text-texto-secundario">
          {vendas.length === 1 ? "1 venda" : `${vendas.length} vendas`} · concluídas somam{" "}
          <b className="font-mono">{reais(somaConcluidas)}</b>
        </p>
      )}

      <ModalCancelar
        venda={cancelando}
        onFechar={() => setCancelando(null)}
        onCancelada={async (venda) => {
          setCancelando(null);
          setErro(null);
          setAviso(`Venda #${venda.id} cancelada. Os produtos voltaram para o estoque.`);
          await carregar();
        }}
      />
    </>
  );
}
