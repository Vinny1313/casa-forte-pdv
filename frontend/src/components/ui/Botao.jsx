"use client";

const VARIANTES = {
  primario: "bg-acao text-texto-acao border-acao hover:brightness-95",
  secundario: "bg-superficie text-texto border-borda-forte hover:bg-superficie-2",
  perigo: "bg-superficie text-erro border-erro hover:bg-erro-suave",
  sucesso: "bg-sucesso text-texto-sucesso border-sucesso hover:brightness-95",
};

const TAMANHOS = {
  normal: "px-4 py-2",
  pequeno: "px-3 py-1 text-[0.85rem]",
  grande: "px-6 py-3 text-[1.1rem]",
};

// Botão com estado de carregando (§10): fica desabilitado até a resposta da API.
export default function Botao({
  variante = "secundario",
  tamanho = "normal",
  carregando = false,
  disabled = false,
  type = "button",
  className = "",
  children,
  ...resto
}) {
  return (
    <button
      type={type}
      disabled={disabled || carregando}
      aria-busy={carregando || undefined}
      className={`inline-flex items-center justify-center gap-2 border-2 font-bold whitespace-nowrap transition disabled:cursor-not-allowed disabled:opacity-55 ${VARIANTES[variante]} ${TAMANHOS[tamanho]} ${className}`}
      {...resto}
    >
      {carregando && (
        <span aria-hidden="true" className="inline-block size-4 animate-spin rounded-full border-2 border-current border-r-transparent" />
      )}
      {children}
    </button>
  );
}
