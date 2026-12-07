"use client";

import { useState } from "react";
import Alerta from "@/components/ui/Alerta";
import Botao from "@/components/ui/Botao";
import Campo from "@/components/ui/Campo";
import { api, mensagemDeErro } from "@/services/api";
import { cpfCnpj as formatarCpfCnpj, telefone as formatarTelefone } from "@/lib/formato";

const digitos = (texto) => texto.replace(/[^0-9]/g, "");

// Cadastro e edição de cliente. Em modo compacto (cadastro rápido no PDV, Tarefa 14)
// mostra só nome e telefone, que bastam para vender a prazo.
export default function FormCliente({ cliente, onSalvo, onCancelar, compacto = false }) {
  const editando = Boolean(cliente);
  const [nome, setNome] = useState(cliente?.nome ?? "");
  const [telefone, setTelefone] = useState(cliente ? formatarTelefone(cliente.telefone) : "");
  const [documento, setDocumento] = useState(cliente?.cpf_cnpj ? formatarCpfCnpj(cliente.cpf_cnpj) : "");
  const [erros, setErros] = useState({});
  const [erro, setErro] = useState(null);
  const [salvando, setSalvando] = useState(false);

  async function salvar(evento) {
    evento.preventDefault();
    const novosErros = {};
    if (!nome.trim()) novosErros.nome = "Informe o nome do cliente.";
    if (![10, 11].includes(digitos(telefone).length)) novosErros.telefone = "Informe DDD e número, por exemplo (92) 99999-0000.";
    if (documento.trim() && ![11, 14].includes(digitos(documento).length)) novosErros.documento = "CPF tem 11 dígitos e CNPJ tem 14.";
    setErros(novosErros);
    if (Object.keys(novosErros).length) return;

    setErro(null);
    setSalvando(true);
    try {
      const corpo = { nome, telefone: digitos(telefone) };
      if (!compacto) corpo.cpf_cnpj = documento.trim() ? digitos(documento) : null;
      const salvo = editando ? await api.put(`/clientes/${cliente.id}`, corpo) : await api.post("/clientes", corpo);
      onSalvo(salvo);
    } catch (e) {
      setErro(mensagemDeErro(e));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <form onSubmit={salvar} className="flex flex-col gap-4" noValidate>
      <Campo rotulo="Nome" value={nome} onChange={(e) => setNome(e.target.value)} maxLength={120} erro={erros.nome} autoFocus />
      <Campo
        rotulo="Telefone"
        type="tel"
        inputMode="tel"
        value={telefone}
        onChange={(e) => setTelefone(e.target.value)}
        maxLength={20}
        erro={erros.telefone}
        placeholder="(92) 99999-0000"
      />
      {!compacto && (
        <Campo
          rotulo="CPF ou CNPJ (opcional)"
          inputMode="numeric"
          value={documento}
          onChange={(e) => setDocumento(e.target.value)}
          maxLength={20}
          erro={erros.documento}
        />
      )}

      <Alerta tipo="erro">{erro}</Alerta>

      <div className="flex justify-end gap-3 border-t-2 border-borda pt-4">
        {onCancelar && <Botao onClick={onCancelar}>Cancelar</Botao>}
        <Botao type="submit" variante="primario" carregando={salvando}>
          {editando ? "Salvar alterações" : "Cadastrar cliente"}
        </Botao>
      </div>
    </form>
  );
}
