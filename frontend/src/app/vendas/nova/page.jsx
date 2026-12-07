"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import BuscaProduto from "@/components/pdv/BuscaProduto";
import Carrinho from "@/components/pdv/Carrinho";
import Confirmacao from "@/components/pdv/Confirmacao";
import Pagamento from "@/components/pdv/Pagamento";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { api, mensagemDeErro } from "@/services/api";
import { adicionarItem, lerQuantidade, totalCarrinho } from "@/lib/carrinho";
import { novaChave } from "@/lib/chave";
import { apagarRascunho, lerRascunho, salvarRascunho, tentativaIncerta } from "@/lib/pdv";

const comVirgula = (valor) => valor.replace(".", ",");
const armazenamento = () => (typeof window === "undefined" ? null : window.sessionStorage);

// A venda no balcão (§4.1).
export default function NovaVenda() {
  const { vendedor } = useVendedor();
  const [itens, setItens] = useState([]); // { produto, quantidade, texto, erro }
  const [forma, setForma] = useState("A_VISTA");
  const [cliente, setCliente] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState(null);
  // A última tentativa ficou sem resposta: talvez a venda já esteja gravada. O carrinho trava
  // até reenviar (a mesma chave devolve a venda gravada) ou descartar.
  const [incerta, setIncerta] = useState(false);
  const [recuperada, setRecuperada] = useState(false);
  const [concluida, setConcluida] = useState(null); // { venda, repetida }
  const [pronta, setPronta] = useState(false);
  // Uma chave por venda (§7.2): criada no primeiro envio, a mesma em toda nova tentativa
  // (inclusive depois de recarregar a página) e trocada só depois de uma venda concluída.
  const chave = useRef(null);
  const refBusca = useRef(null);
  const refsQuantidade = useRef(new Map());
  const focarQuantidade = useRef(null);

  // Recupera a venda aberta nesta aba (rede travou e o atendente recarregou).
  useEffect(() => {
    const rascunho = lerRascunho(armazenamento());
    if (rascunho) {
      chave.current = rascunho.chave ?? null;
      setItens(rascunho.itens ?? []);
      setForma(rascunho.forma ?? "A_VISTA");
      setCliente(rascunho.cliente ?? null);
      setIncerta(Boolean(rascunho.incerta));
      setRecuperada((rascunho.itens ?? []).length > 0);
    }
    setPronta(true);
  }, []);

  useEffect(() => {
    if (!pronta || concluida) return;
    if (itens.length === 0 && !cliente && !incerta && !chave.current) apagarRascunho(armazenamento());
    else salvarRascunho(armazenamento(), { chave: chave.current, itens, forma, cliente, incerta });
  }, [pronta, concluida, itens, forma, cliente, incerta]);

  // Depois de adicionar, o foco vai para a quantidade da linha: digita e Enter volta à busca.
  useEffect(() => {
    if (focarQuantidade.current == null) return;
    const campo = refsQuantidade.current.get(focarQuantidade.current);
    focarQuantidade.current = null;
    campo?.focus();
    campo?.select();
  }, [itens]);

  const bloqueado = salvando || incerta;

  function adicionar(produto) {
    if (bloqueado) return;
    setErro(null);
    setRecuperada(false);
    setItens((atuais) => {
      const somados = adicionarItem(
        atuais.map(({ produto: p, quantidade }) => ({ produto: p, quantidade })),
        produto,
        "1",
      );
      return somados.map((item) => {
        const antes = atuais.find((a) => a.produto.id === item.produto.id);
        if (item.produto.id === produto.id || !antes) return { ...item, texto: comVirgula(item.quantidade), erro: null };
        return antes;
      });
    });
    focarQuantidade.current = produto.id;
  }

  function mudarQuantidade(produtoId, texto) {
    setErro(null);
    setItens((atuais) =>
      atuais.map((item) => {
        if (item.produto.id !== produtoId) return item;
        const lido = lerQuantidade(texto, item.produto.unidade);
        return lido.erro ? { ...item, texto, erro: lido.erro } : { ...item, texto, quantidade: lido.valor, erro: null };
      }),
    );
  }

  function remover(produtoId) {
    setErro(null);
    setItens((atuais) => atuais.filter((item) => item.produto.id !== produtoId));
    refBusca.current?.focus();
  }

  const motivoBloqueio = !vendedor
    ? "Escolha o vendedor no topo da tela."
    : itens.length === 0
      ? "Adicione pelo menos um produto."
      : itens.some((item) => item.erro)
        ? "Corrija as quantidades marcadas em vermelho."
        : forma === "A_PRAZO" && !cliente
          ? "Venda a prazo: escolha ou cadastre o cliente."
          : null;

  async function finalizar() {
    if (motivoBloqueio || salvando) return;
    setErro(null);
    setSalvando(true);
    chave.current ??= novaChave();
    // Grava a chave antes de enviar: se a página for recarregada no meio, a mesma chave volta.
    salvarRascunho(armazenamento(), { chave: chave.current, itens, forma, cliente, incerta: true });
    try {
      const { status, dados } = await api.postComStatus(
        "/vendas",
        {
          vendedor_id: vendedor.id,
          cliente_id: cliente?.id ?? null,
          forma_pagamento: forma,
          itens: itens.map((item) => ({ produto_id: item.produto.id, quantidade: item.quantidade })),
        },
        { "Idempotency-Key": chave.current },
      );
      apagarRascunho(armazenamento());
      setConcluida({ venda: dados, repetida: status === 200 });
    } catch (e) {
      // O carrinho fica como está e a chave não muda: reenviar não duplica a venda.
      setIncerta(tentativaIncerta(e));
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  function novaVenda() {
    apagarRascunho(armazenamento());
    chave.current = null;
    setItens([]);
    setForma("A_VISTA");
    setCliente(null);
    setErro(null);
    setIncerta(false);
    setRecuperada(false);
    setConcluida(null);
  }

  if (concluida) {
    return (
      <>
        <Cabecalho titulo="Venda concluída" />
        <Confirmacao venda={concluida.venda} repetida={concluida.repetida} onNovaVenda={novaVenda} />
      </>
    );
  }

  return (
    <>
      <Cabecalho titulo="Nova venda" subtitulo="Busque o produto, ajuste a quantidade e finalize." />
      <div className="mb-4 flex flex-col gap-2">
        {recuperada && !incerta && (
          <Alerta tipo="info">Venda em andamento recuperada depois de recarregar a página.</Alerta>
        )}
        {incerta && (
          <Alerta tipo="aviso" titulo="Não deu para confirmar se esta venda foi gravada">
            <p>
              Clique em <b>Finalizar Venda</b> de novo quando a conexão voltar: se ela já estiver gravada, o sistema mostra a
              mesma venda, sem cobrar duas vezes. Por isso o carrinho fica travado até lá.
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-3">
              <Botao tamanho="pequeno" onClick={novaVenda}>
                Descartar e começar outra venda
              </Botao>
              <Link href="/vendas" target="_blank" className="text-[0.9rem] underline">
                Conferir no histórico de vendas
              </Link>
            </div>
          </Alerta>
        )}
      </div>
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_24rem]">
        <div className="flex min-w-0 flex-col gap-6">
          <BuscaProduto onAdicionar={adicionar} refBusca={refBusca} bloqueado={bloqueado} />
          <Carrinho
            itens={itens}
            bloqueado={bloqueado}
            onQuantidade={mudarQuantidade}
            onRemover={remover}
            refQuantidade={(id, el) => (el ? refsQuantidade.current.set(id, el) : refsQuantidade.current.delete(id))}
            onConfirmarQuantidade={() => refBusca.current?.focus()}
          />
        </div>
        <Pagamento
          forma={forma}
          onForma={setForma}
          cliente={cliente}
          onCliente={setCliente}
          bloqueado={bloqueado}
          total={totalCarrinho(itens.filter((item) => !item.erro))}
          motivoBloqueio={motivoBloqueio}
          salvando={salvando}
          erro={erro}
          onFinalizar={finalizar}
        />
      </div>
    </>
  );
}
