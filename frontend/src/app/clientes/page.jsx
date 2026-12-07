"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import Cabecalho from "@/components/Cabecalho";
import FormCliente from "@/components/clientes/FormCliente";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import { classeEntrada } from "@/components/ui/Campo";
import Modal from "@/components/ui/Modal";
import Tabela, { Celula } from "@/components/ui/Tabela";
import { useBuscaDebounce } from "@/hooks/useBuscaDebounce";
import { api, mensagemDeErro } from "@/services/api";
import { cpfCnpj, reais, telefone } from "@/lib/formato";

export default function Clientes() {
  const [busca, setBusca] = useState("");
  const termo = useBuscaDebounce(busca.trim());
  const [comDebito, setComDebito] = useState(false);
  const [clientes, setClientes] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [formulario, setFormulario] = useState(null); // null | { cliente? }
  const pedido = useRef(0);

  const carregar = useCallback(async () => {
    const meu = ++pedido.current;
    setCarregando(true);
    try {
      const dados = await api.get("/clientes", { q: termo || undefined, com_debito: comDebito || undefined });
      if (meu === pedido.current) {
        setClientes(dados);
        setErro(null);
      }
    } catch (e) {
      if (meu === pedido.current) setErro(mensagemDeErro(e));
    } finally {
      if (meu === pedido.current) setCarregando(false);
    }
  }, [termo, comDebito]);

  useEffect(() => {
    carregar();
  }, [carregar]);

  return (
    <>
      <Cabecalho titulo="Clientes" subtitulo="Cadastro e quem está devendo no fiado.">
        <Botao variante="primario" onClick={() => setFormulario({})}>
          + Novo cliente
        </Botao>
      </Cabecalho>

      <div className="mb-4 flex flex-wrap items-center gap-4 border-2 border-borda-forte bg-superficie p-4">
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          maxLength={100}
          placeholder="Buscar por nome ou telefone…"
          aria-label="Buscar cliente por nome ou telefone"
          className={`${classeEntrada} min-w-64 flex-1`}
        />
        <label className="flex items-center gap-2 font-bold">
          <input type="checkbox" checked={comDebito} onChange={(e) => setComDebito(e.target.checked)} className="size-5 accent-[var(--acao)]" />
          Só com débito
        </label>
      </div>

      <div className="mb-4 flex flex-col gap-2">
        <Alerta tipo="erro">{erro}</Alerta>
        <Alerta tipo="sucesso">{aviso}</Alerta>
      </div>

      <Tabela
        carregando={carregando}
        vazio={termo ? `Nenhum cliente com "${termo}".` : "Nenhum cliente neste filtro."}
        colunas={[
          { titulo: "Cliente" },
          { titulo: "Telefone" },
          { titulo: "CPF / CNPJ" },
          { titulo: "Deve", direita: true },
          { titulo: "Ações", direita: true },
        ]}
      >
        {clientes.map((c) => {
          const deve = Number(c.saldo_devedor) > 0;
          return (
            <tr key={c.id}>
              <Celula>
                <Link href={`/clientes/${c.id}`} className="font-bold underline decoration-2 underline-offset-4 hover:text-acao">
                  {c.nome}
                </Link>
              </Celula>
              <Celula mono className="whitespace-nowrap">
                {telefone(c.telefone)}
              </Celula>
              <Celula mono className="whitespace-nowrap text-texto-secundario">
                {c.cpf_cnpj ? cpfCnpj(c.cpf_cnpj) : "—"}
              </Celula>
              <Celula direita mono className={`font-bold whitespace-nowrap ${deve ? "text-erro" : "text-sucesso"}`}>
                {deve ? reais(c.saldo_devedor) : "Em dia"}
              </Celula>
              <Celula direita>
                <Botao tamanho="pequeno" onClick={() => setFormulario({ cliente: c })}>
                  Editar
                </Botao>
              </Celula>
            </tr>
          );
        })}
      </Tabela>

      <Modal
        aberto={Boolean(formulario)}
        titulo={formulario?.cliente ? `Editar: ${formulario.cliente.nome}` : "Novo cliente"}
        onFechar={() => setFormulario(null)}
      >
        {formulario && (
          <FormCliente
            key={formulario.cliente?.id ?? "novo"}
            cliente={formulario.cliente}
            onCancelar={() => setFormulario(null)}
            onSalvo={async (salvo) => {
              setFormulario(null);
              setErro(null);
              setAviso(formulario.cliente ? `Alterações salvas: ${salvo.nome}.` : `Cadastro salvo: ${salvo.nome}.`);
              await carregar();
            }}
          />
        )}
      </Modal>
    </>
  );
}
