"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import ModalPagamento from "@/components/fiado/ModalPagamento";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { api, mensagemDeErro } from "@/services/api";
import { cpfCnpj, data, dataHora, qtd, reais, telefone } from "@/lib/formato";

const TIPOS = {
  VENDA: { rotulo: "Venda a prazo", classe: "border-borda-forte" },
  PAGAMENTO: { rotulo: "Pagamento", classe: "border-sucesso text-sucesso" },
  CANCELAMENTO: { rotulo: "Cancelamento", classe: "border-erro text-erro" },
};

// Extrato do cliente (§4.3, item 3): em ordem cronológica, cada venda a prazo com os materiais
// retirados, cada pagamento, cada cancelamento e o saldo depois de cada lançamento.
export default function ExtratoCliente() {
  const { id } = useParams();
  const [cliente, setCliente] = useState(null);
  const [lancamentos, setLancamentos] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [pagando, setPagando] = useState(false);

  const carregar = useCallback(async () => {
    setCarregando(true);
    try {
      const [dados, extrato] = await Promise.all([api.get(`/clientes/${id}`), api.get(`/clientes/${id}/extrato`)]);
      setCliente(dados);
      setLancamentos(extrato);
      setErro(null);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setCarregando(false);
    }
  }, [id]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  const devendo = cliente && Number(cliente.saldo_devedor) > 0;

  return (
    <>
      <nav aria-label="Caminho" className="mb-4 text-texto-secundario">
        <Link href="/fiado" className="underline">
          ← Fiado
        </Link>{" "}
        ·{" "}
        <Link href="/clientes" className="underline">
          Clientes
        </Link>{" "}
        / <span className="font-bold text-texto">Extrato do cliente</span>
      </nav>

      <Alerta tipo="erro">{erro}</Alerta>

      {cliente && (
        <section className="mb-5 flex flex-wrap items-center justify-between gap-5 border-2 border-borda-forte bg-superficie p-5">
          <div>
            <h1 className="titulo-marca text-[1.9rem] leading-tight font-black">{cliente.nome}</h1>
            <p className="text-texto-secundario">
              {telefone(cliente.telefone)}
              {cliente.cpf_cnpj ? ` · ${cpfCnpj(cliente.cpf_cnpj)}` : ""} · cliente desde {data(cliente.criado_em)}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <div className={`border-2 px-5 py-3 text-right ${devendo ? "border-borda-forte bg-superficie-2" : "border-sucesso"}`}>
              <span className="block text-[0.8rem] font-bold tracking-wide uppercase">Saldo devedor</span>
              <span className="font-mono text-[1.8rem] font-black">{reais(cliente.saldo_devedor)}</span>
              {!devendo && <span className="block text-[0.85rem] font-bold text-sucesso">Quitado</span>}
            </div>
            {devendo && (
              <Botao variante="sucesso" tamanho="grande" onClick={() => setPagando(true)}>
                Registrar pagamento
              </Botao>
            )}
          </div>
        </section>
      )}

      <Alerta tipo="sucesso" className="mb-4">
        {aviso}
      </Alerta>

      <h2 className="mb-2 text-[1.2rem] font-bold">Lançamentos do fiado</h2>
      <Tabela
        carregando={carregando}
        vazio="Nenhuma compra a prazo nem pagamento ainda."
        colunas={[
          { titulo: "Data" },
          { titulo: "Lançamento" },
          { titulo: "Materiais e detalhes" },
          { titulo: "Valor", direita: true },
          { titulo: "Saldo após", direita: true },
        ]}
      >
        {lancamentos.map((l, i) => {
          const tipo = TIPOS[l.tipo];
          const abate = Number(l.valor) < 0;
          return (
            <tr key={`${l.tipo}-${l.venda_id ?? ""}-${i}`}>
              <Celula className="whitespace-nowrap align-top">{dataHora(l.data)}</Celula>
              <Celula className="align-top">
                <span className={`inline-block border-2 px-1.5 text-[0.8rem] font-bold whitespace-nowrap ${tipo.classe}`}>{tipo.rotulo}</span>
                {l.venda_id && (
                  <Link href={`/vendas/${l.venda_id}/comprovante`} className="mt-1 block text-[0.85rem] underline">
                    Venda #{l.venda_id}
                  </Link>
                )}
              </Celula>
              <Celula className="align-top">
                <span className="text-texto-secundario">{l.descricao}</span>
                {l.itens.length > 0 && (
                  <ul className="mt-1">
                    {l.itens.map((item, j) => (
                      <li key={j} className="font-mono text-[0.9rem]">
                        {qtd(item.quantidade, item.unidade)} · {item.produto_nome} · {reais(item.subtotal)}
                      </li>
                    ))}
                  </ul>
                )}
              </Celula>
              <Celula direita mono className={`align-top font-bold whitespace-nowrap ${abate ? "text-sucesso" : ""}`}>
                {abate ? `− ${reais(-Number(l.valor))}` : `+ ${reais(l.valor)}`}
              </Celula>
              <Celula direita mono className="align-top font-bold whitespace-nowrap">
                {reais(l.saldo_apos)}
              </Celula>
            </tr>
          );
        })}
      </Tabela>

      <ModalPagamento
        cliente={pagando ? cliente : null}
        onFechar={() => setPagando(false)}
        onRegistrado={async (pagamento) => {
          setPagando(false);
          setAviso(`Pagamento de ${reais(pagamento.valor)} registrado. Saldo agora: ${reais(pagamento.saldo_devedor)}.`);
          await carregar();
        }}
      />
    </>
  );
}
