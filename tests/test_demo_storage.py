from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from app.demo_storage import (
    guardar_portafolio,
    cargar_portafolio,
    ejecutar_sesion_demo,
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
    assert cargar_portafolio("demo-1", ruta_db)["cop"] == Decimal("600000")


def test_rechaza_portafolio_no_demo(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["modo"] = "REAL"
    with pytest.raises(ValueError):
        guardar_portafolio(portafolio, "demo-1", tmp_path / "demo.db")


def test_rechaza_operaciones_reales_activadas(tmp_path):
    portafolio = crear_portafolio_demo()
    portafolio["operaciones_reales"] = True
    with pytest.raises(ValueError):
        guardar_portafolio(portafolio, "demo-1", tmp_path / "demo.db")


def test_portafolio_no_encontrado(tmp_path):
    with pytest.raises(ValueError, match="no encontrado"):
        cargar_portafolio("inexistente", tmp_path / "demo.db")


def test_rechaza_identificador_vacio(tmp_path):
    with pytest.raises(ValueError, match="Identificador"):
        guardar_portafolio(crear_portafolio_demo(), " ", tmp_path / "demo.db")


def test_fallo_de_operacion_hace_rollback_completo(tmp_path):
    ruta = tmp_path / "rollback.db"
    inicial = crear_portafolio_demo()

    def falla(portafolio):
        portafolio["cop"] = Decimal("1")
        portafolio["historial"].clear()
        raise RuntimeError("fallo deliberado")

    with pytest.raises(RuntimeError):
        ejecutar_sesion_demo("sesion-rollback", inicial, falla, ruta)

    with pytest.raises(ValueError, match="no encontrado"):
        cargar_portafolio("sesion-rollback", ruta)


def test_fallo_no_corrompe_sesion_existente(tmp_path):
    ruta = tmp_path / "rollback-existing.db"
    inicial = crear_portafolio_demo()
    guardar_portafolio(inicial, "sesion", ruta)

    def falla(portafolio):
        portafolio["cop"] = Decimal("0")
        raise RuntimeError("fallo deliberado")

    with pytest.raises(RuntimeError):
        ejecutar_sesion_demo("sesion", inicial, falla, ruta)
    assert cargar_portafolio("sesion", ruta) == inicial


def test_dos_solicitudes_concurrentes_no_pierden_actualizaciones(tmp_path):
    ruta = tmp_path / "concurrencia.db"
    inicial = crear_portafolio_demo()

    def incrementar(_):
        def operacion(portafolio):
            portafolio["cop"] += Decimal("1")
            return portafolio["cop"]

        return ejecutar_sesion_demo("sesion-compartida", inicial, operacion, ruta)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(incrementar, range(2)))

    final = cargar_portafolio("sesion-compartida", ruta)
    assert final["cop"] == Decimal("500002")
