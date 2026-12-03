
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

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa(datos),
    ):
        resultado = obtener_info_simbolo()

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

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa(datos),
    ):
        with pytest.raises(RuntimeError):
            obtener_info_simbolo()


def test_obtener_precio_actual():
    datos = {
        "symbol": "USDTCOP",
        "price": "4000.50",
    }

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa(datos),
    ):
        resultado = obtener_precio_actual()

    assert resultado == Decimal("4000.50")


def test_rechaza_precio_cero():
    datos = {
        "symbol": "USDTCOP",
        "price": "0",
    }

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa(datos),
    ):
        with pytest.raises(RuntimeError):
            obtener_precio_actual()


def test_obtener_velas():
    fila = [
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

    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa([fila]),
    ):
        resultado = obtener_velas()

    assert len(resultado) == 1
    assert resultado[0]["open"] == Decimal("3900")
    assert resultado[0]["close"] == Decimal("4000")
    assert resultado[0]["volume"] == Decimal("10.5")
    assert resultado[0]["trades"] == 25


@pytest.mark.parametrize(
    "simbolo",
    ["", "USDTCOP!", "USD TCOP", None, 123],
)
def test_rechaza_simbolo_invalido(simbolo):
    with pytest.raises(ValueError):
        obtener_precio_actual(simbolo)


@pytest.mark.parametrize(
    "intervalo",
    ["", "2h30m", "invalido", None],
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


def test_maneja_error_de_conexion():
    with patch(
        "app.market_data.requests.get",
        side_effect=requests.ConnectionError("Sin conexión"),
    ):
        with pytest.raises(RuntimeError):
            obtener_precio_actual()


def test_rechaza_vela_incompleta():
    with patch(
        "app.market_data.requests.get",
        return_value=respuesta_falsa([[1000, "4000"]]),
    ):
        with pytest.raises(RuntimeError):
            obtener_velas()
