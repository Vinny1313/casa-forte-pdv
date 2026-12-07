"""Simulação de demonstração: um dia de trabalho na Casa Forte, narrado passo a passo.

Roda contra o sistema ligado (docker compose up) e usa a API de verdade. Deixe o navegador aberto em
http://localhost:3000 ao lado: cada passo diz em que tela olhar para ver a mudança.

    python scripts/demonstracao.py              # pausa curta entre os passos
    python scripts/demonstracao.py --passo      # espera Enter a cada passo (para apresentar ao vivo)
    python scripts/demonstracao.py --rapido     # sem pausas

Pode rodar mais de uma vez: repõe o estoque quando falta e reaproveita a cliente nova se ela já existir.
Grava vendas, pagamentos e entradas de verdade no banco (é o que se quer mostrar).
"""

import argparse
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cliente_api import Api  # noqa: E402

D = Decimal
TELA = "http://localhost:3000"


class Demo:
    def __init__(self, api: Api, pausa: float, passo_a_passo: bool):
        self.api = api
        self.pausa = pausa
        self.passo_a_passo = passo_a_passo
        self.numero = 0
        self.vendedores = {v["nome"]: v["id"] for v in api.get("/vendedores").corpo if v["ativo"]}
        self.produtos = {p["nome"]: p for p in api.get("/produtos").corpo}

    # ---- narração -------------------------------------------------------------------------------
    def passo(self, titulo: str, tela: str | None = None) -> None:
        self.numero += 1
        if self.passo_a_passo and self.numero > 1:
            input("\n   [Enter para o próximo passo]")
        else:
            time.sleep(self.pausa)
        print(f"\n{'─' * 72}\n {self.numero:>2}. {titulo}")
        if tela:
            print(f"     tela: {TELA}{tela}")
        print("─" * 72)

    @staticmethod
    def diz(texto: str) -> None:
        print(f"     {texto}")

    @staticmethod
    def reais(valor) -> str:
        inteiro, _, cent = f"{D(valor):,.2f}".partition(".")
        return f"R$ {inteiro.replace(',', '.')},{cent}"

    @staticmethod
    def qtd(valor) -> str:
        v = D(valor).normalize()
        return f"{v:f}".replace(".", ",")

    # ---- ações ----------------------------------------------------------------------------------
    def estoque(self, nome: str) -> Decimal:
        produto = next(p for p in self.api.get("/produtos").corpo if p["nome"] == nome)
        self.produtos[nome] = produto
        return D(produto["estoque_atual"])

    def garantir_estoque(self, nome: str, preciso) -> None:
        falta = D(preciso) - self.estoque(nome)
        if falta > 0:
            self.entrada(nome, falta + 10, silencioso=True)
            self.diz(f"(reposição automática da demonstração: +{self.qtd(falta + 10)} de {nome})")

    def entrada(self, nome: str, quantidade, vendedor: str = "Dono", silencioso: bool = False) -> dict:
        produto = self.produtos[nome]
        r = self.api.post(
            f"/produtos/{produto['id']}/entradas",
            {"quantidade": str(quantidade), "vendedor_id": self.vendedores[vendedor]},
            {"Idempotency-Key": str(uuid.uuid4())},
        )
        self.exigir(r, 201)
        if not silencioso:
            self.diz(
                f"{vendedor} lançou +{self.qtd(quantidade)} {produto['unidade'].lower()} de {nome}: "
                f"estoque {self.qtd(r['saldo_anterior'])} → {self.qtd(r['saldo_posterior'])}"
            )
        return r.corpo

    def vender(self, vendedor: str, itens, forma="A_VISTA", cliente_id=None, chave=None):
        for nome, quantidade in itens:
            self.garantir_estoque(nome, quantidade)
        corpo = {
            "vendedor_id": self.vendedores[vendedor],
            "cliente_id": cliente_id,
            "forma_pagamento": forma,
            "itens": [{"produto_id": self.produtos[n]["id"], "quantidade": str(q)} for n, q in itens],
        }
        return self.api.vender(corpo, chave)

    def mostrar_venda(self, venda: dict) -> None:
        cliente = venda["cliente"]["nome"] if venda["cliente"] else "balcão"
        forma = "à vista" if venda["forma_pagamento"] == "A_VISTA" else "a prazo (fiado)"
        self.diz(f"Venda nº {venda['id']} — {venda['vendedor']['nome']} — {cliente} — {forma}")
        for item in venda["itens"]:
            self.diz(
                f"   {self.qtd(item['quantidade']):>6} {item['unidade']:<4} {item['produto_nome']:<28} "
                f"{self.reais(item['preco_unitario']):>11}  {self.reais(item['subtotal']):>12}"
            )
        self.diz(f"   {'TOTAL':>53} {self.reais(venda['total']):>12}")
        for p in venda.get("abaixo_do_minimo", []):
            self.diz(f"   ⚠ estoque baixo: {p['nome']} ficou com {self.qtd(p['estoque_atual'])} (mínimo {self.qtd(p['estoque_minimo'])})")

    def cliente(self, nome: str, telefone: str) -> dict:
        achados = [c for c in self.api.get("/clientes", {"q": nome.split()[0]}).corpo if c["nome"] == nome]
        if achados:
            return achados[0]
        r = self.api.post("/clientes", {"nome": nome, "telefone": telefone})
        self.exigir(r, 201)
        return r.corpo

    @staticmethod
    def exigir(r, *status) -> None:
        if r.status not in status:
            raise SystemExit(f"\nA demonstração parou: a API respondeu {r.status} {r.corpo}")

    def resumo(self) -> dict:
        r = self.api.get("/dashboard").corpo
        self.diz(f"Vendido hoje: {self.reais(r['total_vendido'])} em {r['qtd_vendas']} venda(s)")
        self.diz(f"A receber (fiado): {self.reais(r['total_a_receber'])}")
        baixos = ", ".join(f"{p['nome']} ({self.qtd(p['estoque_atual'])})" for p in r["estoque_baixo"]) or "nenhum"
        self.diz(f"Estoque baixo: {baixos}")
        return r

    # ---- roteiro --------------------------------------------------------------------------------
    def rodar(self) -> None:
        print("=" * 72)
        print(" CASA FORTE — simulação de um dia de trabalho")
        print(f" API {self.api.base}  ·  telas em {TELA}")
        print("=" * 72)

        self.passo("07h00 · O dono abre a loja e confere o painel", "/")
        self.resumo()

        self.passo("07h15 · Chegou o caminhão: entrada de mercadoria", "/produtos")
        self.entrada("Cimento CP-II 50kg", 40)
        self.entrada("Areia Média", 300)
        self.diz("Cada entrada fica no extrato do produto, com saldo antes e depois.")

        self.passo("08h02 · Primeiro cliente no balcão, pagando à vista", "/vendas/nova")
        r = self.vender("Ana", [("Cimento CP-II 50kg", 2), ("Tijolo 8 furos", 30), ("Fio 2,5mm", 12.5)])
        self.exigir(r, 201)
        self.mostrar_venda(r.corpo)
        primeira = r.corpo

        self.passo("08h03 · A internet piscou e a Ana clicou de novo em Confirmar")
        chave = str(uuid.uuid4())
        r1 = self.vender("Ana", [("Prego 17x27", 1.5)], chave=chave)
        antes = self.estoque("Prego 17x27")
        r2 = self.vender("Ana", [("Prego 17x27", 1.5)], chave=chave)
        self.diz(f"1º envio: {r1.status} (venda nº {r1['id']})  ·  2º envio: {r2.status} (venda nº {r2['id']})")
        self.diz(f"Estoque de prego antes e depois do 2º envio: {self.qtd(antes)} → {self.qtd(self.estoque('Prego 17x27'))} kg")
        self.diz("Mesma chave = mesma venda. Nada é cobrado nem baixado duas vezes.")

        self.passo("09h10 · Pedido maior que o estoque", "/vendas/nova")
        tijolos = self.estoque("Tijolo 8 furos")
        r = self.api.vender(
            {
                "vendedor_id": self.vendedores["Bruno"],
                "forma_pagamento": "A_VISTA",
                "itens": [{"produto_id": self.produtos["Tijolo 8 furos"]["id"], "quantidade": str(tijolos + 1000)}],
            }
        )
        self.diz(f"O sistema recusa ({r.status} {r['erro']}):")
        self.diz(f"“{r['mensagem']}”")

        self.passo("10h30 · João Pedreiro leva material para a obra no fiado", "/fiado")
        joao = self.cliente("João Pedreiro", "92999990000")
        r = self.vender("Bruno", [("Cimento CP-II 50kg", 10), ("Bloco de Concreto 14x19x39", 150)], "A_PRAZO", joao["id"])
        self.exigir(r, 201)
        self.mostrar_venda(r.corpo)
        self.diz(f"Saldo devedor do João depois da compra: {self.reais(r['saldo_devedor_apos'])}")

        self.passo("11h45 · Cliente nova abre crediário e leva telhas", "/clientes")
        marlene = self.cliente("Marlene Construções", "92988887777")
        r = self.vender("Carlos", [("Telha Colonial", 120), ("Cal Hidratada 20kg", 3)], "A_PRAZO", marlene["id"])
        self.exigir(r, 201)
        self.mostrar_venda(r.corpo)

        self.passo("14h20 · O cliente da manhã volta e desiste da compra", "/vendas")
        r = self.api.post(
            f"/vendas/{primeira['id']}/cancelar",
            {"vendedor_id": self.vendedores["Dono"], "motivo": "cliente desistiu da compra"},
        )
        self.exigir(r, 200)
        self.diz(f"Venda nº {primeira['id']} cancelada pelo Dono — motivo: “{r['motivo_cancelamento']}”")
        self.diz(f"Estoque devolvido: cimento agora em {self.qtd(self.estoque('Cimento CP-II 50kg'))} sacos")
        self.diz("Ela continua no histórico, marcada como cancelada, e sai do total do dia.")

        self.passo("16h00 · João passa no caixa e paga parte da dívida", f"/clientes/{joao['id']}")
        saldo = D(self.api.get(f"/clientes/{joao['id']}")["saldo_devedor"])
        valor = min(D("200.00"), saldo)
        r = self.api.post(
            "/fiado/pagamentos",
            {"cliente_id": joao["id"], "valor": str(valor), "vendedor_id": self.vendedores["Ana"]},
            {"Idempotency-Key": str(uuid.uuid4())},
        )
        self.exigir(r, 201)
        self.diz(f"Pagou {self.reais(valor)} (recebido por Ana). Saldo agora: {self.reais(r['saldo_devedor'])}")
        self.diz("Últimos lançamentos do extrato:")
        for lanc in self.api.get(f"/clientes/{joao['id']}/extrato").corpo[-3:]:
            sinal = "+" if D(lanc["valor"]) > 0 else "−"
            self.diz(f"   {lanc['tipo']:<13} {sinal}{self.reais(abs(D(lanc['valor']))):>12}   saldo {self.reais(lanc['saldo_apos'])}")
        r = self.api.post(
            "/fiado/pagamentos",
            {"cliente_id": joao["id"], "valor": "999999.00", "vendedor_id": self.vendedores["Ana"]},
        )
        self.diz(f"Tentar receber mais do que ele deve é recusado: “{r['mensagem']}”")

        self.passo("18h00 · Fim do expediente: o resumo do dia", "/")
        self.resumo()
        devedores = self.api.get("/fiado", {"limite": 3}).corpo
        self.diz("Maiores devedores:")
        for d in devedores:
            self.diz(f"   {d['nome']:<28} {self.reais(d['saldo_devedor']):>12}")

        print(f"\n{'=' * 72}\n Fim da demonstração. Abra {TELA} para ver tudo nas telas.\n{'=' * 72}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default=None, help="endereço da API (padrão: CASAFORTE_API ou localhost:8000)")
    parser.add_argument("--passo", action="store_true", help="espera Enter entre os passos")
    parser.add_argument("--rapido", action="store_true", help="sem pausas")
    args = parser.parse_args()
    api = Api(args.api) if args.api else Api()
    api.esperar()
    Demo(api, pausa=0 if args.rapido else 1.5, passo_a_passo=args.passo).rodar()


if __name__ == "__main__":
    main()
