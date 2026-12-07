// Cliente da API. Caminho relativo: o Next repassa /api/* ao back-end (next.config.mjs).

export class ErroApi extends Error {
  constructor(status, erro, mensagem) {
    super(mensagem);
    this.name = "ErroApi";
    this.status = status;
    this.erro = erro;
    this.mensagem = mensagem;
  }
}

function montarUrl(caminho, params) {
  const busca = new URLSearchParams();
  for (const [chave, valor] of Object.entries(params ?? {})) {
    if (valor !== undefined && valor !== null && valor !== "") busca.set(chave, String(valor));
  }
  const texto = busca.toString();
  return `/api${caminho}${texto ? `?${texto}` : ""}`;
}

async function requisitar(metodo, caminho, { params, corpo, headers, comStatus = false } = {}) {
  let resposta;
  try {
    resposta = await fetch(montarUrl(caminho, params), {
      method: metodo,
      headers: { ...(corpo !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
      body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
      cache: "no-store",
    });
  } catch {
    throw new ErroApi(0, "SEM_CONEXAO", "Sem conexão com o servidor. Confira se o sistema está ligado e tente de novo.");
  }

  const texto = await resposta.text();
  let dados = null;
  if (texto) {
    try {
      dados = JSON.parse(texto);
    } catch {
      dados = null;
    }
  }

  if (!resposta.ok) {
    throw new ErroApi(
      resposta.status,
      dados?.erro ?? "ERRO_INESPERADO",
      dados?.mensagem ?? "O servidor não respondeu como esperado. Tente de novo em instantes.",
    );
  }
  return comStatus ? { status: resposta.status, dados } : dados;
}

export const api = {
  get: (caminho, params) => requisitar("GET", caminho, { params }),
  post: (caminho, corpo, headers) => requisitar("POST", caminho, { corpo, headers }),
  put: (caminho, corpo) => requisitar("PUT", caminho, { corpo }),
  // Para a venda: 201 é venda nova; 200 é a mesma chave reenviada, a venda que já estava gravada (§7.2).
  postComStatus: (caminho, corpo, headers) => requisitar("POST", caminho, { corpo, headers, comStatus: true }),
};

// Mensagem para mostrar na tela a partir de qualquer erro.
export function mensagemDeErro(erro) {
  return erro instanceof ErroApi ? erro.mensagem : "Algo deu errado. Tente de novo.";
}
