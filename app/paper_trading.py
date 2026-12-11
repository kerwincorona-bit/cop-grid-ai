"""Simulador financiero DEMO de COP GRID AI.

Simula compras y ventas de USDT con COP.
No se conecta a Binance ni ejecuta órdenes reales.
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


COMISION_POR_DEFECTO = Decimal("0.001")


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

    return cop, usdt


def crear_portafolio(cop, usdt, costo_base_usdt_cop=None):
    """Crea un portafolio DEMO; permite declarar el costo inicial de USDT."""

    saldo_cop = convertir_decimal(cop, "COP")
    saldo_usdt = convertir_decimal(usdt, "USDT")

    if saldo_cop < 0 or saldo_usdt < 0:
        raise ValueError("Los saldos no pueden ser negativos")

    if costo_base_usdt_cop is None:
        # Si ya hay USDT pero no se conoce su costo histórico, no inventar PnL.
        costo_base = Decimal("0") if saldo_usdt == 0 else None
    else:
        costo_base = convertir_decimal(costo_base_usdt_cop, "Costo base USDT")
        if costo_base < 0 or (saldo_usdt == 0 and costo_base != 0):
            raise ValueError("Costo base inicial inválido")

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "costo_base_usdt_cop": costo_base,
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

    saldo_cop, saldo_usdt = _validar_portafolio(portafolio)

    precio = convertir_decimal(precio, "Precio")
    cantidad_cop = convertir_decimal(cantidad_cop, "Cantidad COP")
    comision = convertir_decimal(comision, "Comisión")

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    if cantidad_cop <= 0:
        raise ValueError("La cantidad COP debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_cop > saldo_cop:
        raise ValueError("Saldo COP insuficiente")

    usdt_bruto = cantidad_cop / precio
    usdt_neto = usdt_bruto * (Decimal("1") - comision)
    comision_cop = cantidad_cop * comision

    # Preparar el registro antes de modificar el portafolio.
    operacion = {
        "tipo": "COMPRA_USDT",
        "color": "verde",
        "precio": precio,
        "cop_utilizados": cantidad_cop,
        "usdt_recibidos": usdt_neto,
        "comision": comision,
        "comision_cop": comision_cop,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    costo_base = portafolio.get("costo_base_usdt_cop")
    if costo_base is None:
        if saldo_usdt == 0:
            costo_base = cantidad_cop
    else:
        costo_base = convertir_decimal(costo_base, "Costo base USDT") + cantidad_cop
    portafolio["costo_base_usdt_cop"] = costo_base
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

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    if cantidad_usdt <= 0:
        raise ValueError("La cantidad USDT debe ser mayor que cero")

    if not Decimal("0") <= comision < Decimal("1"):
        raise ValueError("Comisión fuera de rango")

    if cantidad_usdt > saldo_usdt:
        raise ValueError("Saldo USDT insuficiente")

    cop_brutos = cantidad_usdt * precio
    cop_netos = cop_brutos * (Decimal("1") - comision)
    comision_cop = cop_brutos * comision

    costo_base_total = portafolio.get("costo_base_usdt_cop")
    if costo_base_total is None and saldo_usdt == 0:
        costo_base_total = Decimal("0")

    if costo_base_total is None:
        # USDT iniciales sin costo histórico conocido: reportar PnL desconocido.
        costo_base_cop = None
        ganancia_cop = None
        ganancia_porcentaje = None
        costo_base_restante = None
    else:
        costo_base_total = convertir_decimal(costo_base_total, "Costo base USDT")
        costo_base_cop = costo_base_total * cantidad_usdt / saldo_usdt
        ganancia_cop = cop_netos - costo_base_cop
        ganancia_porcentaje = (
            (ganancia_cop / costo_base_cop) * Decimal("100")
            if costo_base_cop > 0
            else Decimal("0")
        )
        costo_base_restante = max(Decimal("0"), costo_base_total - costo_base_cop)

    # Preparar el registro antes de modificar el portafolio.
    operacion = {
        "tipo": "VENTA_USDT",
        "color": "rojo",
        "precio": precio,
        "usdt_utilizados": cantidad_usdt,
        "cop_recibidos": cop_netos,
        "comision": comision,
        "comision_cop": comision_cop,
        "costo_base_cop": costo_base_cop,
        "ganancia_cop": ganancia_cop,
        "ganancia_porcentaje": ganancia_porcentaje,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    saldo_usdt_restante = saldo_usdt - cantidad_usdt
    portafolio["costo_base_usdt_cop"] = (
        Decimal("0") if saldo_usdt_restante == 0 else costo_base_restante
    )
    portafolio["usdt"] = saldo_usdt_restante
    portafolio["cop"] = saldo_cop + cop_netos
    portafolio["historial"].append(operacion)

    return portafolio


def valorar_portafolio(portafolio, precio):
    """Calcula el valor total expresado en COP."""

    saldo_cop, saldo_usdt = _validar_portafolio(portafolio)

    precio = convertir_decimal(precio, "Precio")

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    valor_usdt = saldo_usdt * precio
    valor_total = saldo_cop + valor_usdt

    ganancia_realizada_cop = Decimal("0")
    for op in portafolio.get("historial", []):
        if (
            isinstance(op, dict)
            and op.get("tipo") == "VENTA_USDT"
            and op.get("ganancia_cop") is not None
        ):
            ganancia_realizada_cop += convertir_decimal(
                op.get("ganancia_cop", 0), "ganancia_cop"
            )

    return {
        "cop": saldo_cop,
        "usdt": saldo_usdt,
        "valor_usdt_cop": valor_usdt,
        "valor_total_cop": valor_total,
        "ganancia_realizada_cop": ganancia_realizada_cop,
        "modo": "DEMO",
        "operaciones_reales": False,
    }
