"""Regras de número do balcão: arredondamento de dinheiro, quantidade inteira e formatação brasileira."""

from decimal import ROUND_HALF_UP, Decimal

from app.errors import ErroNegocio

_CENTAVO = Decimal("0.01")
_UNIDADES_INTEIRAS = {"UN": "unidade", "SACO": "saco"}


def arredondar_dinheiro(valor: Decimal) -> Decimal:
    return valor.quantize(_CENTAVO, rounding=ROUND_HALF_UP)


def validar_quantidade(produto_nome: str, unidade: str, quantidade: Decimal) -> None:
    """RN03: UN e SACO só aceitam quantidade inteira. KG e M aceitam decimais."""
    if unidade in _UNIDADES_INTEIRAS and quantidade != quantidade.to_integral_value():
        raise ErroNegocio(
            "QUANTIDADE_FRACIONADA",
            f"{produto_nome} é vendido em {_UNIDADES_INTEIRAS[unidade]}: informe uma quantidade inteira.",
            422,
        )


def _trocar_separadores(texto: str) -> str:
    # "1,234.5" (padrão do Python) → "1.234,5"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def formatar_reais(valor: Decimal) -> str:
    """R$ 1.250,00; negativo como -R$ 1.250,50 (e nunca "R$ -0,00")."""
    arredondado = arredondar_dinheiro(valor)
    sinal = "-" if arredondado < 0 else ""
    return f"{sinal}R$ " + _trocar_separadores(f"{abs(arredondado):,.2f}")


def formatar_qtd(quantidade: Decimal) -> str:
    texto = f"{quantidade:,.3f}".rstrip("0").rstrip(".")
    return _trocar_separadores(texto)
