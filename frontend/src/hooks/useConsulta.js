"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { mensagemDeErro } from "@/services/api";

// Lista carregada da API que recarrega quando os filtros mudam. Respostas que chegam
// fora de ordem (o filtro mudou no meio) são descartadas: a tela mostra sempre a última busca.
// buscar: função sem argumentos que devolve a promessa; deps: o que faz buscar de novo.
export function useConsulta(buscar, deps, inicial = []) {
  const [dados, setDados] = useState(inicial);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const pedido = useRef(0);

  const recarregar = useCallback(async () => {
    const meu = ++pedido.current;
    setCarregando(true);
    try {
      const resposta = await buscar();
      if (meu === pedido.current) {
        setDados(resposta);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, deps);

  useEffect(() => {
    recarregar();
  }, [recarregar]);

  return { dados, carregando, erro, setErro, recarregar };
}
