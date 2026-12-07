// Título de cada tela, com as ações principais à direita.
export default function Cabecalho({ titulo, subtitulo, children }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-4 border-b-4 border-borda-forte pb-3">
      <div>
        <h1 className="titulo-marca text-[1.9rem] leading-tight font-black uppercase">{titulo}</h1>
        {subtitulo && <p className="text-texto-secundario">{subtitulo}</p>}
      </div>
      {children && <div className="flex flex-wrap gap-3">{children}</div>}
    </div>
  );
}
