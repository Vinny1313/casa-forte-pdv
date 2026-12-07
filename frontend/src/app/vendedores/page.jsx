"use client";

import { useCallback, useEffect, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import { useVendedor } from "@/components/SeletorVendedor";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { api, mensagemDeErro } from "@/services/api";

export default function Vendedores() {
  const { recarregar: recarregarSeletor } = useVendedor();
  const [lista, setLista] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [nome, setNome] = useState("");
  const [salvando, setSalvando] = useState(false);
  const [alterando, setAlterando] = useState(null);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);

  const carregar = useCallback(async () => {
    try {
      setLista(await api.get("/vendedores"));
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  async function adicionar(evento) {
    evento.preventDefault();
    setErro(null);
    setAviso(null);
    setSalvando(true);
    try {
      const novo = await api.post("/vendedores", { nome });
      setNome("");
      setAviso(`${novo.nome} entrou na lista de vendedores.`);
      await Promise.all([carregar(), recarregarSeletor()]);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  async function alternarAtivo(v) {
    setErro(null);
    setAviso(null);
    setAlterando(v.id);
    try {
      await api.put(`/vendedores/${v.id}`, { ativo: !v.ativo });
      setAviso(v.ativo ? `${v.nome} saiu do seletor. O histórico continua salvo.` : `${v.nome} voltou ao seletor.`);
      await Promise.all([carregar(), recarregarSeletor()]);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setAlterando(null);
    }
  }

  return (
    <>
      <Cabecalho titulo="Vendedores" subtitulo="Quem aparece no seletor do topo. Inativar não apaga o histórico." />

      <form onSubmit={adicionar} className="mb-5 flex flex-wrap items-end gap-3 border-2 border-borda-forte bg-superficie p-4">
        <Campo
          rotulo="Novo vendedor"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          maxLength={80}
          required
          placeholder="Nome"
          className="min-w-64 flex-1"
        />
        <Botao type="submit" variante="primario" carregando={salvando}>
          Adicionar
        </Botao>
      </form>

      <div className="mb-4 flex flex-col gap-2">
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <Tabela
        carregando={carregando}
        vazio="Nenhum vendedor cadastrado."
        colunas={[{ titulo: "Nome" }, { titulo: "Situação" }, { titulo: "Ações", direita: true }]}
      >
        {lista.map((v) => (
          <tr key={v.id} className={v.ativo ? "" : "text-texto-secundario"}>
            <Celula className="font-bold">{v.nome}</Celula>
            <Celula>{v.ativo ? "Ativo" : "Inativo"}</Celula>
            <Celula direita>
              <Botao
                tamanho="pequeno"
                variante={v.ativo ? "perigo" : "secundario"}
                carregando={alterando === v.id}
                onClick={() => alternarAtivo(v)}
              >
                {v.ativo ? "Inativar" : "Reativar"}
              </Botao>
            </Celula>
          </tr>
        ))}
      </Tabela>
    </>
  );
}
