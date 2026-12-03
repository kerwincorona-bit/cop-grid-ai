
"""Cerebro adaptativo de COP GRID AI.

Analiza tendencias y volatilidad usando precios históricos.
No ejecuta operaciones ni se conecta a Binance.
"""

from decimal import (
    Context,
    Decimal,
    InvalidOperation,
    localcontext,
)


ALCISTA = "ALCISTA"
BAJISTA = "BAJISTA"
LATERAL = "LATERAL"
TRANSICION = "TRANSICION"

CONTEXTO = Context(prec=28)

UMBRAL_MINIMO_TENDENCIA = Decimal("0.10")
UMBRAL_MINIMO_LATERAL = Decimal("0.10")

MULTIPLICADOR_TENDENCIA = Decimal("0.75")
MULTIPLICADOR_LATERAL_EMA = Decimal("0.50")
MULTIPLICADOR_LATERAL_VARIACION = Decimal("1.00")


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
    if (
        isinstance(valor, bool)
        or not isinstance(valor, int)
        or valor < 2
    ):
        raise ValueError(
            f"{nombre} debe ser un entero igual o mayor que 2"
        )

    return valor


def _calcular_ema(precios, periodo):
    """Calcula una media móvil exponencial."""

    multiplicador = Decimal(2) / Decimal(periodo + 1)
    ema = precios[0]

    for precio in precios[1:]:
        ema += (precio - ema) * multiplicador

    return ema


def _calcular_volatilidad(precios, periodo):
    """Calcula el promedio de variaciones porcentuales absolutas."""

    variaciones = []

    for indice in range(len(precios) - periodo, len(precios)):
        anterior = precios[indice - 1]
        actual = precios[indice]

        variacion = (
            (actual / anterior) - Decimal("1")
        ) * Decimal("100")

        variaciones.append(abs(variacion))

    return sum(variaciones, Decimal("0")) / Decimal(len(variaciones))


def clasificar_regimen(
    cierres,
    periodo_corto=9,
    periodo_largo=21,
    periodo_tendencia=5,
    periodo_volatilidad=14,
):
    """Clasifica el mercado en cuatro estados.

    Los cierres deben estar ordenados del más antiguo
    al más reciente.

    La volatilidad se utiliza para adaptar los umbrales.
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

    periodo_volatilidad = _validar_periodo(
        periodo_volatilidad,
        "periodo_volatilidad",
    )

    if periodo_corto >= periodo_largo:
        raise ValueError(
            "El periodo corto debe ser menor que el periodo largo"
        )

    if isinstance(cierres, (str, bytes)):
        raise ValueError("Los cierres deben ser una lista de precios")

    try:
        datos = list(cierres)
    except TypeError:
        raise ValueError(
            "Los cierres deben ser una lista de precios"
        ) from None

    cantidad_minima = max(
        periodo_largo,
        periodo_tendencia + 1,
        periodo_volatilidad + 1,
    )

    if len(datos) < cantidad_minima:
        raise ValueError("No hay suficientes precios históricos")

    precios = [
        _decimal_positivo(valor, "precio")
        for valor in datos
    ]

    with localcontext(CONTEXTO):
        ema_corta = _calcular_ema(
            precios,
            periodo_corto,
        )

        ema_larga = _calcular_ema(
            precios,
            periodo_largo,
        )

        precio_actual = precios[-1]
        precio_anterior = precios[-1 - periodo_tendencia]

        variacion = (
            (precio_actual / precio_anterior) - Decimal("1")
        ) * Decimal("100")

        diferencia_ema = (
            (ema_corta / ema_larga) - Decimal("1")
        ) * Decimal("100")

        volatilidad = _calcular_volatilidad(
            precios,
            periodo_volatilidad,
        )

        umbral_tendencia = max(
            UMBRAL_MINIMO_TENDENCIA,
            volatilidad * MULTIPLICADOR_TENDENCIA,
        )

        umbral_lateral_ema = max(
            UMBRAL_MINIMO_LATERAL,
            volatilidad * MULTIPLICADOR_LATERAL_EMA,
        )

        umbral_lateral_variacion = max(
            UMBRAL_MINIMO_LATERAL,
            volatilidad * MULTIPLICADOR_LATERAL_VARIACION,
        )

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
            "volatilidad_porcentaje": volatilidad,
            "umbral_tendencia": umbral_tendencia,
            "umbral_lateral_ema": umbral_lateral_ema,
            "umbral_lateral_variacion": umbral_lateral_variacion,
        }
