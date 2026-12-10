
"""Estrategia GRID de COP GRID AI.

Utiliza rangos calculados con datos publicos de Binance.
Simula compras y ventas de USDT.
No ejecuta ordenes reales.
"""

from decimal import Decimal, InvalidOperation

from app.paper_trading import (
    comprar_usdt,
    vender_usdt,
    valorar_portafolio,
)

from app.grid_range import obtener_rango_grid_binance


COMISION_GRID = Decimal("0.001")
MINIMO_COP = Decimal("0.40")
MAXIMO_COP = Decimal("0.60")
FRACCION_OPERACION = Decimal("0.10")


def _decimal(valor, nombre):
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} invalido")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} invalido") from None

    if not numero.is_finite():
        raise ValueError(f"{nombre} debe ser finito")

    return numero


def _validar_estado_grid(portafolio):
    estado = portafolio.get("grid_estado")

    if estado is None:
        return {
            "compra_bloqueada": False,
            "venta_bloqueada": False,
        }

    if not isinstance(estado, dict):
        raise ValueError("Estado GRID invalido")

    if (
        set(estado) != {"compra_bloqueada", "venta_bloqueada"}
        or not isinstance(estado["compra_bloqueada"], bool)
        or not isinstance(estado["venta_bloqueada"], bool)
    ):
        raise ValueError("Estado GRID invalido")

    return estado.copy()


