import { Archivo, Atkinson_Hyperlegible, JetBrains_Mono } from "next/font/google";
import BarraSuperior from "@/components/BarraSuperior";
import { ProvedorVendedor } from "@/components/SeletorVendedor";
import "./globals.css";

// As fontes são baixadas no build e servidas pelo próprio front: o balcão não depende de internet.
const interface_ = Atkinson_Hyperlegible({ subsets: ["latin"], weight: ["400", "700"], variable: "--fonte-interface" });
const titulo = Archivo({ subsets: ["latin"], axes: ["wdth"], variable: "--fonte-titulo" });
const mono = JetBrains_Mono({ subsets: ["latin"], weight: ["400", "700"], variable: "--fonte-mono" });

export const metadata = {
  title: { default: "Casa Forte PDV", template: "%s · Casa Forte PDV" },
  description: "Balcão, estoque e fiado da Casa Forte Materiais de Construção.",
};

export default function RootLayout({ children }) {
  return (
    // data-tema é posto por tema.js antes da hidratação; por isso o aviso fica suprimido só aqui.
    <html lang="pt-BR" suppressHydrationWarning className={`${interface_.variable} ${titulo.variable} ${mono.variable}`}>
      <head>
        {/* Síncrono de propósito: aplica o tema antes da primeira pintura, sem piscar. */}
        <script src="/tema.js" />
      </head>
      <body className="min-h-dvh antialiased">
        <ProvedorVendedor>
          <BarraSuperior />
          <main className="mx-auto max-w-[1400px] px-4 py-6">{children}</main>
        </ProvedorVendedor>
      </body>
    </html>
  );
}
