"""Cliente HTTP mínimo da API do Casa Forte, só com a biblioteca padrão (roda em qualquer Python 3.10+)."""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

# Console do Windows usa cp1252: sem isto os acentos e o "−" quebram a saída.
for _fluxo in (sys.stdout, sys.stderr):
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8")

API_PADRAO = os.environ.get("CASAFORTE_API", "http://localhost:8000")


class Resposta:
    def __init__(self, status: int, corpo):
        self.status = status
        self.corpo = corpo

    def __getitem__(self, chave):
        return self.corpo[chave]

    def __repr__(self) -> str:
        return f"<{self.status} {self.corpo!r}>"


class Api:
    def __init__(self, base: str = API_PADRAO):
        self.base = base.rstrip("/")

    def chamar(self, metodo: str, caminho: str, corpo=None, cabecalhos=None) -> Resposta:
        dados = json.dumps(corpo).encode() if corpo is not None else None
        pedido = urllib.request.Request(self.base + caminho, data=dados, method=metodo)
        pedido.add_header("Content-Type", "application/json")
        for nome, valor in (cabecalhos or {}).items():
            pedido.add_header(nome, valor)
        try:
            with urllib.request.urlopen(pedido, timeout=15) as r:
                texto = r.read().decode()
                return Resposta(r.status, json.loads(texto) if texto else None)
        except urllib.error.HTTPError as erro:
            texto = erro.read().decode()
            try:
                return Resposta(erro.code, json.loads(texto))
            except json.JSONDecodeError:
                return Resposta(erro.code, texto)

    def get(self, caminho: str, params: dict | None = None) -> Resposta:
        if params:
            caminho += "?" + urllib.parse.urlencode(params)
        return self.chamar("GET", caminho)

    def post(self, caminho: str, corpo, cabecalhos=None) -> Resposta:
        return self.chamar("POST", caminho, corpo, cabecalhos)

    def put(self, caminho: str, corpo) -> Resposta:
        return self.chamar("PUT", caminho, corpo)

    def vender(self, corpo, chave: str | None = None) -> Resposta:
        """POST /vendas com Idempotency-Key (nova a cada venda, a não ser que se queira repetir)."""
        return self.post("/vendas", corpo, {"Idempotency-Key": chave or str(uuid.uuid4())})

    def esperar(self, segundos: int = 90) -> None:
        """Espera a API responder /saude (útil logo depois do docker compose up)."""
        limite = time.monotonic() + segundos
        while True:
            try:
                if self.get("/saude").status == 200:
                    return
            except OSError:
                pass
            if time.monotonic() > limite:
                raise SystemExit(f"A API em {self.base} não respondeu em {segundos}s.")
            time.sleep(1)
