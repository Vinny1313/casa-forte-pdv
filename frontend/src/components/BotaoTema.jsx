"use client";

import { useEffect, useState } from "react";

// Alterna claro/escuro e salva a escolha. O tema inicial já foi aplicado por public/tema.js.
export default function BotaoTema() {
  const [tema, setTema] = useState(null);

  useEffect(() => {
    setTema(document.documentElement.getAttribute("data-tema") === "escuro" ? "escuro" : "claro");
  }, []);

  function alternar() {
    const novo = tema === "escuro" ? "claro" : "escuro";
    document.documentElement.setAttribute("data-tema", novo);
    try {
      localStorage.setItem("casaforte.tema", novo);
    } catch {
      // navegador sem armazenamento: o tema vale só até recarregar
    }
    setTema(novo);
  }

  const rotulo = tema === "escuro" ? "Tema claro" : "Tema escuro";
  return (
    <button
      type="button"
      onClick={alternar}
      aria-label={`Mudar para ${rotulo.toLowerCase()}`}
      className="border border-texto-barra px-3 py-1 text-[0.85rem] whitespace-nowrap text-texto-barra hover:bg-barra-controle"
    >
      {tema ? rotulo : "Tema"}
    </button>
  );
}
