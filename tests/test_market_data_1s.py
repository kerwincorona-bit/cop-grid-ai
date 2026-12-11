from decimal import Decimal
from unittest.mock import patch

from app.market_data import obtener_velas_un_segundo


def test_construye_velas_de_un_segundo_con_operaciones_reales():
    import time

    # Fija las dos primeras operaciones dentro del mismo segundo UTC.
    # Así la prueba no falla aleatoriamente al cruzar un límite de segundo.
    base_ms = (int(time.time() * 1000) // 1000) * 1000 - 3000
    trades = [
        {"a": 1, "p": "4000", "q": "2", "T": base_ms + 100},
        {"a": 2, "p": "4002", "q": "3", "T": base_ms + 400},
        {"a": 3, "p": "3999", "q": "1.5", "T": base_ms + 1200},
    ]
    with patch("app.market_data._consultar", return_value=trades) as consulta:
        velas = obtener_velas_un_segundo(segundos=5)
    assert len(velas) == 2
    assert velas[0]["open"] == Decimal("4000")
    assert velas[0]["high"] == Decimal("4002")
    assert velas[0]["low"] == Decimal("4000")
    assert velas[0]["close"] == Decimal("4002")
    assert velas[0]["volume"] == Decimal("5")
    assert velas[1]["close"] == Decimal("3999")
    assert velas[1]["volume"] == Decimal("1.5")
    assert consulta.call_args.args[0] == "/api/v3/aggTrades"


def test_no_inventa_velas_en_segundos_sin_operaciones():
    with patch("app.market_data._consultar", return_value=[]):
        assert obtener_velas_un_segundo(segundos=10) == []


def test_rechaza_periodo_un_segundo_fuera_de_limite():
    import pytest
    with pytest.raises(ValueError):
        obtener_velas_un_segundo(segundos=121)


def test_rechaza_operaciones_agregadas_invalidas():
    import pytest
    with patch("app.market_data._consultar", return_value=[{"a": 1, "p": "0", "q": "2", "T": 1}]):
        with pytest.raises(RuntimeError):
            obtener_velas_un_segundo(segundos=60)


def test_rechaza_ventana_si_binance_alcanza_el_limite_de_1000_operaciones():
    import pytest
    trades = [
        {"a": i, "p": "4000", "q": "1", "T": 0}
        for i in range(1000)
    ]
    with patch("app.market_data._consultar", return_value=trades):
        with pytest.raises(RuntimeError, match="demasiadas operaciones"):
            obtener_velas_un_segundo(segundos=60)


def test_agrega_operaciones_en_velas_de_cinco_segundos():
    import time
    base_ms = (int(time.time() * 1000) // 5000) * 5000 - 10000
    trades = [
        {"a": 1, "p": "4000", "q": "2", "T": base_ms + 500},
        {"a": 2, "p": "4003", "q": "1", "T": base_ms + 4200},
        {"a": 3, "p": "3998", "q": "4", "T": base_ms + 6200},
    ]
    with patch("app.market_data._consultar", return_value=trades):
        velas = obtener_velas_un_segundo(segundos=20, tamano_vela=5)
    assert len(velas) == 2
    assert velas[0]["open"] == Decimal("4000")
    assert velas[0]["high"] == Decimal("4003")
    assert velas[0]["close"] == Decimal("4003")
    assert velas[0]["volume"] == Decimal("3")
    assert velas[0]["close_time"] == velas[0]["open_time"] + 4999
    assert velas[1]["open"] == Decimal("3998")
    assert velas[1]["volume"] == Decimal("4")
