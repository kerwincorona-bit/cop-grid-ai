
"""Integra los datos públicos de Binance con el cerebro adaptativo.

Este módulo analiza el mercado USDTCOP.
No ejecuta compras, ventas ni órdenes.
"""

from datetime import datetime, timezone

from app.market_data import obtener_velas
from app.regime import clasificar_regimen


def analizar_mercado(
    simbolo="USDTCOP",
    intervalo="1h",
    limite=100,
):
    """Obtiene velas cerradas y clasifica el régimen del mercado."""

    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 21 <= limite <= 1000
    ):
        raise ValueError(
            "El límite debe ser un entero entre 21 y 1000"
        )

    velas = obtener_velas(
        simbolo=simbolo,
        intervalo=intervalo,
        limite=min(limite + 1, 1000),
    )

    if not isinstance(velas, list) or not velas:
        raise RuntimeError(
            "Binance no devolvió velas válidas"
        )

    # Comprobar que las velas estén ordenadas y sean coherentes.
    anterior = None

    for vela in velas:
        if not isinstance(vela, dict):
            raise RuntimeError("Binance devolvió una vela inválida")

        apertura = vela.get("open_time")
        cierre = vela.get("close_time")

        if (
            isinstance(apertura, bool)
            or not isinstance(apertura, int)
            or isinstance(cierre, bool)
            or not isinstance(cierre, int)
        ):
            raise RuntimeError("La vela contiene tiempos inválidos")

        if apertura < 0 or cierre < apertura:
            raise RuntimeError("La vela contiene tiempos incoherentes")

        if anterior is not None and apertura <= anterior:
            raise RuntimeError("Las velas no están ordenadas")

        anterior = apertura

    ahora_ms = int(
        datetime.now(timezone.utc).timestamp() * 1000
    )

    if velas[-1]["open_time"] > ahora_ms:
        raise RuntimeError("Binance devolvió una vela futura")

    # Binance puede incluir una vela que todavía está abierta.
    velas_cerradas = list(velas)

    if velas_cerradas[-1]["close_time"] >= ahora_ms:
        velas_cerradas.pop()

    if not velas_cerradas:
        raise RuntimeError("No hay velas cerradas para analizar")

    if len(velas_cerradas) < 21:
        raise RuntimeError(
            "No hay suficientes velas cerradas para analizar"
        )

    cierres = []
    for vela in velas_cerradas:
        if "close" not in vela:
            raise RuntimeError("La vela no contiene precio de cierre")
        cierres.append(vela["close"])

    analisis = clasificar_regimen(cierres)

    return {
        "simbolo": simbolo,
        "intervalo": intervalo,
        "velas_analizadas": len(velas_cerradas),
        "ultima_vela_cerrada_ms": velas_cerradas[-1]["close_time"],
        "analisis": analisis,
        "operaciones_reales": False,
    }
