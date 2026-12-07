"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import Logo from "@/components/Logo";
import SeletorVendedor from "@/components/SeletorVendedor";
import BotaoTema from "@/components/BotaoTema";

const LINKS = [
  { href: "/", rotulo: "Resumo" },
  { href: "/vendas/nova", rotulo: "Nova Venda" },
  { href: "/vendas", rotulo: "Vendas" },
  { href: "/produtos", rotulo: "Produtos" },
  { href: "/clientes", rotulo: "Clientes" },
  { href: "/fiado", rotulo: "Fiado" },
  { href: "/vendedores", rotulo: "Vendedores" },
];

function ativo(caminho, href) {
  if (href === "/") return caminho === "/";
  if (href === "/vendas") return caminho === "/vendas" || /^\/vendas\/\d/.test(caminho);
  return caminho === href || caminho.startsWith(`${href}/`);
}

export default function BarraSuperior() {
  const caminho = usePathname();

  return (
    <header className="nao-imprimir sticky top-0 z-10 bg-barra text-texto-barra">
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2">
        <Link href="/" aria-label="Casa Forte PDV: início">
          <Logo />
        </Link>
        <nav aria-label="Principal" className="flex flex-wrap gap-x-1">
          {LINKS.map((link) => {
            const atual = ativo(caminho, link.href);
            return (
              <Link
                key={link.href}
                href={link.href}
                aria-current={atual ? "page" : undefined}
                className={`border-b-4 px-2 py-2 text-[0.9rem] ${atual ? "border-destaque font-bold" : "border-transparent hover:border-borda"}`}
              >
                {link.rotulo}
              </Link>
            );
          })}
        </nav>
        <div className="ml-auto flex items-center gap-3">
          <SeletorVendedor />
          <BotaoTema />
        </div>
      </div>
    </header>
  );
}
