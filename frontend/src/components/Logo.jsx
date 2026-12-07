// Logotipo (docs/identidade-visual): telhado em chevron sobre o bloco com a porta recortada.
// Na barra escura vale a versão negativa: telhado Laranja Obra e bloco claro.
export function Simbolo({ tamanho = 32, telhado = "#F76707", bloco = "currentColor", className = "" }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 64 64" aria-hidden="true" className={className}>
      <polygon points="32,4 62,28 52,28 32,12 12,28 2,28" fill={telhado} />
      <path fillRule="evenodd" d="M10 31h44v29H10z M27 43h10v17H27z" fill={bloco} />
    </svg>
  );
}

export default function Logo() {
  return (
    <span className="flex items-center gap-2">
      <Simbolo tamanho={34} />
      <span className="titulo-marca text-[1.05rem] leading-none font-black tracking-wide">
        CASA FORTE
        <span className="block text-[0.6rem] font-extrabold tracking-[0.3em] text-destaque">PDV</span>
      </span>
    </span>
  );
}
