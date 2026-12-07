from fastapi import FastAPI

from app.errors import registrar_handlers

app = FastAPI(title="Casa Forte PDV")
registrar_handlers(app)


@app.get("/saude")
def saude() -> dict:
    return {"status": "ok"}
