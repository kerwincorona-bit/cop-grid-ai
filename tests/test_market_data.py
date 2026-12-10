
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
import requests

from app.market_data import (
    obtener_info_simbolo,
    obtener_precio_actual,
    obtener_velas,
)


def respuesta_falsa(datos):
    respuesta = Mock()
    respuesta.json.return_value = datos
    respuesta.raise_for_status.return_value = None
    return respuesta


def fila_valida():
    return [
        1000,
        "3900",
        "4100",
        "3800",
        "4000",
        "10.5",
        2000,
        "42000",
        25,
        "5.2",
        "20800",
        "0",
    ]


def consultar_con_respuesta(datos, funcion, *args, **kwargs):
    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa(datos),
    ):
        return funcion(*args, **kwargs)


def test_obtener_info_simbolo():
    datos = {
        "symbols": [
            {
                "symbol": "USDTCOP",
                "status": "TRADING",
                "isSpotTradingAllowed": True,
            }
        ]
    }

    resultado = consultar_con_respuesta(
        datos,
        obtener_info_simbolo,
    )

    assert resultado["symbol"] == "USDTCOP"
    assert resultado["status"] == "TRADING"


def test_rechaza_simbolo_no_disponible():
    datos = {
        "symbols": [
            {
                "symbol": "USDTCOP",
                "status": "BREAK",
                "isSpotTradingAllowed": True,
            }
        ]
    }

    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_info_simbolo)


@pytest.mark.parametrize(
    "datos",
    [
        None,
        [],
        {},
        {"symbols": "incorrecto"},
        {"symbols": [None]},
        {"symbols": []},
    ],
)
def test_rechaza_respuesta_invalida_de_exchange_info(datos):
    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_info_simbolo)


def test_rechaza_otro_simbolo_en_exchange_info():
    datos = {
        "symbols": [
            {
                "symbol": "BTCUSDT",
                "status": "TRADING",
                "isSpotTradingAllowed": True,
            }
        ]
    }

    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_info_simbolo)


def test_rechaza_simbolo_sin_permiso_spot():
    datos = {
        "symbols": [
            {
                "symbol": "USDTCOP",
                "status": "TRADING",
                "isSpotTradingAllowed": False,
            }
        ]
    }

    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_info_simbolo)


def test_obtener_precio_actual():
    datos = {
        "symbol": "USDTCOP",
        "price": "4000.50",
    }

    resultado = consultar_con_respuesta(
        datos,
        obtener_precio_actual,
    )

    assert resultado == Decimal("4000.50")


@pytest.mark.parametrize(
    "datos",
    [
        None,
        [],
        {},
        {"symbol": "BTCUSDT", "price": "4000"},
        {"symbol": "USDTCOP", "price": "0"},
        {"symbol": "USDTCOP", "price": "-1"},
        {"symbol": "USDTCOP", "price": "NaN"},
        {"symbol": "USDTCOP", "price": "Infinity"},
        {"symbol": "USDTCOP", "price": "texto"},
    ],
)
def test_rechaza_precio_invalido(datos):
    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_precio_actual)


@pytest.mark.parametrize(
    "simbolo",
    ["", "USDTCOP!", "USD TCOP", None, 123],
)
def test_rechaza_simbolo_invalido(simbolo):
    with pytest.raises(ValueError):
        obtener_precio_actual(simbolo)


@pytest.mark.parametrize(
    "intervalo",
    ["", "2h30m", "invalido", None, 123],
)
def test_rechaza_intervalo_invalido(intervalo):
    with pytest.raises(ValueError):
        obtener_velas(intervalo=intervalo)


@pytest.mark.parametrize(
    "limite",
    [0, 1001, -1, 1.5, True, "100"],
)
def test_rechaza_limite_invalido(limite):
    with pytest.raises(ValueError):
        obtener_velas(limite=limite)


def test_obtener_velas():
    resultado = consultar_con_respuesta(
        [fila_valida()],
        obtener_velas,
    )

    assert len(resultado) == 1
    assert resultado[0]["open"] == Decimal("3900")
    assert resultado[0]["close"] == Decimal("4000")
    assert resultado[0]["volume"] == Decimal("10.5")
    assert resultado[0]["trades"] == 25


def test_rechaza_respuesta_de_velas_que_no_es_lista():
    with pytest.raises(RuntimeError):
        consultar_con_respuesta(
            {"error": "incorrecto"},
            obtener_velas,
        )


@pytest.mark.parametrize(
    "fila",
    [
        [],
        [1000, "4000"],
        "fila incorrecta",
        None,
    ],
)
def test_rechaza_vela_incompleta(fila):
    with pytest.raises(RuntimeError):
        consultar_con_respuesta(
            [fila],
            obtener_velas,
        )


