import Link from "next/link";
import Cabecalho from "@/components/Cabecalho";

// O resumo do dia entra na Tarefa 16 (Dia 6). Até lá, a tela leva aos cadastros.
export default function Inicio() {
  return (
    <>
      <Cabecalho titulo="Resumo do dia" subtitulo="O painel com as vendas de hoje chega na próxima etapa." />
      <div className="grid gap-4 sm:grid-cols-3">
        {[
          { href: "/produtos", titulo: "Produtos", texto: "Estoque, entrada de mercadoria e extrato." },
          { href: "/clientes", titulo: "Clientes", texto: "Cadastro, busca e quem está devendo." },
          { href: "/vendedores", titulo: "Vendedores", texto: "Quem atende no balcão." },
        ].map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="border-2 border-borda-forte bg-superficie p-5 hover:bg-superficie-2"
          >
            <span className="titulo-marca block text-[1.3rem] font-black uppercase">{item.titulo}</span>
            <span className="text-texto-secundario">{item.texto}</span>
          </Link>
        ))}
      </div>
    </>
  );
}
