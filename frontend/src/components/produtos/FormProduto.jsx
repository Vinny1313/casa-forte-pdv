"use client";

import { useState } from "react";
import FotoProduto from "@/components/FotoProduto";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import { api, mensagemDeErro } from "@/services/api";
import { FOTOS } from "@/lib/fotos";
import { ROTULO_UNIDADE, parseDecimal } from "@/lib/formato";

const UNIDADES = ["UN", "SACO", "M", "KG"];

// "38.00" -> "38,00" para editar no formato que o balcão digita.
const paraCampo = (valor) => (valor === null || valor === undefined ? "" : String(Number(valor)).replace(".", ","));

// Cadastro e edição de produto. O estoque só muda por entrada, venda ou cancelamento:
// na edição não há campo de estoque, só no cadastro (estoque inicial, que vira uma ENTRADA).
export default function FormProduto({ produto, onSalvo, onCancelar }) {
  const editando = Boolean(produto);
  const { vendedor } = useVendedor();
  const [nome, setNome] = useState(produto?.nome ?? "");
  const [unidade, setUnidade] = useState(produto?.unidade ?? "UN");
  const [preco, setPreco] = useState(paraCampo(produto?.preco_venda));
  const [minimo, setMinimo] = useState(paraCampo(produto?.estoque_minimo ?? "0"));
  const [inicial, setInicial] = useState("0");
  const [imagem, setImagem] = useState(produto?.imagem ?? null);
  const [erros, setErros] = useState({});
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);

  const sufixo = ROTULO_UNIDADE[unidade];

  async function salvar(evento) {
    evento.preventDefault();
    const precoOk = parseDecimal(preco);
    const minimoOk = parseDecimal(minimo || "0");
    const inicialOk = parseDecimal(inicial || "0");
    const novosErros = {};
    if (!precoOk || Number(precoOk) <= 0) novosErros.preco = "Informe o preço, por exemplo 38,00.";
    if (minimoOk === null) novosErros.minimo = "Informe um número, por exemplo 10.";
    if (!editando && inicialOk === null) novosErros.inicial = "Informe um número, por exemplo 20.";
    if (!editando && Number(inicialOk) > 0 && !vendedor) novosErros.inicial = "Escolha o vendedor no topo da tela para lançar o estoque inicial.";
    setErros(novosErros);
    if (Object.keys(novosErros).length) return;

    setErro(null);
    setSalvando(true);
    try {
      const corpo = { nome, unidade, preco_venda: precoOk, estoque_minimo: minimoOk };
      if (imagem) corpo.imagem = imagem;
      const salvo = editando
        ? await api.put(`/produtos/${produto.id}`, corpo)
        : await api.post("/produtos", {
            ...corpo,
            estoque_inicial: inicialOk,
            ...(Number(inicialOk) > 0 ? { vendedor_id: vendedor.id } : {}),
          });
      onSalvo(salvo);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <form onSubmit={salvar} className="flex flex-col gap-4" noValidate>
      <Campo rotulo="Nome" value={nome} onChange={(e) => setNome(e.target.value)} maxLength={120} required autoFocus />

      <Campo rotulo="Unidade de venda" como="select" value={unidade} onChange={(e) => setUnidade(e.target.value)}>
        {UNIDADES.map((u) => (
          <option key={u} value={u}>
            {u} ({ROTULO_UNIDADE[u]})
          </option>
        ))}
      </Campo>

      <div className="grid gap-4 sm:grid-cols-2">
        <Campo
          rotulo="Preço de venda"
          inputMode="decimal"
          value={preco}
          onChange={(e) => setPreco(e.target.value)}
          sufixo={`R$ / ${unidade === "UN" ? "un" : unidade.toLowerCase()}`}
          erro={erros.preco}
          placeholder="0,00"
        />
        <Campo
          rotulo="Estoque mínimo"
          inputMode="decimal"
          value={minimo}
          onChange={(e) => setMinimo(e.target.value)}
          sufixo={sufixo}
          erro={erros.minimo}
          ajuda="Abaixo disso o produto aparece destacado."
        />
      </div>

      {!editando && (
        <Campo
          rotulo="Estoque inicial"
          inputMode="decimal"
          value={inicial}
          onChange={(e) => setInicial(e.target.value)}
          sufixo={sufixo}
          erro={erros.inicial}
          ajuda={vendedor ? `Lançado como entrada por ${vendedor.nome}.` : "Lançado como entrada pelo vendedor do topo."}
        />
      )}

      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 font-bold">Foto do produto</legend>
        <div className="grid grid-cols-4 gap-2 sm:grid-cols-7">
          {/* A API ainda não apaga uma foto já salva, então "Sem foto" só aparece no cadastro ou quando não há foto. */}
          {(!editando || !produto?.imagem) && (
            <OpcaoFoto selecionada={imagem === null} onEscolher={() => setImagem(null)} rotulo="Sem foto">
              <FotoProduto imagem={null} nome="Sem foto" tamanho="size-14" />
            </OpcaoFoto>
          )}
          {FOTOS.map((foto) => (
            <OpcaoFoto
              key={foto.caminho}
              selecionada={imagem === foto.caminho}
              onEscolher={() => setImagem(foto.caminho)}
              rotulo={foto.rotulo}
            >
              <FotoProduto imagem={foto.caminho} nome={foto.rotulo} tamanho="size-14" />
            </OpcaoFoto>
          ))}
        </div>
      </fieldset>

      <Alerta tipo="erro">{erro}</Alerta>

      <div className="flex justify-end gap-3 border-t-2 border-borda pt-4">
        <Botao onClick={onCancelar}>Cancelar</Botao>
        <Botao type="submit" variante="primario" carregando={salvando}>
          {editando ? "Salvar alterações" : "Cadastrar produto"}
        </Botao>
      </div>
    </form>
  );
}

function OpcaoFoto({ selecionada, onEscolher, rotulo, children }) {
  return (
    <button
      type="button"
      onClick={onEscolher}
      aria-pressed={selecionada}
      title={rotulo}
      className={`flex flex-col items-center gap-1 border-2 p-1 text-[0.7rem] ${selecionada ? "border-acao bg-superficie-2 font-bold" : "border-transparent hover:border-borda"}`}
    >
      {children}
      <span className="w-full truncate">{rotulo}</span>
    </button>
  );
}
