from fastapi import FastAPI

from app.errors import registrar_handlers
from app.routers import clientes, produtos, vendedores

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)
app.include_router(vendedores.router)
app.include_router(produtos.router)
app.include_router(clientes.router)


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}
