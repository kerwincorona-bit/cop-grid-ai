
"""Estrategia GRID de COP GRID AI.

Simula compras y ventas de USDT en un rango de precios.
No se conecta a Binance ni ejecuta órdenes reales.
"""

from decimal import Decimal, InvalidOperation

from app.paper_trading import (
    comprar_usdt,
    vender_usdt,
    valorar_portafolio,
)


COMISION_GRID = Decimal("0.001")
MINIMO_COP = Decimal("0.40")
MAXIMO_COP = Decimal("0.60")


def _decimal(valor, nombre):
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} inválido")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} inválido") from None

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser finito")

    return numero


def ejecutar_grid_demo(
    portafolio,
    precio,
    limite_inferior,
    limite_superior,
    nivel_compra,
    nivel_venta,
):
    """Ejecuta como máximo una operación GRID simulada."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("El portafolio debe estar protegido en DEMO")

    precio = _decimal(precio, "Precio")
    inferior = _decimal(limite_inferior, "Límite inferior")
    superior = _decimal(limite_superior, "Límite superior")
    compra = _decimal(nivel_compra, "Nivel de compra")
    venta = _decimal(nivel_venta, "Nivel de venta")

    if precio <= 0:
        raise ValueError("El precio debe ser positivo")

    if inferior <= 0 or superior <= inferior:
        raise ValueError("Rango GRID inválido")

    if not inferior <= compra < venta <= superior:
        raise ValueError("Niveles GRID inválidos")

    if not inferior <= precio <= superior:
        return {
            "estado": "FUERA_DE_RANGO",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    valoracion = valorar_portafolio(portafolio, precio)
    total = valoracion["valor_total_cop"]

    if total <= 0:
        return {
            "estado": "SIN_CAPITAL",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    porcentaje_cop = valoracion["cop"] / total

    operacion = "NINGUNA"
    estado = "SIN_NIVEL_ACTIVADO"

    if precio <= compra and porcentaje_cop > MINIMO_COP:
        margen = porcentaje_cop - MINIMO_COP
        cantidad_cop = min(
            valoracion["cop"] * Decimal("0.10"),
            total * margen,
        )

        if cantidad_cop > 0:
            comprar_usdt(
                portafolio,
                precio,
                cantidad_cop,
                COMISION_GRID,
            )
            operacion = "COMPRA_USDT_GRID_DEMO"
            estado = "COMPRA_SIMULADA"

    elif precio >= venta and porcentaje_cop < MAXIMO_COP:
        margen = MAXIMO_COP - porcentaje_cop
        cantidad_usdt = min(
            valoracion["usdt"] * Decimal("0.10"),
            total * margen / precio,
        )

        if cantidad_usdt > 0:
            vender_usdt(
                portafolio,
                precio,
                cantidad_usdt,
                COMISION_GRID,
            )
            operacion = "VENTA_USDT_GRID_DEMO"
            estado = "VENTA_SIMULADA"

    resultado = valorar_portafolio(portafolio, precio)

    return {
        "estado": estado,
        "operacion": operacion,
        "modo": "DEMO",
        "operaciones_reales": False,
        "valor_total_cop": resultado["valor_total_cop"],
        "porcentaje_cop": (
            resultado["cop"] / resultado["valor_total_cop"]
        ),
        "porcentaje_usdt": (
            resultado["valor_usdt_cop"] / resultado["valor_total_cop"]
        ),
        "portafolio": portafolio,
    }
