
"""Cálculo de la distribución del portafolio COP / USDT.

Módulo puro: no usa red, archivos, claves ni conexión a Binance.

- calcular_portafolio_decimal: cálculos con Decimal y precisión de 50 dígitos.
- calcular_portafolio: convierte los resultados a float exclusivamente para
  mostrarlos. No debe usarse para decisiones financieras.

IMPORTANTE: Decimal evita los errores binarios de float, pero las divisiones
pueden redondearse al límite de precisión configurado.
"""

import math
from decimal import (
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    ROUND_HALF_EVEN,
    Underflow,
    localcontext,
)

Numero = int | float | str | Decimal

_PRECISION = 50
_FLOAT_NORMAL_MINIMO = 2.0 ** -1022

_CONTEXTO = Context(
    prec=_PRECISION,
    rounding=ROUND_HALF_EVEN,
    Emin=-999999,
    Emax=999999,
)

_CONTEXTO.traps[InvalidOperation] = True
_CONTEXTO.traps[DivisionByZero] = True
_CONTEXTO.traps[Overflow] = True
_CONTEXTO.traps[Underflow] = True


def _a_decimal(valor: Numero, nombre: str) -> Decimal:
    """Convierte una entrada a Decimal finito."""
    if isinstance(valor, bool) or not isinstance(
        valor, (int, float, str, Decimal)
    ):
        raise ValueError(
            f"{nombre} debe ser un número, no {type(valor).__name__}"
        )

    try:
        if isinstance(valor, str):
            numero = Decimal(valor.strip())
        elif isinstance(valor, float):
            if not math.isfinite(valor):
                raise ValueError(f"{nombre} debe ser finito")
            numero = Decimal(repr(valor))
        else:
            numero = Decimal(valor)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError(f"{nombre} no es un número válido") from None

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser un número finito")

    if numero.is_zero():
        return Decimal(0)

    return numero


def _a_float(valor: Decimal, nombre: str) -> float:
    """Convierte a float para presentación, rechazando valores no fiables."""
    try:
        resultado = float(valor)
    except (OverflowError, ValueError):
        raise ValueError(
            f"{nombre} no puede representarse como float"
        ) from None

    if not math.isfinite(resultado):
        raise ValueError(
            f"{nombre} es demasiado grande para representarse como float"
        )

    if valor != 0 and abs(resultado) < _FLOAT_NORMAL_MINIMO:
        raise ValueError(
            f"{nombre} es demasiado pequeño para representarse "
            "como float normal"
        )

    return resultado


def calcular_portafolio_decimal(
    cop: Numero,
    usdt: Numero,
    precio: Numero,
) -> dict[str, Decimal]:
    """Calcula el portafolio con Decimal y 50 dígitos de precisión.

    cop: saldo en pesos colombianos (>= 0).
    usdt: saldo en USDT (>= 0).
    precio: COP por cada USDT (> 0).

    Los cálculos se realizan con un contexto aislado del contexto global.
    Las divisiones pueden redondearse a 50 dígitos significativos.
    Cualquier entrada inválida o error aritmético genera ValueError.
    """
    saldo_cop = _a_decimal(cop, "cop")
    saldo_usdt = _a_decimal(usdt, "usdt")
    precio_usdt = _a_decimal(precio, "precio")

    if saldo_cop < 0:
        raise ValueError("cop no puede ser negativo")
    if saldo_usdt < 0:
        raise ValueError("usdt no puede ser negativo")
    if precio_usdt <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    try:
        with localcontext(_CONTEXTO):
            valor_usdt_cop = saldo_usdt * precio_usdt
            valor_total = saldo_cop + valor_usdt_cop

            if valor_total == 0:
                porcentaje_cop = Decimal(0)
                porcentaje_usdt = Decimal(0)
            else:
                porcentaje_cop = saldo_cop * 100 / valor_total
                porcentaje_usdt = valor_usdt_cop * 100 / valor_total

    except ArithmeticError as error:
        raise ValueError(
            "No se pudo calcular el portafolio con estos valores"
        ) from error

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "valor_usdt_en_cop": valor_usdt_cop,
        "valor_total_cop": valor_total,
        "porcentaje_cop": porcentaje_cop,
        "porcentaje_usdt": porcentaje_usdt,
    }


def calcular_portafolio(
    cop: Numero,
    usdt: Numero,
    precio: Numero,
) -> dict[str, float]:
    """Devuelve los resultados como float solo para mostrarlos.

    Para cálculos financieros posteriores, utiliza
    calcular_portafolio_decimal.
    """
    exacto = calcular_portafolio_decimal(cop, usdt, precio)

    return {
        clave: _a_float(valor, clave)
        for clave, valor in exacto.items()
    }
