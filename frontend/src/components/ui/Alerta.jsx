const TIPOS = {
  erro: "border-erro bg-erro-suave text-texto",
  aviso: "border-alerta bg-alerta-suave text-texto",
  sucesso: "border-sucesso bg-superficie text-texto",
  info: "border-borda-forte bg-superficie text-texto",
};

// Mensagem na tela. Erros são anunciados ao leitor de tela na hora (role="alert").
export default function Alerta({ tipo = "info", titulo, children, className = "" }) {
  if (!children && !titulo) return null;
  return (
    <div
      role={tipo === "erro" ? "alert" : "status"}
      className={`border-l-8 border-2 px-4 py-3 ${TIPOS[tipo]} ${className}`}
    >
      {titulo && <p className="font-bold">{titulo}</p>}
      {children && <div>{children}</div>}
    </div>
  );
}
