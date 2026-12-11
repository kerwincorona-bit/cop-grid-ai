"""Integración del cerebro adaptativo con el simulador DEMO.

Solo modifica el portafolio virtual.
Nunca ejecuta órdenes reales.
"""

from decimal import Decimal, InvalidOperation, ROUND_DOWN
from datetime import datetime, timedelta, timezone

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
TOLERANCIA_REBALANCEO = Decimal("0.02")
MINIMO_REBALANCEO_COP = Decimal("1000")
INTERVALO_MINIMO_REBALANCEO = timedelta(seconds=60)
SLIPPAGE_DEMO = Decimal("0.0005")


def _decimal_config(valor, nombre):
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Configuración inválida: {nombre}") from None

    if not numero.is_finite():
        raise ValueError(f"Configuración inválida: {nombre}")

    return numero


def ejecutar_decision_demo(portafolio, decision, precio, slippage=Decimal("0"), reglas_simbolo=None):
    """Rebalancea hacia el objetivo del régimen, respetando límites COP."""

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
    if accion not in ("ACUMULAR_COP", "ACUMULAR_USDT", "GRID_DEMO", "ESPERAR"):
        raise ValueError("Acción desconocida")

    if isinstance(precio, bool):
        raise ValueError("Precio inválido")
    try:
        precio = Decimal(str(precio))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Precio inválido") from None
    slippage = _decimal_config(slippage, "slippage")
    if not precio.is_finite() or precio <= 0 or not Decimal("0") <= slippage < Decimal("0.05"):
        raise ValueError("El precio o deslizamiento no es válido")
    precio_compra = precio * (Decimal("1") + slippage)
    precio_venta = precio * (Decimal("1") - slippage)
    aplicar_filtros = reglas_simbolo is not None
    reglas = reglas_simbolo or {"min_qty": Decimal("0"), "step_size": Decimal("0.00000001"), "min_notional": Decimal("0")}
    if not isinstance(reglas, dict):
        raise ValueError("Filtros del símbolo inválidos")
    min_qty = _decimal_config(reglas.get("min_qty", 0), "min_qty")
    step_size = _decimal_config(reglas.get("step_size", "0.00000001"), "step_size")
    min_notional = _decimal_config(reglas.get("min_notional", 0), "min_notional")
    if min_qty < 0 or step_size <= 0 or min_notional < 0:
        raise ValueError("Filtros del símbolo inválidos")

    valoracion = valorar_portafolio(portafolio, precio)
    total = valoracion["valor_total_cop"]
    if total <= 0:
        return {
            "estado": "SIN_CAPITAL",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    minimo_cop = _decimal_config(MIN_COP_PERCENT, "MIN_COP_PERCENT")
    maximo_cop = _decimal_config(MAX_COP_PERCENT, "MAX_COP_PERCENT")
    objetivo_cop_alcista = _decimal_config(ALCISTA_COP_PERCENT, "ALCISTA_COP_PERCENT")
    objetivo_usdt_bajista = _decimal_config(BAJISTA_USDT_PERCENT, "BAJISTA_USDT_PERCENT")

    if not (Decimal("0") <= minimo_cop <= maximo_cop <= Decimal("1")):
        raise ValueError("Los límites de COP son inválidos")
    if not minimo_cop <= objetivo_cop_alcista <= maximo_cop:
        raise ValueError("Objetivo alcista fuera de los límites")
    if not minimo_cop <= Decimal("1") - objetivo_usdt_bajista <= maximo_cop:
        raise ValueError("Objetivo bajista fuera de los límites")

    if accion == "ACUMULAR_COP":
        objetivo_cop = objetivo_cop_alcista
    elif accion == "ACUMULAR_USDT":
        objetivo_cop = Decimal("1") - objetivo_usdt_bajista
    elif accion == "GRID_DEMO":
        # En mercado lateral, volver gradualmente al equilibrio 50/50.
        objetivo_cop = Decimal("0.50")
    else:
        objetivo_cop = None

    # Con stepSize real, redondear hacia abajo deja una pequeña diferencia.
    # No apuntar al borde exacto: mantener 0.1 pp de margen de seguridad.
    if aplicar_filtros and objetivo_cop is not None:
        if objetivo_cop >= maximo_cop:
            objetivo_cop = maximo_cop - Decimal("0.001")
        elif objetivo_cop <= minimo_cop:
            objetivo_cop = minimo_cop + Decimal("0.001")

    operacion = "NINGUNA"
    estado = "ESPERAR_SENAL"

    if objetivo_cop is not None:
        valor_cop = valoracion["cop"]
        porcentaje_cop_actual = valor_cop / total
        desviacion = abs(porcentaje_cop_actual - objetivo_cop)
        if desviacion <= TOLERANCIA_REBALANCEO:
            estado = "DENTRO_BANDA_TOLERANCIA"
            diferencia = Decimal("0")
        else:
            diferencia = objetivo_cop * total - valor_cop

        if diferencia > 0:
            # Vender USDT aumenta COP; la comisión reduce el valor total.
            factor_neto_venta = (precio_venta / precio) * (Decimal("1") - COMISION_DEMO)
            divisor = factor_neto_venta + objetivo_cop * (Decimal("1") - factor_neto_venta)
            if divisor <= 0:
                raise ValueError("Factor de comisión inválido")
            valor_usdt_a_vender = diferencia / divisor
            cantidad_usdt = min(valor_usdt_a_vender / precio, valoracion["usdt"])
            if aplicar_filtros:
                cantidad_usdt = (cantidad_usdt / step_size).to_integral_value(rounding=ROUND_DOWN) * step_size
            if cantidad_usdt * precio_venta < MINIMO_REBALANCEO_COP or (aplicar_filtros and (cantidad_usdt < min_qty or cantidad_usdt * precio_venta < min_notional)):
                estado = "IMPORTE_INFERIOR_REGLAS_SIMBOLO" if aplicar_filtros and (cantidad_usdt < min_qty or cantidad_usdt * precio_venta < min_notional) else "IMPORTE_INFERIOR_MINIMO"
            elif cantidad_usdt > 0:
                ultimo = portafolio.get("ultimo_rebalanceo_utc")
                ahora = datetime.now(timezone.utc)
                try:
                    ultimo_dt = datetime.fromisoformat(ultimo) if ultimo else None
                    if ultimo_dt and ultimo_dt.tzinfo is None:
                        ultimo_dt = ultimo_dt.replace(tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    ultimo_dt = ahora
                if ultimo_dt and ahora - ultimo_dt < INTERVALO_MINIMO_REBALANCEO:
                    estado = "INTERVALO_MINIMO_NO_CUMPLIDO"
                else:
                    vender_usdt(portafolio, precio_venta, cantidad_usdt, COMISION_DEMO)
                    portafolio["ultimo_rebalanceo_utc"] = ahora.isoformat()
                    operacion = "VENTA_USDT_DEMO"
                    estado = "OPERACION_SIMULADA"
        elif diferencia < 0:
            # Comprar USDT reduce COP; la comisión reduce el valor total.
            factor_neto_compra = (precio / precio_compra) * (Decimal("1") - COMISION_DEMO)
            divisor = Decimal("1") - objetivo_cop * (Decimal("1") - factor_neto_compra)
            if divisor <= 0:
                raise ValueError("Factor de comisión inválido")
            cantidad_cop = min((-diferencia) / divisor, valoracion["cop"])
            cantidad_bruta = (cantidad_cop / precio_compra / step_size).to_integral_value(rounding=ROUND_DOWN) * step_size if aplicar_filtros else cantidad_cop / precio_compra
            notional_compra = cantidad_bruta * precio_compra
            if cantidad_cop < MINIMO_REBALANCEO_COP or (aplicar_filtros and (cantidad_bruta < min_qty or notional_compra < min_notional or notional_compra < MINIMO_REBALANCEO_COP)):
                estado = "IMPORTE_INFERIOR_REGLAS_SIMBOLO" if aplicar_filtros and (cantidad_bruta < min_qty or notional_compra < min_notional) else "IMPORTE_INFERIOR_MINIMO"
            elif cantidad_cop > 0:
                cantidad_cop = notional_compra
                ultimo = portafolio.get("ultimo_rebalanceo_utc")
                ahora = datetime.now(timezone.utc)
                try:
                    ultimo_dt = datetime.fromisoformat(ultimo) if ultimo else None
                    if ultimo_dt and ultimo_dt.tzinfo is None:
                        ultimo_dt = ultimo_dt.replace(tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    ultimo_dt = ahora
                if ultimo_dt and ahora - ultimo_dt < INTERVALO_MINIMO_REBALANCEO:
                    estado = "INTERVALO_MINIMO_NO_CUMPLIDO"
                else:
                    comprar_usdt(portafolio, precio_compra, cantidad_cop, COMISION_DEMO)
                    portafolio["ultimo_rebalanceo_utc"] = ahora.isoformat()
                    operacion = "COMPRA_USDT_DEMO"
                    estado = "OPERACION_SIMULADA"
        else:
            estado = "OBJETIVO_COP_CUMPLIDO"

    resultado = valorar_portafolio(portafolio, precio)
    nuevo_total = resultado["valor_total_cop"]
    if nuevo_total > 0:
        nuevo_porcentaje_cop = resultado["cop"] / nuevo_total
        nuevo_porcentaje_usdt = resultado["valor_usdt_cop"] / nuevo_total
    else:
        nuevo_porcentaje_cop = Decimal("0")
        nuevo_porcentaje_usdt = Decimal("0")

    # Protección final: una comisión o cambio inesperado nunca debe
    # dejar que el simulador reporte una cartera fuera de los límites.
    if operacion != "NINGUNA" and not (minimo_cop - Decimal("1e-9") <= nuevo_porcentaje_cop <= maximo_cop + Decimal("1e-9")):
        raise RuntimeError("El rebalanceo DEMO excedió los límites de COP")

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
