
"""Calculo automatico del rango GRID para COP GRID AI.

Puede calcular rangos con velas recibidas o consultar
velas historicas publicas de Binance.

No ejecuta operaciones reales.
"""

import time
from decimal import Decimal, InvalidOperation

from app.market_data import obtener_velas


MINIMO_VELAS = 20
NIVELES_GRID = 10


def _decimal(valor, nombre):
    if isinstance(valor, bool):
        raise ValueError(f"{nombre} invalido")

    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{nombre} invalido") from None

    if not numero.is_finite() or numero <= 0:
        raise ValueError(f"{nombre} debe ser positivo y finito")

    return numero


def calcular_rango_grid(velas, ahora_ms, niveles=NIVELES_GRID):
    """Calcula limites y niveles GRID usando velas ya cerradas."""

    if not isinstance(velas, (list, tuple)):
        raise ValueError("Las velas deben ser una lista")

    if isinstance(ahora_ms, bool) or not isinstance(ahora_ms, int):
        raise ValueError("La hora actual debe estar en milisegundos")

    if ahora_ms <= 0:
        raise ValueError("La hora actual debe ser positiva")

    if isinstance(niveles, bool) or not isinstance(niveles, int):
        raise ValueError("La cantidad de niveles debe ser entera")

    if niveles < 3:
        raise ValueError("Se necesitan al menos 3 niveles GRID")

    velas_cerradas = []
    tiempos = set()

    for vela in velas:
        if not isinstance(vela, dict):
            raise ValueError("Vela invalida")

        if "close_time" not in vela:
            raise ValueError("La vela no contiene close_time")

        cierre = vela["close_time"]

        if isinstance(cierre, bool) or not isinstance(cierre, int):
            raise ValueError("close_time invalido")

        if cierre <= 0:
            raise ValueError("close_time debe ser positivo")

        if "open_time" not in vela:
            raise ValueError("La vela no contiene open_time")

        apertura = vela["open_time"]

        if isinstance(apertura, bool) or not isinstance(apertura, int):
            raise ValueError("open_time invalido")

        if apertura <= 0 or apertura >= cierre:
            raise ValueError("Tiempo de vela invalido")

        if apertura in tiempos:
            raise ValueError("Hay tiempos de vela duplicados")

        tiempos.add(apertura)

        minimo = _decimal(vela.get("low"), "Minimo")
        maximo = _decimal(vela.get("high"), "Maximo")

        if minimo > maximo:
            raise ValueError("El minimo no puede superar el maximo")

        if cierre < ahora_ms:
            velas_cerradas.append((apertura, minimo, maximo))

    if len(velas_cerradas) < MINIMO_VELAS:
        raise ValueError(
            f"Se necesitan al menos {MINIMO_VELAS} velas cerradas"
        )

    velas_cerradas.sort(key=lambda vela: vela[0])

    limite_inferior = min(v[1] for v in velas_cerradas)
    limite_superior = max(v[2] for v in velas_cerradas)

    if limite_inferior >= limite_superior:
        raise ValueError("El rango historico no tiene amplitud")

    separacion = (
        limite_superior - limite_inferior
    ) / Decimal(niveles)

    niveles = [limite_inferior + separacion * Decimal(i) for i in range(1, niveles)]
    punto_medio = (limite_inferior + limite_superior) / Decimal("2")
    niveles_compra = [nivel for nivel in niveles if nivel < punto_medio]
    niveles_venta = [nivel for nivel in niveles if nivel > punto_medio]
    if not niveles_compra or not niveles_venta:
        raise ValueError("El rango no permite niveles de compra y venta")
    nivel_compra = niveles_compra[-1]
    nivel_venta = niveles_venta[0]

    return {
        "limite_inferior": limite_inferior,
        "limite_superior": limite_superior,
        "nivel_compra": nivel_compra,
        "nivel_venta": nivel_venta,
        "niveles_compra": niveles_compra,
        "niveles_venta": niveles_venta,
        "separacion": separacion,
        "velas_analizadas": len(velas_cerradas),
        "modo": "DEMO",
        "operaciones_reales": False,
    }


def obtener_rango_grid_binance(
    simbolo="USDTCOP",
    intervalo="1h",
    limite=100,
    niveles=NIVELES_GRID,
):
    """Consulta Binance y calcula automaticamente el rango GRID."""

    velas = obtener_velas(
        simbolo=simbolo,
        intervalo=intervalo,
        limite=limite,
    )

    ahora_ms = time.time_ns() // 1_000_000

    resultado = calcular_rango_grid(
        velas=velas,
        ahora_ms=ahora_ms,
        niveles=niveles,
    )

    resultado["simbolo"] = simbolo.strip().upper()
    resultado["intervalo"] = intervalo
    resultado["fuente"] = "BINANCE_PUBLICA"

    return resultado
