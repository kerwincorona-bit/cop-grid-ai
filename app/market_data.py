"""Consulta datos públicos del mercado Spot de Binance.

Este módulo solo consulta información. No crea órdenes ni necesita
claves API privadas.
"""

import re
from functools import lru_cache
from decimal import Decimal, InvalidOperation

import requests


# Endpoint oficial de Binance dedicado exclusivamente a datos públicos.
# Evita depender del host general de la API para consultas de mercado.
BASE_URL = "https://data-api.binance.vision"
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
    except requests.RequestException as error:
        raise RuntimeError(
            "No se pudo conectar con el servicio público de datos de Binance"
        ) from error

    try:
        datos = respuesta.json()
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


def _a_entero(valor, nombre):
    if isinstance(valor, bool):
        raise RuntimeError(
            f"Binance devolvió un valor inválido para {nombre}"
        )

    try:
        numero = int(valor)
    except (ValueError, TypeError, OverflowError):
        raise RuntimeError(
            f"Binance devolvió un valor inválido para {nombre}"
        ) from None

    if isinstance(valor, float) and not valor.is_integer():
        raise RuntimeError(
            f"Binance devolvió un valor inválido para {nombre}"
        )

    if isinstance(valor, str) and str(numero) != valor.strip():
        raise RuntimeError(
            f"Binance devolvió un valor inválido para {nombre}"
        )

    return numero


def obtener_info_simbolo(simbolo="USDTCOP"):
    """Consulta las reglas y el estado del símbolo en Binance Spot."""

    simbolo = _validar_simbolo(simbolo)

    datos = _consultar(
        "/api/v3/exchangeInfo",
        {"symbol": simbolo},
    )

    if not isinstance(datos, dict):
        raise RuntimeError("Binance devolvió información inválida")

    simbolos = datos.get("symbols")

    if not isinstance(simbolos, list) or not simbolos:
        raise RuntimeError("Binance no encontró el símbolo")

    informacion = simbolos[0]

    if not isinstance(informacion, dict):
        raise RuntimeError("La información del símbolo es inválida")

    if informacion.get("symbol") != simbolo:
        raise RuntimeError("Binance devolvió otro símbolo")

    if informacion.get("status") != "TRADING":
        raise RuntimeError("El símbolo no está habilitado para operar")

    if informacion.get("isSpotTradingAllowed") is not True:
        raise RuntimeError("El símbolo no permite operaciones Spot")

    return informacion


@lru_cache(maxsize=32)
def obtener_filtros_simbolo(simbolo="USDTCOP"):
    """Devuelve límites públicos LOT_SIZE y notional del símbolo Spot."""
    informacion = obtener_info_simbolo(simbolo)
    filtros = informacion.get("filters")
    if not isinstance(filtros, list):
        raise RuntimeError("Binance no devolvió filtros del símbolo")
    por_tipo = {f.get("filterType"): f for f in filtros if isinstance(f, dict)}
    lote = por_tipo.get("LOT_SIZE") or por_tipo.get("MARKET_LOT_SIZE")
    notional = por_tipo.get("NOTIONAL") or por_tipo.get("MIN_NOTIONAL")
    if not isinstance(lote, dict):
        raise RuntimeError("Binance no devolvió LOT_SIZE para el símbolo")
    min_qty = _a_decimal(lote.get("minQty"), "minQty")
    step_size = _a_decimal(lote.get("stepSize"), "stepSize")
    min_notional = _a_decimal((notional or {}).get("minNotional", "0"), "minNotional")
    if min_qty < 0 or step_size <= 0 or min_notional < 0:
        raise RuntimeError("Los filtros del símbolo son inválidos")
    return {"min_qty": min_qty, "step_size": step_size, "min_notional": min_notional}


def obtener_precio_actual(simbolo="USDTCOP"):
    """Obtiene el último precio publicado para el símbolo."""

    simbolo = _validar_simbolo(simbolo)

    datos = _consultar(
        "/api/v3/ticker/price",
        {"symbol": simbolo},
    )

    if not isinstance(datos, dict):
        raise RuntimeError("Binance devolvió un precio inválido")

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

    if (
        not isinstance(intervalo, str)
        or intervalo not in INTERVALOS_VALIDOS
    ):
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

    if not isinstance(datos, list):
        raise RuntimeError("Binance devolvió una lista de velas inválida")

    velas = []

    for fila in datos:
        if not isinstance(fila, list) or len(fila) < 11:
            raise RuntimeError("Binance devolvió una vela incompleta")

        vela = {
            "open_time": _a_entero(fila[0], "open_time"),
            "open": _a_decimal(fila[1], "open"),
            "high": _a_decimal(fila[2], "high"),
            "low": _a_decimal(fila[3], "low"),
            "close": _a_decimal(fila[4], "close"),
            "volume": _a_decimal(fila[5], "volume"),
            "close_time": _a_entero(fila[6], "close_time"),
            "quote_volume": _a_decimal(fila[7], "quote_volume"),
            "trades": _a_entero(fila[8], "trades"),
            "taker_buy_base_volume": _a_decimal(
                fila[9], "taker_buy_base_volume"
            ),
            "taker_buy_quote_volume": _a_decimal(
                fila[10], "taker_buy_quote_volume"
            ),
        }

        precios = (
            vela["open"],
            vela["high"],
            vela["low"],
            vela["close"],
        )

        if any(precio <= 0 for precio in precios):
            raise RuntimeError("La vela contiene precios no válidos")

        if (
            vela["high"] < max(precios)
            or vela["low"] > min(precios)
        ):
            raise RuntimeError("La vela tiene máximos o mínimos incoherentes")

        volumenes = (
            vela["volume"],
            vela["quote_volume"],
            vela["taker_buy_base_volume"],
            vela["taker_buy_quote_volume"],
        )

        if any(volumen < 0 for volumen in volumenes):
            raise RuntimeError("La vela contiene volúmenes negativos")

        if (
            vela["taker_buy_base_volume"] > vela["volume"]
            or vela["taker_buy_quote_volume"] > vela["quote_volume"]
        ):
            raise RuntimeError("La vela contiene volúmenes incoherentes")

        if vela["open_time"] < 0 or vela["close_time"] < vela["open_time"]:
            raise RuntimeError("La vela contiene tiempos inválidos")

        if vela["trades"] < 0:
            raise RuntimeError("La vela contiene un número de operaciones inválido")

        velas.append(vela)

    return velas


