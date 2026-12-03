
"""Consulta datos públicos del mercado Spot de Binance.

Este módulo solo consulta información. No crea órdenes ni necesita
claves API privadas.
"""

import re
from decimal import Decimal, InvalidOperation

import requests


BASE_URL = "https://api.binance.com"
TIMEOUT = 10

INTERVALOS_VALIDOS = {
    "1m", "3m", "5m", "15m", "30m",
    "1h", "2h", "4h", "6h", "8h", "12h",
    "1d", "3d", "1w", "1M",
}


def _validar_simbolo(simbolo):
    if not isinstance(simbolo, str):
        raise ValueError("El símbolo debe ser texto")

    simbolo = simbolo.strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{2,20}", simbolo):
        raise ValueError("Símbolo inválido")

    return simbolo


def _consultar(endpoint, parametros):
    url = f"{BASE_URL}{endpoint}"

    try:
        respuesta = requests.get(
            url,
            params=parametros,
            timeout=TIMEOUT,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()

    except requests.RequestException as error:
        raise RuntimeError(
            "No se pudo conectar con Binance"
        ) from error

    except ValueError as error:
        raise RuntimeError(
            "Binance devolvió una respuesta JSON inválida"
        ) from error

    if not isinstance(datos, (dict, list)):
        raise RuntimeError("Respuesta inesperada de Binance")

    if isinstance(datos, dict) and "code" in datos:
        raise RuntimeError(
            f"Error de Binance: {datos.get('msg', 'desconocido')}"
        )

    return datos


def _a_decimal(valor, nombre):
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        raise RuntimeError(
            f"Binance devolvió un valor inválido para {nombre}"
        ) from None

    if not numero.is_finite():
        raise RuntimeError(
            f"Binance devolvió un valor no finito para {nombre}"
        )

    return numero


def obtener_info_simbolo(simbolo="USDTCOP"):
    """Consulta las reglas y el estado del símbolo en Binance Spot."""

    simbolo = _validar_simbolo(simbolo)

    datos = _consultar(
        "/api/v3/exchangeInfo",
        {"symbol": simbolo},
    )

    simbolos = datos.get("symbols")

    if not isinstance(simbolos, list) or not simbolos:
        raise RuntimeError("Binance no encontró el símbolo")

    informacion = simbolos[0]

    if informacion.get("symbol") != simbolo:
        raise RuntimeError("Binance devolvió otro símbolo")

    if informacion.get("status") != "TRADING":
        raise RuntimeError("El símbolo no está habilitado para operar")

    if informacion.get("isSpotTradingAllowed") is not True:
        raise RuntimeError("El símbolo no permite operaciones Spot")

    return informacion


def obtener_precio_actual(simbolo="USDTCOP"):
    """Obtiene el último precio publicado para el símbolo."""

    simbolo = _validar_simbolo(simbolo)

    datos = _consultar(
        "/api/v3/ticker/price",
        {"symbol": simbolo},
    )

    if datos.get("symbol") != simbolo:
        raise RuntimeError("Binance devolvió otro símbolo")

    precio = _a_decimal(datos.get("price"), "precio")

    if precio <= 0:
        raise RuntimeError("El precio recibido no es válido")

    return precio


def obtener_velas(
    simbolo="USDTCOP",
    intervalo="1h",
    limite=100,
):
    """Obtiene velas históricas y devuelve sus valores como Decimal."""

    simbolo = _validar_simbolo(simbolo)

    if intervalo not in INTERVALOS_VALIDOS:
        raise ValueError("Intervalo de velas no válido")

    if (
        isinstance(limite, bool)
        or not isinstance(limite, int)
        or not 1 <= limite <= 1000
    ):
        raise ValueError("El límite debe ser un entero entre 1 y 1000")

    datos = _consultar(
        "/api/v3/klines",
        {
            "symbol": simbolo,
            "interval": intervalo,
            "limit": limite,
        },
    )

    velas = []

    for fila in datos:
        if not isinstance(fila, list) or len(fila) < 11:
            raise RuntimeError("Binance devolvió una vela incompleta")

        try:
            vela = {
                "open_time": int(fila[0]),
                "open": _a_decimal(fila[1], "open"),
                "high": _a_decimal(fila[2], "high"),
                "low": _a_decimal(fila[3], "low"),
                "close": _a_decimal(fila[4], "close"),
                "volume": _a_decimal(fila[5], "volume"),
                "close_time": int(fila[6]),
                "quote_volume": _a_decimal(fila[7], "quote_volume"),
                "trades": int(fila[8]),
                "taker_buy_base_volume": _a_decimal(fila[9], "taker_buy_base_volume"),
                "taker_buy_quote_volume": _a_decimal(fila[10], "taker_buy_quote_volume"),
            }
        except (ValueError, TypeError, OverflowError):
            raise RuntimeError(
                "Binance devolvió datos de vela inválidos"
            ) from None

        if (
            vela["open"] <= 0
            or vela["high"] <= 0
            or vela["low"] <= 0
            or vela["close"] <= 0
            or vela["volume"] < 0
        ):
            raise RuntimeError("La vela contiene valores no válidos")

        if vela["high"] < vela["low"]:
            raise RuntimeError("La vela tiene máximos y mínimos inválidos")

        velas.append(vela)

    return velas
