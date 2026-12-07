"use client";

import { useEffect, useRef, useState } from "react";
import FormCliente from "@/components/clientes/FormCliente";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { classeEntrada } from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import { useBuscaDebounce } from "@/hooks/useBuscaDebounce";
import { api, mensagemDeErro } from "@/services/api";
import { reais, telefone } from "@/lib/formato";

const FORMAS = [
  { valor: "A_VISTA", rotulo: "À vista" },
  { valor: "A_PRAZO", rotulo: "A prazo" },
];

// Painel da direita: forma de pagamento, cliente (obrigatório a prazo, RN04), total e "Finalizar Venda".
export default function Pagamento({ forma, onForma, cliente, onCliente, bloqueado = false, total, motivoBloqueio, salvando, erro, onFinalizar }) {
  const [cadastro, setCadastro] = useState(false);
  const aPrazo = forma === "A_PRAZO";

  return (
    <aside aria-label="Pagamento" className="flex flex-col gap-5 border-2 border-borda-forte bg-superficie p-5 lg:sticky lg:top-20">
      <div>
        <h2 className="mb-2 border-b-2 border-borda pb-1 font-bold">Pagamento</h2>
        <div className="grid grid-cols-2 gap-2" role="group" aria-label="Forma de pagamento">
          {FORMAS.map((f) => {
            const escolhida = forma === f.valor;
            return (
              <button
                key={f.valor}
                type="button"
                aria-pressed={escolhida}
                onClick={() => onForma(f.valor)}
                disabled={bloqueado}
                className={`border-2 px-3 py-3 font-bold ${escolhida ? "border-barra bg-barra text-texto-barra" : "border-borda-forte bg-superficie-2 text-texto-secundario hover:text-texto"}`}
              >
                {f.rotulo}
              </button>
            );
          })}
        </div>
      </div>

      <div>
        <h2 className="mb-2 font-bold">
          Cliente {aPrazo ? <span className="text-erro">(obrigatório a prazo)</span> : <span className="font-normal text-texto-secundario">(opcional)</span>}
        </h2>
        {cliente ? (
          <div className="flex items-start justify-between gap-3 border-2 border-borda-forte bg-superficie-2 p-3">
            <div>
              <span className="block font-bold">{cliente.nome}</span>
              <span className="block text-[0.85rem] text-texto-secundario">{telefone(cliente.telefone)}</span>
              {Number(cliente.saldo_devedor) > 0 && (
                <span className="block text-[0.85rem]">
                  Já deve <b className="font-mono">{reais(cliente.saldo_devedor)}</b>
                </span>
              )}
            </div>
            <Botao tamanho="pequeno" onClick={() => onCliente(null)} disabled={bloqueado}>
              Trocar
            </Botao>
          </div>
        ) : (
          <EscolhaCliente bloqueado={bloqueado} onEscolher={onCliente} onCadastrar={() => setCadastro(true)} />
        )}
      </div>

      <dl className="flex items-baseline justify-between border-t-2 border-borda-forte pt-4">
        <dt className="text-[1.2rem] font-bold">Total</dt>
        <dd className="font-mono text-[1.8rem] font-black">{reais(total)}</dd>
      </dl>

      <Alerta tipo="erro">{erro}</Alerta>

      <div className="flex flex-col gap-2">
        <Botao
          variante="primario"
          tamanho="grande"
          className="w-full py-4 text-[1.25rem]"
          disabled={Boolean(motivoBloqueio)}
          carregando={salvando}
          onClick={onFinalizar}
          aria-describedby={motivoBloqueio ? "motivo-bloqueio" : undefined}
        >
          {salvando ? "Salvando…" : "Finalizar Venda"}
        </Botao>
        {motivoBloqueio && !salvando && (
          <p id="motivo-bloqueio" className="text-center text-[0.9rem] font-bold text-texto-secundario">
            {motivoBloqueio}
          </p>
        )}
      </div>

      <Modal aberto={cadastro} titulo="Cadastro rápido de cliente" onFechar={() => setCadastro(false)}>
        {cadastro && (
          <FormCliente
            compacto
            onCancelar={() => setCadastro(false)}
            onSalvo={(novo) => {
              setCadastro(false);
              onCliente(novo);
            }}
          />
        )}
      </Modal>
    </aside>
  );
}

function EscolhaCliente({ bloqueado, onEscolher, onCadastrar }) {
  const [busca, setBusca] = useState("");
  const termo = useBuscaDebounce(busca.trim());
  const [resultados, setResultados] = useState([]);
  const [erro, setErro] = useState(null);
  const pedido = useRef(0);

  useEffect(() => {
    if (!termo) {
      setResultados([]);
      return;
    }
    const meu = ++pedido.current;
    api
      .get("/clientes", { q: termo })
      .then((dados) => {
        if (meu === pedido.current) {
          setResultados(dados.slice(0, 6));
          setErro(null);
        }
      })
      .catch((e) => {
        if (meu === pedido.current) setErro(mensagemDeErro(e));
      });
  }, [termo]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex gap-2">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          maxLength={100}
          placeholder="Nome ou telefone…"
          aria-label="Buscar cliente por nome ou telefone"
          disabled={bloqueado}
          className={`${classeEntrada} flex-1`}
        />
        <Botao onClick={onCadastrar} disabled={bloqueado}>
          + Cadastro rápido
        </Botao>
      </div>
      <Alerta tipo="erro">{erro}</Alerta>
      {termo && resultados.length === 0 && !erro && (
        <p className="text-[0.85rem] text-texto-secundario">Nenhum cliente com "{termo}". Use o cadastro rápido.</p>
      )}
      {resultados.length > 0 && (
        <ul className="border-2 border-borda-forte">
          {resultados.map((c) => (
            <li key={c.id} className="border-b border-borda last:border-b-0">
              <button
                type="button"
                onClick={() => onEscolher(c)}
                className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left hover:bg-superficie-2"
              >
                <span>
                  <span className="block font-bold">{c.nome}</span>
                  <span className="text-[0.85rem] text-texto-secundario">{telefone(c.telefone)}</span>
                </span>
                {Number(c.saldo_devedor) > 0 && <span className="font-mono text-[0.85rem]">deve {reais(c.saldo_devedor)}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
