"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/services/api";

// "Quem vendeu", sem login (§4.0). O último vendedor escolhido fica salvo neste terminal.
const CHAVE = "casaforte.vendedor";
const ContextoVendedor = createContext(null);

function lerSalvo() {
  try {
    return localStorage.getItem(CHAVE);
  } catch {
    return null;
  }
}

function salvar(id) {
  try {
    if (id) localStorage.setItem(CHAVE, String(id));
    else localStorage.removeItem(CHAVE);
  } catch {
    // sem armazenamento: a escolha vale só até recarregar
  }
}

export function ProvedorVendedor({ children }) {
  const [vendedores, setVendedores] = useState([]);
  const [vendedor, setVendedorEstado] = useState(null);
  const [erro, setErro] = useState(null);

  const recarregar = useCallback(async () => {
    try {
      const ativos = await api.get("/vendedores", { ativo: true });
      setVendedores(ativos);
      setErro(null);
      // Se o salvo foi inativado (ou não existe mais), limpa: o seletor volta a pedir escolha.
      const salvo = ativos.find((v) => String(v.id) === lerSalvo()) ?? null;
      if (!salvo) salvar(null);
      setVendedorEstado(salvo);
    } catch {
      setErro("Não foi possível carregar os vendedores.");
    }
  }, []);

  useEffect(() => {
    recarregar();
  }, [recarregar]);

  const setVendedor = useCallback((novo) => {
    salvar(novo?.id ?? null);
    setVendedorEstado(novo ?? null);
  }, []);

  return (
    <ContextoVendedor.Provider value={{ vendedor, setVendedor, vendedores, recarregar, erro }}>
      {children}
    </ContextoVendedor.Provider>
  );
}

export function useVendedor() {
  const contexto = useContext(ContextoVendedor);
  if (!contexto) throw new Error("useVendedor precisa estar dentro de <ProvedorVendedor>.");
  return contexto;
}

export default function SeletorVendedor() {
  const { vendedor, setVendedor, vendedores, erro } = useVendedor();

  return (
    <label
      className={`flex items-center gap-2 border px-3 py-1 text-[0.85rem] text-texto-barra ${vendedor ? "border-borda bg-barra-controle" : "border-destaque bg-barra-controle ring-2 ring-destaque"}`}
      title={erro ?? undefined}
    >
      <span>Vendedor:</span>
      <select
        value={vendedor?.id ?? ""}
        onChange={(evento) => setVendedor(vendedores.find((v) => String(v.id) === evento.target.value) ?? null)}
        className="bg-barra-controle font-bold text-texto-barra"
        aria-label="Vendedor deste terminal"
      >
        <option value="">{erro ? "indisponível" : "escolha…"}</option>
        {vendedores.map((v) => (
          <option key={v.id} value={v.id}>
            {v.nome}
          </option>
        ))}
      </select>
    </label>
  );
}
