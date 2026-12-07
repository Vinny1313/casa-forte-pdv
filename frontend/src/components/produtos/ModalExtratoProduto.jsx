"use client";

import { useEffect, useState } from "react";
import Alerta from "@/components/ui/Alerta";
import Modal from "@/components/ui/Modal";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { api, mensagemDeErro } from "@/services/api";
import { dataHora, qtd } from "@/lib/formato";

function descricao(mov) {
  if (mov.tipo === "ENTRADA") return "Entrada de mercadoria";
  if (mov.tipo === "SAIDA_VENDA") return `Venda #${mov.venda_id}`;
  if (mov.tipo === "ESTORNO_CANCELAMENTO") return `Cancelamento da venda #${mov.venda_id}`;
  return mov.tipo;
}

// Histórico de movimentações do produto: de onde veio e para onde foi cada unidade.
export default function ModalExtratoProduto({ produto, onFechar }) {
  const [movs, setMovs] = useState([]);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    if (!produto) return;
    let ativo = true;
    setMovs([]);
    setErro(null);
    setCarregando(true);
    api
      .get(`/produtos/${produto.id}/movimentacoes`)
      .then((dados) => ativo && setMovs(dados))
      .catch((e) => ativo && setErro(mensagemDeErro(e)))
      .finally(() => ativo && setCarregando(false));
    return () => {
      ativo = false;
    };
  }, [produto]);

  return (
    <Modal aberto={Boolean(produto)} titulo={produto ? `Extrato: ${produto.nome}` : "Extrato"} onFechar={onFechar} largura="max-w-4xl">
      {produto && (
        <div className="flex flex-col gap-4">
          <p>
            Estoque atual: <b>{qtd(produto.estoque_atual, produto.unidade)}</b>
          </p>
          <Alerta tipo="erro">{erro}</Alerta>
          <Tabela
            carregando={carregando}
            vazio="Nenhuma movimentação registrada."
            colunas={[
              { titulo: "Quando" },
              { titulo: "Movimento" },
              { titulo: "Quantidade", direita: true },
              { titulo: "Saldo", direita: true },
              { titulo: "Vendedor" },
            ]}
          >
            {movs.map((mov) => {
              const sai = mov.tipo === "SAIDA_VENDA";
              return (
                <tr key={mov.id}>
                  <Celula className="whitespace-nowrap">{dataHora(mov.criado_em)}</Celula>
                  <Celula>{descricao(mov)}</Celula>
                  <Celula direita mono className={`font-bold whitespace-nowrap ${sai ? "text-erro" : "text-sucesso"}`}>
                    {sai ? "−" : "+"}
                    {qtd(mov.quantidade, produto.unidade)}
                  </Celula>
                  <Celula direita mono className="whitespace-nowrap">
                    {qtd(mov.saldo_anterior, produto.unidade)} → {qtd(mov.saldo_posterior, produto.unidade)}
                  </Celula>
                  <Celula>{mov.vendedor.nome}</Celula>
                </tr>
              );
            })}
          </Tabela>
        </div>
      )}
    </Modal>
  );
}
