"use client";

import { useEffect, useRef, useState } from "react";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import { api, mensagemDeErro } from "@/services/api";
import { lerDinheiro } from "@/lib/carrinho";
import { novaChave } from "@/lib/chave";
import { reais, telefone } from "@/lib/formato";

// Pagamento de fiado (RN06). O saldo fica à vista; se o valor passar dele, a API recusa (CA09)
// e a mensagem dela aparece aqui. O pagamento registra quem recebeu.
// cliente: { id, nome, telefone, saldo_devedor }
export default function ModalPagamento({ cliente, onFechar, onRegistrado }) {
  const { vendedor } = useVendedor();
  const [valor, setValor] = useState("");
  const [erroCampo, setErroCampo] = useState(null);
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);
  // Mesma chave até dar certo: se a resposta se perder e o atendente clicar de novo, a API devolve
  // o pagamento já gravado em vez de abater a dívida duas vezes.
  const chave = useRef(null);

  useEffect(() => {
    chave.current = novaChave();
    setValor("");
    setErroCampo(null);
    setErro(null);
  }, [cliente?.id]);

  async function confirmar(evento) {
    evento.preventDefault();
    const lido = lerDinheiro(valor);
    if (lido.erro) {
      setErroCampo(lido.erro);
      return;
    }
    setErroCampo(null);
    setErro(null);
    setSalvando(true);
    try {
      const corpo = { cliente_id: cliente.id, valor: lido.valor, vendedor_id: vendedor.id };
      const pagamento = await api.post("/fiado/pagamentos", corpo, { "Idempotency-Key": chave.current });
      chave.current = novaChave();
      onRegistrado(pagamento);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal
      aberto={Boolean(cliente)}
      titulo="Registrar pagamento"
      onFechar={onFechar}
      rodape={
        <>
          <Botao onClick={onFechar}>Cancelar</Botao>
          <Botao type="submit" form="form-pagamento" variante="sucesso" carregando={salvando} disabled={!vendedor}>
            Registrar pagamento
          </Botao>
        </>
      }
    >
      {cliente && (
        <form id="form-pagamento" onSubmit={confirmar} className="flex flex-col gap-5" noValidate>
          <div className="flex items-center justify-between gap-4 border-2 border-borda bg-superficie-2 p-4">
            <div>
              <span className="block text-[1.15rem] font-bold">{cliente.nome}</span>
              <span className="text-texto-secundario">{telefone(cliente.telefone)}</span>
            </div>
            <div className="text-right">
              <span className="block text-[0.8rem] font-bold tracking-wide uppercase">Saldo devedor</span>
              <span className="font-mono text-[1.6rem] font-black">{reais(cliente.saldo_devedor)}</span>
            </div>
          </div>

          {!vendedor && <Alerta tipo="aviso">Escolha o vendedor no topo da tela para registrar o pagamento.</Alerta>}

          <div className="flex flex-col gap-2">
            <Campo
              rotulo="Valor recebido"
              inputMode="decimal"
              value={valor}
              onChange={(e) => setValor(e.target.value)}
              sufixo="R$"
              erro={erroCampo}
              ajuda={vendedor ? `Pagamento total ou parcial. Recebido por ${vendedor.nome}.` : undefined}
            />
            <Botao tamanho="pequeno" className="self-start" onClick={() => setValor(reais(cliente.saldo_devedor).replace("R$ ", ""))}>
              Preencher com o saldo todo
            </Botao>
          </div>

          <Alerta tipo="erro">{erro}</Alerta>
        </form>
      )}
    </Modal>
  );
}
