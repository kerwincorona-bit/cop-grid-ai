
from decimal import Decimal

import pytest

from app.portfolio import (
    calcular_portafolio,
    calcular_portafolio_decimal,
)


def test_distribucion_50_50():
    resultado = calcular_portafolio(500000, 125, 4000)

    assert resultado["porcentaje_cop"] == 50
    assert resultado["porcentaje_usdt"] == 50
    assert resultado["valor_total_cop"] == 1000000


def test_distribucion_70_30():
    resultado = calcular_portafolio(700000, 75, 4000)

    assert resultado["porcentaje_cop"] == 70
    assert resultado["porcentaje_usdt"] == 30


def test_solo_cop():
    resultado = calcular_portafolio(500000, 0, 4000)

    assert resultado["porcentaje_cop"] == 100
    assert resultado["porcentaje_usdt"] == 0


def test_solo_usdt():
    resultado = calcular_portafolio(0, 125, 4000)

    assert resultado["porcentaje_cop"] == 0
    assert resultado["porcentaje_usdt"] == 100


def test_portafolio_vacio():
    resultado = calcular_portafolio(0, 0, 4000)

    assert resultado["valor_total_cop"] == 0
    assert resultado["porcentaje_cop"] == 0
    assert resultado["porcentaje_usdt"] == 0


def test_calculo_decimal():
    resultado = calcular_portafolio_decimal(
        "500000",
        "125",
        "4000",
    )

    assert resultado["valor_total_cop"] == Decimal("1000000")
    assert resultado["porcentaje_cop"] == Decimal("50")
    assert resultado["porcentaje_usdt"] == Decimal("50")


def test_decimal_conserva_cantidad_grande():
    cantidad = "123456789012345678901234567890123456789012345678901"

    resultado = calcular_portafolio_decimal(
        cantidad,
        "0",
        "4000",
    )

    assert resultado["cop"] == Decimal(cantidad)


def test_decimal_usa_precision_de_50_digitos():
    resultado = calcular_portafolio_decimal(
        "1",
        "1",
        "3",
    )

    assert len(resultado["porcentaje_cop"].as_tuple().digits) <= 50
    assert len(resultado["porcentaje_usdt"].as_tuple().digits) <= 50


@pytest.mark.parametrize(
    "cop, usdt, precio",
    [
        (-1, 1, 4000),
        (1, -1, 4000),
        (0, 0, 0),
        (0, 0, -1),
        (0, 1, -4000),
    ],
)
def test_rechaza_saldos_negativos_y_precio_no_positivo(
    cop,
    usdt,
    precio,
):
    with pytest.raises(ValueError):
        calcular_portafolio(cop, usdt, precio)


@pytest.mark.parametrize(
    "cop, usdt, precio",
    [
        (True, 1, 4000),
        (1, False, 4000),
        (1, 1, True),
        (None, 1, 4000),
        (1, None, 4000),
        (1, 1, None),
        ([], 1, 4000),
        (1, {}, 4000),
    ],
)
def test_rechaza_tipos_invalidos(cop, usdt, precio):
    with pytest.raises(ValueError):
        calcular_portafolio(cop, usdt, precio)


@pytest.mark.parametrize(
    "cop, usdt, precio",
    [
        ("NaN", "1", "4000"),
        ("Infinity", "1", "4000"),
        ("-Infinity", "1", "4000"),
        ("1", "NaN", "4000"),
        ("1", "Infinity", "4000"),
        ("1", "1", "NaN"),
        (float("nan"), 1, 4000),
        (1, float("inf"), 4000),
        (1, 1, float("-inf")),
    ],
)
def test_rechaza_valores_no_finitos(cop, usdt, precio):
    with pytest.raises(ValueError):
        calcular_portafolio(cop, usdt, precio)


@pytest.mark.parametrize(
    "cop, usdt, precio",
    [
        ("texto", 1, 4000),
        (1, "texto", 4000),
        (1, 1, "texto"),
        ("", 1, 4000),
        (1, "", 4000),
        (1, 1, ""),
    ],
)
def test_rechaza_texto_invalido(cop, usdt, precio):
    with pytest.raises(ValueError):
        calcular_portafolio(cop, usdt, precio)


def test_rechaza_valor_demasiado_grande_para_float():
    with pytest.raises(ValueError):
        calcular_portafolio("1e400", 0, 4000)


def test_rechaza_valor_subnormal_para_float():
    with pytest.raises(ValueError):
        calcular_portafolio("1e-320", 0, 4000)


def test_decimal_acepta_valor_muy_pequeno():
    resultado = calcular_portafolio_decimal(
        "1e-400",
        "0",
        "4000",
    )

    assert resultado["cop"] == Decimal("1e-400")


def test_decimal_rechaza_desbordamiento():
    with pytest.raises(ValueError):
        calcular_portafolio_decimal(
            "1e999999999",
            "0",
            "4000",
        )


def test_porcentajes_suman_aproximadamente_100():
    resultado = calcular_portafolio_decimal(
        "123456",
        "78.91",
        "4012.34",
    )

    suma = (
        resultado["porcentaje_cop"]
        + resultado["porcentaje_usdt"]
    )

    assert abs(suma - Decimal("100")) < Decimal("1e-48")


def test_precio_decimal_con_fracciones():
    resultado = calcular_portafolio_decimal(
        "100",
        "2",
        "4000.50",
    )

    assert resultado["valor_usdt_en_cop"] == Decimal("8001.00")
    assert resultado["valor_total_cop"] == Decimal("8101.00")


def test_acepta_entradas_decimal():
    resultado = calcular_portafolio_decimal(
        Decimal("500000"),
        Decimal("125"),
        Decimal("4000"),
    )

    assert resultado["valor_total_cop"] == Decimal("1000000")


def test_float_rechaza_valor_menor_que_minimo_normal():
    with pytest.raises(ValueError):
        calcular_portafolio(
            "2.2e-308",
            0,
            4000,
        )
