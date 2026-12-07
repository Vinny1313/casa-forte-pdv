"""Tipos reutilizáveis de entrada. Limites iguais aos das colunas, para o banco nunca arredondar em silêncio."""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# NUMERIC(10,3): até 3 casas; NUMERIC(10,2): até 2 casas.
Quantidade = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3)]
Dinheiro = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]


def Texto(maximo: int) -> type[str]:  # noqa: N802 (usado como tipo)
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximo)]


class Entrada(BaseModel):
    """Base dos corpos de requisição: campo desconhecido é recusado (evita erro de digitação silencioso)."""

    model_config = ConfigDict(extra="forbid")


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

QuantidadeOuZero = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=3)]