def ejecutar_grid_demo(
    portafolio,
    precio,
    limite_inferior,
    limite_superior,
    nivel_compra,
    nivel_venta,
    niveles_compra=None,
    niveles_venta=None,
):
    """Ejecuta como maximo una operacion GRID simulada."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio invalido")

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("El portafolio debe estar protegido en DEMO")

    precio = _decimal(precio, "Precio")
    inferior = _decimal(limite_inferior, "Limite inferior")
    superior = _decimal(limite_superior, "Limite superior")
    compra = _decimal(nivel_compra, "Nivel de compra")
    venta = _decimal(nivel_venta, "Nivel de venta")

    if precio <= 0:
        raise ValueError("El precio debe ser positivo")

    if inferior <= 0 or superior <= inferior:
        raise ValueError("Rango GRID invalido")

    if not inferior <= compra < venta <= superior:
        raise ValueError("Niveles GRID invalidos")

    estado_grid = _validar_estado_grid(portafolio)
    usar_niveles = niveles_compra is not None or niveles_venta is not None
    if usar_niveles:
        compras = [_decimal(v, "Nivel de compra") for v in (niveles_compra or [])]
        ventas = [_decimal(v, "Nivel de venta") for v in (niveles_venta or [])]
        if (not compras or not ventas or
            any(not inferior < v < (inferior + superior) / 2 for v in compras) or
            any(not (inferior + superior) / 2 < v < superior for v in ventas) or
            compras != sorted(set(compras)) or ventas != sorted(set(ventas))):
            raise ValueError("La escalera de niveles GRID es inválida")
        estado_niveles = portafolio.get("grid_niveles_estado", {})
        if not isinstance(estado_niveles, dict) or any(not isinstance(v, bool) for v in estado_niveles.values()):
            raise ValueError("Estado de niveles GRID inválido")
        paso = (superior - inferior) / Decimal(max(len(compras) + len(ventas), 1))
        distancia_rearme_nivel = paso * Decimal("0.25")
        for nivel in compras:
            clave = f"C:{nivel}"
            if estado_niveles.get(clave, False) and precio >= nivel + distancia_rearme_nivel:
                estado_niveles[clave] = False
        for nivel in ventas:
            clave = f"V:{nivel}"
            if estado_niveles.get(clave, False) and precio <= nivel - distancia_rearme_nivel:
                estado_niveles[clave] = False
        portafolio["grid_niveles_estado"] = estado_niveles
        compra = compras[-1]
        venta = ventas[0]
    else:
        estado_niveles = {}

    # Rearmar solo tras alejarse al menos el 25% de la distancia entre
    # niveles. Evita que una oscilacion de 1 COP reactive la misma orden.
    distancia_rearme = (venta - compra) * Decimal("0.25")
    if precio >= compra + distancia_rearme:
        estado_grid["compra_bloqueada"] = False

    if precio <= venta - distancia_rearme:
        estado_grid["venta_bloqueada"] = False

    if not inferior <= precio <= superior:
        portafolio["grid_estado"] = estado_grid

        return {
            "estado": "FUERA_DE_RANGO",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    valoracion = valorar_portafolio(portafolio, precio)
    total = valoracion["valor_total_cop"]

    if total <= 0:
        portafolio["grid_estado"] = estado_grid

        return {
            "estado": "SIN_CAPITAL",
            "operacion": "NINGUNA",
            "modo": "DEMO",
            "operaciones_reales": False,
        }

    porcentaje_cop = valoracion["cop"] / total

    operacion = "NINGUNA"
    resultado_estado = "SIN_NIVEL_ACTIVADO"

    nivel_compra_activo = (
        max((n for n in compras if precio <= n and not estado_niveles.get(f"C:{n}", False)), default=None)
        if usar_niveles else (compra if not estado_grid["compra_bloqueada"] and precio <= compra else None)
    )
    nivel_venta_activo = (
        min((n for n in ventas if precio >= n and not estado_niveles.get(f"V:{n}", False)), default=None)
        if usar_niveles else (venta if not estado_grid["venta_bloqueada"] and precio >= venta else None)
    )

    if (
        nivel_compra_activo is not None
        and porcentaje_cop > MINIMO_COP
    ):
        margen = valoracion["cop"] - MINIMO_COP * total
        divisor = Decimal("1") - MINIMO_COP * COMISION_GRID

        gasto_maximo = margen / divisor

        cantidad_cop = min(
            valoracion["cop"] * FRACCION_OPERACION,
            gasto_maximo,
        )

        if cantidad_cop > 0:
            comprar_usdt(
                portafolio,
                precio,
                cantidad_cop,
                COMISION_GRID,
            )

            if usar_niveles:
                estado_niveles[f"C:{nivel_compra_activo}"] = True
            else:
                estado_grid["compra_bloqueada"] = True
            operacion = "COMPRA_USDT_GRID_DEMO"
            resultado_estado = "COMPRA_SIMULADA"

    elif (
        nivel_venta_activo is not None
        and porcentaje_cop < MAXIMO_COP
    ):
        margen = MAXIMO_COP * total - valoracion["cop"]
        # Limitar COP despues de descontar la comision del valor total.
        divisor = (
            Decimal("1")
            - COMISION_GRID * (Decimal("1") - MAXIMO_COP)
        )

        valor_maximo_venta = margen / divisor
        cantidad_usdt_maxima = valor_maximo_venta / precio

        cantidad_usdt = min(
            valoracion["usdt"] * FRACCION_OPERACION,
            cantidad_usdt_maxima,
        )

        if cantidad_usdt > 0:
            vender_usdt(
                portafolio,
                precio,
                cantidad_usdt,
                COMISION_GRID,
            )

            if usar_niveles:
                estado_niveles[f"V:{nivel_venta_activo}"] = True
            else:
                estado_grid["venta_bloqueada"] = True
            operacion = "VENTA_USDT_GRID_DEMO"
            resultado_estado = "VENTA_SIMULADA"

    portafolio["grid_estado"] = estado_grid
    if usar_niveles:
        portafolio["grid_niveles_estado"] = estado_niveles

    resultado = valorar_portafolio(portafolio, precio)
    total_final = resultado["valor_total_cop"]

    return {
        "estado": resultado_estado,
        "operacion": operacion,
        "modo": "DEMO",
        "operaciones_reales": False,
        "valor_total_cop": total_final,
        "porcentaje_cop": resultado["cop"] / total_final,
        "porcentaje_usdt": (
            resultado["valor_usdt_cop"] / total_final
        ),
        "portafolio": portafolio,
    }


def ejecutar_grid_automatico_demo(
    portafolio,
    precio,
    simbolo="USDTCOP",
    intervalo="1h",
    limite=100,
):
    """Obtiene el rango publico de Binance y ejecuta GRID DEMO."""

    if not isinstance(portafolio, dict):
        raise ValueError("Portafolio invalido")

    if (
        portafolio.get("modo") != "DEMO"
        or portafolio.get("operaciones_reales") is not False
    ):
        raise ValueError("El portafolio debe estar protegido en DEMO")

    rango = obtener_rango_grid_binance(
        simbolo=simbolo,
        intervalo=intervalo,
        limite=limite,
    )

    resultado = ejecutar_grid_demo(
        portafolio=portafolio,
        precio=precio,
        limite_inferior=rango["limite_inferior"],
        limite_superior=rango["limite_superior"],
        nivel_compra=rango["nivel_compra"],
        nivel_venta=rango["nivel_venta"],
    )

    resultado["rango_grid"] = rango

    return resultado
