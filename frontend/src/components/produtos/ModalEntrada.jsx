"use client";

import { useEffect, useRef, useState } from "react";
import FotoProduto from "@/components/FotoProduto";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import { api, mensagemDeErro } from "@/services/api";
import { novaChave } from "@/lib/chave";
import { ROTULO_UNIDADE, parseDecimal, qtd } from "@/lib/formato";

// Entrada de mercadoria (§4.2). Exige vendedor, aceita vírgula e mostra a unidade ao lado (§10).
export default function ModalEntrada({ produto, onFechar, onRegistrada }) {
  const { vendedor } = useVendedor();
  const [quantidade, setQuantidade] = useState("");
  const [erroCampo, setErroCampo] = useState(null);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);
  // Mesma chave até dar certo: clique repetido depois de resposta perdida não soma a carga duas vezes.
  const chave = useRef(null);

  useEffect(() => {
    chave.current = novaChave();
    setQuantidade("");
    setErroCampo(null);
    setErro(null);
  }, [produto?.id]);

  async function confirmar(evento) {
    evento.preventDefault();
    const valor = parseDecimal(quantidade);
    if (!valor || Number(valor) <= 0) {
      setErroCampo("Informe a quantidade recebida, por exemplo 30 ou 7,5.");
      return;
    }
    setErroCampo(null);
    setErro(null);
    setSalvando(true);
    try {
      const corpo = { quantidade: valor, vendedor_id: vendedor.id };
      const mov = await api.post(`/produtos/${produto.id}/entradas`, corpo, { "Idempotency-Key": chave.current });
      chave.current = novaChave();
      onRegistrada(mov);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal
      aberto={Boolean(produto)}
      titulo="Dar entrada em estoque"
      onFechar={onFechar}
      rodape={
        <>
          <Botao onClick={onFechar}>Cancelar</Botao>
          <Botao type="submit" form="form-entrada" variante="primario" carregando={salvando} disabled={!vendedor}>
            Confirmar entrada
          </Botao>
        </>
      }
    >
      {produto && (
        <form id="form-entrada" onSubmit={confirmar} className="flex flex-col gap-5" noValidate>
          <div className="flex gap-4 border-2 border-borda bg-superficie-2 p-4">
            <FotoProduto imagem={produto.imagem} nome={produto.nome} tamanho="size-20" />
            <div className="flex flex-1 flex-col gap-1">
              <span className="text-[0.85rem] text-texto-secundario">Produto selecionado</span>
              <span className="text-[1.15rem] font-bold">{produto.nome}</span>
              <span>
                Estoque atual:{" "}
                <b className={produto.estoque_baixo ? "text-erro" : ""}>{qtd(produto.estoque_atual, produto.unidade)}</b>
                <span className="text-texto-secundario"> · mínimo {qtd(produto.estoque_minimo, produto.unidade)}</span>
              </span>
            </div>
          </div>

          {!vendedor && <Alerta tipo="aviso">Escolha o vendedor no topo da tela para registrar a entrada.</Alerta>}

          <Campo
            rotulo="Quantidade de entrada"
            inputMode="decimal"
            value={quantidade}
            onChange={(e) => setQuantidade(e.target.value)}
            sufixo={ROTULO_UNIDADE[produto.unidade]}
            erro={erroCampo}
            ajuda={vendedor ? `Quantidade recebida do fornecedor. Registrada por ${vendedor.nome}.` : undefined}
            autoFocus
          />

          <Alerta tipo="erro">{erro}</Alerta>
        </form>
      )}
    </Modal>
  );
}
