import logging

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import registrar_handlers
from app.routers import clientes, dashboard, fiado, produtos, vendas, vendedores

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)
app.include_router(vendedores.router)
app.include_router(produtos.router)
app.include_router(clientes.router)
app.include_router(vendas.router)
app.include_router(fiado.router)
app.include_router(dashboard.router)


@app.get("/saude")
def saude(db: Session = Depends(get_db)) -> dict:
    """Usada pelo healthcheck do Docker: só fica verde se o banco também responde."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "banco": "ok"}