@pytest.mark.parametrize(
    "indice, valor",
    [
        (1, "NaN"),
        (2, "Infinity"),
        (3, "texto"),
        (4, "0"),
        (5, "-1"),
        (7, "-1"),
        (9, "-1"),
        (10, "-1"),
        (0, -1),
        (6, 500),
        (8, -1),
    ],
)
def test_rechaza_campos_invalidos_de_vela(indice, valor):
    fila = fila_valida()
    fila[indice] = valor

    with pytest.raises(RuntimeError):
        consultar_con_respuesta([fila], obtener_velas)


@pytest.mark.parametrize(
    "indice, valor",
    [
        (1, "4200"),
        (2, "3900"),
        (3, "4050"),
        (4, "4200"),
    ],
)
def test_rechaza_ohlc_incoherente(indice, valor):
    fila = fila_valida()
    fila[indice] = valor

    with pytest.raises(RuntimeError):
        consultar_con_respuesta([fila], obtener_velas)


@pytest.mark.parametrize(
    "indice, valor",
    [
        (9, "11"),
        (10, "43000"),
    ],
)
def test_rechaza_volumen_de_compra_mayor_al_total(indice, valor):
    fila = fila_valida()
    fila[indice] = valor

    with pytest.raises(RuntimeError):
        consultar_con_respuesta([fila], obtener_velas)


def test_maneja_error_de_conexion():
    with patch(
        "app.market_data.requests.get",
        side_effect=requests.ConnectionError("Sin conexión"),
    ):
        with pytest.raises(RuntimeError):
            obtener_precio_actual()


def test_maneja_error_http():
    with patch(
        "app.market_data.requests.get",
        side_effect=requests.Timeout("Tiempo agotado"),
    ):
        with pytest.raises(RuntimeError):
            obtener_precio_actual()


def test_maneja_json_invalido():
    respuesta = Mock()
    respuesta.raise_for_status.return_value = None
    respuesta.json.side_effect = ValueError("JSON incorrecto")

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta,
    ):
        with pytest.raises(RuntimeError):
            obtener_precio_actual()


def test_maneja_error_de_binance():
    datos = {
        "code": -1121,
        "msg": "Invalid symbol",
    }

    with pytest.raises(RuntimeError):
        consultar_con_respuesta(
            datos,
            obtener_precio_actual,
        )



def test_obtener_libro_ordenes_publico():
    from app.market_data import obtener_libro_ordenes

    datos = {
        "lastUpdateId": 123,
        "bids": [["4000", "2.5"], ["3999", "3"]],
        "asks": [["4001", "1.5"], ["4002", "2"]],
    }
    resultado = consultar_con_respuesta(datos, obtener_libro_ordenes)
    assert resultado["simbolo"] == "USDTCOP"
    assert resultado["bids"][0]["precio"] == Decimal("4000")
    assert resultado["asks"][0]["cantidad"] == Decimal("1.5")
    assert resultado["operaciones_reales"] is False


@pytest.mark.parametrize("datos", [
    None,
    [],
    {},
    {"bids": "incorrecto", "asks": []},
    {"bids": [["0", "1"]], "asks": []},
    {"bids": [["4000", "-1"]], "asks": []},
    {"bids": [["4000"]], "asks": []},
])
def test_rechaza_libro_de_ordenes_invalido(datos):
    from app.market_data import obtener_libro_ordenes

    with pytest.raises(RuntimeError):
        consultar_con_respuesta(datos, obtener_libro_ordenes)


def test_rechaza_limite_libro_ordenes_invalido():
    from app.market_data import obtener_libro_ordenes

    with pytest.raises(ValueError):
        obtener_libro_ordenes(limite=7)


def test_rechaza_ventana_5s_no_alineada():
    from app.market_data import obtener_velas_un_segundo
    with pytest.raises(ValueError, match="múltiplo"):
        obtener_velas_un_segundo(segundos=7, tamano_vela=5)


def test_obtener_filtros_simbolo(monkeypatch):
    import app.market_data as market_data
    monkeypatch.setattr(market_data, "obtener_info_simbolo", lambda simbolo: {
        "filters": [
            {"filterType": "LOT_SIZE", "minQty": "0.01", "stepSize": "0.01"},
            {"filterType": "MIN_NOTIONAL", "minNotional": "10"},
        ]
    })
    reglas = market_data.obtener_filtros_simbolo()
    assert reglas == {
        "min_qty": Decimal("0.01"),
        "step_size": Decimal("0.01"),
        "min_notional": Decimal("10"),
    }
