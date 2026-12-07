from app.schemas.comum import Entrada, Saida, Texto


class VendedorCriar(Entrada):
    nome: Texto(80)


class VendedorAtualizar(Entrada):
    nome: Texto(80) | None = None
    ativo: bool | None = None


class VendedorSaida(Saida):
    id: int
    nome: str
    ativo: bool
