"use client";

import { useEffect, useState } from "react";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import { api, mensagemDeErro } from "@/services/api";
import { dataHora, reais } from "@/lib/formato";

// Cancelamento (RN10, §4.4): exige vendedor e motivo de pelo menos 5 caracteres.
// A prazo com parte já paga, a API recusa (CANCELAMENTO_BLOQUEADO) e a mensagem aparece aqui.
export default function ModalCancelar({ venda, onFechar, onCancelada }) {
  const { vendedor } = useVendedor();
  const [motivo, setMotivo] = useState("");
  const [erroCampo, setErroCampo] = useState(null);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    setMotivo("");
    setErroCampo(null);
    setErro(null);
  }, [venda?.id]);

  async function confirmar(evento) {
    evento.preventDefault();
    if (motivo.trim().length < 5) {
      setErroCampo("Escreva o motivo com pelo menos 5 letras, por exemplo: cliente desistiu.");
      return;
    }
    setErroCampo(null);
    setErro(null);
    setSalvando(true);
    try {
      const cancelada = await api.post(`/vendas/${venda.id}/cancelar`, { vendedor_id: vendedor.id, motivo: motivo.trim() });
      onCancelada(cancelada);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  const aPrazo = venda?.forma_pagamento === "A_PRAZO";

  return (
    <Modal
      aberto={Boolean(venda)}
      titulo={venda ? `Cancelar venda #${venda.id}` : ""}
      onFechar={onFechar}
      rodape={
        <>
          <Botao onClick={onFechar}>Voltar</Botao>
          <Botao type="submit" form="form-cancelar" variante="perigo" carregando={salvando} disabled={!vendedor}>
            Confirmar cancelamento
          </Botao>
        </>
      }
    >
      {venda && (
        <form id="form-cancelar" onSubmit={confirmar} className="flex flex-col gap-5" noValidate>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 border-2 border-borda bg-superficie-2 p-4">
            <dt className="text-texto-secundario">Data</dt>
            <dd>{dataHora(venda.criado_em)}</dd>
            <dt className="text-texto-secundario">Cliente</dt>
            <dd>{venda.cliente_nome ?? "Consumidor no balcão"}</dd>
            <dt className="text-texto-secundario">Pagamento</dt>
            <dd>{aPrazo ? "A prazo" : "À vista"}</dd>
            <dt className="text-texto-secundario">Total</dt>
            <dd className="font-mono font-bold">{reais(venda.total)}</dd>
          </dl>

          <p>
            Os produtos voltam para o estoque.{" "}
            {aPrazo
              ? `O total sai do saldo devedor de ${venda.cliente_nome}.`
              : "O dinheiro é devolvido ao cliente fora do sistema."}
          </p>

          {!vendedor && <Alerta tipo="aviso">Escolha o vendedor no topo da tela para cancelar.</Alerta>}

          <Campo
            rotulo="Motivo do cancelamento"
            como="textarea"
            rows={3}
            value={motivo}
            onChange={(e) => setMotivo(e.target.value)}
            maxLength={200}
            erro={erroCampo}
            ajuda={vendedor ? `Fica gravado na venda, com o nome de ${vendedor.nome}.` : undefined}
          />

          <Alerta tipo="erro">{erro}</Alerta>
        </form>
      )}
    </Modal>
  );
}
