"""Teste de ponta a ponta: percorre a operação inteira da loja contra a API rodando de verdade.

Cada etapa confere o que o atendente veria (status, total, estoque, saldo do fiado, resumo do dia).
Termina com código 1 se alguma conferência falhar.

    python scripts/operacao_completa.py                 # API em http://localhost:8000
    python scripts/operacao_completa.py --api http://localhost:18000

Cria registros próprios (nomes com um sufixo único), então pode rodar mais de uma vez no mesmo banco.
O scripts/testar.sh roda este teste numa pilha separada, para não sujar o banco da demonstração.
"""

import argparse
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cliente_api import Api  # noqa: E402

D = Decimal
falhas: list[str] = []


def conferir(descricao: str, condicao: bool, detalhe="") -> None:
    if condicao:
        print(f"  ok    {descricao}")
    else:
        print(f"  FALHA {descricao}  {detalhe}")
        falhas.append(descricao)


def etapa(titulo: str) -> None:
    print(f"\n» {titulo}")


def estoque(api: Api, produto_id: int) -> Decimal:
    produtos = api.get("/produtos").corpo
    return D(next(p["estoque_atual"] for p in produtos if p["id"] == produto_id))


def saldo(api: Api, cliente_id: int) -> Decimal:
    return D(api.get(f"/clientes/{cliente_id}")["saldo_devedor"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default=None, help="endereço da API (padrão: CASAFORTE_API ou localhost:8000)")
    args = parser.parse_args()
    api = Api(args.api) if args.api else Api()
    api.esperar()
    sufixo = uuid.uuid4().hex[:6]
    saude = api.get("/saude").corpo
    if saude != {"status": "ok", "banco": "ok"}:
        print(f"API respondeu /saude = {saude}")
        return 1
    print(f"Operação completa contra {api.base} (registros com sufixo {sufixo})")

    etapa("Cadastros")
    r = api.post("/vendedores", {"nome": f"Vendedor E2E {sufixo}"})
    conferir("vendedor cadastrado (201)", r.status == 201, r)
    vendedor = r["id"]
    r = api.post(
        "/produtos",
        {
            "nome": f"Saco de teste {sufixo}",
            "unidade": "SACO",
            "preco_venda": "12.50",
            "estoque_minimo": "3",
            "estoque_inicial": "10",
            "vendedor_id": vendedor,
        },
    )
    conferir("produto cadastrado com 10 em estoque", r.status == 201 and D(r["estoque_atual"]) == 10, r)
    produto = r["id"]
    movs = api.get(f"/produtos/{produto}/movimentacoes").corpo
    conferir("estoque inicial virou uma ENTRADA", [m["tipo"] for m in movs] == ["ENTRADA"], movs)
    r = api.post("/clientes", {"nome": f"Cliente E2E {sufixo}", "telefone": "(92) 99999-0000"})
    conferir("cliente cadastrado com saldo zero", r.status == 201 and D(r["saldo_devedor"]) == 0, r)
    cliente = r["id"]
    r = api.post("/clientes", {"nome": "Sem DDD", "telefone": "9999"})
    conferir("telefone sem DDD é recusado (422)", r.status == 422, r)
    antes = api.get("/dashboard").corpo

    etapa("Venda no balcão (à vista)")
    chave = str(uuid.uuid4())
    corpo = {"vendedor_id": vendedor, "forma_pagamento": "A_VISTA", "itens": [{"produto_id": produto, "quantidade": "2"}]}
    r = api.vender(corpo, chave)
    conferir("venda criada (201) com total R$ 25,00", r.status == 201 and D(r["total"]) == D("25.00"), r)
    venda_vista = r["id"]
    conferir("estoque baixou para 8", estoque(api, produto) == 8)
    r = api.vender(corpo, chave)
    conferir("mesma chave (duplo clique) devolve a mesma venda (200)", r.status == 200 and r["id"] == venda_vista, r)
    conferir("o duplo clique não baixou o estoque de novo", estoque(api, produto) == 8)
    r = api.vender({**corpo, "itens": [{"produto_id": produto, "quantidade": "20"}]})
    conferir("venda acima do estoque recusada (ESTOQUE_INSUFICIENTE)", r.status == 409 and r["erro"] == "ESTOQUE_INSUFICIENTE", r)
    r = api.vender({**corpo, "itens": [{"produto_id": produto, "quantidade": "1.5"}]})
    conferir("meio saco recusado (unidade inteira)", r.status == 422, r)
    conferir("estoque continua 8 depois das recusas", estoque(api, produto) == 8)
    r = api.get(f"/vendas/{venda_vista}")
    conferir("comprovante traz itens e vendedor", len(r["itens"]) == 1 and r["vendedor"]["id"] == vendedor, r)

    etapa("Fiado (venda a prazo)")
    r = api.vender({**corpo, "forma_pagamento": "A_PRAZO"})
    conferir("a prazo sem cliente recusado (CLIENTE_OBRIGATORIO)", r.status == 422 and r["erro"] == "CLIENTE_OBRIGATORIO", r)
    r = api.vender({**corpo, "forma_pagamento": "A_PRAZO", "cliente_id": cliente, "itens": [{"produto_id": produto, "quantidade": "5"}]})
    conferir("venda a prazo de R$ 62,50", r.status == 201 and D(r["total"]) == D("62.50"), r)
    venda_prazo = r["id"]
    conferir("comprovante mostra o saldo depois da venda", D(r["saldo_devedor_apos"]) == D("62.50"), r)
    conferir("aviso de estoque baixo (sobrou 3, mínimo 3)", any(p["id"] == produto for p in r["abaixo_do_minimo"]), r)
    conferir("saldo do cliente: R$ 62,50", saldo(api, cliente) == D("62.50"))
    r = api.post("/fiado/pagamentos", {"cliente_id": cliente, "valor": "100.00", "vendedor_id": vendedor})
    conferir("pagamento acima do saldo recusado", r.status == 409 and r["erro"] == "PAGAMENTO_MAIOR_QUE_SALDO", r)
    chave_pag = {"Idempotency-Key": str(uuid.uuid4())}
    pagamento = {"cliente_id": cliente, "valor": "20.00", "vendedor_id": vendedor}
    r = api.post("/fiado/pagamentos", pagamento, chave_pag)
    conferir("pagamento de R$ 20,00 deixa saldo R$ 42,50", r.status == 201 and D(r["saldo_devedor"]) == D("42.50"), r)
    r2 = api.post("/fiado/pagamentos", pagamento, chave_pag)
    conferir("pagamento repetido com a mesma chave não abate de novo", r2.status == 200 and r2["id"] == r["id"], r2)
    conferir("saldo continua R$ 42,50", saldo(api, cliente) == D("42.50"))
    extrato = api.get(f"/clientes/{cliente}/extrato").corpo
    tipos = [(l["tipo"], D(l["valor"]), D(l["saldo_apos"])) for l in extrato]
    conferir(
        "extrato: venda +62,50 e pagamento −20,00",
        (("VENDA", D("62.50"), D("62.50")) in tipos) and (("PAGAMENTO", D("-20.00"), D("42.50")) in tipos),
        tipos,
    )
    devedores = api.get("/fiado").corpo
    conferir("cliente aparece na lista de devedores", any(d["cliente_id"] == cliente and D(d["saldo_devedor"]) == D("42.50") for d in devedores))

    etapa("Cancelamento")
    r = api.post(f"/vendas/{venda_vista}/cancelar", {"vendedor_id": vendedor, "motivo": "cliente desistiu"})
    conferir("venda à vista cancelada", r.status == 200 and r["status"] == "CANCELADA", r)
    conferir("estoque devolvido (3 + 2 = 5)", estoque(api, produto) == 5)
    r = api.post(f"/vendas/{venda_vista}/cancelar", {"vendedor_id": vendedor, "motivo": "cliente desistiu"})
    conferir("cancelar de novo é recusado (VENDA_JA_CANCELADA)", r.status == 409 and r["erro"] == "VENDA_JA_CANCELADA", r)
    r = api.post(f"/vendas/{venda_prazo}/cancelar", {"vendedor_id": vendedor, "motivo": "cliente desistiu"})
    conferir("fiado já pago em parte não cancela (CANCELAMENTO_BLOQUEADO)", r.status == 409 and r["erro"] == "CANCELAMENTO_BLOQUEADO", r)
    tipos_mov = [m["tipo"] for m in api.get(f"/produtos/{produto}/movimentacoes").corpo]
    conferir("movimentação registra entrada, saídas e estorno", {"ENTRADA", "SAIDA_VENDA", "ESTORNO_CANCELAMENTO"} <= set(tipos_mov), tipos_mov)

    etapa("Estoque e resumo do dia")
    chave_ent = {"Idempotency-Key": str(uuid.uuid4())}
    r = api.post(f"/produtos/{produto}/entradas", {"quantidade": "10", "vendedor_id": vendedor}, chave_ent)
    conferir("entrada de 10 sacos (estoque 15)", r.status == 201 and D(r["saldo_posterior"]) == 15, r)
    r2 = api.post(f"/produtos/{produto}/entradas", {"quantidade": "10", "vendedor_id": vendedor}, chave_ent)
    conferir("entrada repetida com a mesma chave não soma de novo", r2.status == 200 and estoque(api, produto) == 15, r2)
    depois = api.get("/dashboard").corpo
    conferir(
        "resumo: +R$ 62,50 vendidos (a cancelada não conta)",
        D(depois["total_vendido"]) - D(antes["total_vendido"]) == D("62.50"),
        (antes["total_vendido"], depois["total_vendido"]),
    )
    conferir("resumo: +1 venda", depois["qtd_vendas"] - antes["qtd_vendas"] == 1)
    conferir("resumo: +R$ 42,50 a receber", D(depois["total_a_receber"]) - D(antes["total_a_receber"]) == D("42.50"))

    etapa("Concorrência: 8 caixas disputando 5 sacos")
    api.put(f"/produtos/{produto}", {"estoque_minimo": "0"})
    disponivel = estoque(api, produto)
    sobra = {"vendedor_id": vendedor, "forma_pagamento": "A_VISTA", "itens": [{"produto_id": produto, "quantidade": str(disponivel - 5)}]}
    api.vender(sobra)
    conferir("estoque preparado em 5", estoque(api, produto) == 5)
    um = {"vendedor_id": vendedor, "forma_pagamento": "A_VISTA", "itens": [{"produto_id": produto, "quantidade": "1"}]}
    with ThreadPoolExecutor(max_workers=8) as pool:
        resultados = list(pool.map(lambda _: api.vender(um).status, range(8)))
    conferir("exatamente 5 vendas passaram", resultados.count(201) == 5, resultados)
    conferir("as outras 3 foram recusadas por estoque", resultados.count(409) == 3, resultados)
    conferir("estoque terminou em zero, nunca negativo", estoque(api, produto) == 0)

    etapa("Tempo de resposta (50 leituras de cada tela)")
    for caminho in ("/produtos", "/vendas", "/fiado", "/dashboard", f"/clientes/{cliente}/extrato"):
        tempos = []
        for _ in range(50):
            inicio = time.perf_counter()
            api.get(caminho)
            tempos.append((time.perf_counter() - inicio) * 1000)
        p95 = statistics.quantiles(tempos, n=20)[18]
        conferir(f"{caminho:<28} mediana {statistics.median(tempos):5.1f} ms, p95 {p95:5.1f} ms", p95 < 500)

    print()
    if falhas:
        print(f"{len(falhas)} conferência(s) falharam:")
        for f in falhas:
            print(f"  - {f}")
        return 1
    print("Operação completa: tudo conferido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
