from fastapi import FastAPI

from app.errors import registrar_handlers
from app.routers import vendedores

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)
app.include_router(vendedores.router)


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}
