from decimal import Decimal

import pytest

from app.demo_storage import (
    guardar_portafolio,
    cargar_portafolio,
)


def crear_portafolio_demo():
    return {
        "cop": Decimal("500000"),
        "usdt": Decimal("125"),
        "modo": "DEMO",
        "operaciones_reales": False,
        "historial": [
            {
                "tipo": "COMPRA_USDT",
                "precio": Decimal("4000"),
                "cop_utilizados": Decimal("100000"),
                "usdt_recibidos": Decimal("24.975"),
                "comision": Decimal("0.001"),
            }
        ],
        "grid_estado": {
            "compra_bloqueada": True,
            "venta_bloqueada": False,
        },
    }


def test_guardar_y_cargar_portafolio(tmp_path):
    ruta_db = tmp_path / "demo.db"
    original = crear_portafolio_demo()

    guardar_portafolio(original, "demo-1", ruta_db)

    recuperado = cargar_portafolio("demo-1", ruta_db)

    assert recuperado == original
    assert recuperado["cop"] == Decimal("500000")
    assert recuperado["usdt"] == Decimal("125")
    assert recuperado["historial"][0]["precio"] == Decimal("4000")
    assert recuperado["grid_estado"]["compra_bloqueada"] is True
    assert recuperado["operaciones_reales"] is False


def test_actualizar_portafolio_existente(tmp_path):
    ruta_db = tmp_path / "demo.db"
    portafolio = crear_portafolio_demo()

    guardar_portafolio(portafolio, "demo-1", ruta_db)

    portafolio["cop"] = Decimal("600000")

    guardar_portafolio(portafolio, "demo-1", ruta_db)

    recuperado = cargar_portafolio("demo-1", ruta_db)

    assert recuperado["cop"] == Decimal("600000")


def test_rechaza_portafolio_no_demo(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["modo"] = "REAL"

    with pytest.raises(ValueError):
        guardar_portafolio(
            portafolio,
            "demo-1",
            tmp_path / "demo.db",
        )


def test_rechaza_operaciones_reales_activadas(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["operaciones_reales"] = True

    with pytest.raises(ValueError):
        guardar_portafolio(
            portafolio,
            "demo-1",
            tmp_path / "demo.db",
        )


def test_portafolio_no_encontrado(tmp_path):
    with pytest.raises(ValueError, match="no encontrado"):
        cargar_portafolio(
            "inexistente",
            tmp_path / "demo.db",
        )


def test_rechaza_identificador_vacio(tmp_path):
    with pytest.raises(ValueError, match="Identificador"):
        guardar_portafolio(
            crear_portafolio_demo(),
            " ",
            tmp_path / "demo.db",
        )
