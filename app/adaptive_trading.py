"""Integración del cerebro adaptativo con el simulador DEMO.

Solo modifica el portafolio virtual.
Nunca ejecuta órdenes reales.
"""

from decimal import Decimal

from app.paper_trading import (
    comprar_usdt,
    vender_usdt,
    valorar_portafolio,
)


OBJETIVO_USDT = Decimal("0.50")
COMISION_DEMO = Decimal("0.001")


def ejecutar_decision_demo(
    portafolio,
    decision,
    precio,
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
    except Exception as error:
        raise ValueError("Precio inválido") from error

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

    porcentaje_usdt = valor_usdt / total
    porcentaje_cop = valor_cop / total

    # La comisión reduce el valor total después de operar.
    factor = Decimal("1") - COMISION_DEMO / Decimal("2")

    if accion == "ACUMULAR_USDT":
        diferencia = (
            OBJETIVO_USDT * total - valor_usdt
        )

        if diferencia <= 0:
            operacion = "NINGUNA"
            estado = "OBJETIVO_USDT_CUMPLIDO"

        else:
            cantidad_cop = diferencia / factor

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
            OBJETIVO_USDT * total - valor_usdt
        )

        if diferencia >= 0:
            operacion = "NINGUNA"
            estado = "OBJETIVO_COP_CUMPLIDO"

        else:
            cantidad_cop = (-diferencia) / factor
            cantidad_usdt = cantidad_cop / precio

            vender_usdt(
                portafolio,
                precio=precio,
                cantidad_usdt=cantidad_usdt,
                comision=COMISION_DEMO,
            )

            operacion = "VENTA_USDT_DEMO"
            estado = "OPERACION_SIMULADA"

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