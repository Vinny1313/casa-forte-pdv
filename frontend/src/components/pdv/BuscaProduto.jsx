"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import FotoProduto from "@/components/FotoProduto";
import Alerta from "@/components/ui/Alerta";
import { classeEntrada } from "@/components/ui/Campo";
import { useBuscaDebounce } from "@/hooks/useBuscaDebounce";
import { api, mensagemDeErro } from "@/services/api";
import { qtd, reais } from "@/lib/formato";

// Busca do PDV: só produtos ativos (RN07). Enter adiciona o primeiro resultado (§10).
export default function BuscaProduto({ onAdicionar, refBusca }) {
  const [busca, setBusca] = useState("");
  const termo = useBuscaDebounce(busca.trim());
  const [produtos, setProdutos] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const pedido = useRef(0);

  const carregar = useCallback(async () => {
    const meu = ++pedido.current;
    setCarregando(true);
    try {
      const dados = await api.get("/produtos", { ativo: true, q: termo || undefined });
      if (meu === pedido.current) {
        setProdutos(dados);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [termo]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  async function teclou(evento) {
    if (evento.key !== "Enter") return;
    evento.preventDefault();
    // Quem digitou e apertou Enter antes do debounce quer o resultado do que digitou, não o da busca anterior.
    let lista = produtos;
    const digitado = busca.trim();
    if (digitado !== termo) {
      try {
        lista = await api.get("/produtos", { ativo: true, q: digitado || undefined });
      } catch (e) {
        setErro(mensagemDeErro(e));
        return;
      }
    }
    if (lista.length > 0) {
      onAdicionar(lista[0]);
      setBusca("");
    }
  }

  return (
    <section aria-label="Produtos" className="flex flex-col gap-4">
      <input
        ref={refBusca}
        type="search"
        value={busca}
        onChange={(e) => setBusca(e.target.value)}
        onKeyDown={teclou}
        maxLength={100}
        placeholder="Buscar produto… (Enter adiciona o primeiro)"
        aria-label="Buscar produto"
        className={`${classeEntrada} py-3 text-[1.15rem]`}
        autoFocus
      />
      <Alerta tipo="erro">{erro}</Alerta>

      {!carregando && produtos.length === 0 && !erro && (
        <p className="border-2 border-dashed border-borda p-4 text-texto-secundario">
          {termo ? `Nenhum produto ativo com "${termo}".` : "Nenhum produto ativo cadastrado."}
        </p>
      )}

      <ul className="grid grid-cols-[repeat(auto-fill,minmax(13rem,1fr))] gap-3" aria-busy={carregando || undefined}>
        {produtos.map((p) => {
          const zerado = Number(p.estoque_atual) <= 0;
          return (
            <li key={p.id} className="flex flex-col border-2 border-borda-forte bg-superficie">
              <FotoProduto imagem={p.imagem} nome={p.nome} tamanho="h-28 w-full" className="border-0 border-b-2 border-borda" />
              <div className="flex flex-1 flex-col gap-1 p-3">
                <span className="leading-tight font-bold">{p.nome}</span>
                <span className="w-fit border border-borda px-1.5 font-mono text-[0.75rem]">{p.unidade}</span>
                <span className={`text-[0.85rem] ${zerado ? "font-bold text-erro" : "text-texto-secundario"}`}>
                  {zerado ? "Sem estoque" : `Disponível: ${qtd(p.estoque_atual, p.unidade)}`}
                </span>
                <div className="mt-auto flex items-center justify-between gap-2 border-t border-borda pt-2">
                  <span className="font-mono font-bold">{reais(p.preco_venda)}</span>
                  <button
                    type="button"
                    onClick={() => onAdicionar(p)}
                    className="border-2 border-borda-forte bg-superficie-2 px-2 py-1 text-[0.85rem] font-bold hover:bg-acao hover:text-texto-acao"
                    aria-label={`Adicionar ${p.nome}`}
                  >
                    + Adicionar
                  </button>
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
