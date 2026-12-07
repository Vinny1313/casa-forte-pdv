"use client";

import { useId } from "react";

export const classeEntrada =
  "w-full border-2 border-borda-forte bg-superficie px-3 py-2 text-texto placeholder:text-texto-secundario disabled:opacity-60";

// Campo com rótulo, texto de ajuda, erro e um sufixo opcional (a unidade ao lado da quantidade, §10).
export default function Campo({ rotulo, ajuda, erro, sufixo, como = "input", className = "", children, ...resto }) {
  const id = useId();
  const idAjuda = ajuda || erro ? `${id}-ajuda` : undefined;
  const Elemento = como;

  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      <label htmlFor={id} className="font-bold">
        {rotulo}
      </label>
      <div className="flex">
        <Elemento
          id={id}
          aria-invalid={erro ? true : undefined}
          aria-describedby={idAjuda}
          className={`${classeEntrada} ${erro ? "border-erro" : ""}`}
          {...resto}
        >
          {children}
        </Elemento>
        {sufixo && (
          <span className="flex items-center border-2 border-l-0 border-borda-forte bg-superficie-2 px-3 font-bold whitespace-nowrap">
            {sufixo}
          </span>
        )}
      </div>
      {(erro || ajuda) && (
        <p id={idAjuda} className={`text-[0.85rem] ${erro ? "font-bold text-erro" : "text-texto-secundario"}`}>
          {erro || ajuda}
        </p>
      )}
    </div>
  );
}
