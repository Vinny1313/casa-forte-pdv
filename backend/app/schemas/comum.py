"""Tipos reutilizáveis de entrada. Limites iguais aos das colunas, para o banco nunca arredondar em silêncio."""

from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

ID_MAXIMO = 2_147_483_647  # coluna INTEGER do PostgreSQL


def _casas(exemplo: str):
    # Padroniza as casas (1E+2 → 100.000; 7.3330 → 7.333): a resposta mostra o valor como foi gravado.
    return AfterValidator(lambda valor: valor.quantize(Decimal(exemplo)))


# NUMERIC(10,3): até 3 casas; NUMERIC(10,2): até 2 casas.
Quantidade = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3), _casas("0.001")]
QuantidadeOuZero = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=3), _casas("0.001")]
Dinheiro = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2), _casas("0.01")]

# Id no corpo: inteiro de verdade (true, "2" e 2.5 são recusados; true viraria o vendedor 1) e dentro da coluna.
Id = Annotated[int, Field(strict=True, ge=1, le=ID_MAXIMO)]

# Texto sem byte nulo (o PostgreSQL não guarda \x00).
SEM_BYTE_NULO = r"^[^\x00]*$"


def Texto(maximo: int) -> type[str]:  # noqa: N802 (usado como tipo)
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximo, pattern=SEM_BYTE_NULO)
    ]


def id_existe_no_banco(valor: int) -> bool:
    """Id de endereço fora da coluna INTEGER nunca existe: o service responde 404 em vez de erro do banco."""
    return 1 <= valor <= ID_MAXIMO


class Entrada(BaseModel):
    """Base dos corpos de requisição: campo desconhecido é recusado (evita erro de digitação silencioso)."""

    model_config = ConfigDict(extra="forbid")


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
