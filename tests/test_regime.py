
from decimal import Decimal

import pytest

from app.regime import (
    ALCISTA,
    BAJISTA,
    LATERAL,
    TRANSICION,
    clasificar_regimen,
)


def tendencia_alcista():
    return [
        Decimal("100") * (Decimal("1.01") ** i)
        for i in range(40)
    ]


def tendencia_bajista():
    return [
        Decimal("100") * (Decimal("0.99") ** i)
        for i in range(40)
    ]


def test_detecta_mercado_alcista():
    precios = tendencia_alcista()

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == ALCISTA
    assert resultado["precio_actual"] == precios[-1]


def test_detecta_mercado_bajista():
    precios = tendencia_bajista()

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == BAJISTA


def test_detecta_mercado_lateral():
    precios = [Decimal("4000")] * 40

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == LATERAL


def test_detecta_transicion():
    precios = tendencia_alcista()[:30]
    ultimo = precios[-1]

    for _ in range(5):
        ultimo *= Decimal("0.99")
        precios.append(ultimo)

    resultado = clasificar_regimen(precios)

    assert resultado["regimen"] == TRANSICION


def test_devuelve_indicadores_decimal():
    resultado = clasificar_regimen(tendencia_alcista())

    campos = [
        "precio_actual",
        "ema_corta",
        "ema_larga",
        "diferencia_ema_porcentaje",
        "variacion_porcentaje",
        "volatilidad_porcentaje",
        "umbral_tendencia",
        "umbral_lateral_ema",
        "umbral_lateral_variacion",
    ]

    for campo in campos:
        assert isinstance(resultado[campo], Decimal)


def test_volatilidad_es_cero_en_mercado_plano():
    resultado = clasificar_regimen(
        [Decimal("4000")] * 40
    )

    assert resultado["volatilidad_porcentaje"] == Decimal("0")


def test_umbral_tendencia_no_es_menor_al_minimo():
    resultado = clasificar_regimen(
        [Decimal("4000")] * 40
    )

    assert resultado["umbral_tendencia"] >= Decimal("0.10")


def test_mayor_volatilidad_aumenta_umbral_tendencia():
    estable = [Decimal("100")] * 30

    variable = [
        Decimal("100") if i % 2 == 0 else Decimal("102")
        for i in range(30)
    ]

    resultado_estable = clasificar_regimen(estable)
    resultado_variable = clasificar_regimen(variable)

    assert (
        resultado_variable["volatilidad_porcentaje"]
        > resultado_estable["volatilidad_porcentaje"]
    )

    assert (
        resultado_variable["umbral_tendencia"]
        > resultado_estable["umbral_tendencia"]
    )


def test_rechaza_historial_insuficiente():
    with pytest.raises(ValueError):
        clasificar_regimen([100, 101, 102])


def test_rechaza_historial_no_iterable():
    with pytest.raises(ValueError):
        clasificar_regimen(None)


@pytest.mark.parametrize(
    "cierres",
    [
        "400040004000",
        b"40004000",
    ],
)
def test_rechaza_texto_como_historial(cierres):
    with pytest.raises(ValueError):
        clasificar_regimen(cierres)


def test_rechaza_precios_no_positivos():
    precios = [100] * 30
    precios[-1] = 0

    with pytest.raises(ValueError):
        clasificar_regimen(precios)


@pytest.mark.parametrize(
    "precio",
    [
        "texto",
        None,
        True,
        "NaN",
        "Infinity",
        "-Infinity",
        "-10",
        "0",
    ],
)
def test_rechaza_precios_invalidos(precio):
    precios = [100] * 30
    precios[-1] = precio

    with pytest.raises(ValueError):
        clasificar_regimen(precios)


@pytest.mark.parametrize(
    "periodo_corto, periodo_largo, periodo_tendencia, periodo_volatilidad",
    [
        (1, 21, 5, 14),
        (9, 1, 5, 14),
        (21, 9, 5, 14),
        (9, 21, 1, 14),
        (9, 21, 5, 1),
        (9, 21, True, 14),
        (9, 21, 2.5, 14),
        (9, 21, 5, True),
    ],
)
def test_rechaza_periodos_invalidos(
    periodo_corto,
    periodo_largo,
    periodo_tendencia,
    periodo_volatilidad,
):
    with pytest.raises(ValueError):
        clasificar_regimen(
            [100] * 40,
            periodo_corto=periodo_corto,
            periodo_largo=periodo_largo,
            periodo_tendencia=periodo_tendencia,
            periodo_volatilidad=periodo_volatilidad,
        )


def test_rechaza_historial_corto_para_volatilidad():
    with pytest.raises(ValueError):
        clasificar_regimen(
            [100] * 14,
            periodo_volatilidad=14,
        )


def test_acepta_precios_decimal():
    precios = [
        Decimal("4000"),
        Decimal("4001"),
        Decimal("4002"),
    ] + [Decimal("4002")] * 27

    resultado = clasificar_regimen(precios)

    assert isinstance(resultado["precio_actual"], Decimal)
