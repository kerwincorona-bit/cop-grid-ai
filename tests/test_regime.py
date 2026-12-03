
from decimal import Decimal

import pytest

from app.regime import (
    ALCISTA,
    BAJISTA,
    LATERAL,
    TRANSICION,
    clasificar_regimen,
)


def test_detecta_mercado_alcista():
    precios = [
        Decimal("100") * (Decimal("1.01") ** i)
        for i in range(40)
    ]

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == ALCISTA
    assert resultado["precio_actual"] == precios[-1]


def test_detecta_mercado_bajista():
    precios = [
        Decimal("100") * (Decimal("0.99") ** i)
        for i in range(40)
    ]

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == BAJISTA


def test_detecta_mercado_lateral():
    precios = [Decimal("4000")] * 40

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == LATERAL


def test_detecta_transicion():
    precios = [
        Decimal("100") * (Decimal("1.02") ** i)
        for i in range(30)
    ]

    ultimo = precios[-1]

    for _ in range(5):
        ultimo *= Decimal("0.99")
        precios.append(ultimo)

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == TRANSICION


def test_devuelve_indicadores_decimal():
    precios = [
        Decimal("100") * (Decimal("1.01") ** i)
        for i in range(40)
    ]

    resultado = clasificar_regimen(precios)

    assert isinstance(resultado["precio_actual"], Decimal)
    assert isinstance(resultado["ema_corta"], Decimal)
    assert isinstance(resultado["ema_larga"], Decimal)
    assert isinstance(
        resultado["diferencia_ema_porcentaje"],
        Decimal,
    )
    assert isinstance(resultado["variacion_porcentaje"], Decimal)


def test_rechaza_historial_insuficiente():
    with pytest.raises(ValueError):
        clasificar_regimen([100, 101, 102])


def test_rechaza_precios_no_positivos():
    with pytest.raises(ValueError):
        clasificar_regimen([100, 101, 0, 103, 104] + [105] * 20)


@pytest.mark.parametrize(
    "precio",
    [
        "texto",
        None,
        True,
        "NaN",
        "Infinity",
        "-Infinity",
    ],
)
def test_rechaza_precios_invalidos(precio):
    precios = [100] * 25
    precios[-1] = precio

    with pytest.raises(ValueError):
        clasificar_regimen(precios)


@pytest.mark.parametrize(
    "periodo_corto, periodo_largo, periodo_tendencia",
    [
        (1, 21, 5),
        (9, 1, 5),
        (21, 9, 5),
        (9, 21, 1),
        (9, 21, True),
        (9, 21, 2.5),
    ],
)
def test_rechaza_periodos_invalidos(
    periodo_corto,
    periodo_largo,
    periodo_tendencia,
):
    with pytest.raises(ValueError):
        clasificar_regimen(
            [100] * 30,
            periodo_corto=periodo_corto,
            periodo_largo=periodo_largo,
            periodo_tendencia=periodo_tendencia,
        )


def test_rechaza_historial_que_no_es_iterable():
    with pytest.raises(ValueError):
        clasificar_regimen(None)
