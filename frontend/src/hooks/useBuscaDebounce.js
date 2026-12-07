"use client";

import { useEffect, useState } from "react";

// Devolve o valor só depois de 250 ms sem digitação (§10), para não chamar a API a cada tecla.
export function useBuscaDebounce(valor, atraso = 250) {
  const [atrasado, setAtrasado] = useState(valor);
  useEffect(() => {
    const id = setTimeout(() => setAtrasado(valor), atraso);
    return () => clearTimeout(id);
  }, [valor, atraso]);
  return atrasado;
}