def obtener_libro_ordenes(simbolo="USDTCOP", limite=10):
    """Consulta profundidad pública de Binance; nunca coloca órdenes."""
    simbolo = _validar_simbolo(simbolo)
    if isinstance(limite, bool) or not isinstance(limite, int) or limite not in (5, 10, 20):
        raise ValueError("El límite del libro debe ser 5, 10 o 20")

    datos = _consultar(
        "/api/v3/depth",
        {"symbol": simbolo, "limit": limite},
    )
    if not isinstance(datos, dict):
        raise RuntimeError("Binance devolvió un libro de órdenes inválido")

    resultado = {}
    for lado in ("bids", "asks"):
        filas = datos.get(lado)
        if not isinstance(filas, list) or len(filas) > limite:
            raise RuntimeError("Binance devolvió niveles inválidos")
        niveles = []
        for fila in filas:
            if not isinstance(fila, list) or len(fila) != 2:
                raise RuntimeError("Binance devolvió un nivel incompleto")
            precio = _a_decimal(fila[0], "precio del libro")
            cantidad = _a_decimal(fila[1], "cantidad del libro")
            if precio <= 0 or cantidad <= 0:
                raise RuntimeError("Binance devolvió un nivel no válido")
            niveles.append({"precio": precio, "cantidad": cantidad})
        resultado[lado] = niveles

    resultado["simbolo"] = simbolo
    resultado["modo"] = "DATOS_PUBLICOS"
    resultado["operaciones_reales"] = False
    return resultado


def obtener_velas_un_segundo(simbolo="USDTCOP", segundos=60, tamano_vela=1):
    """Construye velas OHLCV de 1 o 5 segundos con operaciones públicas.
    Solo devuelve intervalos con operaciones reales; no inventa velas en huecos.
    """
    from datetime import datetime, timezone
    simbolo = _validar_simbolo(simbolo)
    if isinstance(segundos, bool) or not isinstance(segundos, int) or not 1 <= segundos <= 120:
        raise ValueError("El periodo debe estar entre 1 y 120 segundos")
    if isinstance(tamano_vela, bool) or not isinstance(tamano_vela, int) or tamano_vela not in (1, 5):
        raise ValueError("El tamaño de vela debe ser 1 o 5 segundos")
    if segundos < tamano_vela or segundos % tamano_vela != 0:
        raise ValueError("El periodo debe ser múltiplo del tamaño de vela")
    ahora_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    ancho_ms = tamano_vela * 1000
    # Cerrar la ventana en el último límite completo para no publicar
    # una vela de 1s/5s que todavía está formándose.
    fin_ms = (ahora_ms // ancho_ms) * ancho_ms
    inicio_ms = fin_ms - segundos * 1000
    datos = _consultar("/api/v3/aggTrades", {
        "symbol": simbolo, "startTime": inicio_ms, "endTime": fin_ms - 1, "limit": 1000
    })
    if not isinstance(datos, list):
        raise RuntimeError("Binance devolvió operaciones agregadas inválidas")
    # El endpoint limita la respuesta a 1.000 operaciones. Si se alcanza
    # el límite, no podemos asegurar que la ventana esté completa.
    if len(datos) >= 1000:
        raise RuntimeError(
            "Hay demasiadas operaciones para cubrir toda la ventana consultada; "
            "reduce el periodo consultado"
        )
    velas = {};
    for trade in datos:
        if not isinstance(trade, dict):
            raise RuntimeError("Binance devolvió una operación inválida")
        tiempo = _a_entero(trade.get("T"), "tiempo de operación")
        precio = _a_decimal(trade.get("p"), "precio de operación")
        cantidad = _a_decimal(trade.get("q"), "cantidad de operación")
        _a_entero(trade.get("a"), "identificador de operación")
        if tiempo < inicio_ms or tiempo >= fin_ms or precio <= 0 or cantidad <= 0:
            raise RuntimeError("Binance devolvió una operación fuera de rango")
        ancho_ms = tamano_vela * 1000
        apertura_ms = (tiempo // ancho_ms) * ancho_ms
        vela = velas.get(apertura_ms)
        if vela is None:
            velas[apertura_ms] = {
                "open_time": apertura_ms, "close_time": apertura_ms + ancho_ms - 1,
                "open": precio, "high": precio, "low": precio,
                "close": precio, "volume": cantidad,
            }
        else:
            vela["high"] = max(vela["high"], precio)
            vela["low"] = min(vela["low"], precio)
            vela["close"] = precio
            vela["volume"] += cantidad
    # Defensa adicional: solo intervalos completamente cerrados.
    return [velas[t] for t in sorted(velas) if t + ancho_ms <= fin_ms]
