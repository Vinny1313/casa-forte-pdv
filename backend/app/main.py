from fastapi import FastAPI

from app.errors import registrar_handlers
from app.routers import produtos, vendedores

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)
app.include_router(vendedores.router)
app.include_router(produtos.router)


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}
