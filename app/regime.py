
"""Clasificación del régimen del mercado para COP GRID AI.

Este módulo analiza precios históricos y clasifica el mercado.
No ejecuta operaciones ni se conecta a Binance.
"""

from decimal import Decimal, InvalidOperation


ALCISTA = "ALCISTA"
BAJISTA = "BAJISTA"
LATERAL = "LATERAL"
TRANSICION = "TRANSICION"


def _decimal_positivo(valor, nombre):
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} debe ser un número positivo")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} no es válido") from None

    if not numero.is_finite() or numero <= 0:
        raise ValueError(f"{nombre} debe ser finito y positivo")

    return numero


def _validar_periodo(valor, nombre):
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 2:
        raise ValueError(f"{nombre} debe ser un entero igual o mayor que 2")

    return valor


def _calcular_ema(precios, periodo):
    """Calcula una media móvil exponencial."""
    multiplicador = Decimal(2) / Decimal(periodo + 1)

    ema = precios[0]

    for precio in precios[1:]:
        ema = (
            (precio - ema) * multiplicador
            + ema
        )

    return ema


def clasificar_regimen(
    cierres,
    periodo_corto=9,
    periodo_largo=21,
    periodo_tendencia=5,
):
    """Clasifica el mercado como ALCISTA, BAJISTA, LATERAL o TRANSICION.

    Los cierres deben estar ordenados del más antiguo al más reciente.
    """

    periodo_corto = _validar_periodo(
        periodo_corto,
        "periodo_corto",
    )
    periodo_largo = _validar_periodo(
        periodo_largo,
        "periodo_largo",
    )
    periodo_tendencia = _validar_periodo(
        periodo_tendencia,
        "periodo_tendencia",
    )

    if periodo_corto >= periodo_largo:
        raise ValueError(
            "El periodo corto debe ser menor que el periodo largo"
        )

    try:
        datos = list(cierres)
    except TypeError:
        raise ValueError("Los cierres deben ser una lista de precios") from None

    if len(datos) < max(periodo_largo, periodo_tendencia + 1):
        raise ValueError("No hay suficientes precios históricos")

    precios = [
        _decimal_positivo(valor, "precio")
        for valor in datos
    ]

    ema_corta = _calcular_ema(precios, periodo_corto)
    ema_larga = _calcular_ema(precios, periodo_largo)

    precio_actual = precios[-1]
    precio_anterior = precios[-1 - periodo_tendencia]

    variacion = (
        (precio_actual / precio_anterior) - Decimal("1")
    ) * Decimal("100")

    diferencia_ema = (
        (ema_corta / ema_larga) - Decimal("1")
    ) * Decimal("100")

    umbral_tendencia = Decimal("0.50")
    umbral_lateral_ema = Decimal("0.25")
    umbral_lateral_variacion = Decimal("0.50")

    if (
        diferencia_ema >= umbral_tendencia
        and variacion >= umbral_tendencia
    ):
        regimen = ALCISTA

    elif (
        diferencia_ema <= -umbral_tendencia
        and variacion <= -umbral_tendencia
    ):
        regimen = BAJISTA

    elif (
        abs(diferencia_ema) <= umbral_lateral_ema
        and abs(variacion) <= umbral_lateral_variacion
    ):
        regimen = LATERAL

    else:
        regimen = TRANSICION

    return {
        "regimen": regimen,
        "precio_actual": precio_actual,
        "ema_corta": ema_corta,
        "ema_larga": ema_larga,
        "diferencia_ema_porcentaje": diferencia_ema,
        "variacion_porcentaje": variacion,
    }
