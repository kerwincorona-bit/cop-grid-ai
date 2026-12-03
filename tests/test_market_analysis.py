
from decimal import Decimal
from unittest.mock import patch

import pytest

from app.market_analysis import analizar_mercado


def crear_vela(open_time, close_time, precio="4000"):
    valor = Decimal(precio)

    return {
        "open_time": open_time,
        "close_time": close_time,
        "open": valor,
        "high": valor,
        "low": valor,
        "close": valor,
        "volume": Decimal("1"),
    }


def crear_velas_cerradas(cantidad=21):
    return [
        crear_vela(
            i * 2000,
            i * 2000 + 999,
            str(4000 + i),
        )
        for i in range(cantidad)
    ]


@patch("app.market_analysis.clasificar_regimen")
@patch("app.market_analysis.obtener_velas")
def test_analiza_velas_cerradas(
    mock_velas,
    mock_clasificar,
):
    mock_velas.return_value = crear_velas_cerradas(21)

    mock_clasificar.return_value = {
        "regimen": "ALCISTA"
    }

    with patch("app.market_analysis.datetime") as mock_datetime:
        mock_datetime.now.return_value.timestamp.return_value = 1000

        resultado = analizar_mercado()

    assert resultado["simbolo"] == "USDTCOP"
    assert resultado["intervalo"] == "1h"
    assert resultado["velas_analizadas"] == 21
    assert resultado["analisis"]["regimen"] == "ALCISTA"
    assert resultado["operaciones_reales"] is False

    mock_clasificar.assert_called_once_with(
        [
            Decimal(str(4000 + i))
            for i in range(21)
        ]
    )


@patch("app.market_analysis.obtener_velas")
def test_rechaza_respuesta_vacia(mock_velas):
    mock_velas.return_value = []

    with pytest.raises(RuntimeError):
        analizar_mercado()


@pytest.mark.parametrize(
    "limite",
    [
        0,
        20,
        1001,
        True,
        2.5,
        "100",
    ],
)
def test_rechaza_limite_invalido(limite):
    with pytest.raises(ValueError):
        analizar_mercado(limite=limite)


@patch("app.market_analysis.obtener_velas")
def test_rechaza_velas_desordenadas(mock_velas):
    mock_velas.return_value = [
        crear_vela(2000, 2999),
        crear_vela(1000, 1999),
    ]

    with pytest.raises(RuntimeError):
        analizar_mercado()


@patch("app.market_analysis.obtener_velas")
def test_rechaza_vela_con_tiempo_invalido(mock_velas):
    vela = crear_vela(1000, 1999)
    vela["close_time"] = "incorrecto"
    mock_velas.return_value = [vela]

    with pytest.raises(RuntimeError):
        analizar_mercado()


@patch("app.market_analysis.obtener_velas")
def test_rechaza_vela_futura(mock_velas):
    mock_velas.return_value = [
        crear_vela(20000, 30000),
    ]

    with patch("app.market_analysis.datetime") as mock_datetime:
        mock_datetime.now.return_value.timestamp.return_value = 10

        with pytest.raises(RuntimeError):
            analizar_mercado()


@patch("app.market_analysis.clasificar_regimen")
@patch("app.market_analysis.obtener_velas")
def test_descarta_ultima_vela_abierta(
    mock_velas,
    mock_clasificar,
):
    velas = crear_velas_cerradas(21)

    velas.append(
        crear_vela(
            50000,
            1_000_000,
            "4050",
        )
    )

    mock_velas.return_value = velas

    mock_clasificar.return_value = {
        "regimen": "LATERAL"
    }

    with patch("app.market_analysis.datetime") as mock_datetime:
        mock_datetime.now.return_value.timestamp.return_value = 1000

        resultado = analizar_mercado()

    assert resultado["velas_analizadas"] == 21

    mock_clasificar.assert_called_once_with(
        [
            Decimal(str(4000 + i))
            for i in range(21)
        ]
    )


@patch("app.market_analysis.obtener_velas")
def test_no_hay_velas_cerradas(mock_velas):
    mock_velas.return_value = [
        crear_vela(1000, 12000),
    ]

    with patch("app.market_analysis.datetime") as mock_datetime:
        mock_datetime.now.return_value.timestamp.return_value = 10

        with pytest.raises(RuntimeError):
            analizar_mercado()


@patch("app.market_analysis.obtener_velas")
def test_rechaza_menos_de_21_velas_cerradas(mock_velas):
    mock_velas.return_value = crear_velas_cerradas(20)

    with patch("app.market_analysis.datetime") as mock_datetime:
        mock_datetime.now.return_value.timestamp.return_value = 1000

        with pytest.raises(RuntimeError):
            analizar_mercado()