"use client";

import { useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import BuscaProduto from "@/components/pdv/BuscaProduto";
import Carrinho from "@/components/pdv/Carrinho";
import Confirmacao from "@/components/pdv/Confirmacao";
import Pagamento from "@/components/pdv/Pagamento";
import { useVendedor } from "@/components/SeletorVendedor";
import { api, mensagemDeErro } from "@/services/api";
import { adicionarItem, lerQuantidade, totalCarrinho } from "@/lib/carrinho";
import { novaChave } from "@/lib/chave";

const comVirgula = (valor) => valor.replace(".", ",");

// A venda no balcão (§4.1).
export default function NovaVenda() {
  const { vendedor } = useVendedor();
  const [itens, setItens] = useState([]); // { produto, quantidade, texto, erro }
  const [forma, setForma] = useState("A_VISTA");
  const [cliente, setCliente] = useState(null);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState(null);
  const [concluida, setConcluida] = useState(null);
  const chave = useRef(null);
  const refBusca = useRef(null);
  const refsQuantidade = useRef(new Map());
  const focarQuantidade = useRef(null);

  // Uma chave por venda (§7.2): a mesma em toda nova tentativa, trocada só depois de uma venda concluída.
  useEffect(() => {
    chave.current = novaChave();
  }, []);

  // Depois de adicionar, o foco vai para a quantidade da linha: digita e Enter volta à busca.
  useEffect(() => {
    if (focarQuantidade.current == null) return;
    const campo = refsQuantidade.current.get(focarQuantidade.current);
    focarQuantidade.current = null;
    campo?.focus();
    campo?.select();
  }, [itens]);

  function adicionar(produto) {
    setErro(null);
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
    try {
      const venda = await api.post(
        "/vendas",
        {
          vendedor_id: vendedor.id,
          cliente_id: cliente?.id ?? null,
          forma_pagamento: forma,
          itens: itens.map((item) => ({ produto_id: item.produto.id, quantidade: item.quantidade })),
        },
        { "Idempotency-Key": chave.current },
      );
      setConcluida(venda);
    } catch (e) {
      // O carrinho fica como está e a chave não muda: reenviar não duplica a venda.
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  function novaVenda() {
    chave.current = novaChave();
    setItens([]);
    setForma("A_VISTA");
    setCliente(null);
    setErro(null);
    setConcluida(null);
  }

  if (concluida) {
    return (
      <>
        <Cabecalho titulo="Venda concluída" />
        <Confirmacao venda={concluida} onNovaVenda={novaVenda} />
      </>
    );
  }

  return (
    <>
      <Cabecalho titulo="Nova venda" subtitulo="Busque o produto, ajuste a quantidade e finalize." />
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_24rem]">
        <div className="flex min-w-0 flex-col gap-6">
          <BuscaProduto onAdicionar={adicionar} refBusca={refBusca} />
          <Carrinho
            itens={itens}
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
