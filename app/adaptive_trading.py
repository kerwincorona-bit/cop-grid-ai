"""Integración del cerebro adaptativo con el simulador DEMO.

Solo modifica el portafolio virtual.
Nunca ejecuta órdenes reales.
"""

from decimal import Decimal, InvalidOperation

from app.config import (
    ALCISTA_COP_PERCENT,
    BAJISTA_USDT_PERCENT,
    MIN_COP_PERCENT,
    MAX_COP_PERCENT,
)
from app.paper_trading import (
    comprar_usdt,
    vender_usdt,
    valorar_portafolio,
)


COMISION_DEMO = Decimal("0.001")


def _decimal_config(valor, nombre):
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Configuración inválida: {nombre}") from None

    if not numero.is_finite():
        raise ValueError(f"Configuración inválida: {nombre}")

    return numero


def ejecutar_decision_demo(
    portafolio,
    decision,
    precio,
    rango_grid=None,
):
    """Ejecuta una decisión únicamente en el simulador."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    if not isinstance(decision, dict):
        raise ValueError("Decisión inválida")

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("El portafolio no está protegido en DEMO")

    if (
        decision.get("modo") != "DEMO"
        or decision.get("operaciones_reales") is not False
    ):
        raise ValueError("La decisión no está protegida en DEMO")

    accion = decision.get("accion")

    if accion not in (
        "ACUMULAR_COP",
        "ACUMULAR_USDT",
        "GRID_DEMO",
        "ESPERAR",
    ):
        raise ValueError("Acción desconocida")

    if isinstance(precio, bool):
        raise ValueError("Precio inválido")

    try:
        precio = Decimal(str(precio))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Precio inválido") from None

    if not precio.is_finite() or precio <= 0:
        raise ValueError("El precio debe ser positivo y finito")

    valoracion = valorar_portafolio(portafolio, precio)
    total = valoracion["valor_total_cop"]

    if total <= 0:
        return {
            "estado": "SIN_CAPITAL",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    valor_usdt = valoracion["valor_usdt_cop"]
    valor_cop = valoracion["cop"]

    minimo_cop = _decimal_config(
        MIN_COP_PERCENT, "MIN_COP_PERCENT"
    )
    maximo_cop = _decimal_config(
        MAX_COP_PERCENT, "MAX_COP_PERCENT"
    )

    objetivo_cop_alcista = _decimal_config(
        ALCISTA_COP_PERCENT, "ALCISTA_COP_PERCENT"
    )
    objetivo_usdt_bajista = _decimal_config(
        BAJISTA_USDT_PERCENT, "BAJISTA_USDT_PERCENT"
    )

    if not (
        Decimal("0") <= minimo_cop <= maximo_cop <= Decimal("1")
    ):
        raise ValueError("Los límites de COP son inválidos")

    if not minimo_cop <= objetivo_cop_alcista <= maximo_cop:
        raise ValueError("Objetivo alcista fuera de los límites")

    if not minimo_cop <= Decimal("1") - objetivo_usdt_bajista <= maximo_cop:
        raise ValueError("Objetivo bajista fuera de los límites")

    factor_compra = (
        Decimal("1") - COMISION_DEMO
        + objetivo_usdt_bajista * COMISION_DEMO
    )

    factor_venta = (
        Decimal("1") - COMISION_DEMO
        + objetivo_cop_alcista * COMISION_DEMO
    )

    if factor_compra <= 0 or factor_venta <= 0:
        raise ValueError("Factor de comisión inválido")

    if accion == "ACUMULAR_USDT":
        diferencia = (
            objetivo_usdt_bajista * total - valor_usdt
        )

        if diferencia <= 0:
            operacion = "NINGUNA"
            estado = "OBJETIVO_USDT_CUMPLIDO"

        else:
            cantidad_cop = min(diferencia / factor_compra, valor_cop)

            if cantidad_cop <= 0:
                operacion = "NINGUNA"
                estado = "SIN_SALDO_COP"
            else:
                comprar_usdt(
                    portafolio,
                    precio=precio,
                    cantidad_cop=cantidad_cop,
                    comision=COMISION_DEMO,
                )

                operacion = "COMPRA_USDT_DEMO"
                estado = "OPERACION_SIMULADA"

    elif accion == "ACUMULAR_COP":
        diferencia = (
            objetivo_cop_alcista * total - valor_cop
        )

        if diferencia <= 0:
            operacion = "NINGUNA"
            estado = "OBJETIVO_COP_CUMPLIDO"

        else:
            valor_usdt_a_vender = diferencia / factor_venta
            cantidad_usdt = min(
                valor_usdt_a_vender / precio,
                valoracion["usdt"],
            )

            if cantidad_usdt <= 0:
                operacion = "NINGUNA"
                estado = "SIN_SALDO_USDT"
            else:
                vender_usdt(
                    portafolio,
                    precio=precio,
                    cantidad_usdt=cantidad_usdt,
                    comision=COMISION_DEMO,
                )

                operacion = "VENTA_USDT_DEMO"
                estado = "OPERACION_SIMULADA"

    elif accion == "GRID_DEMO" and isinstance(rango_grid, dict):
        from app.grid_strategy import ejecutar_grid_demo

        return ejecutar_grid_demo(
            portafolio=portafolio,
            precio=precio,
            limite_inferior=rango_grid["limite_inferior"],
            limite_superior=rango_grid["limite_superior"],
            nivel_compra=rango_grid["nivel_compra"],
            nivel_venta=rango_grid["nivel_venta"],
        )

    else:
        operacion = "NINGUNA"
        estado = "ESPERAR_SENAL"

    resultado = valorar_portafolio(portafolio, precio)
    nuevo_total = resultado["valor_total_cop"]

    if nuevo_total > 0:
        nuevo_porcentaje_cop = resultado["cop"] / nuevo_total
        nuevo_porcentaje_usdt = (
            resultado["valor_usdt_cop"] / nuevo_total
        )
    else:
        nuevo_porcentaje_cop = Decimal("0")
        nuevo_porcentaje_usdt = Decimal("0")

    return {
        "estado": estado,
        "operacion": operacion,
        "modo": "DEMO",
        "operaciones_reales": False,
        "valor_total_cop": nuevo_total,
        "porcentaje_cop": nuevo_porcentaje_cop,
        "porcentaje_usdt": nuevo_porcentaje_usdt,
        "portafolio": portafolio,
    }
