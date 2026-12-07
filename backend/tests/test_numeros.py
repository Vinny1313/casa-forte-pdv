from decimal import Decimal

import pytest

from app.errors import ErroNegocio
from app.services.busca import escapar_like
from app.services.numeros import arredondar_dinheiro, formatar_qtd, formatar_reais, validar_quantidade


def test_arredonda_half_up() -> None:
    assert arredondar_dinheiro(Decimal("7.333") * Decimal("1.99")) == Decimal("14.59")
    assert arredondar_dinheiro(Decimal("0.005")) == Decimal("0.01")
    assert arredondar_dinheiro(Decimal("0.0049")) == Decimal("0.00")


def test_saco_recusa_fracionado() -> None:
    with pytest.raises(ErroNegocio) as e:
        validar_quantidade("Cimento CP-II 50kg", "SACO", Decimal("2.5"))
    assert e.value.codigo == "QUANTIDADE_FRACIONADA" and e.value.status == 422
    assert e.value.mensagem == "Cimento CP-II 50kg é vendido em saco: informe uma quantidade inteira."


def test_unidade_recusa_fracionado() -> None:
    with pytest.raises(ErroNegocio) as e:
        validar_quantidade("Tijolo 8 furos", "UN", Decimal("0.5"))
    assert e.value.mensagem == "Tijolo 8 furos é vendido em unidade: informe uma quantidade inteira."


def test_saco_aceita_inteiro_com_casas_zeradas() -> None:
    validar_quantidade("Cimento CP-II 50kg", "SACO", Decimal("3.000"))


def test_metro_aceita_fracionado() -> None:
    validar_quantidade("Fio 2,5mm", "M", Decimal("7.5"))


def test_formatar_reais() -> None:
    assert formatar_reais(Decimal("1250")) == "R$ 1.250,00"
    assert formatar_reais(Decimal("0.15")) == "R$ 0,15"
    assert formatar_reais(Decimal("1234567.891")) == "R$ 1.234.567,89"


def test_formatar_qtd() -> None:
    assert formatar_qtd(Decimal("7.500")) == "7,5"
    assert formatar_qtd(Decimal("20.000")) == "20"
    assert formatar_qtd(Decimal("2.350")) == "2,35"
    assert formatar_qtd(Decimal("1500")) == "1.500"


def test_escapar_like() -> None:
    assert escapar_like("50%_x") == "50\\%\\_x"
    assert escapar_like("a\\b") == "a\\\\b"
