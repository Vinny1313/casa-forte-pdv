// Tabela padrão: cabeçalho forte, linhas largas para leitura de longe.
export default function Tabela({ colunas, vazio = "Nada encontrado.", children, carregando = false }) {
  const linhas = Array.isArray(children) ? children.filter(Boolean) : children ? [children] : [];
  return (
    <div className="overflow-x-auto border-2 border-borda-forte bg-superficie">
      <table className="w-full border-collapse text-left">
        <thead className="bg-superficie-2">
          <tr>
            {colunas.map((coluna) => (
              <th
                key={coluna.chave ?? coluna.titulo}
                scope="col"
                className={`border-b-2 border-borda-forte px-3 py-2 text-[0.85rem] font-bold tracking-wide uppercase ${coluna.direita ? "text-right" : ""} ${coluna.className ?? ""}`}
              >
                {coluna.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {carregando && linhas.length === 0 ? (
            <tr>
              <td colSpan={colunas.length} className="px-3 py-6 text-center text-texto-secundario">
                Carregando…
              </td>
            </tr>
          ) : linhas.length === 0 ? (
            <tr>
              <td colSpan={colunas.length} className="px-3 py-6 text-center text-texto-secundario">
                {vazio}
              </td>
            </tr>
          ) : (
            children
          )}
        </tbody>
      </table>
    </div>
  );
}

export function Celula({ direita = false, mono = false, className = "", children, ...resto }) {
  return (
    <td
      className={`border-b border-borda px-3 py-2 align-middle ${direita ? "text-right" : ""} ${mono ? "font-mono" : ""} ${className}`}
      {...resto}
    >
      {children}
    </td>
  );
}
