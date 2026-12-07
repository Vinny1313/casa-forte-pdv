"use client";

import { useEffect, useRef } from "react";

// Painel lateral sobre a tela (como no wireframe de Produtos). Usa <dialog>: o navegador
// prende o foco dentro dele e fecha com Esc, sem biblioteca.
export default function Modal({ aberto, titulo, onFechar, rodape, largura = "max-w-xl", children }) {
  const ref = useRef(null);
  const cliqueComecouFora = useRef(false);

  useEffect(() => {
    const dialogo = ref.current;
    if (!dialogo) return;
    if (aberto && !dialogo.open) {
      dialogo.showModal();
      // showModal põe o foco no primeiro botão (o "×"), e um Enter ali fecharia o painel.
      // No balcão quem abre um painel quer digitar: o foco vai para o primeiro campo.
      dialogo.querySelector("input:not([type=hidden]), select, textarea")?.focus();
    }
    if (!aberto && dialogo.open) dialogo.close();
  }, [aberto]);

  return (
    <dialog
      ref={ref}
      onCancel={(evento) => {
        evento.preventDefault();
        onFechar();
      }}
      // Fecha ao clicar fora só se o clique começou fora: selecionar texto num campo e soltar
      // o mouse fora do painel também gera um "click" no <dialog>, e apagaria o que foi digitado.
      onMouseDown={(evento) => {
        cliqueComecouFora.current = evento.target === ref.current;
      }}
      onClick={(evento) => {
        if (evento.target === ref.current && cliqueComecouFora.current) onFechar();
        cliqueComecouFora.current = false;
      }}
      className={`m-0 ml-auto h-dvh max-h-dvh w-full ${largura} border-0 border-l-4 border-borda-forte bg-superficie p-0 text-texto`}
    >
      {aberto && (
        <div className="flex h-full flex-col">
          <header className="flex items-center justify-between gap-4 border-b-2 border-borda-forte bg-superficie-2 px-6 py-4">
            <h2 className="titulo-marca text-[1.4rem] font-black">{titulo}</h2>
            <button
              type="button"
              onClick={onFechar}
              aria-label="Fechar"
              className="border-2 border-transparent px-2 text-[1.6rem] leading-none hover:border-borda-forte"
            >
              ×
            </button>
          </header>
          <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
          {rodape && (
            <footer className="flex justify-end gap-3 border-t-2 border-borda-forte bg-superficie-2 px-6 py-4">{rodape}</footer>
          )}
        </div>
      )}
    </dialog>
  );
}
