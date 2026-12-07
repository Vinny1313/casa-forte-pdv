"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import FotoProduto from "@/components/FotoProduto";
import FormProduto from "@/components/produtos/FormProduto";
import ModalEntrada from "@/components/produtos/ModalEntrada";
import ModalExtratoProduto from "@/components/produtos/ModalExtratoProduto";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { classeEntrada } from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { useBuscaDebounce } from "@/hooks/useBuscaDebounce";
import { api, mensagemDeErro } from "@/services/api";
import { qtd, reais } from "@/lib/formato";

const SITUACOES = { ativos: true, inativos: false, todos: undefined };

export default function Produtos() {
  const [busca, setBusca] = useState("");
  const termo = useBuscaDebounce(busca.trim());
  const [somenteBaixo, setSomenteBaixo] = useState(false);
  const [situacao, setSituacao] = useState("ativos");
  const [produtos, setProdutos] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [formulario, setFormulario] = useState(null); // null | { produto? }
  const [entrada, setEntrada] = useState(null);
  const [extrato, setExtrato] = useState(null);
  const [alterando, setAlterando] = useState(null);
  const pedido = useRef(0);

  const carregar = useCallback(async () => {
    const meu = ++pedido.current; // descarta respostas antigas quando a busca muda rápido
    setCarregando(true);
    try {
      const dados = await api.get("/produtos", {
        q: termo || undefined,
        estoque_baixo: somenteBaixo || undefined,
        ativo: SITUACOES[situacao],
      });
      if (meu === pedido.current) {
        setProdutos(dados);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [termo, somenteBaixo, situacao]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  async function alternarAtivo(produto) {
    setErro(null);
    setAviso(null);
    setAlterando(produto.id);
    try {
      await api.put(`/produtos/${produto.id}`, { ativo: !produto.ativo });
      setAviso(produto.ativo ? `${produto.nome} saiu do balcão (produto inativo).` : `${produto.nome} voltou ao balcão.`);
      await carregar();
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setAlterando(null);
    }
  }

  const baixos = produtos.filter((p) => p.ativo && p.estoque_baixo).length;

  return (
    <>
      <Cabecalho titulo="Produtos" subtitulo="Estoque, preço e entrada de mercadoria.">
        <Botao variante="primario" onClick={() => setFormulario({})}>
          + Novo produto
        </Botao>
      </Cabecalho>

      <div className="mb-4 flex flex-wrap items-center gap-4 border-2 border-borda-forte bg-superficie p-4">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          maxLength={100}
          placeholder="Buscar produto pelo nome…"
          aria-label="Buscar produto pelo nome"
          className={`${classeEntrada} min-w-64 flex-1`}
        />
        <label className="flex items-center gap-2 font-bold">
          <input type="checkbox" checked={somenteBaixo} onChange={(e) => setSomenteBaixo(e.target.checked)} className="size-5 accent-[var(--acao)]" />
          Só estoque baixo
        </label>
        <label className="flex items-center gap-2 font-bold">
          Mostrar
          <select value={situacao} onChange={(e) => setSituacao(e.target.value)} className={`${classeEntrada} w-auto`}>
            <option value="ativos">Ativos</option>
            <option value="inativos">Inativos</option>
            <option value="todos">Todos</option>
          </select>
        </label>
      </div>

      <div className="mb-4 flex flex-col gap-2">
        {baixos > 0 && !somenteBaixo && (
          <Alerta tipo="aviso">
            {baixos === 1 ? "1 produto está" : `${baixos} produtos estão`} com estoque no mínimo ou abaixo. Hora de repor.
          </Alerta>
        )}
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <Tabela
        carregando={carregando}
        vazio={termo ? `Nenhum produto com "${termo}".` : "Nenhum produto neste filtro."}
        colunas={[
          { titulo: "Foto" },
          { titulo: "Produto" },
          { titulo: "Preço", direita: true },
          { titulo: "Estoque", direita: true },
          { titulo: "Mínimo", direita: true },
          { titulo: "Ações", direita: true },
        ]}
      >
        {produtos.map((p) => {
          const baixo = p.ativo && p.estoque_baixo;
          return (
            <tr
              key={p.id}
              className={`${baixo ? "bg-alerta-suave" : ""} ${p.ativo ? "" : "text-texto-secundario"}`}
            >
              <Celula className={baixo ? "border-l-8 border-l-alerta" : ""}>
                <FotoProduto imagem={p.imagem} nome={p.nome} />
              </Celula>
              <Celula>
                <span className="block font-bold">{p.nome}</span>
                <span className="mt-1 flex flex-wrap gap-2 text-[0.75rem]">
                  <span className="border border-borda px-1.5 font-mono">{p.unidade}</span>
                  {baixo && <span className="bg-alerta px-1.5 font-bold text-texto-alerta">Estoque baixo</span>}
                  {!p.ativo && <span className="border border-borda px-1.5">Inativo</span>}
                </span>
              </Celula>
              <Celula direita mono className="whitespace-nowrap">
                {reais(p.preco_venda)}
              </Celula>
              <Celula direita mono className={`font-bold whitespace-nowrap ${baixo ? "text-erro" : ""}`}>
                {qtd(p.estoque_atual, p.unidade)}
              </Celula>
              <Celula direita mono className="whitespace-nowrap text-texto-secundario">
                {qtd(p.estoque_minimo, p.unidade)}
              </Celula>
              <Celula direita>
                <div className="flex flex-wrap justify-end gap-2">
                  <Botao tamanho="pequeno" variante="primario" onClick={() => setEntrada(p)} disabled={!p.ativo}>
                    Dar entrada
                  </Botao>
                  <Botao tamanho="pequeno" onClick={() => setExtrato(p)}>
                    Extrato
                  </Botao>
                  <Botao tamanho="pequeno" onClick={() => setFormulario({ produto: p })}>
                    Editar
                  </Botao>
                  <Botao
                    tamanho="pequeno"
                    variante={p.ativo ? "perigo" : "secundario"}
                    carregando={alterando === p.id}
                    onClick={() => alternarAtivo(p)}
                  >
                    {p.ativo ? "Inativar" : "Reativar"}
                  </Botao>
                </div>
              </Celula>
            </tr>
          );
        })}
      </Tabela>
      {!carregando && produtos.length > 0 && (
        <p className="mt-2 text-[0.85rem] text-texto-secundario">
          {produtos.length === 1 ? "1 produto" : `${produtos.length} produtos`}
        </p>
      )}

      <Modal
        aberto={Boolean(formulario)}
        titulo={formulario?.produto ? `Editar: ${formulario.produto.nome}` : "Novo produto"}
        onFechar={() => setFormulario(null)}
        largura="max-w-2xl"
      >
        {formulario && (
          <FormProduto
            key={formulario.produto?.id ?? "novo"}
            produto={formulario.produto}
            onCancelar={() => setFormulario(null)}
            onSalvo={async (salvo) => {
              setFormulario(null);
              setErro(null);
              setAviso(formulario.produto ? `Alterações salvas: ${salvo.nome}.` : `Produto cadastrado: ${salvo.nome}.`);
              await carregar();
            }}
          />
        )}
      </Modal>

      <ModalEntrada
        produto={entrada}
        onFechar={() => setEntrada(null)}
        onRegistrada={async (mov) => {
          const nomeProduto = entrada.nome;
          const unidade = entrada.unidade;
          setEntrada(null);
          setErro(null);
          setAviso(`Entrada de ${qtd(mov.quantidade, unidade)} em ${nomeProduto}. Estoque agora: ${qtd(mov.saldo_posterior, unidade)}.`);
          await carregar();
        }}
      />

      <ModalExtratoProduto produto={extrato} onFechar={() => setExtrato(null)} />
    </>
  );
}
