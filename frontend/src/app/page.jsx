"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import ModalEntrada from "@/components/produtos/ModalEntrada";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { api, mensagemDeErro } from "@/services/api";
import { dataHora, qtd, reais } from "@/lib/formato";

// Resumo do dia: o que o dono olha ao chegar (vendido hoje, a receber, estoque para repor).
export default function Inicio() {
  const [resumo, setResumo] = useState(null);
  const [vendasHoje, setVendasHoje] = useState([]);
  const [devedores, setDevedores] = useState([]);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [entrada, setEntrada] = useState(null);

  const carregar = useCallback(async () => {
    try {
      // Só o que a tela mostra: 5 devedores e 8 vendas. O fiado não depende do resumo, então vai junto.
      const [dados, fiado] = await Promise.all([api.get("/dashboard"), api.get("/fiado", { ordem: "valor", limite: 5 })]);
      // "Hoje" é o dia da loja (fuso de Manaus), que a API devolve em dados.data.
      const vendas = await api.get("/vendas", { de: dados.data, ate: dados.data, limite: 8 });
      setResumo(dados);
      setVendasHoje(vendas);
      setDevedores(fiado);
      setErro(null);
    } catch (e) {
      setErro(mensagemDeErro(e));
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const [ano, mes, dia] = resumo?.data.split("-") ?? [];

  return (
    <>
      <Cabecalho titulo="Resumo do dia" subtitulo={resumo ? `Hoje, ${dia}/${mes}/${ano}.` : "Carregando…"}>
        <Link href="/vendas/nova" className="inline-flex items-center border-2 border-acao bg-acao px-5 py-3 text-[1.1rem] font-bold text-texto-acao hover:brightness-95">
          + Nova venda
        </Link>
      </Cabecalho>

      <div className="mb-4 flex flex-col gap-2">
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <Cartao rotulo="Vendido hoje" valor={resumo ? reais(resumo.total_vendido) : "…"} href="/vendas">
          {resumo && (resumo.qtd_vendas === 1 ? "1 venda concluída" : `${resumo.qtd_vendas} vendas concluídas`)}
        </Cartao>
        <Cartao rotulo="Total a receber (fiado)" valor={resumo ? reais(resumo.total_a_receber) : "…"} href="/fiado">
          {devedores.length > 0 ? "Ver quem está devendo" : resumo && "Ninguém devendo"}
        </Cartao>
        <Cartao
          rotulo="Produtos com estoque baixo"
          valor={resumo ? String(resumo.estoque_baixo.length) : "…"}
          destaque={resumo?.estoque_baixo.length > 0}
          href="/produtos"
        >
          {resumo && (resumo.estoque_baixo.length > 0 ? "No mínimo ou abaixo: hora de repor" : "Tudo acima do mínimo")}
        </Cartao>
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Painel titulo="Estoque baixo">
          {resumo && resumo.estoque_baixo.length === 0 && <p className="p-4 text-texto-secundario">Nenhum produto no mínimo. Tudo em ordem.</p>}
          <ul>
            {resumo?.estoque_baixo.map((p) => {
              const zerado = Number(p.estoque_atual) <= 0;
              return (
                <li key={p.id} className="flex items-center justify-between gap-3 border-b border-borda px-4 py-3 last:border-b-0">
                  <div>
                    <span className="block font-bold">{p.nome}</span>
                    <span className="text-[0.85rem] text-texto-secundario">
                      Tem <b className={zerado ? "text-erro" : "text-texto"}>{qtd(p.estoque_atual, p.unidade)}</b> · mínimo{" "}
                      {qtd(p.estoque_minimo, p.unidade)}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className={`px-1.5 text-[0.75rem] font-bold ${zerado ? "bg-erro text-texto-acao" : "bg-alerta text-texto-alerta"}`}>
                      {zerado ? "Zerado" : "Baixo"}
                    </span>
                    <Botao tamanho="pequeno" variante="primario" onClick={() => setEntrada({ ...p, estoque_baixo: true })}>
                      Dar entrada
                    </Botao>
                  </div>
                </li>
              );
            })}
          </ul>
        </Painel>

        <Painel titulo="Maiores devedores" link={{ href: "/fiado", rotulo: "Ver fiado" }}>
          {resumo && devedores.length === 0 && <p className="p-4 text-texto-secundario">Ninguém devendo.</p>}
          <ul>
            {devedores.map((d) => (
              <li key={d.cliente_id} className="flex items-center justify-between gap-3 border-b border-borda px-4 py-3 last:border-b-0">
                <Link href={`/clientes/${d.cliente_id}`} className="font-bold underline decoration-2 underline-offset-2">
                  {d.nome}
                </Link>
                <span className="font-mono font-bold">{reais(d.saldo_devedor)}</span>
              </li>
            ))}
          </ul>
        </Painel>
      </div>

      <Painel titulo="Vendas de hoje" link={{ href: "/vendas", rotulo: "Ver histórico" }}>
        {resumo && vendasHoje.length === 0 && <p className="p-4 text-texto-secundario">Nenhuma venda hoje ainda.</p>}
        {vendasHoje.length > 0 && (
          <table className="w-full border-collapse text-left">
            <thead className="text-[0.8rem] uppercase">
              <tr className="border-b-2 border-borda-forte">
                <th className="px-4 py-2">Hora</th>
                <th className="px-4 py-2">Vendedor</th>
                <th className="px-4 py-2">Cliente</th>
                <th className="px-4 py-2">Pagamento</th>
                <th className="px-4 py-2 text-right">Total</th>
              </tr>
            </thead>
            <tbody>
              {vendasHoje.slice(0, 8).map((v) => {
                const cancelada = v.status === "CANCELADA";
                return (
                  <tr key={v.id} className={`border-b border-borda last:border-b-0 ${cancelada ? "text-texto-secundario" : ""}`}>
                    <td className="px-4 py-2 font-mono">{dataHora(v.criado_em).split(" ").pop()}</td>
                    <td className="px-4 py-2">{v.vendedor_nome}</td>
                    <td className="px-4 py-2">{v.cliente_nome ?? "Balcão"}</td>
                    <td className="px-4 py-2">
                      {v.forma_pagamento === "A_PRAZO" ? "A prazo" : "À vista"}
                      {cancelada && <span className="ml-2 text-[0.8rem] font-bold text-erro">cancelada</span>}
                    </td>
                    <td className={`px-4 py-2 text-right font-mono font-bold ${cancelada ? "line-through" : ""}`}>{reais(v.total)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </Painel>

      <ModalEntrada
        produto={entrada}
        onFechar={() => setEntrada(null)}
        onRegistrada={async (mov) => {
          const { nome, unidade } = entrada;
          setEntrada(null);
          setAviso(`Entrada de ${qtd(mov.quantidade, unidade)} em ${nome}. Estoque agora: ${qtd(mov.saldo_posterior, unidade)}.`);
          await carregar();
        }}
      />
    </>
  );
}

function Cartao({ rotulo, valor, destaque = false, href, children }) {
  return (
    <Link
      href={href}
      className={`flex flex-col gap-1 border-2 p-5 hover:bg-superficie-2 ${destaque ? "border-alerta border-l-8 bg-alerta-suave" : "border-borda-forte bg-superficie"}`}
    >
      <span className="text-[0.85rem] font-bold tracking-wide uppercase">{rotulo}</span>
      <span className="font-mono text-[2rem] leading-tight font-black">{valor}</span>
      <span className="text-[0.9rem] text-texto-secundario">{children}</span>
    </Link>
  );
}

function Painel({ titulo, link, children }) {
  return (
    <section className="border-2 border-borda-forte bg-superficie">
      <header className="flex items-center justify-between border-b-2 border-borda-forte bg-superficie-2 px-4 py-2">
        <h2 className="font-bold">{titulo}</h2>
        {link && (
          <Link href={link.href} className="text-[0.9rem] underline">
            {link.rotulo}
          </Link>
        )}
      </header>
      {children}
    </section>
  );
}
