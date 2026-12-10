
from decimal import Decimal

import pytest

from app.grid_range import calcular_rango_grid


def crear_velas(cantidad=20):
    velas = []

    for i in range(cantidad):
        velas.append({
            "open_time": 1000 + i * 1000,
            "close_time": 1500 + i * 1000,
            "low": "90" if i == 0 else "100",
            "high": "130" if i == 19 else "110",
        })

    return velas


def test_calcula_rango_con_velas_cerradas():
    velas = crear_velas()

    resultado = calcular_rango_grid(
        velas,
        ahora_ms=100000,
    )

    assert resultado["limite_inferior"] == Decimal("90")
    assert resultado["limite_superior"] == Decimal("130")
    assert resultado["nivel_compra"] == Decimal("106")
    assert resultado["nivel_venta"] == Decimal("114")
    assert resultado["niveles_compra"] == [Decimal("94"), Decimal("98"), Decimal("102"), Decimal("106")]
    assert resultado["niveles_venta"] == [Decimal("114"), Decimal("118"), Decimal("122"), Decimal("126")]
    assert resultado["velas_analizadas"] == 20
    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False


def test_descarta_vela_que_no_ha_cerrado():
    velas = crear_velas()

    velas.append({
        "open_time": 50000,
        "close_time": 100000,
        "low": "1",
        "high": "1000",
    })

    resultado = calcular_rango_grid(
        velas,
        ahora_ms=100000,
    )

    assert resultado["limite_inferior"] == Decimal("90")
    assert resultado["limite_superior"] == Decimal("130")
    assert resultado["velas_analizadas"] == 20


def test_rechaza_historial_insuficiente():
    velas = crear_velas(19)

    with pytest.raises(ValueError):
        calcular_rango_grid(velas, 100000)


def test_rechaza_velas_no_validas():
    with pytest.raises(ValueError):
        calcular_rango_grid("incorrecto", 100000)


def test_rechaza_precio_invalido():
    velas = crear_velas()
    velas[0]["low"] = "NaN"

    with pytest.raises(ValueError):
        calcular_rango_grid(velas, 100000)


def test_rechaza_minimo_superior_al_maximo():
    velas = crear_velas()
    velas[0]["low"] = "150"
    velas[0]["high"] = "120"

    with pytest.raises(ValueError):
        calcular_rango_grid(velas, 100000)


def test_rechaza_rango_sin_amplitud():
    velas = crear_velas()

    for vela in velas:
        vela["low"] = "100"
        vela["high"] = "100"

    with pytest.raises(ValueError):
        calcular_rango_grid(velas, 100000)


def test_rechaza_niveles_insuficientes():
    velas = crear_velas()

    with pytest.raises(ValueError):
        calcular_rango_grid(
            velas,
            ahora_ms=100000,
            niveles=2,
        )


def test_rechaza_tiempos_duplicados():
    velas = crear_velas()
    velas[1]["open_time"] = velas[0]["open_time"]

    with pytest.raises(ValueError):
        calcular_rango_grid(velas, 100000)

import app.grid_range as grid_range


def test_obtener_rango_grid_binance(monkeypatch):
    velas = crear_velas()
    llamadas = {}

    def obtener_velas_falsa(**kwargs):
        llamadas.update(kwargs)
        return velas

    monkeypatch.setattr(
        grid_range,
        "obtener_velas",
        obtener_velas_falsa,
    )

    monkeypatch.setattr(
        grid_range.time,
        "time_ns",
        lambda: 100_000_000_000,
    )

    resultado = grid_range.obtener_rango_grid_binance()

    assert llamadas["simbolo"] == "USDTCOP"
    assert llamadas["intervalo"] == "1h"
    assert llamadas["limite"] == 100

    assert resultado["limite_inferior"] == Decimal("90")
    assert resultado["limite_superior"] == Decimal("130")
    assert resultado["simbolo"] == "USDTCOP"
    assert resultado["intervalo"] == "1h"
    assert resultado["fuente"] == "BINANCE_PUBLICA"
    assert resultado["modo"] == "DEMO"
    assert resultado["operaciones_reales"] is False


def test_binance_grid_rechaza_historial_insuficiente(monkeypatch):
    monkeypatch.setattr(
        grid_range,
        "obtener_velas",
        lambda **kwargs: crear_velas(19),
    )

    monkeypatch.setattr(
        grid_range.time,
        "time_ns",
        lambda: 100_000_000_000,
    )

    with pytest.raises(ValueError):
        grid_range.obtener_rango_grid_binance()

