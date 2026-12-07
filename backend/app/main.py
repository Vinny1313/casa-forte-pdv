from fastapi import FastAPI

from app.errors import registrar_handlers
from app.routers import clientes, dashboard, fiado, produtos, vendas, vendedores

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)
app.include_router(vendedores.router)
app.include_router(produtos.router)
app.include_router(clientes.router)
app.include_router(vendas.router)
app.include_router(fiado.router)
app.include_router(dashboard.router)


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}
