"""Cerebro de decisiones adaptativas de COP GRID AI.

Genera decisiones simuladas según el régimen del mercado.
No ejecuta compras, ventas ni órdenes reales.
"""


ALCISTA = "ALCISTA"
BAJISTA = "BAJISTA"
LATERAL = "LATERAL"
TRANSICION = "TRANSICION"


def generar_decision(analisis):
    """Genera una decisión DEMO según el régimen detectado."""

    if not isinstance(analisis, dict):
        raise ValueError("El análisis debe ser un diccionario")

    regimen = analisis.get("regimen")

    if not isinstance(regimen, str):
        raise ValueError("El análisis no contiene un régimen válido")

    regimen = regimen.strip().upper()

    if regimen == ALCISTA:
        accion = "ACUMULAR_COP"
        explicacion = (
            "Preparar una posible venta de USDT para acumular COP"
        )

    elif regimen == BAJISTA:
        accion = "ACUMULAR_USDT"
        explicacion = (
            "Preparar posibles compras de USDT a precios inferiores"
        )

    elif regimen == LATERAL:
        accion = "GRID_DEMO"
        explicacion = (
            "Preparar una estrategia GRID simulada"
        )

    elif regimen == TRANSICION:
        accion = "EVALUAR_GRID_DEMO"
        explicacion = (
            "Evaluar GRID DEMO solo si existe un rango válido y el precio "
            "está dentro de sus límites; de lo contrario, esperar"
        )

    elif regimen == "INCIERTO":
        accion = "ESPERAR"
        explicacion = (
            "Esperar una señal más clara antes de operar"
        )

    else:
        raise ValueError("Régimen de mercado desconocido")

    return {
        "regimen": regimen,
        "accion": accion,
        "explicacion": explicacion,
        "modo": "DEMO",
        "operaciones_reales": False,
    }