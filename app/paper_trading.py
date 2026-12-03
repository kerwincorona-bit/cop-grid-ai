"""Simulador financiero DEMO de COP GRID AI.

Simula compras y ventas de USDT con COP.
No se conecta a Binance ni ejecuta órdenes reales.
"""

from decimal import Decimal, InvalidOperation


COMISION_POR_DEFECTO = Decimal("0.001")


def convertir_decimal(valor, nombre):
    """Convierte un valor a Decimal y rechaza entradas inválidas."""

    if isinstance(valor, bool):
        raise ValueError(f"{nombre} no puede ser booleano")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} no es válido")

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser finito")

    return numero


def crear_portafolio(cop, usdt):
    """Crea un portafolio simulado."""

    saldo_cop = convertir_decimal(cop, "COP")
    saldo_usdt = convertir_decimal(usdt, "USDT")

    if saldo_cop < 0 or saldo_usdt < 0:
        raise ValueError("Los saldos no pueden ser negativos")

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [],
    }


def comprar_usdt(
    portafolio,
    precio,
    cantidad_cop,
    comision=COMISION_POR_DEFECTO,
):
    """Simula la compra de USDT utilizando COP."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    precio = convertir_decimal(precio, "Precio")
    cantidad_cop = convertir_decimal(cantidad_cop, "Cantidad COP")
    comision = convertir_decimal(comision, "Comisión")

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    if cantidad_cop <= 0:
        raise ValueError("La cantidad COP debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_cop > portafolio["cop"]:
        raise ValueError("Saldo COP insuficiente")

    usdt_bruto = cantidad_cop / precio
    usdt_neto = usdt_bruto * (Decimal("1") - comision)

    portafolio["cop"] -= cantidad_cop
    portafolio["usdt"] += usdt_neto

    portafolio["historial"].append({
        "tipo": "COMPRA_USDT",
        "precio": precio,
        "cop_utilizados": cantidad_cop,
        "usdt_recibidos": usdt_neto,
        "comision": comision,
    })

    return portafolio


def vender_usdt(
    portafolio,
    precio,
    cantidad_usdt,
    comision=COMISION_POR_DEFECTO,
):
    """Simula la venta de USDT para recibir COP."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    precio = convertir_decimal(precio, "Precio")
    cantidad_usdt = convertir_decimal(cantidad_usdt, "Cantidad USDT")
    comision = convertir_decimal(comision, "Comisión")

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    if cantidad_usdt <= 0:
        raise ValueError("La cantidad USDT debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_usdt > portafolio["usdt"]:
        raise ValueError("Saldo USDT insuficiente")

    cop_brutos = cantidad_usdt * precio
    cop_netos = cop_brutos * (Decimal("1") - comision)

    portafolio["usdt"] -= cantidad_usdt
    portafolio["cop"] += cop_netos

    portafolio["historial"].append({
        "tipo": "VENTA_USDT",
        "precio": precio,
        "usdt_utilizados": cantidad_usdt,
        "cop_recibidos": cop_netos,
        "comision": comision,
    })

    return portafolio


def valorar_portafolio(portafolio, precio):
    """Calcula el valor total del portafolio expresado en COP."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    precio = convertir_decimal(precio, "Precio")

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    valor_usdt = portafolio["usdt"] * precio
    valor_total = portafolio["cop"] + valor_usdt

    return {
        "cop": portafolio["cop"],
        "usdt": portafolio["usdt"],
        "valor_usdt_cop": valor_usdt,
        "valor_total_cop": valor_total,
        "modo": "DEMO",
        "operaciones_reales": False,
    }