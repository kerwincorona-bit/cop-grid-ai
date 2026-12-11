
"""Simulador financiero DEMO de COP GRID AI.

Simula compras y ventas de USDT con COP.
No se conecta a Binance ni ejecuta órdenes reales.
"""

from decimal import Decimal, InvalidOperation


COMISION_POR_DEFECTO = Decimal("0.001")
MAXIMO_SALDO_COP = Decimal("1000000000000000")
MAXIMO_SALDO_USDT = Decimal("1000000000000")
MAXIMO_PRECIO_COP = Decimal("1000000000")


def convertir_decimal(valor, nombre):
    """Convierte a Decimal y rechaza entradas inválidas."""

    if isinstance(valor, bool):
        raise ValueError(f"{nombre} no puede ser booleano")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} no es válido") from None

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser finito")

    return numero


def _validar_portafolio(portafolio):
    """Valida toda la estructura antes de modificarla."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio inválido")

    if portafolio.get("modo") != "DEMO":
        raise ValueError("El portafolio debe estar en modo DEMO")

    if portafolio.get("operaciones_reales") is not False:
        raise ValueError("Las operaciones reales deben estar deshabilitadas")

    if not isinstance(portafolio.get("historial"), list):
        raise ValueError("El historial del portafolio debe ser una lista")

    cop = convertir_decimal(portafolio.get("cop"), "COP")
    usdt = convertir_decimal(portafolio.get("usdt"), "USDT")

    if cop < 0 or usdt < 0:
        raise ValueError("Los saldos no pueden ser negativos")
    if cop > MAXIMO_SALDO_COP or usdt > MAXIMO_SALDO_USDT:
        raise ValueError("El saldo supera el límite máximo permitido para DEMO")

    return cop, usdt


def crear_portafolio(cop, usdt):
    """Crea un portafolio simulado."""

    saldo_cop = convertir_decimal(cop, "COP")
    saldo_usdt = convertir_decimal(usdt, "USDT")

    if saldo_cop < 0 or saldo_usdt < 0:
        raise ValueError("Los saldos no pueden ser negativos")
    if saldo_cop > MAXIMO_SALDO_COP or saldo_usdt > MAXIMO_SALDO_USDT:
        raise ValueError("El saldo supera el límite máximo permitido para DEMO")

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [],
        "usdt_costo_cop": Decimal("0"),
        "usdt_costo_conocido": Decimal("0"),
    }


def comprar_usdt(
    portafolio,
    precio,
    cantidad_cop,
    comision=COMISION_POR_DEFECTO,
):
    """Simula la compra de USDT utilizando COP."""

    saldo_cop, saldo_usdt = _validar_portafolio(portafolio)

    precio = convertir_decimal(precio, "Precio")
    cantidad_cop = convertir_decimal(cantidad_cop, "Cantidad COP")
    comision = convertir_decimal(comision, "Comisión")

    if precio <= 0 or precio > MAXIMO_PRECIO_COP:
        raise ValueError("El precio está fuera del rango permitido")

    if cantidad_cop <= 0:
        raise ValueError("La cantidad COP debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_cop > saldo_cop:
        raise ValueError("Saldo COP insuficiente")

    usdt_bruto = cantidad_cop / precio
    usdt_neto = usdt_bruto * (Decimal("1") - comision)

    # El costo incluye los COP usados para adquirir el USDT neto recibido.
    if "usdt_costo_cop" not in portafolio:
        portafolio["usdt_costo_cop"] = Decimal("0")
        portafolio["usdt_costo_conocido"] = Decimal("0")
    costo_actual = portafolio.get("usdt_costo_cop")
    cantidad_conocida = portafolio.get("usdt_costo_conocido")
    if costo_actual is not None and cantidad_conocida is not None:
        portafolio["usdt_costo_cop"] = convertir_decimal(costo_actual, "Costo USDT") + cantidad_cop
        portafolio["usdt_costo_conocido"] = convertir_decimal(cantidad_conocida, "USDT con costo conocido") + usdt_neto

    # Preparar el registro antes de modificar el portafolio.
    operacion = {
        "tipo": "COMPRA_USDT",
        "color": "verde",
        "precio": precio,
        "cop_utilizados": cantidad_cop,
        "usdt_recibidos": usdt_neto,
        "comision": comision,
        "comision_cop": cantidad_cop * comision,
    }

    portafolio["cop"] = saldo_cop - cantidad_cop
    portafolio["usdt"] = saldo_usdt + usdt_neto
    portafolio["historial"].append(operacion)

    return portafolio


def vender_usdt(
    portafolio,
    precio,
    cantidad_usdt,
    comision=COMISION_POR_DEFECTO,
):
    """Simula la venta de USDT para recibir COP."""

    saldo_cop, saldo_usdt = _validar_portafolio(portafolio)

    precio = convertir_decimal(precio, "Precio")
    cantidad_usdt = convertir_decimal(cantidad_usdt, "Cantidad USDT")
    comision = convertir_decimal(comision, "Comisión")

    if precio <= 0 or precio > MAXIMO_PRECIO_COP:
        raise ValueError("El precio está fuera del rango permitido")

    if cantidad_usdt <= 0:
        raise ValueError("La cantidad USDT debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_usdt > saldo_usdt:
        raise ValueError("Saldo USDT insuficiente")

    cop_brutos = cantidad_usdt * precio
    cop_netos = cop_brutos * (Decimal("1") - comision)

    # Ganancia realizada por costo promedio. Si hay USDT heredado sin costo
    # conocido, no se inventa una ganancia: primero se consume ese saldo.
    costo_actual = portafolio.get("usdt_costo_cop")
    cantidad_conocida = portafolio.get("usdt_costo_conocido")
    costo_base = None
    ganancia_neta = None
    rentabilidad = None
    if costo_actual is not None and cantidad_conocida is not None:
        costo_actual = convertir_decimal(costo_actual, "Costo USDT")
        cantidad_conocida = convertir_decimal(cantidad_conocida, "USDT con costo conocido")
        saldo_desconocido = max(Decimal("0"), saldo_usdt - cantidad_conocida)
        cantidad_conocida_vendida = max(Decimal("0"), cantidad_usdt - saldo_desconocido)
        if cantidad_conocida_vendida > 0 and cantidad_conocida > 0:
            costo_base_conocido = costo_actual * cantidad_conocida_vendida / cantidad_conocida
        else:
            costo_base_conocido = Decimal("0")
        if saldo_desconocido == 0:
            costo_base = costo_base_conocido
            ganancia_neta = cop_netos - costo_base
            rentabilidad = (ganancia_neta / costo_base * Decimal("100")) if costo_base else None
        portafolio["usdt_costo_cop"] = costo_actual - costo_base_conocido
        portafolio["usdt_costo_conocido"] = cantidad_conocida - cantidad_conocida_vendida

    # Preparar el registro antes de modificar el portafolio.
    operacion = {
        "tipo": "VENTA_USDT",
        "color": "rojo",
        "precio": precio,
        "usdt_utilizados": cantidad_usdt,
        "cop_recibidos": cop_netos,
        "comision": comision,
        "comision_cop": cop_brutos * comision,
        "costo_base_cop": costo_base,
        "ganancia_neta_cop": ganancia_neta,
        "rentabilidad_pct": rentabilidad,
    }

    portafolio["usdt"] = saldo_usdt - cantidad_usdt
    portafolio["cop"] = saldo_cop + cop_netos
    portafolio["historial"].append(operacion)

    return portafolio


def valorar_portafolio(portafolio, precio):
    """Calcula el valor total expresado en COP."""

    saldo_cop, saldo_usdt = _validar_portafolio(portafolio)

    precio = convertir_decimal(precio, "Precio")

    if precio <= 0 or precio > MAXIMO_PRECIO_COP:
        raise ValueError("El precio está fuera del rango permitido")

    valor_usdt = saldo_usdt * precio
    valor_total = saldo_cop + valor_usdt

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "valor_usdt_cop": valor_usdt,
        "valor_total_cop": valor_total,
        "modo": "DEMO",
        "operaciones_reales": False,
    }
