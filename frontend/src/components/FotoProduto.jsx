// Foto do produto, ou um quadro vazio quando não houver foto.
export default function FotoProduto({ imagem, nome, tamanho = "size-14", className = "" }) {
  if (!imagem) {
    return (
      <div
        role="img"
        aria-label={`${nome}: sem foto`}
        className={`${tamanho} flex shrink-0 items-center justify-center border-2 border-dashed border-borda bg-superficie-2 text-texto-secundario ${className}`}
      >
        <svg viewBox="0 0 24 24" className="size-1/2" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <rect x="3" y="4" width="18" height="16" />
          <path d="M3 16l5-5 4 4 3-3 6 6" />
          <circle cx="16" cy="9" r="1.5" />
        </svg>
      </div>
    );
  }
  // <img> simples: fotos locais e pequenas, next/image não se paga aqui.
  return <img src={imagem} alt={nome} className={`${tamanho} shrink-0 border border-borda object-cover ${className}`} />;
}
